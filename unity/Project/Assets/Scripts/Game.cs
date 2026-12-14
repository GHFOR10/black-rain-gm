using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

// باران سیاه — Unity FPS zombie game. Everything is built at runtime from
// Resources (Blender FBX models, procedural textures, generated sounds).
public class Game : MonoBehaviour
{
    // ---------- state ----------
    enum State { Menu, Playing, Paused, Over }
    State state = State.Menu;
    float health = 100f, maxHealth = 100f;
    int ammo = 30, magSize = 30, reserve = 120, healCharges = 2;
    int score = 0, kills = 0, wave = 0, toSpawn = 0, spawnedThisWave = 0;
    float spawnTimer = 0f, betweenWaves = 0f;
    bool reloading = false;
    float lastShot = -9f, fireHeld = 0f;
    float yaw = 0f, pitch = 0f, bobT = 0f;
    Vector3 playerPos = new Vector3(0, 0, -34);
    float recoil = 0f, shake = 0f, hurtFlash = 0f, hitmarkT = 0f;
    int qualityLevel = 2; float fpsAcc = 0f; int fpsFrames = 0; float fpsTimer = 0f;

    Camera cam; Transform camT, gunT, muzzleT;
    Light sun, muzzleLight;
    readonly List<Light> fireLights = new List<Light>();
    readonly List<Zombie> zombies = new List<Zombie>();
    readonly List<Pickup> pickups = new List<Pickup>();
    GameObject zombiePrefab, gunPrefab;
    Font faFont;
    readonly Dictionary<string, Texture2D> texCache = new Dictionary<string, Texture2D>();
    readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
    AudioSource[] pool; int poolIdx = 0;

    // UI
    Canvas canvas; Text hudText, waveText, centerText, titleText, subText, btnText;
    Image healthBar, hurtImg, hitmark, menuPanel;
    GameObject hudRoot, menuRoot, joyBase, joyKnob;
    Vector2 joyVec = Vector2.zero; int joyFinger = -1, aimFinger = -1;
    Vector2 joyCenter, aimLast;
    bool fireDown = false;

    static string Fa(string s) { return Persian.Shape(s); }

    void Awake()
    {
        Screen.orientation = ScreenOrientation.LandscapeLeft;
        Screen.sleepTimeout = SleepTimeout.NeverSleep;
        QualitySettings.vSyncCount = 0;
        Application.targetFrameRate = 60;
        faFont = Resources.Load<Font>("Fonts/Persian");
        BuildEnvironment();
        BuildPlayer();
        BuildAudio();
        BuildUI();
        ShowMenu(false);
        foreach (var a in System.Environment.GetCommandLineArgs())
            if (a == "-brshot") StartCoroutine(ShotCo());
    }

    IEnumerator ShotCo()
    {
        Debug.Log("BRSHOT start");
        QualitySettings.shadows = ShadowQuality.Disable;
        var pf = camT.GetComponent<PostFX>(); if (pf != null) pf.enabled = false;
        yield return new WaitForSecondsRealtime(1.5f);
        Debug.Log("BRSHOT starting game");
        StartGame();
        Debug.Log("BRSHOT game started");
        playerPos = new Vector3(0, 0, -20); yaw = 0; pitch = -2;
        for (int i = 0; i < 3; i++)
        {
            SpawnZombie();
            var z = zombies[zombies.Count - 1];
            z.transform.position = new Vector3(-2.2f + i * 2.2f, 0, -12f - i * 2.5f);
        }
        yield return new WaitForSecondsRealtime(2.5f);
        Debug.Log("BRSHOT capturing");
        ScreenCapture.CaptureScreenshot("/tmp/br-shot.png");
        yield return new WaitForSecondsRealtime(1.5f);
        Debug.Log("BRSHOT quit");
        Application.Quit();
    }

    // ================= environment =================
    Texture2D Tex(string name)
    {
        Texture2D t;
        if (texCache.TryGetValue(name, out t)) return t;
        t = Resources.Load<Texture2D>("Textures/" + name);
        texCache[name] = t; return t;
    }

    void FixMaterials(GameObject root)
    {
        foreach (var r in root.GetComponentsInChildren<Renderer>(true))
        {
            var mats = r.sharedMaterials;
            for (int i = 0; i < mats.Length; i++)
            {
                if (mats[i] == null) continue;
                string n = mats[i].name.ToLowerInvariant();
                var m = new Material(Shader.Find("Standard"));
                m.name = mats[i].name;
                Color col = Color.white; float smooth = 0.25f, metal = 0f;
                string texName = null;
                if (n.Contains("brickdark")) { texName = "brick_dark"; smooth = .22f; col = new Color(1.05f,1.02f,1f); }
                else if (n.Contains("brick")) { texName = "brick"; smooth = .35f; }
                else if (n.Contains("stone")) { texName = "stone"; smooth = .3f; }
                else if (n.Contains("asphalt")) { texName = "asphalt"; smooth = .38f; metal = .02f; col = new Color(1.12f, 1.12f, 1.15f); }
                else if (n.Contains("sidewalk")) { texName = "sidewalk"; smooth = .3f; col = new Color(1.1f,1.08f,1.02f); }
                else if (n.Contains("windowlit")) { texName = "window_lit"; m.SetColor("_EmissionColor", new Color(1f, .72f, .35f) * .18f); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("windowfire")) { texName = "window_fire"; m.SetColor("_EmissionColor", new Color(1f, .38f, .08f) * .9f); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("windowdark")) { texName = "window_dark"; smooth = .95f; metal = .55f; col = new Color(.85f,.95f,1.15f); }
                else if (n.Contains("window")) { texName = "window_dark"; smooth = .9f; metal = .3f; }
                else if (n.Contains("wood")) { texName = "wood"; smooth = .3f; }
                else if (n.Contains("rust") || n.Contains("metal")) { texName = "rust_metal"; smooth = .55f; metal = .65f; }
                else if (n.Contains("carbodyblue")) { texName = "car_body"; smooth = .85f; metal = .5f; col = new Color(.45f, .6f, 1.1f); }
                else if (n.Contains("carbodygrey") || n.Contains("carbodygray")) { texName = "car_body"; smooth = .8f; metal = .5f; col = new Color(.85f, .88f, .92f); }
                else if (n.Contains("car")) { texName = "car_body"; smooth = .85f; metal = .5f; }
                else if (n.Contains("roof")) { texName = "roof"; smooth = .2f; }
                else if (n.Contains("awningteal")) { texName = "awning"; smooth = .4f; col = new Color(.35f, .95f, .9f); }
                else if (n.Contains("awning")) { texName = "awning"; smooth = .4f; }
                else if (n.Contains("signhotel")) { texName = "sign_hotel"; m.SetColor("_EmissionColor", new Color(1f, .6f, .25f) * .12f); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("signbakery")) { texName = "sign_bakery"; m.SetColor("_EmissionColor", new Color(1f, .85f, .5f) * .12f); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("sign")) { texName = "sign_cafe"; m.SetColor("_EmissionColor", new Color(.2f, .9f, 1f) * .12f); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("zombieskin") || n.Contains("skin")) { texName = "zombie_skin"; smooth = .45f; }
                else if (n.Contains("zombieclothred")) { texName = "zombie_cloth"; smooth = .15f; col = new Color(1.15f, .45f, .4f); }
                else if (n.Contains("zombiecloth") || n.Contains("cloth")) { texName = "zombie_cloth"; smooth = .15f; }
                else if (n.Contains("gun")) { texName = "gun_metal"; smooth = .7f; metal = .85f; }
                else if (n.Contains("charred")) { col = new Color(.04f, .035f, .03f); smooth = .15f; }
                else if (n.Contains("cone")) { col = new Color(.95f, .42f, .08f); smooth = .5f; }
                else if (n.Contains("sandbag")) { texName = "sidewalk"; col = new Color(.62f, .55f, .38f); smooth = .1f; }
                else if (n.Contains("trim")) { texName = "stone"; col = new Color(1.05f, 1.0f, .9f); smooth = .4f; }
                else if (n.Contains("roadline")) { col = new Color(.85f, .8f, .55f); smooth = .7f; }
                else if (n.Contains("metaldark")) { texName = "gun_metal"; col = new Color(.55f, .58f, .65f); smooth = .6f; metal = .8f; }
                else if (n.Contains("gungrip")) { col = new Color(.12f, .1f, .09f); smooth = .35f; }
                else if (n.Contains("handskin")) { texName = "zombie_skin"; col = new Color(1.25f, 1.05f, .9f); smooth = .5f; }
                else if (n.Contains("sightglow")) { col = new Color(.3f, 0, 0); m.SetColor("_EmissionColor", new Color(2.6f, .2f, .1f)); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("eye")) { col = new Color(.2f, 0, 0); m.SetColor("_EmissionColor", new Color(3f, .15f, .05f)); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("lampglow") || n.Contains("lamp")) { col = new Color(.9f, .88f, .8f); smooth = .6f; metal = .3f; }
                else if (n.Contains("fire")) { col = new Color(1f, .4f, .1f); m.SetColor("_EmissionColor", new Color(2.6f, .8f, .15f)); m.EnableKeyword("_EMISSION"); }
                else if (n.Contains("puddle") || n.Contains("water")) { texName = "asphalt"; col = new Color(1.05f, 1.05f, 1.08f); smooth = .35f; }
                else if (n.Contains("tire") || n.Contains("rubber")) { col = new Color(.05f, .05f, .06f); smooth = .3f; }
                else if (n.Contains("hair")) { col = new Color(.08f, .06f, .05f); }
                else if (n.Contains("blood") || n.Contains("wound")) { col = new Color(.35f, .02f, .02f); smooth = .8f; }
                else if (n.Contains("teeth") || n.Contains("bone")) { col = new Color(.85f, .8f, .65f); }
                if (texName != null) { var tx = Tex(texName); if (tx != null) m.mainTexture = tx; }
                m.color = col; m.SetFloat("_Glossiness", smooth); m.SetFloat("_Metallic", metal);
                mats[i] = m;
            }
            r.sharedMaterials = mats;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            r.receiveShadows = true;
        }
    }

