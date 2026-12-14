#!/bin/bash
# Assemble APK manually from Unity-generated Gradle project (Gradle daemon
# cannot run in this sandbox). Usage: assemble_apk.sh <gradleDir> <outApk>
set -e
G="$1"; OUT="$2"
SDK="$HOME/Unity/Hub/Editor/6000.3.30f1/Editor/Data/PlaybackEngines/AndroidPlayer/SDK"
BT="$SDK/build-tools/36.0.0"
AJAR="$SDK/platforms/android-35/android.jar"
JDK="$HOME/Unity/Hub/Editor/6000.3.30f1/Editor/Data/PlaybackEngines/AndroidPlayer/OpenJDK/bin"
export PATH="$JDK:$PATH"
WORK="$(mktemp -d /root/apkwork.XXXXXX)"
echo "work=$WORK"

# merged manifest (written explicitly; permissions/features from Unity manifest)
python3 - "$G" "$WORK" <<'PY'
import sys, pathlib, re
G, W = sys.argv[1], sys.argv[2]
unity = pathlib.Path(G, "unityLibrary/src/main/AndroidManifest.xml").read_text()
perms = "\n".join(re.findall(r'<uses-(?:permission|feature)[^>]*/>', unity))
act = re.search(r'<activity[^>]*android:name="([^"]+)"', unity)
act_name = act.group(1) if act else "com.unity3d.player.UnityPlayerActivity"
thm = re.search(r'<activity[^>]*android:theme="([^"]+)"', unity)
act_theme = thm.group(1) if thm else "@style/UnityThemeSelector"
manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.ghfor10.blackrainunity"
    android:versionCode="1" android:versionName="1.0"
    android:installLocation="preferExternal">
  <uses-sdk android:minSdkVersion="25" android:targetSdkVersion="35" />
{perms}
  <application android:label="@string/app_name" android:icon="@mipmap/app_icon"
      android:appCategory="game" android:enableOnBackInvokedCallback="true"
      android:extractNativeLibs="true" android:hardwareAccelerated="false">
    <activity android:name="{act_name}"
        android:exported="true" android:launchMode="singleTask" android:enabled="true"
        android:screenOrientation="landscape" android:resizeableActivity="true"
        android:theme="{act_theme}"
        android:configChanges="mcc|mnc|locale|touchscreen|keyboard|keyboardHidden|navigation|orientation|screenLayout|uiMode|screenSize|smallestScreenSize|fontScale|layoutDirection|density">
      <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
      </intent-filter>
      <meta-data android:name="unityplayer.UnityActivity" android:value="true" />
      <meta-data android:name="android.app.lib_name" android:value="game" />
      <meta-data android:name="notch_support" android:value="true" />
      <meta-data android:name="WindowManagerPreference:FreeformWindowSize" android:value="@string/FreeformWindowSize_maximize" />
      <meta-data android:name="WindowManagerPreference:FreeformWindowOrientation" android:value="@string/FreeformWindowOrientation_landscape" />
      <layout android:minHeight="300px" android:minWidth="400px" />
    </activity>
    <meta-data android:name="unity.splash-mode" android:value="0" />
    <meta-data android:name="unity.splash-enable" android:value="True" />
    <meta-data android:name="unity.launch-fullscreen" android:value="True" />
    <meta-data android:name="unity.render-outside-safearea" android:value="True" />
    <meta-data android:name="notch.config" android:value="portrait|landscape" />
    <meta-data android:name="unity.auto-report-fully-drawn" android:value="true" />
    <meta-data android:name="unity.strip-engine-code" android:value="true" />
    <meta-data android:name="unity.run-without-focus" android:value="false" />
    <meta-data android:name="unity.auto-set-game-state" android:value="true" />
  </application>
  <supports-screens android:smallScreens="true" android:normalScreens="true"
      android:largeScreens="true" android:xlargeScreens="true" android:anyDensity="true" />
</manifest>
"""
pathlib.Path(W, "AndroidManifest.xml").write_text(manifest)
print("manifest ok")
PY

# resources: launcher + unityLibrary
mkdir -p "$WORK/res"
cp -r "$G/launcher/src/main/res/." "$WORK/res/"
cp -r "$G/unityLibrary/src/main/res/." "$WORK/res/"
cp "$G/launcher/src/main/res/values/strings.xml" "$WORK/res/values/appname.xml"
# remove AppCompat-dependent style parents (classic Activity build)
python3 - "$WORK" <<'PYEOF'
import pathlib, re, sys
for f in pathlib.Path(sys.argv[1], "res").rglob("styles.xml"):
    t = f.read_text()
    t = t.replace('parent="Theme.AppCompat.Light.NoActionBar"', 'parent="android:Theme.Material.Light.NoActionBar.Fullscreen"')
    f.write_text(t)
PYEOF
"$BT/aapt2" compile --dir "$WORK/res" -o "$WORK/res.zip"
"$BT/aapt2" link -o "$WORK/base.apk" -I "$AJAR" \
  --manifest "$WORK/AndroidManifest.xml" \
  -A "$G/unityLibrary/src/main/assets" \
  --java "$WORK/gen" \
  "$WORK/res.zip"

# java: UnityPlayerGameActivity + generated R
mkdir -p "$WORK/classes" "$WORK/dex"
find "$G/unityLibrary/src/main/java" "$WORK/gen" -name "*.java" > "$WORK/sources.txt"
"$JDK/javac" -source 17 -target 17 -cp "$AJAR:$G/unityLibrary/libs/unity-classes.jar" \
  -d "$WORK/classes" @"$WORK/sources.txt"

# dex: compiled classes + unity-classes.jar + common.aar classes
mkdir -p "$WORK/common" && cd "$WORK/common" && unzip -oq "$G/unityLibrary/libs/common.aar" classes.jar && mv classes.jar common-classes.jar
"$BT/d8" --release --min-api 25 --lib "$AJAR" --output "$WORK/dex" \
  "$WORK/classes/com/unity3d/player/"*.class \
  "$G/unityLibrary/libs/unity-classes.jar" \
  "$WORK/common/common-classes.jar" 2>/dev/null || \
"$BT/d8" --release --min-api 25 --lib "$AJAR" --output "$WORK/dex" \
  $(find "$WORK/classes" -name "*.class") \
  "$G/unityLibrary/libs/unity-classes.jar" \
  "$WORK/common/common-classes.jar"

# package: base + dex + native libs
cp "$WORK/base.apk" "$WORK/unsigned.apk"
cd "$WORK/dex" && zip -q "$WORK/unsigned.apk" classes*.dex
mkdir -p "$WORK/lib/arm64-v8a"
cp "$G/unityLibrary/src/main/jniLibs/arm64-v8a/"*.so "$WORK/lib/arm64-v8a/"
cd "$WORK" && zip -q -9 -r unsigned.apk lib

"$BT/zipalign" -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"

# sign with debug keystore
KS="$HOME/workspace/android-build/manual-build/debug.keystore"
"$BT/apksigner" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
  --out "$OUT" "$WORK/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT" | head -5
ls -lh "$OUT"
echo "ASSEMBLE-OK work=$WORK"
