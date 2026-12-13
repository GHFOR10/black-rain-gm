import bpy, bmesh, math, random, struct, os
from mathutils import Vector
random.seed(11)
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","assets")
os.makedirs(OUT,exist_ok=True)
# regions: BRICK0 STONE1 ASPHALT2 SIDE3 WINLIT4 WINDARK5 WINFIRE6 SHOP7 AWNING8 WOOD9 METAL10 CAR11 CLOTH12 SKIN13 GUN14 FLAME15
def reset():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    for d in (bpy.data.meshes,bpy.data.materials):
        pass
def mat(reg,r=1,g=1,b=1,e=0,spec=0.25):
    name=f"m{reg}_{r:.2f}_{g:.2f}_{b:.2f}_{e:.2f}_{spec:.2f}"
    m=bpy.data.materials.get(name)
    if not m:
        m=bpy.data.materials.new(name); m.use_nodes=True
    return m
def assign(o,m):
    if o.data.materials: o.data.materials[0]=m
    else: o.data.materials.append(m)
def box(x,y,z,sx,sy,sz,m,rx=0,ry=0,rz=0,bev=0):
    bpy.ops.mesh.primitive_cube_add(location=(x,y,z),rotation=(rx,ry,rz))
    o=bpy.context.object; o.dimensions=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bev>0:
        mod=o.modifiers.new("bev",'BEVEL'); mod.width=bev; mod.segments=2
        bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
    assign(o,m); return o
def cyl(x,y,z,rad,depth,m,rx=0,ry=0,rz=0,verts=18):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=rad,depth=depth,location=(x,y,z),rotation=(rx,ry,rz))
    o=bpy.context.object; assign(o,m); return o
def sph(x,y,z,sx,sy,sz,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=14,location=(x,y,z))
    o=bpy.context.object; o.dimensions=(sx,sy,sz); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    assign(o,m); return o
def cone(x,y,z,r1,r2,depth,m,rx=0,ry=0,rz=0):
    bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=r1,radius2=r2,depth=depth,location=(x,y,z),rotation=(rx,ry,rz))
    o=bpy.context.object; assign(o,m); return o
def ico(x,y,z,s,m):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=s,location=(x,y,z),
        rotation=(random.random()*3,random.random()*3,random.random()*3))
    o=bpy.context.object; assign(o,m); return o

