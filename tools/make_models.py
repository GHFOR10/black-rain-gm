# Original low-poly models generated with Blender's Python API (headless).
# Exports: models/street.glb, models/zombie.glb, models/gun.glb
import bpy, math, os, random, sys
random.seed(7)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}
def mat(name, color, rough=0.9, metallic=0.0, emission=None, estr=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        try:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1)
            bsdf.inputs["Emission Strength"].default_value = estr
        except KeyError:
            bsdf.inputs["Emission"].default_value = (*emission, 1)
    MATS[name] = m; return m

def box(name, loc, scale, material, rot=(0,0,0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 2
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if material: o.data.materials.append(material)
    return o

def cyl(name, loc, radius, depth, material, rot=(0,0,0), verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if material: o.data.materials.append(material)
    return o

def sphere(name, loc, radius, material, scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=radius, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: o.data.materials.append(material)
    return o

def cone(name, loc, r1, r2, depth, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if material: o.data.materials.append(material)
    return o

# ---------- materials ----------
asphalt = mat("asphalt", (0.03,0.035,0.045), 0.35, 0.1)
sidewalk = mat("sidewalk", (0.09,0.09,0.10), 0.6)
line_m = mat("roadline", (0.45,0.38,0.15), 0.7)
brick1 = mat("brick_red", (0.16,0.06,0.045), 0.95)
brick2 = mat("brick_brown", (0.13,0.09,0.06), 0.95)
brick3 = mat("brick_grey", (0.10,0.10,0.11), 0.95)
brick4 = mat("brick_dark", (0.07,0.05,0.05), 0.95)
roof_m = mat("roof", (0.05,0.04,0.05), 0.95)
trim = mat("trim", (0.20,0.18,0.16), 0.85)
win_lit = mat("window_lit", (0.9,0.45,0.12), 0.4, emission=(1.0,0.42,0.08), estr=2.2)
win_fire = mat("window_fire", (1.0,0.30,0.03), 0.4, emission=(1.0,0.25,0.02), estr=4.0)
win_dark = mat("window_dark", (0.02,0.03,0.05), 0.25, 0.3)
lamp_m = mat("lamp_glow", (1.0,0.62,0.25), 0.3, emission=(1.0,0.55,0.18), estr=5.0)
metal = mat("metal_dark", (0.05,0.05,0.06), 0.45, 0.8)
wood = mat("wood", (0.16,0.10,0.05), 0.9)
barrel_m = mat("barrel_rust", (0.20,0.08,0.03), 0.7, 0.4)
car_m = mat("car_burnt", (0.06,0.06,0.07), 0.5, 0.6)
car_glass = mat("car_glass", (0.03,0.05,0.07), 0.2, 0.5)
tire = mat("tire", (0.015,0.015,0.015), 0.95)
skin = mat("zombie_skin", (0.28,0.34,0.22), 0.95)
skin2 = mat("zombie_skin_dark", (0.18,0.22,0.14), 0.95)
cloth = mat("zombie_cloth", (0.08,0.07,0.09), 0.95)
cloth2 = mat("zombie_cloth_red", (0.16,0.04,0.04), 0.95)
eye_m = mat("zombie_eyes", (1,0.05,0.02), 0.3, emission=(1,0.03,0.01), estr=6.0)
gun_m = mat("gun_metal", (0.04,0.04,0.045), 0.35, 0.85)
gun_grip = mat("gun_grip", (0.10,0.06,0.03), 0.8)
sight_m = mat("sight_dot", (1,0.1,0.05), 0.3, emission=(1,0.08,0.03), estr=4.0)

groups = {"street": [], "zombie": [], "gun": []}
def reg(group, obj): groups[group].append(obj); return obj

# ---------- STREET ----------
S = "street"
reg(S, box("road", (0,0,-0.05), (11, 90, 0.1), asphalt))
for sx in (-6.4, 6.4):
    reg(S, box("sidewalk", (sx,0,0.04), (2.6, 90, 0.18), sidewalk))
for i in range(-8, 9):
    reg(S, box("dash", (0, i*5, 0.012), (0.18, 2.2, 0.02), line_m))
# puddles (glossy discs)
puddle = mat("puddle", (0.05,0.08,0.12), 0.05, 0.6)
for i in range(14):
    reg(S, cyl("puddle", (random.uniform(-4.5,4.5), random.uniform(-42,14), 0.015),
               random.uniform(0.5,1.3), 0.02, puddle, verts=14))

bricks = [brick1, brick2, brick3, brick4]
for side in (-1, 1):
    y = -46
    while y < 20:
        w = random.uniform(7, 11)      # along street
        h = random.uniform(9, 18)
        depth = random.uniform(5, 7)
        x = side * (7.7 + depth/2)
        bm = random.choice(bricks)
        reg(S, box("building", (x, y + w/2, h/2), (depth, w, h), bm))
        reg(S, box("roof", (x, y + w/2, h + 0.25), (depth + 0.5, w + 0.5, 0.5), roof_m))
        reg(S, box("cornice", (side*7.75, y + w/2, h - 0.4), (0.35, w, 0.35), trim))
        # shopfront / door
        reg(S, box("shopfront", (side*7.68, y + w/2, 1.5), (0.15, w*0.62, 3.0),
                   win_fire if random.random() < 0.3 else win_dark))
        reg(S, box("awning", (side*7.15, y + w/2, 3.15), (1.2, w*0.66, 0.08),
                   cloth2 if side < 0 else mat("awning_teal",(0.02,0.10,0.11),0.9),
                   rot=(0, side*math.radians(18), 0)))
        # windows grid on street face
        cols = max(2, int(w // 2.2)); rows = max(2, int((h - 4) // 2.6))
        for c in range(cols):
            for r in range(rows):
                wy = y + (c + 0.5) * (w / cols); wz = 4.2 + r * 2.6
                roll = random.random()
                wm = win_fire if roll < 0.14 else (win_lit if roll < 0.45 else win_dark)
                reg(S, box("window", (side*7.66, wy, wz), (0.1, 1.0, 1.5), wm))
                reg(S, box("sill", (side*7.62, wy, wz - 0.85), (0.22, 1.2, 0.1), trim))
        y += w + random.uniform(0.2, 1.0)

# lamps
for i, ly in enumerate(range(-40, 18, 11)):
    side = -1 if i % 2 == 0 else 1
    x = side * 5.9
    reg(S, cyl("lamp_pole", (x, ly, 2.6), 0.07, 5.2, metal, verts=8))
    reg(S, box("lamp_arm", (x - side*0.55, ly, 5.15), (1.2, 0.09, 0.09), metal))
    reg(S, sphere("lamp_bulb", (x - side*1.1, ly, 5.0), 0.20, lamp_m))
    reg(S, cone("lamp_shade", (x - side*1.1, ly, 5.22), 0.34, 0.08, 0.25, metal))

# crates & barrels & debris
for i in range(16):
    side = random.choice((-1,1)); x = side*random.uniform(4.6,6.6); y = random.uniform(-42,12)
    s = random.uniform(0.6,1.1)
    reg(S, box("crate", (x,y,s/2), (s,s,s), wood, rot=(0,0,random.uniform(0,3)), bevel=0.02))
    if random.random() < 0.4:
        reg(S, box("crate2", (x,y,s+s*0.35), (s*0.7,s*0.7,s*0.7), wood, rot=(0,0,random.uniform(0,3))))
for i in range(12):
    side = random.choice((-1,1)); x = side*random.uniform(4.4,6.4); y = random.uniform(-42,12)
    reg(S, cyl("barrel", (x,y,0.45), 0.32, 0.9, barrel_m, verts=12))
    reg(S, cyl("barrel_rim", (x,y,0.92), 0.34, 0.06, metal, verts=12))
for i in range(20):
    reg(S, box("debris", (random.uniform(-5,5), random.uniform(-44,14), 0.08),
               (random.uniform(0.3,1.2), random.uniform(0.2,0.7), 0.16), brick3,
               rot=(0,0,random.uniform(0,3))))

# wrecked car (angled, burnt)
car = []
cx, cy, ang = -2.6, -18, math.radians(24)
def carpart(name, lx, ly, lz, scale, material, rotz=0, bevel=0.0):
    wx = cx + lx*math.cos(ang) - ly*math.sin(ang)
    wy = cy + lx*math.sin(ang) + ly*math.cos(ang)
    return reg(S, box(name, (wx, wy, lz), scale, material, rot=(0,0,ang+rotz), bevel=bevel))
carpart("car_body", 0, 0, 0.55, (1.8, 4.4, 0.65), car_m, bevel=0.08)
carpart("car_cabin", 0, -0.2, 1.15, (1.6, 2.2, 0.6), car_glass, bevel=0.08)
carpart("car_hood", 0, 1.9, 0.82, (1.7, 0.9, 0.12), car_m)
for wx, wy in ((-0.85,1.45),(0.85,1.45),(-0.85,-1.45),(0.85,-1.45)):
    px = cx + wx*math.cos(ang) - wy*math.sin(ang); py = cy + wx*math.sin(ang) + wy*math.cos(ang)
    reg(S, cyl("wheel", (px,py,0.34), 0.34, 0.24, tire, rot=(0,math.radians(90),ang), verts=14))
# second car far
cx, cy, ang = 3.0, -34, math.radians(-12)
carpart("car2_body", 0, 0, 0.55, (1.8, 4.4, 0.65), mat("car_blue",(0.03,0.06,0.12),0.4,0.6), bevel=0.08)
carpart("car2_cabin", 0, -0.2, 1.15, (1.6, 2.2, 0.6), car_glass, bevel=0.08)
for wx, wy in ((-0.85,1.45),(0.85,1.45),(-0.85,-1.45),(0.85,-1.45)):
    px = cx + wx*math.cos(ang) - wy*math.sin(ang); py = cy + wx*math.sin(ang) + wy*math.cos(ang)
    reg(S, cyl("wheel2", (px,py,0.34), 0.34, 0.24, tire, rot=(0,math.radians(90),ang), verts=14))

# barricade at far end
for i in range(7):
    reg(S, box("barricade", (-4.5 + i*1.5, -46, 0.7), (1.4, 0.5, 1.4), wood, rot=(0,0,random.uniform(-0.15,0.15))))

# ---------- ZOMBIE (origin at feet, faces +Y) ----------
Z = "zombie"
reg(Z, box("z_torso", (0,0,1.12), (0.52,0.30,0.72), cloth, rot=(math.radians(8),0,0), bevel=0.05))
reg(Z, box("z_hips", (0,0,0.74), (0.44,0.27,0.24), cloth2, bevel=0.04))
reg(Z, sphere("z_head", (0,0.06,1.72), 0.21, skin, scale=(0.92,0.98,1.08)))
reg(Z, box("z_jaw", (0,0.20,1.58), (0.20,0.14,0.10), skin2))
for ex in (-0.075, 0.075):
    reg(Z, sphere("z_eye", (ex,0.245,1.76), 0.028, eye_m))
reg(Z, box("z_hair", (0,-0.03,1.88), (0.40,0.36,0.14), mat("hair",(0.03,0.025,0.02),1.0), bevel=0.05))
for s in (-1,1):
    # arms reaching forward (+Y), slightly down
    reg(Z, cyl("z_arm", (s*0.34,0.34,1.30), 0.085, 0.78, cloth, rot=(math.radians(72),0,s*math.radians(6)), verts=9))
    reg(Z, sphere("z_hand", (s*0.37,0.70,1.18), 0.095, skin, scale=(0.9,1.25,0.7)))
    # legs mid-stride
    reg(Z, cyl("z_leg", (s*0.15, s*0.10, 0.36), 0.11, 0.74, cloth2, rot=(s*math.radians(14),0,0), verts=9))
    reg(Z, box("z_shoe", (s*0.15, s*0.22+0.06, 0.05), (0.16,0.34,0.10), tire))
reg(Z, box("z_wound", (0.12,0.17,1.25), (0.18,0.03,0.26), mat("blood",(0.25,0.01,0.01),0.6)))

# ---------- GUN viewmodel (faces +Y) ----------
G = "gun"
reg(G, box("g_receiver", (0,0,0), (0.07,0.46,0.11), gun_m, bevel=0.015))
reg(G, cyl("g_barrel", (0,0.36,0.02), 0.022, 0.30, gun_m, rot=(math.radians(90),0,0), verts=10))
reg(G, cyl("g_muzzle", (0,0.52,0.02), 0.032, 0.07, metal, rot=(math.radians(90),0,0), verts=10))
reg(G, box("g_handguard", (0,0.24,-0.01), (0.075,0.24,0.09), gun_grip, bevel=0.015))
reg(G, box("g_mag", (0,0.05,-0.17), (0.055,0.10,0.24), gun_m, rot=(math.radians(10),0,0)))
reg(G, box("g_grip", (0,-0.17,-0.14), (0.06,0.09,0.22), gun_grip, rot=(math.radians(-18),0,0), bevel=0.02))
reg(G, box("g_stock", (0,-0.34,-0.02), (0.06,0.24,0.10), gun_grip, bevel=0.02))
reg(G, box("g_sight_post", (0,0.30,0.10), (0.015,0.03,0.09), gun_m))
reg(G, sphere("g_dot", (0,0.30,0.155), 0.012, sight_m))
reg(G, box("g_rear_sight", (0,-0.14,0.095), (0.07,0.04,0.07), gun_m))
reg(G, sphere("g_hand", (0.01,0.22,-0.10), 0.055, mat("hand_skin",(0.45,0.30,0.20),0.8), scale=(1,1.3,0.9)))


# ---------- join by material (fewer draw calls on phone) ----------
def join_by_material(objs):
    by = {}
    for o in objs:
        key = o.data.materials[0].name if o.data.materials else "none"
        by.setdefault(key, []).append(o)
    out = []
    for key, lst in by.items():
        if len(lst) == 1:
            out.append(lst[0]); continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in lst: o.select_set(True)
        bpy.context.view_layer.objects.active = lst[0]
        bpy.ops.object.join()
        joined = bpy.context.active_object
        joined.name = "joined_" + key
        out.append(joined)
    return out
for name in groups:
    groups[name] = join_by_material(groups[name])

# ---------- export each group ----------
stats = {}
for name, objs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    tris = 0
    for o in objs:
        o.select_set(True)
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_texcoords=False)
    stats[name] = (len(objs), tris, os.path.getsize(path))
    print(f"EXPORTED {name}: objects={len(objs)} tris={tris} bytes={os.path.getsize(path)}")
print("BLENDER_VERSION", bpy.app.version_string)
print("DONE", stats)
