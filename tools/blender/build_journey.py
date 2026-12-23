"""
Pictures of the can that goes down the home page (frontend/public/models/journey), rendered with Blender's Cycles.

  python build_journey.py a 620 40     the can turns          (24 pictures)
  python build_journey.py c 620 40     it is crushed          (30)
  python build_journey.py d 620 40     the Coin stands up     (10)
  python build_journey.py e 620 40     the Coin turns         (24)

Needs, in the current folder: an empty folder "j2", the label "label.png" (transparent, 2074 x 1220) and the light
"studio.exr" (Poly Haven, CC0, from the npm package @pmndrs/assets). The PNG files are then saved as WebP.
"""
import bpy,bmesh,math,sys,os,random,time
from mathutils import noise,Vector
what,W,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); ONLY=[int(x) for x in sys.argv[4].split(",")] if len(sys.argv)>4 else None
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
root=os.path.dirname(bpy.__file__); H=[os.path.join(p,f) for p,_,fs in os.walk(root) for f in fs if f.endswith('.exr')]
if what=="list": print(H); sys.exit()
hd=[os.getcwd()+"/"+os.environ.get("ENVI","studio")+".exr"]
S.render.engine="CYCLES"; C=S.cycles; C.samples=SPP; C.use_denoising=True; C.denoiser="OPENIMAGEDENOISE"; C.max_bounces=14; C.transmission_bounces=12; C.film_transparent_glass=(what!="glass")
S.render.film_transparent=True; S.render.resolution_x=S.render.resolution_y=W; S.view_settings.view_transform="AgX"; S.view_settings.look="AgX - Medium High Contrast"
S.render.image_settings.file_format="PNG"; S.render.image_settings.color_mode="RGBA"
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; e=n.new("ShaderNodeTexEnvironment"); e.image=bpy.data.images.load(hd[0]); m=n.new("ShaderNodeMapping"); c=n.new("ShaderNodeTexCoord"); l.new(c.outputs["Generated"],m.inputs[0]); l.new(m.outputs[0],e.inputs[0]); l.new(e.outputs[0],n["Background"].inputs[0]); n["Background"].inputs[1].default_value=1.05; m.inputs[2].default_value[2]=1.2
def area(loc,size,power,col=(1,1,1)):
    d=bpy.data.lights.new("a","AREA"); d.shape="RECTANGLE"; d.size=size[0]; d.size_y=size[1]; d.energy=power; d.color=col; o=bpy.data.objects.new("a",d); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-2.4,-1.5,3.6),(3.2,3.2),105,(1,.96,.9)); area((2.8,-.6,1.4),(1.8,2.6),24,(.88,.94,1)); area((.4,2.8,1.8),(2.4,.6),45)
