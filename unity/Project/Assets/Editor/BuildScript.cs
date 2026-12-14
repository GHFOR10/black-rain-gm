using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class BuildScript
{
    public static void Setup()
    {
        PlayerSettings.companyName = "GM";
        PlayerSettings.productName = "باران سیاه";
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.ghfor10.blackrainunity");
        PlayerSettings.bundleVersion = "1.1";
        PlayerSettings.Android.bundleVersionCode = 2;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel25;
        PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevel35;
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
        PlayerSettings.allowedAutorotateToPortrait = false;
        PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
        PlayerSettings.allowedAutorotateToLandscapeLeft = true;
        PlayerSettings.allowedAutorotateToLandscapeRight = true;
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
        PlayerSettings.Android.applicationEntry = AndroidApplicationEntry.Activity;
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android,
            new[] { UnityEngine.Rendering.GraphicsDeviceType.OpenGLES3,
                    UnityEngine.Rendering.GraphicsDeviceType.Vulkan });

        // AlwaysIncluded shaders (runtime Shader.Find must not be stripped)
        var gs = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
        var arr = gs.FindProperty("m_AlwaysIncludedShaders");
        string[] shaderNames = { "Standard", "Sprites/Default", "Particles/Standard Unlit", "BlackRain/Post", "UI/Default", "Skybox/Procedural" };
        arr.arraySize = shaderNames.Length;
        for (int i = 0; i < shaderNames.Length; i++)
            arr.GetArrayElementAtIndex(i).objectReferenceValue = Shader.Find(shaderNames[i]);
        gs.ApplyModifiedProperties();

        // SFG2-style optimization: ASTC compressed textures on Android
        EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources/Textures" }))
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            var imp = AssetImporter.GetAtPath(path) as TextureImporter;
            if (imp == null) continue;
            imp.mipmapEnabled = true;
            imp.anisoLevel = 4;
            imp.filterMode = FilterMode.Trilinear;
            var ps = imp.GetPlatformTextureSettings("Android");
            ps.overridden = true;
            ps.format = TextureImporterFormat.ASTC_6x6;
            ps.compressionQuality = 100;
            ps.maxTextureSize = 2048;
            imp.SetPlatformTextureSettings(ps);
            imp.SaveAndReimport();
        }

        // icon
        var icon = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/icon.png");
        if (icon != null)
        {
            var sizes = PlayerSettings.GetIconSizes(NamedBuildTarget.Android, IconKind.Application);
            var icons = new Texture2D[sizes.Length];
            for (int i = 0; i < sizes.Length; i++) icons[i] = icon;
            PlayerSettings.SetIcons(NamedBuildTarget.Android, icons, IconKind.Application);
        }

        // scene with bootstrap
        Directory.CreateDirectory("Assets/Scenes");
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var go = new GameObject("Game");
        go.AddComponent<Game>();
        EditorSceneManager.SaveScene(scene, "Assets/Scenes/Main.unity");
        EditorBuildSettings.scenes = new[]
        {
            new EditorBuildSettingsScene("Assets/Scenes/Main.unity", true)
        };
        AssetDatabase.SaveAssets();
        Debug.Log("SETUP-OK");
    }

    public static void BuildLinux()
    {
        Setup();
        string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "../../BuildLinux"));
        Directory.CreateDirectory(outDir);
        var opts = new BuildPlayerOptions
        {
            scenes = new[] { "Assets/Scenes/Main.unity" },
            locationPathName = Path.Combine(outDir, "BlackRain"),
            target = BuildTarget.StandaloneLinux64,
            options = BuildOptions.None
        };
        var report = BuildPipeline.BuildPlayer(opts);
        Debug.Log("LINUX-BUILD: " + report.summary.result + " errors=" + report.summary.totalErrors);
    }

    public static void BuildAndroid()
    {
        Setup();
        string outDir = Path.GetFullPath(Path.Combine(Application.dataPath, "../../Build"));
        Directory.CreateDirectory(outDir);
        EditorUserBuildSettings.exportAsGoogleAndroidProject = true;
        string apk = Path.Combine(outDir, "GradleProject");
        var opts = new BuildPlayerOptions
        {
            scenes = new[] { "Assets/Scenes/Main.unity" },
            locationPathName = apk,
            target = BuildTarget.Android,
            options = BuildOptions.None
        };
        var report = BuildPipeline.BuildPlayer(opts);
        Debug.Log("BUILD-RESULT: " + report.summary.result +
                  " size=" + report.summary.totalSize +
                  " errors=" + report.summary.totalErrors);
        if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
            EditorApplication.Exit(2);
    }
}
