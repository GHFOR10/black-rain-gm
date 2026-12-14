باران سیاه (Black Rain) — models & textures for Unity Android FPS
========================================================================

Regenerate everything (textures + FBX + preview + this file):
    python3 Tools/make_models.py
    (uses PIL/numpy for textures, then Blender 4.2 headless for models)

Unity import: default FBX settings. Bake Axis Conversion OFF, scale 1
(1 unit = 1 metre). Materials are named after their textures
(Brick -> brick.png, WindowLit -> window_lit.png, ...); assign the
PNGs from Assets/Textures to the matching materials. Emissive
materials to enable in Unity: WindowLit, WindowFire, SignCafe,
SignHotel, SignBakery, EyeGlow, LampGlow, FireGlow, SightGlow.
Puddle wants smoothness ~0.95 / metallic ~0.6 for wet reflections.

Orientation (FBX axis_forward=-Z, axis_up=Y; Blender (x,y,z) ->
Unity (x,z,-y)):
  street : length along Unity Z (90 m), width X (16 m), origin at
           street centre on the ground. Barricade/far end at Unity
           z = +42.5, spawn end at z = -45. Building fronts |x|=5.3.
  zombie : faces Unity +Z, height 1.80 m, feet at y=0. Child object
           origins sit at the joints (see below) for procedural
           walk/attack animation by rotating Head/ArmL/ArmR/LegL/LegR.
  gun    : barrel points Unity +Z, origin at the grip, length 0.85 m
           (muzzle z=+0.65, butt z=-0.20). All part origins = grip.

--- street.fbx  (941052 bytes, 52430 tris after re-import) ---
  Unity size (x,y,z): 16.15 x 23.82 x 90.15 m
  Unity bbox min: (-8.07, -0.28, -45.08)  max: (8.08, 23.55, 45.08)
  Objects (name, type, origin in Blender coords; Unity origin = (x,z,-y)):
    Street_Asphalt  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Sidewalk  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Trim  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_RoadLine  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Puddle  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_MetalDark  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_BrickDark  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Stone  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Roof  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_WindowDark  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_SignCafe  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Awning  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_WindowLit  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_RustMetal  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Wood  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_WindowFire  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_SignHotel  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Brick  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_SignBakery  [MESH]  origin=(-0.0, 0.0, 0.0)  unity_origin=(-0.0, 0.0, -0.0)
    Street_LampGlow  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_AwningTeal  [MESH]  origin=(-0.0, 0.0, 0.0)  unity_origin=(-0.0, 0.0, -0.0)
    Street_Charred  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Lamp1  [EMPTY]  origin=(-3.6, -40.0, 5.42)  unity_origin=(-3.6, 5.42, 40.0)
    Lamp2  [EMPTY]  origin=(3.6, -28.0, 5.42)  unity_origin=(3.6, 5.42, 28.0)
    Lamp3  [EMPTY]  origin=(-3.6, -16.0, 5.42)  unity_origin=(-3.6, 5.42, 16.0)
    Lamp4  [EMPTY]  origin=(3.6, -4.0, 5.42)  unity_origin=(3.6, 5.42, 4.0)
    Lamp5  [EMPTY]  origin=(-3.6, 8.0, 5.42)  unity_origin=(-3.6, 5.42, -8.0)
    Lamp6  [EMPTY]  origin=(3.6, 20.0, 5.42)  unity_origin=(3.6, 5.42, -20.0)
    Lamp7  [EMPTY]  origin=(-3.6, 32.0, 5.42)  unity_origin=(-3.6, 5.42, -32.0)
    Street_Tire  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_FireGlow  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_CarBodyBlue  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_CarBodyGrey  [MESH]  origin=(0.0, -0.0, 0.0)  unity_origin=(0.0, 0.0, 0.0)
    Street_CarBody  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_ConeOrange  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Street_Sandbag  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Fire1  [EMPTY]  origin=(2.6, -41.4, 0.7)  unity_origin=(2.6, 0.7, 41.4)
    Fire2  [EMPTY]  origin=(-4.492, -26.33, 1.15)  unity_origin=(-4.492, 1.15, 26.33)
    Fire3  [EMPTY]  origin=(-1.9, -14.0, 1.1)  unity_origin=(-1.9, 1.1, 14.0)
    Fire4  [EMPTY]  origin=(-4.6, -7.921, 0.6)  unity_origin=(-4.6, 0.6, 7.921)
    Fire5  [EMPTY]  origin=(4.6, 20.743, 0.6)  unity_origin=(4.6, 0.6, -20.743)
  Materials: Asphalt, Awning, AwningTeal, Brick, BrickDark, CarBody, CarBodyBlue, CarBodyGrey, Charred, ConeOrange, FireGlow, LampGlow, MetalDark, Puddle, RoadLine, Roof, RustMetal, Sandbag, Sidewalk, SignBakery, SignCafe, SignHotel, Stone, Tire, Trim, WindowDark, WindowFire, WindowLit, Wood