area((-1.2,-3.4,.9),(2.6,2.0),46); cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera=cam; cam.data.lens=85
def look(d,z,h): cam.location=(0,-d,h); cam.rotation_euler=(Vector((0,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()
def mat(name): m=bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes["Principled BSDF"]
def lathe(name,P,seg=160,fn=None,sub=0):
    bm=bmesh.new(); R=[]
    for i,(r,z) in enumerate(P):
        R.append([bm.verts.new(fn(r,z,2*math.pi*k/seg) if fn else (r*math.cos(2*math.pi*k/seg),r*math.sin(2*math.pi*k/seg),z)) for k in range(seg)])
    for a,b in zip(R,R[1:]):
        for k in range(seg): bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
    if P[0][0]>1e-3: bm.faces.new(R[0][::-1])
    if P[-1][0]>1e-3 and P[-1]!=P[0]: bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); [setattr(p,"use_smooth",True) for p in me.polygons]
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o); return o
def interp(K,n):
    out=[]; 
    for (r0,z0),(r1,z1) in zip(K,K[1:]):
        k=max(1,int(math.hypot(r1-r0,z1-z0)/n)); out+=[(r0+(r1-r0)*i/k,z0+(z1-z0)*i/k) for i in range(k)]
    return out+[K[-1]]
piv=bpy.data.objects.new("p",None); S.collection.objects.link(piv); h=1.22
def shape(c,f):
    def fn(r,z,t):
        u=max(0,min(1,(z-.12)/(h-.3))); e=math.sin(math.pi*u)**.8 if 0<u<1 else 0
        k=math.sin(3*t+5.2*u+.6)*math.sin(6.4*u*math.pi+1.2*math.sin(t)); ridge=(1-abs(k))**2.2-.35
        big=math.exp(-((t-3.9+(6.283 if t<.8 else 0))**2)/.55-((u-.55)**2)/.045)
        nn=noise.noise(Vector((math.cos(t)*1.6,math.sin(t)*1.6,z*2.4)))
        r2=r*(1+c*e*(.055*ridge+.05*nn-.30*big)+f*(.42*e*(.6+.4*math.sin(9*u*math.pi))+.10+.10*nn)); sh=c*(1-f)*(.085*e*math.sin(2.2*u*3.14)+.10*u)
        zz=z*(1-.10*c)-.05*c*(1-f)*u*math.cos(t-.4); zz=(zz-h/2)*(1-.875*f)+(1-f*.0)*0+.03*f*nn
        return Vector((r2*math.cos(t)+sh,r2*math.sin(t)-.03*e*c*(1-f),zz))
    return fn
K=[(.001,.055),(.2,.045),(.235,.005),(.25,.0),(.268,.012),(.33,.12),(.33,h-.22),(.268,h-.05),(.262,h-.02),(.27,h),(.262,h+.012),(.25,h-.0),(.243,h-.045),(.22,h-.04),(.001,h-.038)]

def ch(K,k):
    for _ in range(k):
        o=[K[0]]
        for a,b in zip(K,K[1:]): o+=[(a[0]*.8+b[0]*.2,a[1]*.8+b[1]*.2),(a[0]*.2+b[0]*.8,a[1]*.2+b[1]*.8)]
        K=o+[K[-1]]
    return K
P=interp(ch(K,3),.009); seg=220
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def shoot(name,k):
    S.render.filepath=f"{os.getcwd()}/j2/{name}{k:02}.png"; t=time.time(); bpy.ops.render.render(write_still=True); print(name,k,round(time.time()-t,1),flush=True)
def want(k): return (ONLY is None or k in ONLY) and not (ONLY is None and os.path.exists(f"{os.getcwd()}/j2/{what}{k:02}.png"))
if what in "ac":
    f0=shape(0,0); o=lathe("can",P,seg,f0); G=[(r,z,2*math.pi*k/seg) for r,z in P for k in range(seg)]
    m,n,l,b=mat("alu"); b.inputs["Metallic"].default_value=1; b.inputs["Base Color"].default_value=(.91,.92,.93,1); b.inputs["Roughness"].default_value=.2; b.inputs["Anisotropic"].default_value=.6
    g=n.new("ShaderNodeTexCoord"); s=n.new("ShaderNodeSeparateXYZ"); l.new(g.outputs["Object"],s.inputs[0]); r=n.new("ShaderNodeValToRGB"); r.color_ramp.interpolation="CONSTANT"; E=r.color_ramp.elements; E[0].position=0; E[0].color=(.91,.92,.93,1); E[1].position=.2; E[1].color=(.02,.30,.27,1)
    for p,c in((.60,(.91,.92,.93,1)),(.64,(.02,.30,.27,1)),(.67,(.91,.92,.93,1))): x=E.new(p); x.color=c
    d=n.new("ShaderNodeMath"); d.operation="DIVIDE"; d.inputs[1].default_value=1.12; l.new(s.outputs[2],d.inputs[0]); l.new(d.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs["Base Color"])
    t=n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value=9; q=n.new("ShaderNodeMapRange"); q.inputs[3].default_value=.14; q.inputs[4].default_value=.36; l.new(t.outputs[0],q.inputs[0]); l.new(q.outputs[0],b.inputs["Roughness"])
    t2=n.new("ShaderNodeTexNoise"); t2.inputs["Scale"].default_value=26; bu=n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value=.05; l.new(t2.outputs[0],bu.inputs["Height"]); l.new(bu.outputs[0],b.inputs["Normal"]); o.data.materials.append(m)
    bpy.ops.mesh.primitive_torus_add(major_radius=.06,minor_radius=.013); tb=bpy.context.object; tb.scale=(1.45,.95,.6); m2,_,_,b2=mat("tab"); b2.inputs["Metallic"].default_value=1; b2.inputs["Base Color"].default_value=(.8,.81,.83,1); b2.inputs["Roughness"].default_value=.22; tb.data.materials.append(m2); [setattr(p,"use_smooth",True) for p in tb.data.polygons]
    # the printed label is glued to the metal: it is placed before the crush
    uvl=o.data.uv_layers.new(name="UVMap")
    for pl in o.data.polygons:
        ks=[o.data.vertices[v].index%seg for v in pl.vertices]; wrap=max(ks)-min(ks)>seg/2
        for li,v,kk in zip(pl.loop_indices,pl.vertices,ks): uvl.data[li].uv=(((kk+(seg if wrap and kk<seg/2 else 0))/seg+.5)%1.0 if not wrap else ((kk+(seg if kk<seg/2 else 0))/seg+.5)-1,G[v][1]/h)
    im=n.new("ShaderNodeTexImage"); im.image=bpy.data.images.load(os.getcwd()+"/label.png"); im.extension="REPEAT"; mxx=n.new("ShaderNodeMix"); mxx.data_type="RGBA"; mxx.inputs[6].default_value=(.91,.92,.93,1); l.new(im.outputs[0],mxx.inputs[7]); l.new(im.outputs[1],mxx.inputs[0]); l.new(mxx.outputs[2],b.inputs["Base Color"])
    mm=n.new("ShaderNodeMath"); mm.operation="MULTIPLY_ADD"; mm.inputs[1].default_value=-.28; mm.inputs[2].default_value=1; l.new(im.outputs[1],mm.inputs[0]); l.new(mm.outputs[0],b.inputs["Metallic"])
    for x in(o,tb): x.parent=piv
    def pose(c,f):
        fn=shape(c,f)
        for v,g in zip(o.data.vertices,G): v.co=fn(*g)
        o.data.update(); q=fn(.12,h-.02,0); tb.location=q; tb.rotation_euler=(.05*c,.09*c,0)
    look(4.6,0,.95)
    if what=="a":
        pose(0,0)
        for k in range(24):
            if want(k): piv.rotation_euler=(0,0,2*math.pi*k/24); shoot("a",k)
    else:
        for k in range(30):
            if not want(k): continue
            u=(k+1)/30; pose(ease(u/.55),ease((u-.5)/.5)); piv.rotation_euler=(0,0,0); shoot("c",k)
else:
    R=.56; T=.055; prof=[(.001,T*.62),(R*.80,T*.62),(R*.83,T*.5),(R*.86,T),(R*.97,T),(R,T*.7),(R,-T*.7),(R*.97,-T),(R*.86,-T),(R*.83,-T*.5),(R*.80,-T*.62),(.001,-T*.62)]
    reed=lambda r,z,t:Vector((r*(1-(.012*(math.sin(t*90)>0) if r>R*.985 else 0))*math.cos(t),r*(1-(.012*(math.sin(t*90)>0) if r>R*.985 else 0))*math.sin(t),z))
    o=lathe("coin",interp(prof,.03),720,reed); m,n,l,b=mat("brass"); b.inputs["Metallic"].default_value=1; b.inputs["Base Color"].default_value=(.86,.53,.13,1)
    t=n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value=5; t.inputs["Detail"].default_value=8; q=n.new("ShaderNodeMapRange"); q.inputs[3].default_value=.14; q.inputs[4].default_value=.42; l.new(t.outputs[0],q.inputs[0]); l.new(q.outputs[0],b.inputs["Roughness"]); o.data.materials.append(m); o.parent=piv
    sc=.0345
    for side in(1,-1):
        cu=bpy.data.curves.new("R","CURVE"); cu.dimensions="3D"; cu.bevel_depth=.043; cu.bevel_resolution=5; cu.use_fill_caps=True
        arc=[(16.7+3.7*math.sin(a),13.9-3.7*math.cos(a)) for a in [math.pi*i/14 for i in range(15)]]
        for pts in([(12.6,22),(12.6,10.2)]+arc+[(12.6,17.6)],[(16.4,17.6),(20.6,22)]):
            sp=cu.splines.new("POLY"); sp.points.add(len(pts)-1)
            for pp,(x,y) in zip(sp.points,pts): pp.co=(side*(x-16.3)*sc,(16-y)*sc,side*T*.62,1)
        c=bpy.data.objects.new("R",cu); S.collection.objects.link(c); c.scale=(1,1,1); cu.materials.append(m); c.parent=piv
    look(4.6,0,.95)
    from mathutils import Matrix,Euler
    def tilt(a,spin): piv.matrix_world=Matrix.Rotation(spin,4,'Z')@Matrix.Rotation(a,4,'X')
    if what=="d":
        for k in range(10):
            if want(k): tilt(math.pi/2*ease(k/9)*.985,0); shoot("d",k)
    else:
        for k in range(24):
            if want(k): tilt(math.pi/2*.985,2*math.pi*k/24); shoot("e",k)