    static Bounds BoundsOf(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>(true);
        if (rs.Length == 0) return new Bounds(go.transform.position, Vector3.one);
        Bounds b = rs[0].bounds;
        foreach (var r in rs) b.Encapsulate(r.bounds);
        return b;
    }

    void BuildEnvironment()
    {
        // clear blue daytime sky
        var skySh = Shader.Find("Skybox/Procedural");
        if (skySh != null)
        {
            var sky = new Material(skySh);
            sky.SetFloat("_SunSize", 0.045f);
            sky.SetFloat("_SunSizeConvergence", 6f);
            sky.SetFloat("_AtmosphereThickness", 1.05f);
            sky.SetColor("_SkyTint", new Color(0.32f, 0.58f, 1.0f));
            sky.SetColor("_GroundColor", new Color(0.55f, 0.52f, 0.47f));
            sky.SetFloat("_Exposure", 1.25f);
            RenderSettings.skybox = sky;
        }
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.Linear;
        RenderSettings.fogColor = new Color(0.72f, 0.84f, 0.98f);
        RenderSettings.fogStartDistance = 55f;
        RenderSettings.fogEndDistance = 190f;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Skybox;
        RenderSettings.ambientIntensity = 1.15f;
        RenderSettings.reflectionIntensity = 1.0f;
        QualitySettings.pixelLightCount = 2;
        QualitySettings.shadows = ShadowQuality.All;
        QualitySettings.shadowResolution = ShadowResolution.High;
        QualitySettings.shadowDistance = 95f;
        QualitySettings.shadowCascades = 2;
        QualitySettings.antiAliasing = 4;
        QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable;
        QualitySettings.lodBias = 2.0f;
        QualitySettings.maximumLODLevel = 0;

        var sunGo = new GameObject("Sun");
        sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sun.color = new Color(1f, 0.94f, 0.84f);
        sun.intensity = 1.35f;
        sun.shadows = LightShadows.Soft;
        sun.shadowStrength = 0.92f;
        sun.shadowBias = 0.03f;
        sun.shadowNormalBias = 0.25f;
        sunGo.transform.rotation = Quaternion.Euler(52f, -35f, 0f);
        RenderSettings.sun = sun;

        // street model
        var streetPrefab = Resources.Load<GameObject>("Models/street");
        GameObject street;
        if (streetPrefab != null)
        {
            street = Instantiate(streetPrefab);
            FixMaterials(street);
            Bounds b = BoundsOf(street);
            float len = Mathf.Max(b.size.z, b.size.x);
            float s = 92f / Mathf.Max(1f, len);
            // if street runs along X, rotate to Z
            if (b.size.x > b.size.z) street.transform.rotation = Quaternion.Euler(0, 90, 0);
            street.transform.localScale = Vector3.one * s;
            b = BoundsOf(street);
            street.transform.position -= new Vector3(b.center.x, b.min.y, b.center.z);
            // static batching for performance
            foreach (var t in street.GetComponentsInChildren<Transform>(true))
                t.gameObject.isStatic = true;
            StaticBatchingUtility.Combine(street);
        }
        else
        {
            street = FallbackStreet();
        }

        // lamp + fire lights from empties (or fallback positions)
        var lampPts = new List<Vector3>(); var firePts = new List<Vector3>();
        foreach (var t in street.GetComponentsInChildren<Transform>(true))
        {
            string n = t.name.ToLowerInvariant();
            if (n.StartsWith("lamp") && (n.Contains("light") || n.Contains("point") || n.Length <= 6))
                lampPts.Add(t.position);
            else if (n.StartsWith("fire")) firePts.Add(t.position);
        }
        if (lampPts.Count == 0)
            for (int i = 0; i < 6; i++) lampPts.Add(new Vector3(i % 2 == 0 ? -6.2f : 6.2f, 4.6f, -36 + i * 14));
        if (firePts.Count == 0)
            firePts.AddRange(new[] { new Vector3(-5.5f, .4f, 18), new Vector3(5.8f, .4f, -6),
                                     new Vector3(-6f, .4f, -26), new Vector3(4.5f, .4f, 34) });

        // street lamps stay off in daytime
        foreach (var p in firePts)
        {
            if (fireLights.Count >= 5) break;
            var go = new GameObject("FireLight");
            go.transform.position = p + Vector3.up * 1.1f;
            var l = go.AddComponent<Light>();
            l.type = LightType.Point; l.color = new Color(1f, 0.42f, 0.12f);
            l.intensity = 1.1f; l.range = 11f;
            fireLights.Add(l);
            MakeFire(go.transform.position - Vector3.up * 1.1f);
        }

        // reflection probe for wet look
        var probeGo = new GameObject("Probe");
        probeGo.transform.position = new Vector3(0, 4, 0);
        var probe = probeGo.AddComponent<ReflectionProbe>();
        probe.mode = UnityEngine.Rendering.ReflectionProbeMode.Realtime;
        probe.refreshMode = UnityEngine.Rendering.ReflectionProbeRefreshMode.ViaScripting;
        probe.size = new Vector3(24, 18, 96);
        probe.resolution = 128;
        probe.RenderProbe();

    }

    GameObject FallbackStreet()
    {
        var root = new GameObject("StreetFallback");
        var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
        ground.transform.SetParent(root.transform);
        ground.transform.localScale = new Vector3(16, .2f, 92);
        ground.transform.position = new Vector3(0, -.1f, 0);
        var gm = new Material(Shader.Find("Standard")); gm.mainTexture = Tex("asphalt");
        gm.SetFloat("_Glossiness", .38f); ground.GetComponent<Renderer>().material = gm;
        var brick = new Material(Shader.Find("Standard")); brick.mainTexture = Tex("brick");
        for (int side = -1; side <= 1; side += 2)
            for (int i = 0; i < 8; i++)
            {
                var b = GameObject.CreatePrimitive(PrimitiveType.Cube);
                b.transform.SetParent(root.transform);
                float h = 11 + (i * 37 % 9);
                b.transform.localScale = new Vector3(7, h, 11);
                b.transform.position = new Vector3(side * 11.5f, h / 2, -40 + i * 11.5f);
                b.GetComponent<Renderer>().material = brick;
            }
        return root;
    }