def export(name):
    # join all, triangulate, write binary: int count, then 13 floats/vert (pos uv rgb e spec normal) in game coords: x, y_up, z ; blender z up -> game y=z, game z=-y? We built in game-like coords using blender (x, depth, up)?? 
    # Convention in this script: blender X=game X, blender Y=game -Z? We pass locations as (x, up, depth) to box() mapping below.
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=bpy.context.selected_objects[0]
    if len(bpy.context.selected_objects)>1: bpy.ops.object.join()
    o=bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
    me=o.data; me.calc_loop_triangles()
    uv=me.uv_layers.active.data if me.uv_layers.active else None
    verts=[]
    for tri in me.loop_triangles:
        mname=me.materials[tri.material_index].name if me.materials and me.materials[tri.material_index] else "m1_1_1_1_0_0.25"
        parts=mname[1:].split('_'); reg=int(parts[0]); r,g,b,e,spec=[float(v) for v in parts[1:6]]
        cx,cy=reg%4,reg//4
        n=(o.matrix_world.to_3x3() @ tri.normal).normalized()
        for li in tri.loops:
            v=o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            u,vv=(uv[li].uv if uv else (0,0))
            u=(cx+0.02+ (u%1.0)*0.96)/4.0; vv=(cy+0.02+(vv%1.0)*0.96)/4.0
            # blender (x,y,z) where y=game depth(z), z=game up(y)
            verts += [v.x, v.z, v.y, u, vv, r,g,b,e,spec, n.x, n.z, n.y]
    path=os.path.join(OUT,name+".mesh")
    with open(path,'wb') as f:
        f.write(struct.pack('<i',len(verts)//13)); f.write(struct.pack('<%df'%len(verts),*verts))
    print(name, len(verts)//13, "verts", os.path.getsize(path))

# NOTE coordinate helper: box(x, up, depth, sx, height, sdepth) -> blender loc (x, depth, up), dims (sx, sdepth, height)
_orig_box=box
def box(x,y,z,sx,sy,sz,m,rx=0,ry=0,rz=0,bev=0):
    return _orig_box(x,z,y,sx,sz,sy,m,rx=rx,ry=rz,rz=ry,bev=bev)
_orig_cyl=cyl
def cyl(x,y,z,rad,depth,m,rx=0,ry=0,rz=0,verts=18):
    # default axis vertical (game Y): blender cylinder axis Z already vertical
    return _orig_cyl(x,z,y,rad,depth,m,rx=rx,ry=ry,rz=rz,verts=verts)
_orig_sph=sph
def sph(x,y,z,sx,sy,sz,m): return _orig_sph(x,z,y,sx,sz,sy,m)
_orig_cone=cone
def cone(x,y,z,r1,r2,depth,m,rx=0,ry=0,rz=0): return _orig_cone(x,z,y,r1,r2,depth,m,rx=rx,ry=ry,rz=rz)
_orig_ico=ico
def ico(x,y,z,s,m): return _orig_ico(x,z,y,s,m)

# ---------------- STREET ----------------
reset(); r=random
for i in range(11):
    z0=14-i*6
    box(0,0.0,z0-3,14,0.06,6,mat(2,.92,.92,1,0,.95))
    box(-8.6,0.075,z0-3,3.2,0.15,6,mat(3,.88,.88,.92,0,.5))
    box(8.6,0.075,z0-3,3.2,0.15,6,mat(3,.88,.88,.92,0,.5))
    box(-7.05,0.09,z0-3,0.18,0.18,6,mat(1,.7,.7,.72,0,.4))
    box(7.05,0.09,z0-3,0.18,0.18,6,mat(1,.7,.7,.72,0,.4))
for i in range(16): box(0,0.045,11.2-i*4,0.26,0.02,1.7,mat(1,1.15,1.05,.62,.14,.6))
for i in range(8): # manholes / drains
    cyl(-4.5+(i%3)*4.5,0.045,8-i*7,0.45,0.03,mat(10,.45,.47,.5,0,.8),verts=20)
for side in (-1,1):
    for i in range(7):
        z=8-i*9.5; h=8.5+r.random()*7; x=side*13.6
        wall=0 if r.random()<.55 else 1; tint=.72+r.random()*.5
        box(x,h/2,z,7,h,9,mat(wall,tint,tint*.95,tint*.92,0,.18),bev=.04)
        box(x,h+.2,z,7.7,.4,9.7,mat(1,.55,.55,.6,0,.3))
        box(x,h+.65,z,6.4,.5,8.4,mat(1,.3,.28,.34,0,.2))
        box(x-side*1,h+1.1,z-2,1.4,.9,1.4,mat(10,.6,.62,.66,0,.6)) # roof AC
        cyl(x+side*2,h+1.2,z+2.5,.16,1.6,mat(10,.5,.5,.55,0,.6))
        box(side*10.12,1.6,z,.3,3.2,9,mat(7,1,1,1,.12,.35)) # shopfront
        box(side*9.85,3.45,z-0,1.5,.09,8.6,mat(8,1,1,1,0,.25),rz=side*0.32) # awning slanted
        box(side*9.95,4.15,z,.16,.6,5.4,mat(7,1.12,1.02,.95,.6,.3)) # sign
        for pz in (-4.4,4.4): box(side*10.02,h/2,z+pz,.4,h,.55,mat(1,.68,.66,.68,0,.3))
        cyl(side*10.0,h/2,z+4.05,.07,h,mat(10,.42,.44,.48,0,.7),verts=10) # drainpipe
        for wy in range(5):
            for wz in range(4):
                yy=5.35+wy*2.4
                if yy>h-.8: continue
                zz=z-3.3+wz*2.2; t=r.random()
                reg,e=(4,.95) if t<.4 else ((6,1) if t<.54 else (5,.07))
                box(side*10.06,yy,zz,.14,1.6,1.2,mat(reg,1,1,1,e,.85))
                box(side*9.96,yy-.88,zz,.3,.14,1.45,mat(1,.82,.8,.82,0,.35))
                box(side*9.98,yy+.88,zz,.26,.16,1.45,mat(1,.6,.58,.6,0,.3))
                if r.random()<.3: # balcony
                    box(side*9.55,yy-.95,zz,1.0,.1,1.7,mat(1,.5,.5,.54,0,.4))
                    for bx in range(5): cyl(side*9.12,yy-.5,zz-.75+bx*.38,.025,.9,mat(10,.35,.37,.4,0,.7),verts=6)
                    box(side*9.12,yy-.05,zz,.06,.07,1.7,mat(10,.4,.42,.46,0,.7))
        # broken shop window boards
        if r.random()<.6:
            for k in range(3): box(side*9.9,1.1+k*.75,z-2.5,.1,.42,3.4,mat(9,.9,.88,.85,0,.2),rx=.18*(k-1))
# lamps
for i in range(6):
    z=6-i*10; x=-7.7 if i%2==0 else 7.7; d=1 if x<0 else -1
    cyl(x,2.35,z,.075,4.7,mat(10,.42,.44,.48,0,.75),verts=12)
    cyl(x,4.78,z,.16,.22,mat(10,.5,.52,.56,0,.75),verts=12)
    box(x+d*.55,4.72,z,1.25,.1,.12,mat(10,.45,.47,.5,0,.75))
    box(x+d*1.1,4.58,z,.55,.16,.34,mat(10,.3,.32,.36,0,.7),bev=.03)
    sph(x+d*1.1,4.44,z,.34,.26,.26,mat(15,1.35,1.08,.62,1,.2))
# props: crates with frames, barrels
for i in range(20):
    x=( -1 if r.random()<.5 else 1)*(4.6+r.random()*2.2); z=7-r.random()*50
    if r.random()<.55:
        s=.95+r.random()*.35
        box(x,s/2,z,s,s,s,mat(9,1,1,1,0,.2),ry=r.random()*.5,bev=.02)
        box(x,s+.02,z,s*1.02,.07,s*1.02,mat(9,.72,.7,.68,0,.2),ry=0)
        if r.random()<.5: box(x,s+s*.38,z,s*.76,s*.76,s*.76,mat(9,.92,.9,.88,0,.2),ry=r.random()*.6)
    else:
        cyl(x,.55,z,.36,1.1,mat(10,1,1,1,0,.65),verts=20)
        for yy in (.18,.55,.92): cyl(x,yy,z,.385,.07,mat(10,.55,.57,.6,0,.7),verts=20)
# debris / rubble
for i in range(70):
    x=-6.6+r.random()*13.2; z=10-r.random()*56; s=.1+r.random()*.34
    ico(x,s*.55,z,s,mat(1 if r.random()<.6 else 9,.78,.76,.74,0,.25))
# wrecked cars detailed
for i in range(3):
    x=-3.5 if i%2==0 else 3.7; z=-8-i*15; ct=.75+r.random()*.55
    box(x,.68,z,2.04,.82,4.7,mat(11,ct,ct,ct,0,.8),bev=.13)
    box(x,.34,z,2.1,.3,4.8,mat(11,ct*.55,ct*.55,ct*.58,0,.7),bev=.08)
    box(x,1.42,z-.3,1.8,.68,2.5,mat(5,.85,.9,1,.05,.95),bev=.16)
    box(x,1.79,z-.3,1.88,.09,2.6,mat(11,ct*.8,ct*.8,ct*.82,0,.8),bev=.04)
    for wx,wz in ((-1.0,-1.55),(1.0,-1.55),(-1.0,1.55),(1.0,1.55)):
        cyl(x+wx,.34,z+wz,.35,.3,mat(10,.16,.16,.18,0,.35),rz=math.pi/2,verts=20)
        cyl(x+wx*1.06,.34,z+wz,.17,.32,mat(10,.62,.64,.68,0,.85),rz=math.pi/2,verts=14)
    box(x,.5,z-2.42,2.0,.3,.16,mat(10,.5,.52,.56,0,.8),bev=.04)
    box(x,.5,z+2.42,2.0,.3,.16,mat(10,.5,.52,.56,0,.8),bev=.04)
    for sx in (-.62,.62):
        sph(x+sx,.78,z-2.38,.42,.3,.14,mat(15,1.25,1.05,.58,.95,.4))
        box(x+sx,.8,z+2.38,.44,.24,.1,mat(15,1.15,.16,.12,.9,.4))
        box(x+sx*1.72,1.35,z-1.35,.1,.24,.3,mat(11,ct,ct,ct,0,.8)) # mirrors
    box(x,1.06,z-2.1,1.7,.1,.5,mat(10,.28,.3,.34,0,.7),rx=.35) # hood crumple
# barricade
box(0,.85,-46,14,1.7,1.1,mat(9,1,1,1,0,.2))
box(0,1.86,-46,14,.32,.9,mat(10,.8,.5,.45,0,.6))
for i in range(7): box(-6+i*2,1.15,-45.35,.36,2.3,.36,mat(9,.85,.85,.85,0,.2),rx=.12)
for i in range(5): cyl(-5+i*2.5,.5,-44.6,.36,1.0,mat(10,.9,.9,.9,0,.65),verts=18)
export("street")

# ---------------- ZOMBIE PARTS (origin at joint, limbs extend -Y) ----------------
def part_torso():
    reset()
    box(0,0,0,.64,.8,.42,mat(12,1,1,1,0,.3),bev=.09)
    box(0,.34,.02,.7,.2,.46,mat(12,.82,.82,.8,0,.3),bev=.06) # shoulders
    box(0,-.42,0,.52,.16,.36,mat(12,.6,.58,.55,0,.3),bev=.05) # hips/belt
    box(-.14,.08,.23,.2,.34,.04,mat(12,.45,.2,.18,.08,.2)) # wound patch front (+z local facing player)
    box(.16,-.18,.23,.16,.22,.04,mat(15,.55,.08,.08,.25,.2))
    export("z_torso")
def part_head():
    reset()
    sph(0,0,0,.37,.44,.38,mat(13,1,1,1,0,.42))
    box(0,-.2,.07,.26,.14,.28,mat(13,.88,.86,.8,0,.4),bev=.05) # jaw
    sph(0,.15,-.03,.4,.24,.4,mat(10,.14,.12,.11,0,.25)) # hair
    sph(-.085,.03,.18,.07,.07,.05,mat(15,1.7,.12,.08,1,.2))
    sph(.085,.03,.18,.07,.07,.05,mat(15,1.7,.12,.08,1,.2))
    box(0,-.13,.2,.17,.07,.03,mat(15,.6,.05,.05,.5,.2)) # mouth
    for k in range(4): box(-.06+k*.04,-.1,.215,.022,.05,.015,mat(1,1.05,1,.9,.1,.4)) # teeth
    box(0,.0,.2,.06,.11,.05,mat(13,.8,.78,.72,0,.4),bev=.02) # nose
    export("z_head")
def part_arm():
    reset()
    sph(0,0,0,.24,.24,.24,mat(12,.9,.9,.88,0,.3))
    box(0,-.26,0,.2,.52,.2,mat(12,1,1,1,0,.3),bev=.06)
    box(0,-.62,.03,.16,.34,.16,mat(13,1,1,1,0,.42),bev=.05) # forearm skin
    sph(0,-.84,.05,.19,.2,.1,mat(13,.95,.92,.85,0,.42)) # hand
    for k in range(4): box(-.06+k*.04,-.98,.06,.028,.14,.028,mat(13,.9,.88,.8,0,.4),rx=.25)
    export("z_arm")
def part_leg():
    reset()
    box(0,-.26,0,.25,.55,.28,mat(12,.78,.78,.76,0,.3),bev=.07)
    box(0,-.68,0,.2,.4,.22,mat(12,.66,.65,.62,0,.3),bev=.06)
    box(0,-.92,.07,.22,.13,.38,mat(10,.2,.19,.2,0,.5),bev=.04) # shoe
    export("z_leg")
part_torso(); part_head(); part_arm(); part_leg()

# ---------------- GUN ----------------
reset()
box(0,-.02,-.25,.085,.17,.68,mat(14,1,1,1.05,0,.85),bev=.02) # receiver
box(0,.045,-.25,.095,.045,.6,mat(14,.62,.64,.7,0,.9)) # top rail
for k in range(7): box(0,.075,-.5+k*.085,.1,.03,.035,mat(14,.5,.52,.58,0,.9))
box(0,-.01,-.68,.1,.14,.34,mat(9,.72,.68,.62,0,.35),bev=.03) # handguard
for k in range(4): box(0,-.01,-.8+k*.09,.115,.15,.03,mat(14,.55,.57,.62,0,.85))
cyl(0,.045,-1.02,.032,.42,mat(14,1.12,1.12,1.18,0,.95),rx=math.pi/2,verts=16) # barrel
cyl(0,.045,-1.26,.05,.14,mat(14,.68,.7,.76,0,.9),rx=math.pi/2,verts=16) # muzzle brake
for k in range(3): box(0,.045,-1.31+k*.05,.115,.05,.022,mat(14,.4,.42,.48,0,.9))
box(0,-.24,-.18,.07,.34,.13,mat(14,.85,.85,.9,0,.85),rx=.22,bev=.02) # mag
box(0,-.42,-.11,.075,.07,.15,mat(14,.55,.57,.62,0,.85),rx=.22)
box(0,-.2,.1,.075,.3,.11,mat(9,.8,.76,.7,0,.35),rx=-.35,bev=.03) # grip
box(0,-.01,.3,.07,.2,.36,mat(9,.85,.81,.76,0,.35),bev=.04) # stock
box(0,.13,-.32,.09,.11,.3,mat(14,.9,.9,.96,0,.9),bev=.025) # sight
cyl(0,.13,-.49,.042,.05,mat(5,.9,.95,1.1,.25,.95),rx=math.pi/2,verts=18) # lens
sph(0,.13,-.3,.035,.035,.035,mat(15,1.5,.15,.15,1,.2)) # red dot
box(0,-.12,-.02,.05,.05,.16,mat(14,.6,.62,.68,0,.9)) # trigger guard area
sph(.03,-.2,-.66,.13,.16,.3,mat(13,1.05,.95,.85,0,.45)) # front hand
for k in range(4): box(-.035+k*.03,-.13,-.72,.026,.13,.026,mat(13,.95,.88,.78,0,.45),rz=.5)
sph(.03,-.22,.08,.12,.15,.24,mat(13,1,.9,.8,0,.45)) # grip hand
export("gun")
print("DONE")