--- zombie.fbx  (170300 bytes, 5816 tris after re-import) ---
  Unity size (x,y,z): 0.90 x 1.88 x 1.30 m
  Unity bbox min: (-0.45, -0.02, -0.34)  max: (0.45, 1.86, 0.96)
  Objects (name, type, origin in Blender coords; Unity origin = (x,z,-y)):
    Torso  [MESH]  origin=(-0.0, -0.0, 0.94)  unity_origin=(-0.0, 0.94, 0.0)
    Head  [MESH]  origin=(0.0, -0.02, 1.44)  unity_origin=(0.0, 1.44, 0.02)
    ArmL  [MESH]  origin=(0.27, -0.02, 1.38)  unity_origin=(0.27, 1.38, 0.02)
    ArmR  [MESH]  origin=(-0.27, -0.02, 1.38)  unity_origin=(-0.27, 1.38, 0.02)
    LegL  [MESH]  origin=(0.13, 0.0, 0.94)  unity_origin=(0.13, 0.94, -0.0)
    LegR  [MESH]  origin=(-0.13, 0.0, 0.94)  unity_origin=(-0.13, 0.94, -0.0)
  Materials: Blood, EyeGlow, Hair, RustMetal, Teeth, Tire, ZombieCloth, ZombieClothRed, ZombieSkin

--- gun.fbx  (98140 bytes, 3054 tris after re-import) ---
  Unity size (x,y,z): 0.12 x 0.64 x 0.86 m
  Unity bbox min: (-0.05, -0.37, -0.2)  max: (0.08, 0.28, 0.65)
  Objects (name, type, origin in Blender coords; Unity origin = (x,z,-y)):
    Receiver  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Barrel  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Magazine  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Stock  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Sight  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
    Hand  [MESH]  origin=(0.0, 0.0, 0.0)  unity_origin=(0.0, 0.0, -0.0)
  Materials: GunGrip, GunMetal, HandSkin, MetalDark, RustMetal, SightGlow, Tire, WindowDark, ZombieCloth

Zombie joint origins (Unity coords, metres):
  Head: (0, 1.44, 0.02)
  Torso: (0, 0.94, 0)
  ArmL: (0.27, 1.38, 0.02)
  ArmR: (-0.27, 1.38, 0.02)
  LegL: (0.13, 0.94, 0)
  LegR: (-0.13, 0.94, 0)

Street empties: Lamp1..LampN sit at lamp bulbs (attach PointLights),
Fire1..FireN sit at fire spots (attach particle systems + flicker
lights). Positions are listed with the street objects above.

Textures (19 PNGs in Assets/Textures):
  asphalt.png  (4822455 bytes)
  awning.png  (1171315 bytes)
  brick.png  (1269018 bytes)
  brick_dark.png  (1337772 bytes)
  car_body.png  (1483219 bytes)
  gun_metal.png  (1111068 bytes)
  roof.png  (1242590 bytes)
  rust_metal.png  (1675906 bytes)
  sidewalk.png  (1287816 bytes)
  sign_bakery.png  (546016 bytes)
  sign_cafe.png  (562718 bytes)
  sign_hotel.png  (562690 bytes)
  stone.png  (1236962 bytes)
  window_dark.png  (950056 bytes)
  window_fire.png  (1195664 bytes)
  window_lit.png  (991436 bytes)
  wood.png  (1117939 bytes)
  zombie_cloth.png  (1501116 bytes)
  zombie_skin.png  (1512365 bytes)

UVs: buildings/road/sidewalk/crates use world-space planar UVs so
textures tile at a consistent real-world scale; windows, signs,
awnings and shopfronts use 0..1 face UVs (full texture per quad).
Persian signs read کافه باران / هتل ستاره / نانوایی and are placed
so the text is not mirrored from the street.