    static Texture2D glowTex;
    void AddGlowSprite(Transform parent, Color col, float size)
    {
        if (glowTex == null)
        {
            glowTex = new Texture2D(128, 128);
            for (int y = 0; y < 128; y++) for (int x = 0; x < 128; x++)
            {
                float d = Vector2.Distance(new Vector2(x, y), new Vector2(64, 64)) / 64f;
                float a = Mathf.Clamp01(1f - d); a *= a;
                glowTex.SetPixel(x, y, new Color(1, 1, 1, a));
            }
            glowTex.Apply();
        }
        var go = new GameObject("Glow");
        go.transform.SetParent(parent, false);
        var sr = go.AddComponent<SpriteRenderer>();
        sr.sprite = Sprite.Create(glowTex, new Rect(0, 0, 128, 128), new Vector2(.5f, .5f), 128f);
        sr.color = col;
        var ssh = Shader.Find("Sprites/Default");
        if (ssh != null) sr.material = new Material(ssh);
        go.transform.localScale = Vector3.one * size;
        go.AddComponent<Billboard>();
    }

    ParticleSystem MakeParticles(string name, int max, Color col, float size, float speed,
                                 float life, Vector3 shapeScale, bool stretch)
    {
        var go = new GameObject(name);
        var ps = go.AddComponent<ParticleSystem>();
        var main = ps.main;
        main.maxParticles = max; main.startLifetime = life;
        main.startSpeed = speed; main.startSize = size;
        main.startColor = col; main.simulationSpace = ParticleSystemSimulationSpace.World;
        var em = ps.emission; em.rateOverTime = max / life;
        var sh = ps.shape; sh.shapeType = ParticleSystemShapeType.Box; sh.scale = shapeScale;
        var r = ps.GetComponent<ParticleSystemRenderer>();
        var psh = Shader.Find("Particles/Standard Unlit");
        r.material = new Material(psh != null ? psh : Shader.Find("Standard"));
        r.material.SetColor("_Color", col);
        if (stretch) { r.renderMode = ParticleSystemRenderMode.Stretch; r.lengthScale = 3.2f; r.velocityScale = 0.12f; }
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        r.receiveShadows = false;
        return ps;
    }

    void MakeFire(Vector3 pos)
    {
        var ps = MakeParticles("Fire", 55, new Color(1f, .48f, .12f, .85f), .55f, 1.6f, .75f,
                               new Vector3(1.6f, .4f, 1.6f), false);
        var main = ps.main; main.startSize = new ParticleSystem.MinMaxCurve(.35f, .8f);
        var col = ps.colorOverLifetime; col.enabled = true;
        var grad = new Gradient();
        grad.SetKeys(
            new[] { new GradientColorKey(new Color(1f, .85f, .35f), 0), new GradientColorKey(new Color(1f, .35f, .05f), .55f), new GradientColorKey(new Color(.25f, .05f, .02f), 1) },
            new[] { new GradientAlphaKey(.95f, 0), new GradientAlphaKey(.7f, .6f), new GradientAlphaKey(0, 1) });
        col.color = grad;
        var vel = ps.velocityOverLifetime; vel.enabled = true;
        vel.space = ParticleSystemSimulationSpace.World;
        vel.x = new ParticleSystem.MinMaxCurve(0f);
        vel.y = new ParticleSystem.MinMaxCurve(2.6f);
        vel.z = new ParticleSystem.MinMaxCurve(0f);
        ps.transform.position = pos + Vector3.up * .25f;
        // smoke
        var smoke = MakeParticles("Smoke", 22, new Color(.12f, .12f, .15f, .35f), 1.5f, 1f, 3.4f,
                                  new Vector3(1.4f, .5f, 1.4f), false);
        var svel = smoke.velocityOverLifetime; svel.enabled = true;
        svel.space = ParticleSystemSimulationSpace.World;
        svel.x = new ParticleSystem.MinMaxCurve(0f);
        svel.y = new ParticleSystem.MinMaxCurve(1.7f);
        svel.z = new ParticleSystem.MinMaxCurve(0f);
        smoke.transform.position = pos + Vector3.up * 1.4f;
    }

    // ================= player & gun =================
    void BuildPlayer()
    {
        var camGo = new GameObject("PlayerCamera");
        camGo.tag = "MainCamera";
        cam = camGo.AddComponent<Camera>();
        camT = camGo.transform;
        cam.fieldOfView = 72f;
        cam.nearClipPlane = .05f; cam.farClipPlane = 240f;
        cam.clearFlags = CameraClearFlags.Skybox;
        cam.backgroundColor = new Color(0.45f, 0.68f, 0.98f);
        cam.allowHDR = false;
        cam.useOcclusionCulling = true;
        camGo.AddComponent<AudioListener>();
        var post = camGo.AddComponent<PostFX>();
        post.Init();

        gunPrefab = Resources.Load<GameObject>("Models/gun");
        GameObject gun;
        if (gunPrefab != null)
        {
            gun = Instantiate(gunPrefab);
            FixMaterials(gun);
            Bounds b = BoundsOf(gun);
            float len = Mathf.Max(b.size.x, Mathf.Max(b.size.y, b.size.z));
            gun.transform.localScale = Vector3.one * (0.82f / Mathf.Max(.01f, len));
        }
        else
        {
            gun = new GameObject("GunFallback");
            var body = GameObject.CreatePrimitive(PrimitiveType.Cube);
            body.transform.SetParent(gun.transform);
            body.transform.localScale = new Vector3(.07f, .11f, .62f);
            var mm = new Material(Shader.Find("Standard")); mm.color = new Color(.1f, .1f, .12f);
            mm.SetFloat("_Metallic", .8f); mm.SetFloat("_Glossiness", .65f);
            body.GetComponent<Renderer>().material = mm;
        }
        foreach (var c in gun.GetComponentsInChildren<Collider>(true)) Destroy(c);
        gunT = gun.transform;
        gunT.SetParent(camT, false);
        gunT.localPosition = new Vector3(.27f, -.25f, .52f);
        gunT.localRotation = Quaternion.identity;

        muzzleT = new GameObject("Muzzle").transform;
        muzzleT.SetParent(gunT, false);
        muzzleT.localPosition = new Vector3(0, .04f, .48f);
        muzzleLight = muzzleT.gameObject.AddComponent<Light>();
        muzzleLight.type = LightType.Point;
        muzzleLight.color = new Color(1f, .72f, .35f);
        muzzleLight.range = 11f; muzzleLight.intensity = 0f;
        AddGlowSprite(muzzleT, new Color(1f, .8f, .45f, 0f), .55f);

        zombiePrefab = Resources.Load<GameObject>("Models/zombie");
        UpdateCamera(0f);
    }

    void BuildAudio()
    {
        pool = new AudioSource[10];
        for (int i = 0; i < pool.Length; i++)
        {
            pool[i] = gameObject.AddComponent<AudioSource>();
            pool[i].playOnAwake = false;
        }
    }

    AudioClip Clip(string n)
    {
        AudioClip c;
        if (clips.TryGetValue(n, out c)) return c;
        c = Resources.Load<AudioClip>("Audio/" + n);
        clips[n] = c; return c;
    }

    void Play(string n, float vol = 1f, float pitchVar = 0f)
    {
        var c = Clip(n); if (c == null) return;
        var src = pool[poolIdx++ % pool.Length];
        src.clip = c; src.volume = vol;
        src.pitch = 1f + (pitchVar > 0 ? Random.Range(-pitchVar, pitchVar) : 0f);
        src.Play();
    }

    // ================= UI =================
    Text MakeText(Transform parent, string txt, int size, Color col, TextAnchor anchor,
                  Vector2 aMin, Vector2 aMax, Vector2 offMin, Vector2 offMax, bool bold = true)
    {
        var go = new GameObject("Text");
        go.transform.SetParent(parent, false);
        var t = go.AddComponent<Text>();
        t.font = faFont; t.text = Fa(txt); t.fontSize = size; t.color = col;
        t.alignment = anchor; t.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
        t.horizontalOverflow = HorizontalWrapMode.Overflow;
        t.verticalOverflow = VerticalWrapMode.Overflow;
        t.raycastTarget = false;
        var sh = go.AddComponent<Shadow>();
        sh.effectColor = new Color(0, 0, 0, .85f); sh.effectDistance = new Vector2(2, -2);
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = aMin; rt.anchorMax = aMax; rt.offsetMin = offMin; rt.offsetMax = offMax;
        return t;
    }

