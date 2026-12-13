#!/bin/bash
set -euo pipefail
SDK=~/workspace/android-build/android-sdk; JDK=~/workspace/android-build/jdk; BT=$SDK/build-tools/34.0.0
ANDROID_JAR=$SDK/platforms/android-34/android.jar
SRC=~/workspace/black-rain-gm/native
OUT=~/workspace/your_files/black-rain-gm/black-rain-gm-native.apk
BUILD=$SRC/out; KS=~/workspace/android-build/manual-build/debug.keystore
export PATH="$JDK/bin:$PATH"
rm -rf "$BUILD"; mkdir -p "$BUILD/classes" "$BUILD/dex" "$BUILD/gen"
"$BT/aapt" package -f -m -J "$BUILD/gen" -M "$SRC/AndroidManifest.xml" -S "$SRC/res" -A "$SRC/assets" -I "$ANDROID_JAR" -F "$BUILD/unsigned.apk"
javac -encoding UTF-8 --release 8 -cp "$ANDROID_JAR" -d "$BUILD/classes" "$BUILD/gen/com/ghfor10/blackraingm/R.java" "$SRC/src/com/ghfor10/blackraingm/MainActivity.java"
"$BT/d8" --lib "$ANDROID_JAR" --output "$BUILD/dex" $(find "$BUILD/classes" -name "*.class")
(cd "$BUILD/dex" && "$BT/aapt" add "$BUILD/unsigned.apk" classes.dex >/dev/null)
"$BT/zipalign" -f 4 "$BUILD/unsigned.apk" "$BUILD/aligned.apk"
mkdir -p "$(dirname "$OUT")"
"$BT/apksigner" sign --ks "$KS" --ks-key-alias androiddebugkey --ks-pass pass:android --key-pass pass:android --out "$OUT" "$BUILD/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT" | head -5
"$BT/aapt" dump badging "$OUT" | head -8
ls -l "$OUT"