    Image MakeImage(Transform parent, Color col, Vector2 aMin, Vector2 aMax, Vector2 offMin, Vector2 offMax)
    {
        var go = new GameObject("Image");
        go.transform.SetParent(parent, false);
        var img = go.AddComponent<Image>();
        img.color = col; img.raycastTarget = false;
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = aMin; rt.anchorMax = aMax; rt.offsetMin = offMin; rt.offsetMax = offMax;
        return img;
    }

    HoldButton MakeButton(Transform parent, string label, int size, Color bg,
                          Vector2 anchor, Vector2 pos, Vector2 sz, System.Action onDown, System.Action onUp = null)
    {
        var go = new GameObject("Btn_" + label);
        go.transform.SetParent(parent, false);
        var img = go.AddComponent<Image>();
        img.color = bg;
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = anchor; rt.anchorMax = anchor; rt.pivot = new Vector2(.5f, .5f);
        rt.anchoredPosition = pos; rt.sizeDelta = sz;
        var hb = go.AddComponent<HoldButton>();
        hb.onDown = onDown; hb.onUp = onUp; hb.img = img; hb.baseColor = bg;
        MakeText(go.transform, label, size, Color.white, TextAnchor.MiddleCenter,
                 Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
        return hb;
    }

    // --- procedural circular button sprites with icons ---
    static float Smooth(float a, float b, float x)
    { float t = Mathf.Clamp01((x - a) / (b - a)); return t * t * (3f - 2f * t); }

    // icon kinds: 0 bullet/target, 1 magazine, 2 heal cross, 3 pause, 4 plain circle
    Sprite CircleSprite(Color fill, Color ring, int icon)
    {
        const int N = 256;
        var tex = new Texture2D(N, N, TextureFormat.RGBA32, false);
        tex.filterMode = FilterMode.Bilinear;
        for (int y = 0; y < N; y++) for (int x = 0; x < N; x++)
        {
            float u = (x + .5f) / N * 2f - 1f, v = (y + .5f) / N * 2f - 1f;
            float d = Mathf.Sqrt(u * u + v * v);
            float alpha = 1f - Smooth(.965f, 1f, d);
            Color c = fill;
            // outer ring + inner highlight ring
            float ringF = Smooth(.86f, .90f, d) * (1f - Smooth(.955f, .985f, d));
            c = Color.Lerp(c, ring, ringF);
            float hi = (1f - Smooth(.80f, .86f, d)) * Smooth(.74f, .80f, d);
            c = Color.Lerp(c, new Color(1, 1, 1, 1), hi * .18f);
            // soft top light
            c = Color.Lerp(c, Color.white, Mathf.Clamp01(v) * .10f * (1f - d));
            float iconA = IconAlpha(icon, u, v);
            if (iconA > 0f) c = Color.Lerp(c, Color.white, iconA);
            c.a = alpha * Mathf.Lerp(fill.a, 1f, Mathf.Max(ringF, iconA));
            tex.SetPixel(x, y, c);
        }
        tex.Apply();
        return Sprite.Create(tex, new Rect(0, 0, N, N), new Vector2(.5f, .5f), N);
    }

    static float RectA(float u, float v, float x0, float x1, float y0, float y1, float r)
    {
        float dx = Mathf.Max(Mathf.Max(x0 - u, u - x1), 0f);
        float dy = Mathf.Max(Mathf.Max(y0 - v, v - y1), 0f);
        float dist = Mathf.Sqrt(dx * dx + dy * dy);
        bool inside = u >= x0 && u <= x1 && v >= y0 && v <= y1;
        return inside ? 1f : 1f - Smooth(r * .6f, r, dist);
    }

    static float IconAlpha(int icon, float u, float v)
    {
        if (icon == 0) // bullet inside target ring
        {
            float d = Mathf.Sqrt(u * u + v * v);
            float ringA = Smooth(.40f, .44f, d) * (1f - Smooth(.52f, .56f, d));
            float ticks = 0f;
            if (Mathf.Abs(u) < .045f && Mathf.Abs(v) > .56f && Mathf.Abs(v) < .72f) ticks = 1f;
            if (Mathf.Abs(v) < .045f && Mathf.Abs(u) > .56f && Mathf.Abs(u) < .72f) ticks = 1f;
            // bullet: pointed tip up, body, base
            float bullet = 0f;
            if (v > -.34f && v < .30f && Mathf.Abs(u) < .115f) bullet = 1f;
            if (v >= .30f && v < .52f && Mathf.Abs(u) < .115f * (1f - (v - .30f) / .22f)) bullet = 1f;
            float baseA = RectA(u, v, -.16f, .16f, -.46f, -.36f, .03f);
            return Mathf.Max(Mathf.Max(ringA, ticks), Mathf.Max(bullet, baseA));
        }
        if (icon == 1) // curved magazine with bullets
        {
            float a = 0f;
            // magazine body: slanted rounded bar
            float rot = (u * .82f + v * .57f), across = (-u * .57f + v * .82f);
            if (rot > -.52f && rot < .34f && Mathf.Abs(across + rot * rot * .35f) < .17f) a = 1f;
            // feed lips
            a = Mathf.Max(a, RectA(u, v, -.02f, .34f, .30f, .44f, .04f));
            // bullet tips above
            float b1 = RectA(u, v, .04f, .15f, .44f, .60f, .05f);
            float b2 = RectA(u, v, .19f, .30f, .44f, .58f, .05f);
            // ribs (cut lines handled by caller contrast: keep simple)
            return Mathf.Max(a, Mathf.Max(b1, b2));
        }
        if (icon == 2) // heal cross in ring
        {
            float d = Mathf.Sqrt(u * u + v * v);
            float ringA = Smooth(.52f, .56f, d) * (1f - Smooth(.64f, .68f, d));
            float cross = Mathf.Max(RectA(u, v, -.14f, .14f, -.42f, .42f, .05f),
                                    RectA(u, v, -.42f, .42f, -.14f, .14f, .05f));
            return Mathf.Max(ringA, cross);
        }
        if (icon == 3) // pause bars
        {
            return Mathf.Max(RectA(u, v, -.30f, -.10f, -.34f, .34f, .05f),
                             RectA(u, v, .10f, .30f, -.34f, .34f, .05f));
        }
        return 0f;
    }

    HoldButton MakeCircleButton(Transform parent, string label, Color fill, Color ring, int icon,
                                Vector2 anchor, Vector2 pos, float diameter,
                                System.Action onDown, System.Action onUp = null)
    {
        var go = new GameObject("Btn_" + label);
        go.transform.SetParent(parent, false);
        var img = go.AddComponent<Image>();
        img.sprite = CircleSprite(fill, ring, icon);
        img.color = Color.white;
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = anchor; rt.anchorMax = anchor; rt.pivot = new Vector2(.5f, .5f);
        rt.anchoredPosition = pos; rt.sizeDelta = new Vector2(diameter, diameter);
        var hb = go.AddComponent<HoldButton>();
        hb.onDown = onDown; hb.onUp = onUp; hb.img = img; hb.baseColor = Color.white;
        if (!string.IsNullOrEmpty(label))
            MakeText(go.transform, label, 21, Color.white, TextAnchor.LowerCenter,
                     Vector2.zero, Vector2.one, new Vector2(0, 6), Vector2.zero);
        return hb;
    }

    void BuildUI()
    {
        var es = new GameObject("EventSystem");
        es.AddComponent<EventSystem>();
        es.AddComponent<StandaloneInputModule>();

        var cGo = new GameObject("Canvas");
        canvas = cGo.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = cGo.AddComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1280, 720);
        scaler.matchWidthOrHeight = .5f;
        cGo.AddComponent<GraphicRaycaster>();

        hurtImg = MakeImage(canvas.transform, new Color(.7f, 0, 0, 0), Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);

        hudRoot = new GameObject("HUD"); hudRoot.transform.SetParent(canvas.transform, false);
        var hudRt = hudRoot.AddComponent<RectTransform>();
        hudRt.anchorMin = Vector2.zero; hudRt.anchorMax = Vector2.one;
        hudRt.offsetMin = Vector2.zero; hudRt.offsetMax = Vector2.zero;

        // top bar
        MakeImage(hudRoot.transform, new Color(0, 0, 0, .45f), new Vector2(0, 1), new Vector2(1, 1),
                  new Vector2(0, -64), Vector2.zero);
        hudText = MakeText(hudRoot.transform, "", 30, Color.white, TextAnchor.MiddleRight,
                           new Vector2(.45f, 1), new Vector2(1, 1), new Vector2(0, -64), new Vector2(-18, 0));
        waveText = MakeText(hudRoot.transform, "", 30, new Color(1f, .75f, .4f), TextAnchor.MiddleLeft,
                            new Vector2(0, 1), new Vector2(.45f, 1), new Vector2(70, -64), Vector2.zero);
        // health bar (right side under top bar)
        MakeImage(hudRoot.transform, new Color(0, 0, 0, .55f), new Vector2(1, 1), new Vector2(1, 1),
                  new Vector2(-318, -92), new Vector2(-18, -70));
        healthBar = MakeImage(hudRoot.transform, new Color(.85f, .18f, .16f), new Vector2(1, 1), new Vector2(1, 1),
                              new Vector2(-314, -88), new Vector2(-22, -74));

        // crosshair + hitmarker
        MakeImage(hudRoot.transform, new Color(1, 1, 1, .9f), new Vector2(.5f, .5f), new Vector2(.5f, .5f),
                  new Vector2(-1.5f, -11), new Vector2(1.5f, 11));
        MakeImage(hudRoot.transform, new Color(1, 1, 1, .9f), new Vector2(.5f, .5f), new Vector2(.5f, .5f),
                  new Vector2(-11, -1.5f), new Vector2(11, 1.5f));
        hitmark = MakeImage(hudRoot.transform, new Color(1f, .25f, .15f, 0), new Vector2(.5f, .5f), new Vector2(.5f, .5f),
                            new Vector2(-16, -16), new Vector2(16, 16));
        centerText = MakeText(hudRoot.transform, "", 44, new Color(1f, .8f, .45f), TextAnchor.MiddleCenter,
                              new Vector2(.2f, .62f), new Vector2(.8f, .8f), Vector2.zero, Vector2.zero);

        // joystick visuals
        joyBase = MakeImage(hudRoot.transform, Color.white, Vector2.zero, Vector2.zero,
                            Vector2.zero, Vector2.zero).gameObject;
        joyBase.GetComponent<Image>().sprite =
            CircleSprite(new Color(.05f, .1f, .18f, .30f), new Color(1, 1, 1, .55f), 4);
        var jb = joyBase.GetComponent<RectTransform>();
        jb.pivot = new Vector2(.5f, .5f); jb.sizeDelta = new Vector2(190, 190);
        joyKnob = MakeImage(hudRoot.transform, Color.white, Vector2.zero, Vector2.zero,
                            Vector2.zero, Vector2.zero).gameObject;
        joyKnob.GetComponent<Image>().sprite =
            CircleSprite(new Color(1, 1, 1, .38f), new Color(1, 1, 1, .8f), 4);
        var jk = joyKnob.GetComponent<RectTransform>();
        jk.pivot = new Vector2(.5f, .5f); jk.sizeDelta = new Vector2(84, 84);
        joyBase.SetActive(false); joyKnob.SetActive(false);

        // action buttons (right side): circular, icon, semi-transparent
        MakeCircleButton(hudRoot.transform, "آتش",
                   new Color(.72f, .13f, .09f, .62f), new Color(1f, .55f, .42f, .95f), 0,
                   new Vector2(1, 0), new Vector2(-118, 128), 168f,
                   () => fireDown = true, () => fireDown = false);
        MakeCircleButton(hudRoot.transform, "خشاب",
                   new Color(.08f, .14f, .26f, .60f), new Color(.55f, .75f, 1f, .95f), 1,
                   new Vector2(1, 0), new Vector2(-262, 88), 112f,
                   () => StartReload());
        MakeCircleButton(hudRoot.transform, "درمان",
                   new Color(.07f, .38f, .18f, .60f), new Color(.5f, 1f, .65f, .95f), 2,
                   new Vector2(1, 0), new Vector2(-118, 288), 112f,
                   () => UseHeal());
        MakeCircleButton(hudRoot.transform, "",
                   new Color(.04f, .07f, .12f, .55f), new Color(1, 1, 1, .8f), 3,
                   new Vector2(0, 1), new Vector2(38, -34), 58f,
                   () => { if (state == State.Playing) PauseGame(); });

        // menu overlay
        menuRoot = new GameObject("Menu"); menuRoot.transform.SetParent(canvas.transform, false);
        var mRt = menuRoot.AddComponent<RectTransform>();
        mRt.anchorMin = Vector2.zero; mRt.anchorMax = Vector2.one;
        mRt.offsetMin = Vector2.zero; mRt.offsetMax = Vector2.zero;
        menuPanel = MakeImage(menuRoot.transform, new Color(.02f, .08f, .18f, .55f),
                              Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
        titleText = MakeText(menuRoot.transform, "باران سیاه", 92, Color.white,
                             TextAnchor.MiddleCenter, new Vector2(.1f, .58f), new Vector2(.9f, .92f),
                             Vector2.zero, Vector2.zero);
        subText = MakeText(menuRoot.transform, "", 30, new Color(.8f, .86f, .95f),
                           TextAnchor.MiddleCenter, new Vector2(.1f, .34f), new Vector2(.9f, .58f),
                           Vector2.zero, Vector2.zero, false);
        var btn = MakeButton(menuRoot.transform, "شروع بازی", 38, new Color(.72f, .13f, .1f, .95f),
                             new Vector2(.5f, .22f), Vector2.zero, new Vector2(320, 92),
                             () => StartGame());
        btnText = btn.GetComponentInChildren<Text>();
    }

    void ShowMenu(bool over)
    {
        state = over ? State.Over : State.Menu;
        menuRoot.SetActive(true); hudRoot.SetActive(false);
        if (over)
        {
            titleText.text = Fa("بازی تمام شد");
            subText.text = Fa("امتیاز: " + score + "   موج: " + wave + "   کشته‌ها: " + kills);
            btnText.text = Fa("دوباره بازی کن");
        }
        else
        {
            titleText.text = Fa("باران سیاه");
            subText.text = Fa("خیابان آفتابی و زامبی‌ها...\nبا جوی‌استیک حرکت کن، با کشیدن صفحه نشانه بگیر");
            btnText.text = Fa("شروع بازی");
        }
    }

    void PauseGame()
    {
        state = State.Paused;
        menuRoot.SetActive(true);
        titleText.text = Fa("مکث");
        subText.text = Fa("امتیاز: " + score + "   موج: " + wave);
        btnText.text = Fa("ادامه بده");
        Time.timeScale = 0f;
    }

    void StartGame()
    {
        if (state == State.Paused)
        {
            state = State.Playing; Time.timeScale = 1f;
            menuRoot.SetActive(false); hudRoot.SetActive(true);
            return;
        }
        foreach (var z in zombies) if (z != null) Destroy(z.gameObject);
        zombies.Clear();
        foreach (var p in pickups) if (p != null) Destroy(p.gameObject);
        pickups.Clear();
        health = maxHealth; ammo = magSize; reserve = 120; healCharges = 2;
        score = 0; kills = 0; wave = 0; reloading = false;
        playerPos = new Vector3(0, 0, -34); yaw = 0; pitch = 0;
        state = State.Playing; Time.timeScale = 1f;
        menuRoot.SetActive(false); hudRoot.SetActive(true);
        Play("start", .9f);
        NextWave();
        UpdateHUD();
    }

    void NextWave()
    {
        wave++;
        toSpawn = 4 + wave * 3;
        spawnedThisWave = 0;
        spawnTimer = 1.2f;
        Play("wave", .95f);
        ShowCenter("موج " + wave);
        if (wave > 1) { reserve += 45; SpawnPickup(Pickup.Kind.Ammo); }
        if (wave % 2 == 0) SpawnPickup(Pickup.Kind.Heal);
    }

    float centerT = 0f;
    void ShowCenter(string s) { centerText.text = Fa(s); centerT = 2.4f; }

    void UpdateHUD()
    {
        hudText.text = Fa("جان " + Mathf.CeilToInt(health) + "   تیر " + ammo + "/" + reserve +
                          "   درمان " + healCharges + "   امتیاز " + score);
        waveText.text = Fa("موج " + wave);
        float f = Mathf.Clamp01(health / maxHealth);
        var rt = healthBar.rectTransform;
        rt.offsetMin = new Vector2(-22 - 292f * f, -88);
        healthBar.color = f > .35f ? new Color(.2f, .75f, .3f) : new Color(.9f, .2f, .15f);
    }

    // ================= gameplay =================
    void SpawnZombie()
    {
        GameObject go;
        if (zombiePrefab != null)
        {
            go = Instantiate(zombiePrefab);
            FixMaterials(go);
            Bounds b = BoundsOf(go);
            float s = 1.82f / Mathf.Max(.1f, b.size.y);
            go.transform.localScale = Vector3.one * s;
        }
        else go = FallbackZombie();
        float x = Random.Range(-5.2f, 5.2f);
        float z = Random.value < .75f ? Random.Range(26f, 42f) : playerPos.z + Random.Range(-30f, -22f);
        go.transform.position = new Vector3(x, 0, z);
        var zmb = go.AddComponent<Zombie>();
        zmb.Init(this, 60f + wave * 14f, Random.Range(1.15f, 1.55f) + wave * .07f);
        zombies.Add(zmb);
        spawnedThisWave++;
    }

    GameObject FallbackZombie()
    {
        var root = new GameObject("Zombie");
        var skin = new Material(Shader.Find("Standard")); skin.mainTexture = Tex("zombie_skin");
        var cloth = new Material(Shader.Find("Standard")); cloth.mainTexture = Tex("zombie_cloth");
        void Part(string n, Vector3 pos, Vector3 scale, Material m)
        {
            var p = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            p.name = n; p.transform.SetParent(root.transform, false);
            p.transform.localPosition = pos; p.transform.localScale = scale;
            p.GetComponent<Renderer>().material = m;
            Destroy(p.GetComponent<Collider>());
        }
        Part("Torso", new Vector3(0, 1.15f, 0), new Vector3(.52f, .62f, .34f), cloth);
        Part("Head", new Vector3(0, 1.68f, 0), new Vector3(.34f, .36f, .34f), skin);
        Part("ArmL", new Vector3(-.36f, 1.25f, .28f), new Vector3(.17f, .5f, .17f), skin);
        Part("ArmR", new Vector3(.36f, 1.25f, .28f), new Vector3(.17f, .5f, .17f), skin);
        Part("LegL", new Vector3(-.16f, .45f, 0), new Vector3(.2f, .48f, .2f), cloth);
        Part("LegR", new Vector3(.16f, .45f, 0), new Vector3(.2f, .48f, .2f), cloth);
        return root;
    }

    void SpawnPickup(Pickup.Kind kind)
    {
        var go = new GameObject("Pickup");
        go.transform.position = new Vector3(Random.Range(-4.5f, 4.5f), .65f,
                                            Mathf.Clamp(playerPos.z + Random.Range(6f, 20f), -40, 40));
        var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
        box.transform.SetParent(go.transform, false);
        box.transform.localScale = new Vector3(.5f, .34f, .5f);
        Destroy(box.GetComponent<Collider>());
        var m = new Material(Shader.Find("Standard"));
        Color c = kind == Pickup.Kind.Ammo ? new Color(1f, .72f, .2f)
                : kind == Pickup.Kind.Heal ? new Color(.25f, .95f, .4f) : new Color(1f, .3f, .3f);
        m.color = c; m.SetColor("_EmissionColor", c * 1.4f); m.EnableKeyword("_EMISSION");
        box.GetComponent<Renderer>().material = m;
        AddGlowSprite(go.transform, new Color(c.r, c.g, c.b, .5f), 1.7f);
        var pk = go.AddComponent<Pickup>(); pk.kind = kind;
        pickups.Add(pk);
    }

    void StartReload()
    {
        if (state != State.Playing || reloading || ammo == magSize || reserve <= 0) return;
        reloading = true;
        Play("reload", .95f);
        StartCoroutine(ReloadCo());
    }

    IEnumerator ReloadCo()
    {
        yield return new WaitForSeconds(1.35f);
        int take = Mathf.Min(magSize - ammo, reserve);
        ammo += take; reserve -= take; reloading = false;
        UpdateHUD();
    }

    void UseHeal()
    {
        if (state != State.Playing || healCharges <= 0 || health >= maxHealth) return;
        healCharges--; health = Mathf.Min(maxHealth, health + 45f);
        Play("heal", .9f);
        ShowCenter("درمان شدی");
        UpdateHUD();
    }

    void Shoot()
    {
        if (reloading) return;
        if (ammo <= 0)
        {
            Play("dry", .8f); lastShot = Time.time; StartReload(); return;
        }
        ammo--; lastShot = Time.time;
        recoil = 1f; shake = Mathf.Min(1f, shake + .35f);
        muzzleLight.intensity = 3.2f;
        var glow = muzzleT.GetComponentInChildren<SpriteRenderer>();
        if (glow != null) glow.color = new Color(1f, .82f, .45f, .95f);
        Play("shot", 1f, .06f);

        Ray ray = cam.ViewportPointToRay(new Vector3(.5f, .5f, 0));
        RaycastHit hit;
        Vector3 end = ray.origin + ray.direction * 90f;
        if (Physics.Raycast(ray, out hit, 90f))
        {
            end = hit.point;
            var part = hit.collider.GetComponent<ZombiePart>();
            if (part != null && part.zombie != null && !part.zombie.dead)
            {
                bool head = part.isHead;
                float dmg = head ? 100f : 34f;
                hitmarkT = .18f;
                Play(head ? "headshot" : "hit", .9f, .08f);
                BloodBurst(hit.point);
                if (part.zombie.TakeDamage(dmg))
                {
                    kills++;
                    int pts = head ? 150 : 100;
                    score += pts;
                    ShowCenter((head ? "هدشات! +" : "+") + pts);
                    Play("zombie_die", .9f, .1f);
                    if (Random.value < .16f)
                        SpawnPickup(Random.value < .55f ? Pickup.Kind.Ammo : Pickup.Kind.Health);
                }
            }
            else SparkBurst(hit.point);
        }
        Tracer(muzzleT.position, end);
        if (ammo == 0) StartReload();
        UpdateHUD();
    }

    void Tracer(Vector3 a, Vector3 b)
    {
        var go = new GameObject("Tracer");
        var lr = go.AddComponent<LineRenderer>();
        lr.positionCount = 2; lr.SetPosition(0, a); lr.SetPosition(1, b);
        lr.startWidth = .018f; lr.endWidth = .006f;
        var tsh = Shader.Find("Sprites/Default");
        var m = new Material(tsh != null ? tsh : Shader.Find("Standard"));
        m.color = new Color(1f, .82f, .45f, .85f);
        lr.material = m;
        Destroy(go, .055f);
    }

    void BloodBurst(Vector3 pos)
    {
        var ps = MakeParticles("Blood", 26, new Color(.55f, .03f, .03f, .95f), .09f, 2.4f, .55f,
                               new Vector3(.1f, .1f, .1f), false);
        var em = ps.emission; em.rateOverTime = 0;
        em.SetBursts(new[] { new ParticleSystem.Burst(0f, 26) });
        var main = ps.main; main.loop = false;
        ps.transform.position = pos;
        Destroy(ps.gameObject, 1.2f);
    }

    void SparkBurst(Vector3 pos)
    {
        var ps = MakeParticles("Spark", 12, new Color(1f, .75f, .35f, .95f), .045f, 2f, .35f,
                               new Vector3(.08f, .08f, .08f), false);
        var em = ps.emission; em.rateOverTime = 0;
        em.SetBursts(new[] { new ParticleSystem.Burst(0f, 12) });
        var main = ps.main; main.loop = false;
        ps.transform.position = pos;
        Destroy(ps.gameObject, .8f);
    }

    public void DamagePlayer(float dmg)
    {
        if (state != State.Playing) return;
        health -= dmg; hurtFlash = 1f; shake = Mathf.Min(1f, shake + .5f);
        Play("hurt", .9f, .08f);
        if (health <= 0)
        {
            health = 0;
            Play("gameover", 1f);
            ShowMenu(true);
        }
        UpdateHUD();
    }

    public void ZombieGroan() { if (state == State.Playing) Play("groan", .55f, .18f); }

    // ================= input & update =================
    void Update()
    {
        float dt = Time.deltaTime;
        // ambient animation always
        foreach (var l in fireLights)
            l.intensity = 1.05f + Mathf.Sin(Time.time * 11f + l.GetInstanceID()) * .25f + Random.Range(-.12f, .12f);
        AdaptQuality(dt);

        if (state != State.Playing) { UpdateCamera(dt); return; }

        HandleTouch();
        HandleKeyboard(dt);

        // movement
        Vector3 move = Vector3.zero;
        Vector3 fwd = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
        Vector3 right = Quaternion.Euler(0, yaw, 0) * Vector3.right;
        move += fwd * joyVec.y + right * joyVec.x;
        if (Input.GetKey(KeyCode.W)) move += fwd;
        if (Input.GetKey(KeyCode.S)) move -= fwd;
        if (Input.GetKey(KeyCode.A)) move -= right;
        if (Input.GetKey(KeyCode.D)) move += right;
        if (move.sqrMagnitude > 1f) move.Normalize();
        playerPos += move * 4.6f * dt;
        playerPos.x = Mathf.Clamp(playerPos.x, -5.6f, 5.6f);
        playerPos.z = Mathf.Clamp(playerPos.z, -41f, 41f);
        if (move.sqrMagnitude > .01f) bobT += dt * 8.5f;

        // mouse aim (editor/desktop test)
        if (Input.GetMouseButton(0) && Input.touchCount == 0 && Input.mousePosition.x < Screen.width * .55f)
        {
            yaw += Input.GetAxis("Mouse X") * 2.4f;
            pitch = Mathf.Clamp(pitch - Input.GetAxis("Mouse Y") * 2.4f, -55f, 55f);
        }
        if (Input.GetKeyDown(KeyCode.R)) StartReload();
        if (Input.GetKeyDown(KeyCode.F)) UseHeal();
        bool wantFire = fireDown || Input.GetKey(KeyCode.Space) ||
                        (Input.GetMouseButton(0) && Input.touchCount == 0 && Input.mousePosition.x >= Screen.width * .55f);
        if (wantFire && Time.time - lastShot > .135f) Shoot();

        // spawning
        int alive = 0;
        foreach (var z in zombies) if (z != null && !z.dead) alive++;
        if (spawnedThisWave < toSpawn)
        {
            spawnTimer -= dt;
            if (spawnTimer <= 0 && alive < 7) { SpawnZombie(); spawnTimer = Random.Range(.7f, 1.6f); }
        }
        else if (alive == 0)
        {
            betweenWaves += dt;
            if (betweenWaves > 2.6f) { betweenWaves = 0; NextWave(); }
        }
        zombies.RemoveAll(z => z == null);

        // pickups
        for (int i = pickups.Count - 1; i >= 0; i--)
        {
            var p = pickups[i];
            if (p == null) { pickups.RemoveAt(i); continue; }
            p.transform.Rotate(0, 90f * dt, 0);
            p.transform.position += Vector3.up * Mathf.Sin(Time.time * 3f + i) * .25f * dt;
            Vector3 d = p.transform.position - playerPos; d.y = 0;
            if (d.magnitude < 1.5f)
            {
                if (p.kind == Pickup.Kind.Ammo) { reserve += 60; ShowCenter("تیر +۶۰"); }
                else if (p.kind == Pickup.Kind.Heal) { healCharges++; ShowCenter("درمان +۱"); }
                else { health = Mathf.Min(maxHealth, health + 35f); ShowCenter("جان +۳۵"); }
                Play("pickup", .9f);
                Destroy(p.gameObject); pickups.RemoveAt(i);
                UpdateHUD();
            }
        }

        if (centerT > 0) { centerT -= dt; if (centerT <= 0) centerText.text = ""; }
        UpdateCamera(dt);
    }

    void HandleTouch()
    {
        for (int i = 0; i < Input.touchCount; i++)
        {
            var t = Input.GetTouch(i);
            if (t.phase == TouchPhase.Began)
            {
                if (t.position.x < Screen.width * .42f && joyFinger == -1)
                {
                    joyFinger = t.fingerId; joyCenter = t.position;
                    joyBase.SetActive(true); joyKnob.SetActive(true);
                    SetJoyPos(joyBase, t.position); SetJoyPos(joyKnob, t.position);
                }
                else if (aimFinger == -1 && t.position.x >= Screen.width * .42f)
                {
                    // ignore touches starting on buttons (right-bottom cluster)
                    float nx = t.position.x / Screen.width, ny = t.position.y / Screen.height;
                    bool onButton = nx > .62f && ny < .48f;
                    if (!onButton) { aimFinger = t.fingerId; aimLast = t.position; }
                }
            }
            else if (t.phase == TouchPhase.Moved || t.phase == TouchPhase.Stationary)
            {
                if (t.fingerId == joyFinger)
                {
                    Vector2 d = (t.position - joyCenter) / (Screen.height * .16f);
                    if (d.magnitude > 1f) d.Normalize();
                    joyVec = d;
                    SetJoyPos(joyKnob, joyCenter + d * Screen.height * .11f);
                }
                else if (t.fingerId == aimFinger)
                {
                    Vector2 d = t.position - aimLast;
                    aimLast = t.position;
                    yaw += d.x * .16f;
                    pitch = Mathf.Clamp(pitch - d.y * .16f, -55f, 55f);
                }
            }
            else if (t.phase == TouchPhase.Ended || t.phase == TouchPhase.Canceled)
            {
                if (t.fingerId == joyFinger)
                {
                    joyFinger = -1; joyVec = Vector2.zero;
                    joyBase.SetActive(false); joyKnob.SetActive(false);
                }
                if (t.fingerId == aimFinger) aimFinger = -1;
            }
        }
    }

    void SetJoyPos(GameObject go, Vector2 screenPos)
    {
        var rt = go.GetComponent<RectTransform>();
        float sx = 1280f / Screen.width, sy = 720f / Screen.height;
        float s = Mathf.Min(sx, sy);
        // canvas scaler match .5 — approximate conversion is fine for visuals
        rt.anchoredPosition = new Vector2(screenPos.x * sx, screenPos.y * sy);
        rt.localScale = Vector3.one;
    }

    void HandleKeyboard(float dt) { }

    void UpdateCamera(float dt)
    {
        recoil = Mathf.Max(0f, recoil - dt * 7f);
        shake = Mathf.Max(0f, shake - dt * 2.6f);
        hurtFlash = Mathf.Max(0f, hurtFlash - dt * 1.8f);
        hitmarkT = Mathf.Max(0f, hitmarkT - dt);
        if (muzzleLight != null) muzzleLight.intensity = Mathf.Max(0f, muzzleLight.intensity - dt * 42f);
        if (hurtImg != null) hurtImg.color = new Color(.7f, 0, 0, hurtFlash * .42f);
        if (hitmark != null) hitmark.color = new Color(1f, .25f, .15f, hitmarkT > 0 ? .9f : 0f);

        float bobY = Mathf.Sin(bobT) * .045f;
        float shX = Random.Range(-1f, 1f) * shake * .35f;
        float shY = Random.Range(-1f, 1f) * shake * .35f;
        camT.position = playerPos + new Vector3(0, 1.66f + bobY, 0);
        camT.rotation = Quaternion.Euler(pitch - recoil * 1.6f + shX, yaw + shY, Mathf.Sin(bobT * .5f) * .4f);
        if (gunT != null)
        {
            gunT.localPosition = new Vector3(.27f, -.25f + Mathf.Sin(bobT) * .012f,
                                             .52f - recoil * .07f);
            gunT.localRotation = Quaternion.Euler(-recoil * 7f + (reloading ? -24f : 0f), 0, 0);
        }
        var glow = muzzleT != null ? muzzleT.GetComponentInChildren<SpriteRenderer>() : null;
        if (glow != null && muzzleLight.intensity <= 0f)
            glow.color = new Color(1f, .82f, .45f, 0f);
    }

    void AdaptQuality(float dt)
    {
        fpsAcc += dt; fpsFrames++; fpsTimer += dt;
        if (fpsTimer < 2.5f) return;
        float fps = fpsFrames / Mathf.Max(.01f, fpsAcc);
        fpsAcc = 0; fpsFrames = 0; fpsTimer = 0;
        if (state != State.Playing) return;
        if (fps < 34f && qualityLevel > 0)
        {
            qualityLevel--;
            ApplyQuality();
        }
        else if (fps > 56f && qualityLevel < 2)
        {
            qualityLevel++;
            ApplyQuality();
        }
    }

    void ApplyQuality()
    {
        if (qualityLevel == 2)
        {
            QualitySettings.shadows = ShadowQuality.All;
            QualitySettings.shadowDistance = 95f;
            QualitySettings.shadowResolution = ShadowResolution.High;
            QualitySettings.antiAliasing = 4;
            QualitySettings.pixelLightCount = 2;
        }
        else if (qualityLevel == 1)
        {
            QualitySettings.shadows = ShadowQuality.All;
            QualitySettings.shadowDistance = 55f;
            QualitySettings.shadowResolution = ShadowResolution.Medium;
            QualitySettings.antiAliasing = 2;
            QualitySettings.pixelLightCount = 2;
        }
        else
        {
            QualitySettings.shadows = ShadowQuality.Disable;
            QualitySettings.antiAliasing = 0;
            QualitySettings.pixelLightCount = 1;
        }
    }
}

public class Billboard : MonoBehaviour
{
    void LateUpdate()
    {
        if (Camera.main != null)
            transform.rotation = Camera.main.transform.rotation;
    }
}

public class HoldButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
{
    public System.Action onDown, onUp;
    public Image img; public Color baseColor = Color.white;
    public void OnPointerDown(PointerEventData e)
    {
        if (img != null) img.color = new Color(baseColor.r * 1.35f, baseColor.g * 1.35f, baseColor.b * 1.35f, baseColor.a);
        transform.localScale = Vector3.one * .93f;
        if (onDown != null) onDown();
    }
    void Release()
    {
        if (img != null) img.color = baseColor;
        transform.localScale = Vector3.one;
        if (onUp != null) onUp();
    }
    public void OnPointerUp(PointerEventData e) { Release(); }
    public void OnPointerExit(PointerEventData e) { Release(); }
}

public class Pickup : MonoBehaviour
{
    public enum Kind { Ammo, Heal, Health }
    public Kind kind;
}

public class ZombiePart : MonoBehaviour
{
    public Zombie zombie;
    public bool isHead;
}

public class Zombie : MonoBehaviour
{
    Game game;
    float hp, speed, attackT = 0f, groanT, animT, deathT = 0f;
    public bool dead = false;
    Transform head, torso, armL, armR, legL, legR;
    Vector3 baseHeadPos;
    Quaternion baseHeadRot, baseArmL, baseArmR, baseLegL, baseLegR;

    public void Init(Game g, float health, float spd)
    {
        game = g; hp = health; speed = spd;
        groanT = Random.Range(1f, 6f);
        animT = Random.Range(0f, 10f);
        head = FindPart("Head"); torso = FindPart("Torso");
        armL = FindPart("ArmL"); armR = FindPart("ArmR");
        legL = FindPart("LegL"); legR = FindPart("LegR");
        if (head != null) { baseHeadPos = head.localPosition; baseHeadRot = head.localRotation; }
        if (armL != null) baseArmL = armL.localRotation;
        if (armR != null) baseArmR = armR.localRotation;
        if (legL != null) baseLegL = legL.localRotation;
        if (legR != null) baseLegR = legR.localRotation;

        // colliders: body capsule + head sphere (in root space, height 1.82)
        var body = gameObject.AddComponent<CapsuleCollider>();
        body.center = new Vector3(0, .95f, 0); body.height = 1.9f; body.radius = .34f;
        body.isTrigger = true;
        var bp = gameObject.AddComponent<ZombiePart>(); bp.zombie = this; bp.isHead = false;
        var headGo = new GameObject("HeadHit");
        headGo.transform.SetParent(transform, false);
        headGo.transform.localPosition = new Vector3(0, 1.62f, 0);
        var hs = headGo.AddComponent<SphereCollider>();
        hs.radius = .27f; hs.isTrigger = true;
        var hp2 = headGo.AddComponent<ZombiePart>(); hp2.zombie = this; hp2.isHead = true;
    }

    Transform FindPart(string n)
    {
        foreach (var t in GetComponentsInChildren<Transform>(true))
            if (t.name == n) return t;
        return null;
    }

    public bool TakeDamage(float dmg)
    {
        if (dead) return false;
        hp -= dmg;
        // knockback
        transform.position -= transform.forward * .18f;
        if (hp <= 0)
        {
            dead = true; deathT = 0f;
            foreach (var c in GetComponentsInChildren<Collider>(true)) c.enabled = false;
            return true;
        }
        return false;
    }

    void Update()
    {
        float dt = Time.deltaTime;
        if (dead)
        {
            deathT += dt;
            float f = Mathf.Clamp01(deathT * 2.2f);
            transform.rotation = Quaternion.Euler(-88f * f, transform.eulerAngles.y, 0);
            transform.position = new Vector3(transform.position.x,
                .25f * f - Mathf.Max(0f, deathT - 2.2f) * .5f, transform.position.z);
            if (deathT > 3.4f) Destroy(gameObject);
            return;
        }
        if (Camera.main == null) return;
        Vector3 target = Camera.main.transform.position;
        Vector3 to = target - transform.position; to.y = 0;
        float dist = to.magnitude;
        if (dist > .01f)
        {
            Quaternion look = Quaternion.LookRotation(to.normalized);
            transform.rotation = Quaternion.Slerp(transform.rotation, look, dt * 3.2f);
        }
        if (dist > 1.55f)
        {
            transform.position += transform.forward * speed * dt;
            transform.position = new Vector3(Mathf.Clamp(transform.position.x, -6.4f, 6.4f), 0,
                                             Mathf.Clamp(transform.position.z, -43f, 44f));
            animT += dt * speed * 3.4f;
        }
        else
        {
            attackT -= dt;
            animT += dt * 6f;
            if (attackT <= 0f)
            {
                attackT = 1.05f;
                game.DamagePlayer(Random.Range(7f, 13f));
            }
        }
        groanT -= dt;
        if (groanT <= 0f) { groanT = Random.Range(4f, 11f); if (dist < 30f) game.ZombieGroan(); }

        // procedural animation
        float swing = Mathf.Sin(animT) * 34f;
        if (legL != null) legL.localRotation = baseLegL * Quaternion.Euler(swing, 0, 0);
        if (legR != null) legR.localRotation = baseLegR * Quaternion.Euler(-swing, 0, 0);
        float reach = dist <= 1.8f ? -16f + Mathf.Sin(animT * 1.7f) * 20f : Mathf.Sin(animT * .8f) * 9f;
        if (armL != null) armL.localRotation = baseArmL * Quaternion.Euler(reach, 0, 7f);
        if (armR != null) armR.localRotation = baseArmR * Quaternion.Euler(reach + Mathf.Sin(animT * .9f + 1f) * 8f, 0, -7f);
        if (head != null)
        {
            head.localRotation = baseHeadRot * Quaternion.Euler(Mathf.Sin(animT * .6f) * 7f, 0, Mathf.Sin(animT * .45f) * 11f);
            head.localPosition = baseHeadPos + Vector3.up * Mathf.Abs(Mathf.Sin(animT)) * .03f;
        }
        if (torso != null)
            torso.localRotation = Quaternion.Euler(6f + Mathf.Sin(animT * .5f) * 3f, Mathf.Sin(animT) * 5f, 0);
    }
}

public class PostFX : MonoBehaviour
{
    Material mat;
    public void Init()
    {
        var sh = Shader.Find("BlackRain/Post");
        if (sh != null) mat = new Material(sh);
    }
    void OnRenderImage(RenderTexture src, RenderTexture dst)
    {
        if (mat == null) { Graphics.Blit(src, dst); return; }
        mat.SetFloat("_TimeX", Time.time);
        Graphics.Blit(src, dst, mat);
    }
}
