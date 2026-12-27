"""
The street of the home page (frontend/public/models/street), rendered with Blender's Cycles.

  python build_signs.py                        the signs of the shops, as pictures (needs playwright and Chrome)
  python build_street.py wide 2400 22 <0-4>    the five steps: 0 is the mess, 4 is the clean street
  python build_street.py truck 1920 40 <0-2>   the truck alone, with cans, clothes or boxes
  python build_street.py calc 2400 22 4 <0-6>  one material on the pavement: plastic, aluminium, glass, cardboard, textile, oil, electronics
  python build_street.py beach 2400 22 4       the beach full of bottles
  python build_street.py r0 900 30 4           the pictures of the four roles: r0, r1, r2, r3
  python build_street.py login 2200 24 4       the pictures of the login and register pages
  python build_street.py yard 2400 22 4        the wall behind the bins of the Declare page
  python build_street.py strip-cafe 2400 26 4  the strips at the top of the pages: strip-cafe, strip-truck, strip-depot
  python pack.py                               makes the WebP files of the site

Needs the Python package "bpy". In metres. x: along the street, y: away from the camera, z: up.
"""
import bpy,bmesh,math,random,sys,os
from mathutils import Vector,noise,Matrix
VIEW,W,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); R=random.Random(5); pi=math.pi; ST=int(sys.argv[4]) if len(sys.argv)>4 else 4   # step: 0 total mess ... 4 clean
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; col=S.collection
S.render.engine="CYCLES"; C=S.cycles; C.samples=SPP; C.use_denoising=True; C.denoiser="OPENIMAGEDENOISE"; C.max_bounces=7; C.adaptive_threshold=.02
S.view_settings.view_transform="AgX"; S.view_settings.look="AgX - Medium High Contrast"; S.view_settings.exposure=.3
# ---- materials
MM={}
def mat(name,c,rough=.8,metal=0,var=.12,scale=3,bump=.15,bs=40,stain=0,c2=None,trans=0,emit=0):
    if name in MM: return MM[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n["Principled BSDF"]; MM[name]=m
    c=[((v/255+.055)/1.055)**2.4 if v/255>.04 else v/255/12.92 for v in c]; dk=[v*(1-var*2.2) for v in c] if c2 is None else [((v/255+.055)/1.055)**2.4 for v in c2]
    b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal; b.inputs["Transmission Weight"].default_value=trans
    if emit: b.inputs["Emission Color"].default_value=(*c,1); b.inputs["Emission Strength"].default_value=emit
    if not var: b.inputs["Base Color"].default_value=(*c,1); return m
    g=n.new("ShaderNodeNewGeometry"); t=n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value=scale; t.inputs["Detail"].default_value=9; t.inputs["Roughness"].default_value=.65; l.new(g.outputs["Position"],t.inputs["Vector"])
    r=n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[1].position=.62; r.color_ramp.elements[0].color=(*dk,1); r.color_ramp.elements[1].color=(*c,1); l.new(t.outputs[0],r.inputs[0]); out=r.outputs[0]
    if stain: # rain marks below the roof and dirt near the ground
        sp=n.new("ShaderNodeSeparateXYZ"); l.new(g.outputs["Position"],sp.inputs[0]); mp=n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(3.2,3.2,.22); l.new(g.outputs["Position"],mp.inputs[0]); t2=n.new("ShaderNodeTexNoise"); t2.inputs["Scale"].default_value=1.6; t2.inputs["Detail"].default_value=6; l.new(mp.outputs[0],t2.inputs[0])
        k=n.new("ShaderNodeMapRange"); k.inputs[1].default_value=.52; k.inputs[2].default_value=.78; k.inputs[4].default_value=stain; l.new(t2.outputs[0],k.inputs[0])
        lo=n.new("ShaderNodeMapRange"); lo.inputs[1].default_value=.1; lo.inputs[2].default_value=.9; lo.inputs[3].default_value=.5*stain; lo.inputs[4].default_value=0; l.new(sp.outputs[2],lo.inputs[0]); ad=n.new("ShaderNodeMath"); ad.use_clamp=True; l.new(k.outputs[0],ad.inputs[0]); l.new(lo.outputs[0],ad.inputs[1])
        mx=n.new("ShaderNodeMix"); mx.data_type="RGBA"; l.new(ad.outputs[0],mx.inputs[0]); l.new(out,mx.inputs[6]); mx.inputs[7].default_value=(.30,.22,.14,1); out=mx.outputs[2]
    l.new(out,b.inputs["Base Color"])
    if bump:
        t3=n.new("ShaderNodeTexNoise"); t3.inputs["Scale"].default_value=bs; t3.inputs["Detail"].default_value=5; l.new(g.outputs["Position"],t3.inputs["Vector"]); u=n.new("ShaderNodeBump"); u.inputs["Strength"].default_value=bump; u.inputs["Distance"].default_value=.02; l.new(t3.outputs[0],u.inputs["Height"]); l.new(u.outputs[0],b.inputs["Normal"])
    return m
def pic(name,file,rough=.5,emit=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n["Principled BSDF"]; i=n.new("ShaderNodeTexImage"); i.image=bpy.data.images.load(os.path.abspath(file)); l.new(i.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=rough
    if emit: l.new(i.outputs[0],b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value=emit
    return m
white=mat("white",(243,239,230),.9,var=.05,scale=1.4,bump=.35,bs=14,stain=.42); cream=mat("cream",(236,216,180),.9,var=.07,scale=1.2,bump=.35,bs=14,stain=.45); far=mat("far",(232,226,216),.95,var=.06,scale=.6,stain=.3)
blue=mat("blue",(24,98,176),.45,var=.1,scale=6,bump=.12,bs=30); teal=mat("teal",(58,150,190),.5,var=.1); stone=mat("stone",(214,186,138),.85,var=.12,scale=5,bump=.5,bs=22); road=mat("road",(112,110,108),.93,var=.16,scale=1.1,bump=.5,bs=60); pave=mat("pave",(190,180,164),.9,var=.12,scale=2.4,bump=.3,bs=30); curb=mat("curb",(214,210,200),.85,var=.12)
wood=mat("wood",(150,96,56),.55,var=.2,scale=7,bump=.2); dark=mat("dark",(34,36,38),.5,var=.05); rub=mat("rub",(26,26,27),.85,var=.1); steel=mat("steel",(176,180,184),.35,1,var=.12,scale=9); rust=mat("rust",(196,190,182),.6,.3,var=.3,scale=4,c2=(150,96,60)); card=mat("card",(196,150,100),.9,var=.12,scale=5); gold=mat("gold",(240,176,48),.24,1,var=0); goldd=mat("goldd",(190,120,20),.3,1,var=0)
glassg=mat("glassg",(20,120,66),.08,var=0,trans=.55); glassc=mat("glassc",(200,232,238),.05,var=0,trans=.85); pet=mat("pet",(150,205,232),.12,var=0,trans=.6); wht=mat("wht",(248,248,246),.4,var=0); ink=mat("ink",(18,20,22),.25,var=0); red=mat("red",(186,44,34),.6,var=.08); green=mat("green",(30,122,74),.45,var=.07); yel=mat("yel",(238,176,40),.45,var=.07); bblue=mat("bblue",(34,92,178),.45,var=.07); terra=mat("terra",(188,98,62),.85,var=.12); tileb=mat("tileb",(232,240,242),.25,var=.05); warm=mat("warm",(255,206,140),.9,var=.04)
# ---- shapes
def ob(name,bm,m,smooth=False,at=(0,0,0),rot=(0,0,0),bev=0):
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); col.objects.link(o); o.location=at; o.rotation_euler=rot
    for x in(m if isinstance(m,(list,tuple)) else [m]): me.materials.append(x)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if bev: q=o.modifiers.new("b","BEVEL"); q.width=bev; q.segments=2; q.limit_method="ANGLE"
    return o
def box(x0,x1,y0,y1,z0,z1,m,bev=0,rot=(0,0,0)):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); c=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)
    for v in bm.verts: v.co=Vector((v.co.x*abs(x1-x0),v.co.y*abs(y1-y0),v.co.z*abs(z1-z0)))
    return ob("box",bm,m,False,c,rot,bev)
def lathe(P,m,at,seg=28,rot=(0,0,0),s=1,mats=None):
    bm=bmesh.new(); Q=[[bm.verts.new((r*s*math.cos(2*pi*k/seg),r*s*math.sin(2*pi*k/seg),z*s)) for k in range(seg)] for r,z in P]
    for i,(a,b) in enumerate(zip(Q,Q[1:])):
        for k in range(seg): f=bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k])); f.material_index=mats[i] if mats else 0
    bm.faces.new(Q[0]); bm.faces.new(Q[-1]); o=ob("l",bm,m,True,at,rot); q=o.modifiers.new("e","EDGE_SPLIT"); q.split_angle=.7; return o
def cyl(a,b,r,m,seg=10):
    a,b=Vector(a),Vector(b); d=b-a; bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=d.length); o=ob("c",bm,m,True,(a+b)/2); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); q=o.modifiers.new("e","EDGE_SPLIT"); q.split_angle=.7; return o
def line(P,r,m,res=2):
    c=bpy.data.curves.new("w","CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=res; s=c.splines.new("POLY"); s.points.add(len(P)-1)
    for p,q in zip(s.points,P): p.co=(*q,1)
    o=bpy.data.objects.new("w",c); col.objects.link(o); c.materials.append(m); return o
def wire(a,b,sag,r=.012): line([(a[0]+(b[0]-a[0])*t/16,a[1]+(b[1]-a[1])*t/16,a[2]+(b[2]-a[2])*t/16-sag*4*(t/16)*(1-t/16)) for t in range(17)],r,dark,1)
def panel(x0,x1,z0,z1,y,m): # picture facing the camera
    bm=bmesh.new(); v=[bm.verts.new(p) for p in((x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1))]; f=bm.faces.new(v); u=bm.loops.layers.uv.new()
    for lo,q in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): lo[u].uv=q
    me=bpy.data.meshes.new("p"); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new("p",me); col.objects.link(o); me.materials.append(m); return o
def wall(x0,x1,z0,z1,holes,m,y=0,t=.3):
    X=sorted({x0,x1,*[h[0] for h in holes],*[h[1] for h in holes]}); Z=sorted({z0,z1,*[h[2] for h in holes],*[h[3] for h in holes]})
    for a,b in zip(X,X[1:]):
        for c,d in zip(Z,Z[1:]):
            if not any(h[0]<=a and b<=h[1] and h[2]<=c and d<=h[3] for h in holes): box(a,b,y,y+t,c,d,m)
def parapet(x0,x1,z,m,y=0,depth=5): box(x0-.08,x1+.08,y-.1,y+.3,z,z+.18,m,.03); box(x0,x1,y,y+.22,z+.18,z+.75,m,.04); box(x0-.05,x1+.05,y-.05,y+.27,z+.75,z+.85,m,.02)
def arch(cx,z0,w,h,y,m,t=.06,n=20): # filled round-headed shape
    bm=bmesh.new(); r=w/2; P=[(cx-r,z0),(cx+r,z0)]+[(cx+r*math.cos(pi*k/n),z0+h-r+r*math.sin(pi*k/n)) for k in range(n+1)]; a=[bm.verts.new((x,y,z)) for x,z in P]; b=[bm.verts.new((x,y+t,z)) for x,z in P]
    bm.faces.new(a); bm.faces.new(b); [bm.faces.new((a[i],a[(i+1)%len(P)],b[(i+1)%len(P)],b[i])) for i in range(len(P))]; return ob("arch",bm,m)
def door(cx,z0,w=1.25,h=2.65):
    arch(cx,z0,w+.44,h+.22,-.07,stone,.12); arch(cx,z0,w,h,-.1,blue,.08); cyl((cx,-.115,z0),(cx,-.115,z0+h-.06),.012,ink)
    for sx in(-1,1):
        for i in range(3):
            for j in range(9):
                x=cx+sx*(.14+i*.17); z=z0+.25+j*.24
                if z<z0+h-w/2 or math.hypot(x-cx,z-(z0+h-w/2))<w/2-.08: lathe([(.026,0),(.022,.014),(.008,.026)],ink,(x,-.1,z),8,(pi/2,0,0))
        lathe([(.07,0),(.07,.02),(.05,.03)],gold,(cx+sx*.12,-.1,z0+1.25),16,(pi/2,0,0))
    box(cx-w/2-.3,cx+w/2+.3,-.42,.05,z0-.16,z0,stone,.03)
def window(cx,z0,w,h,cage=True):
    box(cx-w/2-.12,cx+w/2+.12,-.05,.02,z0-.12,z0+h+.12,stone,.02); box(cx-w/2,cx+w/2,-.07,-.03,z0,z0+h,blue); 
    for sx in(-1,1): box(cx+sx*w/4-w/4+.05,cx+sx*w/4+w/4-.05,-.085,-.06,z0+.08,z0+h-.08,teal); [box(cx+sx*w/4-w/4+.07,cx+sx*w/4+w/4-.07,-.105,-.08,z0+.12+i*.1,z0+.17+i*.1,blue) for i in range(int((h-.25)/.1))]
    if cage: # the round-bellied blue window grille
        f=lambda z:-.12-.34*math.sin(pi*min(1,max(0,(z0+h+.05-z)/(h*1.02))))**.8
        n=9
        for i in range(n): x=cx-w/2+w*i/(n-1); line([(x,f(z0+h*k/12),z0+h*k/12) for k in range(13)],.013,blue)
        for k in range(0,13,3): z=z0+h*k/12; line([(cx-w/2,-.05,z),(cx-w/2,f(z),z),(cx+w/2,f(z),z),(cx+w/2,-.05,z)],.013,blue)
def dish(x,y,z,s=.42,a=.5):
    o=lathe([(.001,0),(s*.35,.02*s),(s*.7,.12*s),(s,.28*s),(s*.99,.31*s),(s*.68,.15*s),(.02,.03*s)],rust,(x,y,z+.7),24,(1.05,0,a)); cyl((x,y+.05,z),(x,y+.05,z+.7),.03,steel); d=Matrix.Rotation(a,3,'Z')@Vector((0,-.55*s*1.4,.32*s)); cyl((x,y,z+.62),(x+d.x,y+d.y,z+.72+d.z),.012,steel)
def bottle(x,y,z,s,m=glassg,cap=gold,rot=(0,0,0)): lathe([(.10,0),(.125,.02),(.13,.06),(.13,.50),(.115,.60),(.055,.74),(.045,.80),(.045,.95),(.056,.955),(.056,1.0),(.05,1.02)],[m,cap,wht],(x,y,z),24,rot,s,[0,0,0,0,0,0,0,1,1,1]); lathe([(.1312,.16),(.1318,.17),(.1318,.40),(.1312,.41)],wht,(x,y,z),24,rot,s)
petc=mat("petc",(170,216,238),.08,var=0,trans=.72)
def water(x,y,z,s,cap,rot=(0,0,0)): # plastic water bottle: ribs, round shoulders, short neck, wide cap
    P=[(.12,0),(.15,.02),(.158,.05)]
    for i in range(5): P+=[(.158,.07+i*.05),(.145,.095+i*.05)]
    P+=[(.158,.33),(.158,.56)]+[(.158,.60),(.15,.67),(.125,.74),(.09,.80),(.062,.835),(.055,.86),(.055,.875)]; n=len(P)-1; Q=P+[(.075,.876),(.075,.955),(.068,.965)]
    lathe(Q,[petc,cap],(x,y,z),32,rot,s,[0]*n+[1]*3); lathe([(.1585,.345),(.1605,.35),(.1605,.545),(.1585,.55)],[bblue if cap!=bblue else wht],(x,y,z),32,rot,s)
def coin(x,y,z,r,rz=0): 
    o=lathe([(r*.8,-.05*r),(r*.84,-.085*r),(r,-.08*r),(r,.08*r),(r*.84,.085*r),(r*.8,.05*r)],gold,(x,y,z+r),56,(pi/2-.12,0,rz)); k=r/.56*.0345
    c=bpy.data.curves.new("R","CURVE"); c.dimensions="3D"; c.bevel_depth=.05*r/.56; arc=[(16.7+3.7*math.sin(a),13.9-3.7*math.cos(a)) for a in [pi*i/14 for i in range(15)]]
    for P in([(12.6,22),(12.6,10.2)]+arc+[(12.6,17.6)],[(16.4,17.6),(20.6,22)]):
        sp=c.splines.new("POLY"); sp.points.add(len(P)-1)
        for p,(a,b) in zip(sp.points,P): p.co=((a-16.3)*k,(16-b)*k,.05*r,1)
    q=bpy.data.objects.new("R",c); col.objects.link(q); c.materials.append(goldd); q.location=o.location; q.rotation_euler=o.rotation_euler
def leaves(centre,rad,n,size,ms,seed,flat=1): # petals or leaves in a cloud
    r=random.Random(seed); bm=bmesh.new()
    for _ in range(n):
        d=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized()*(r.random()**.4); p=Vector((centre[0]+d.x*rad[0],centre[1]+d.y*rad[1],centre[2]+d.z*rad[2])); p+=Vector((noise.noise(p*1.3),noise.noise(p*1.3+Vector((9,0,0))),noise.noise(p*1.3+Vector((0,9,0)))))*.5
        s=size*r.uniform(.6,1.2); M=Matrix.Rotation(r.random()*6.3,3,Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized()); v=[bm.verts.new(p+M@Vector(q)*s) for q in((0,-.6,0),(.42,0,.12),(0,.7,0),(-.42,0,.12))]; f=bm.faces.new(v); f.material_index=r.randrange(len(ms))
    return ob("leaves",bm,ms)
lf=[mat("lf%d"%i,c,.6,var=0) for i,c in enumerate([(62,104,44),(84,128,56),(48,84,38)])]; fl=[mat("fl%d"%i,c,.6,var=0) for i,c in enumerate([(206,30,96),(226,52,120),(178,20,84)])]
def shutter(O): # metal shutter, down
    for i in range(int((O[3]-O[2])/.11)): box(O[0],O[1],.02+.03*(i%2),.2,O[2]+i*.11,O[2]+i*.11+.11,mat("shut",(150,156,160),.55,.4,var=.25,scale=2.5,c2=(134,98,72)))
# ---- ground
box(-40,40,-9,-2.6,-.2,0,road); box(-40,40,-2.6,-2.4,-.2,.17,curb,.02); box(-40,40,-2.4,9,-.2,.15,pave); box(-40,40,-9.25,-9,-.2,.17,curb,.02); box(-40,40,-40,-9.25,-.2,.15,pave)
for i in range(-40,40): box(i-.006,i+.006,-2.4,0,.148,.153,dark)
for j in(1,): box(-40,40,-1.206,-1.194,.148,.153,dark)
for i in range(-20,20,2): box(i,i+1.0,-5.85,-5.73,0,.006,wht)
mound=lambda px,py,m:sum(H*math.exp(-(((px-x)/rx)**2+((py-y)/ry)**2)*1.4) for x,y,rx,ry,H in m)
canm=[[steel,mat("ca%d"%i,c,.3,.55,var=0)] for i,c in enumerate([(206,38,34),(24,92,190),(240,130,30),(34,140,80),(228,228,230),(238,190,40)])]
def can(p,rot,k,sq,seed): # sq: how crushed
    P=[(.001,0),(.2,0),(.22,.03),(.22,.12),(.22,.22),(.22,.32),(.22,.42),(.22,.52),(.22,.6),(.17,.68),(.16,.7),(.001,.69)]; seg=18; bm=bmesh.new(); Q=[]
    for z0,(rr,z) in enumerate(P):
        e=math.sin(pi*min(1,z/.7)); Q.append([bm.verts.new((rr*math.cos(a)*(1-sq*e*.45*(.5+.5*math.sin(2*a+seed)))+sq*.1*e*math.sin(z*9+seed),rr*math.sin(a)*(1-sq*e*.35*(.5+.5*math.sin(3*a+z*8+seed))),(z-.35)*(1-.45*sq))) for a in [2*pi*q/seg for q in range(seg)]])
    for i,(a,b) in enumerate(zip(Q,Q[1:])):
        for q in range(seg): f=bm.faces.new((a[q],a[(q+1)%seg],b[(q+1)%seg],b[q])); f.material_index=1 if 2<=i<=7 else 0
    o=ob("can",bm,canm[k],True,p,rot); o.scale=(.85,)*3
shirt=[(-.62,.5),(-.3,.62),(-.12,.55),(.12,.55),(.3,.62),(.62,.5),(.52,.2),(.34,.26),(.36,-.65),(-.36,-.65),(-.34,.26),(-.52,.2)]
def inside(x,y,P):
    c=False
    for (a,b),(d,e) in zip(P,P[1:]+P[:1]):
        if (b>y)!=(e>y) and x<(d-a)*(y-b)/(e-b)+a: c=not c
    return c
CL=[mat("cl%d"%i,c,.95,var=.06,scale=8,bump=.35,bs=120) for i,c in enumerate([(196,52,44),(38,82,150),(236,232,222),(232,170,52),(70,140,120),(120,62,110),(222,120,90),(54,58,66),(140,180,210),(182,150,110)])]
def cloth(px,py,h,s,seed,m,lift=0): # a shirt or a sheet, wrinkled, lying on whatever is below
    q=random.Random(seed); a=q.random()*6.28; n=22; tee=q.random()<.55; bm=bmesh.new(); G={}
    for i in range(n+1):
        for j in range(n+1):
            u,v=(i/n-.5)*1.36,(j/n-.5)*1.36
            if tee and not inside(u,v,shirt) or not tee and (abs(u)>.6 or abs(v)>.5): continue
            u2,v2=u*s*(1+.12*math.sin(v*7+seed)),v*s*(1+.12*math.sin(u*8+seed)); x=px+u2*math.cos(a)-v2*math.sin(a); y=py+u2*math.sin(a)+v2*math.cos(a)
            w=Vector((x*2.3,y*2.3,3.1)); f=abs(noise.noise(w))*.5+abs(noise.noise(w*2.1))*.18+abs(noise.noise(Vector((x*3+seed,y*3,seed*.37))))*.05; G[i,j]=bm.verts.new((x,y,max(h(x,y),.02)+lift+f*.5))
    for (i,j) in list(G):
        k=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        if all(t in G for t in k): bm.faces.new([G[t] for t in k])
    o=ob("cloth",bm,m,True); d=o.modifiers.new("s","SOLIDIFY"); d.thickness=.018; d=o.modifiers.new("ss","SUBSURF"); d.levels=d.render_levels=1
def ground(x,y): return .15 if -2.4<y<0 or y<-9.2 else 0
def heap(x,y,rx,ry,H,base,n,seed): # clothes on a hidden mound
    h=lambda a,b:base+mound(a,b,[(x,y,rx,ry,H)]); q=random.Random(seed)
    for i in range(n): d=q.random()**.55; t=q.random()*6.28; cloth(x+rx*d*math.cos(t),y+ry*d*math.sin(t),h,q.uniform(.55,.95),seed*50+i,CL[(i*7+i//10)%len(CL)],i*.42/n)
# ---- 1. the house with its kitchen
H=(-10.9,-8.0,1.0,2.95); DX=-1.75; wall(-13.9,-7,0,6.3,[(H[0]+DX,H[1]+DX,1.0,2.95)],white); box(-13.9,-13.6,.3,5,0,6.3,white); box(-7.3,-7,.3,5,0,6.3,white); box(-13.55,-7.35,.3,4.98,6.1,6.28,white); parapet(-13.9,-7,6.3,white); old=set(bpy.data.objects)
box(-11.6,-7.35,.3,3.2,.15,.3,terra); box(-11.6,-7.35,3.0,3.1,0,3.3,tileb); box(-11.65,-11.55,.3,3.1,0,3.3,warm); box(-7.4,-7.3,.3,3.1,0,3.3,warm); box(-11.6,-7.35,.3,3.1,3.25,3.35,warm)
for i in range(18):
    for j in range(5):
        if (i+j)%2: panel(-11.5+i*.235,-11.27+i*.235,1.35+j*.235,1.58+j*.235,2.985,blue if (i//2+j)%2 else tileb)
box(-11.5,-7.5,2.4,3,.3,1.25,wood,.02); box(-11.5,-7.5,2.36,3.02,1.25,1.31,stone,.01); box(-11.0,-9.3,2.7,2.98,2.62,2.68,wood)
for i,(m,s) in enumerate([(terra,.16),(wht,.13),(yel,.12),(teal,.15),(wht,.12)]): lathe([(s*.7,0),(s,.05),(s*1.05,s*1.6),(s*.9,s*1.7)],m,(-10.85+i*.36,2.84,2.68),20)
lathe([(.2,0),(.22,.02),(.22,.26),(.2,.27),(.02,.3),(.02,.34)],steel,(-8.4,2.65,1.31)); box(-7.95,-7.5,2.35,3,.3,2.2,wht,.05)
for a in((H[0]-.14,H[0],H[2]+.0,H[3]-.0),(H[1],H[1]+.14,H[2]+.0,H[3]-.0),(H[0]-.18,H[1]+.18,H[3]+.0,H[3]+.14)): box(a[0],a[1],-.06,.3,a[2],a[3],blue,.015)
box(H[0]-.25,H[1]+.25,-.5,.5,H[2]-.1,H[2],stone,.02)
for sx,x in((-1,H[0]-.16),(1,H[1]+.16)): 
    a=x+sx*.8; box(min(a,x),max(a,x),-.12,-.07,H[2],H[3]+.05,blue,.01); [box(min(a,x)+.08,max(a,x)-.08,-.145,-.11,H[2]+.1+i*.12,H[2]+.16+i*.12,teal) for i in range(15)]
bottle(-9.55,-.12,1.0,.78,mat('oil',(206,170,30),.06,var=0,trans=.6),dark); lathe([(.001,0),(.2,0),(.22,.03),(.22,.6),(.17,.68),(.16,.7),(.001,.69)],[steel,bblue],(-10.2,-.1,1.0),32,(0,0,0),.8,[0,0,1,0,0,0]); bottle(-10.55,.12,1.0,.6,pet,bblue); lathe([(.12,0),(.13,.02),(.13,.3),(.1,.36),(.1,.42)],glassc,(-9.05,-.05,1.0),20); box(-8.8,-8.25,-.3,.15,1.0,1.36,card,.01,(0,0,.12))
L=bpy.data.lights.new("k","AREA"); L.energy=130; L.color=(1,.74,.45); L.size=1.6; o=bpy.data.objects.new("k",L); col.objects.link(o); o.location=(-9.5,1.7,3.1)
for o in set(bpy.data.objects)-old: o.location.x+=DX
door(-7.86,.31,1.12,2.6)
window(-12.1,3.9,1.15,1.45); window(-9.3,3.9,1.15,1.45)
dish(-11.9,1.2,6.4,.5,.4); dish(-10.5,2.2,6.4,.42,.7); lathe([(.55,0),(.6,.05),(.6,1.0),(.5,1.1),(.2,1.18),(.2,1.25)],wht,(-8.1,2,7.1),32); box(-8.7,-7.5,1.4,2.6,6.3,7.1,white)
box(-7.75,-7.15,-.38,-.02,4.2,4.75,wht,.03); lathe([(.2,0),(.2,.01)],dark,(-7.52,-.385,4.48),24,(pi/2,0,0)); line([(-7.2,-.1,4.3),(-7.1,-.05,3.9),(-7.1,-.05,.2)],.02,wht)
for i in range(3): lathe([(.13,0),(.17,.26),(.19,.27),(.19,.31),(.16,.31)],terra,(-6.75,-.4,.15),20) if i<1 else None
leaves((-6.75,-.4,.85),(.28,.25,.42),420,.13,lf+fl[:1],2)
# laundry between the house and the next roof
# ---- 2. garden wall, door, bougainvillea, bins
wall(-7,1.0,0,2.75,[],cream,.35,.25); box(-7,1.0,.27,.68,2.75,2.88,stone,.02)
dry=[mat("dry%d"%i,c,.8,var=0) for i,c in enumerate([(138,118,78),(112,104,66),(156,134,96)])]
gr=dry if ST==0 else lf; nf=[0,.12,.45,.85,1][ST]
leaves((-4.1,.6,3.1),(2.0,.8,.85),[700,1300,1500,1500,1500][ST],.15,gr,8)
if nf: leaves((-4.1,.45,3.3),(1.9,.75,.85),int(2600*nf),.15,fl,7); leaves((-2.9,.2,2.4),(.75,.35,.8),int(800*nf),.14,fl+lf[:1],9); leaves((-5.6,.2,2.6),(.5,.3,.6),int(420*nf),.14,fl,10)
line([(-3.6,.9,0),(-3.7,.9,1.6),(-4.0,.8,2.8)],.07,wood)
def binn(x,m,look=.02,smile=1 if ST>1 else -1 if ST==0 else 0):
    bm=bmesh.new(); a=[]; 
    for z,w,d in((0,.33,.30),(1.02,.44,.40)): a.append([bm.verts.new((sx*w,sy*d,z)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))])
    [bm.faces.new((a[0][i],a[0][(i+1)%4],a[1][(i+1)%4],a[1][i])) for i in range(4)]; bm.faces.new(a[0]); bm.faces.new(a[1]); y=-1.35; ob("bin",bm,m,False,(x,y,.24),(0,0,0),.05)
    box(x-.49,x+.49,y-.45,y+.45,1.25,1.33,m,.03); lathe([(.46,0),(.44,.05),(.3,.12),(.02,.16)],m,(x,y,1.33),4,(0,0,pi/4)) if 0 else box(x-.45,x+.45,y-.41,y+.41,1.33,1.42,m,.05); cyl((x-.35,y+.46,1.36),(x+.35,y+.46,1.36),.03,m)
    for s in(-1,1): 
        cyl((x+s*.36,y+.3,.13+.15),(x+s*.44,y+.3,.13+.15),.14,rub,20); f=lambda z:y-.30-.10*(z-.24)/1.02
        e=lathe([(.108,0),(.1,.03),(.07,.052),(.02,.062)],wht,(x+s*.15,f(.98)-.0,.98),24,(pi/2-.098,0,0)); lathe([(.052,0),(.045,.015),(.01,.022)],ink,(x+s*.15+look,f(.99)-.055,.985 if ST else .95),18,(pi/2-.098,0,0))
    line([(x+.14*math.cos(t),f(.74)-.012,(.78 if smile>0 else .68 if smile<0 else .74)+.12*smile*math.sin(t)) for t in [pi+pi*k/12 for k in range(13)]],.018,ink)
for x,m in((-6.0,green),(-4.95,bblue),(-3.9,yel)): binn(x,m)
# far city behind the garden
for i,(x0,x1,h) in enumerate([] if VIEW=='calc' else [(-9,-5.6,5.6),(-5.7,-3.4,4.9),(-3.3,-.6,5.9),(-.7,2,4.8)]):
    y=11+i%2*2; box(x0,x1,y,y+3,0,h,far); [box(x,x+.5,y-.02,y+.05,z,z+.8,teal if (j+k)%2 else dark) for j,x in enumerate([x0+.5+q*1.1 for q in range(int((x1-x0-.6)/1.1))]) for k,z in enumerate((2.9,)) if z+1<h]; dish(x0+.8,y+.5,h,.5,.3+i*.2); dish(x1-.6,y+.9,h,.4,.8)
box(-2.6,-1.5,15,16.1,0,9.2,far); box(-2.75,-1.35,14.85,16.25,9.2,9.4,far); box(-2.35,-1.75,15.3,15.9,9.4,10.5,far); lathe([(.36,0),(.38,.1),(.3,.32),(.12,.5),(.02,.62),(.02,.9)],green,(-2.05,15.6,10.5),24)
# palm
def palm(x,y,h,seed):
    r=random.Random(seed); line([(x+.25*math.sin(t*1.2),y,h*t) for t in [k/10 for k in range(11)]],.15,wood,3); top=Vector((x+.25*math.sin(1.2),y,h)); bm=bmesh.new()
    for i in range(24):
        a=i*2.4+r.random()*.3; el=r.uniform(-.1,1.1); L=r.uniform(1.7,2.3); d=Vector((math.cos(a),math.sin(a),0)); side=Vector((-d.y,d.x,0)); q=[]
        for k in range(17): t=k/16; q.append(top+d*L*t*math.cos(el*.6)+Vector((0,0,L*(t*math.sin(el)-.95*t*t))))
        for k in range(1,16):
            for s in(-1,1): w=.52*math.sin(pi*min(1,k/16+.12))*r.uniform(.8,1.1); p=q[k]; e=p+side*s*w+(q[k]-q[k-1]).normalized()*w*.7-Vector((0,0,w*.35)); t=(q[k]-q[k-1]).normalized()*.035; bm.faces.new([bm.verts.new(v) for v in(p-t,p+t,e)])
        for a1,b1 in zip(q,q[1:]): u=side*.018; bm.faces.new([bm.verts.new(v) for v in(a1-u,a1+u,b1+u,b1-u)])
    ob("palm",bm,lf[1])
palm(-.4,3.4,6.0,4)
# ---- 3. the collector's truck, facing right
def truck(x,y):
    w=.95; prof=[(2.62,.55),(2.62,1.25),(2.95,2.12),(3.15,2.22),(4.1,2.22),(4.32,2.1),(4.66,1.3),(4.8,1.2),(4.86,.55)]; bm=bmesh.new(); a=[bm.verts.new((px,-w,pz)) for px,pz in prof]; b=[bm.verts.new((px,w,pz)) for px,pz in prof]; n=len(prof); bm.faces.new(a); bm.faces.new(b); [bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i])) for i in range(n)]; ob("cab",bm,wht,False,(x,y,0),(0,0,0),.09).modifiers[0].segments=5
    g=[(3.32,1.32),(3.38,1.98),(4.08,1.98),(4.42,1.32)]; bm=bmesh.new(); bm.faces.new([bm.verts.new((p,0,q)) for p,q in g]); ob("glass",bm,ink,False,(x,y-w-.006,0)); box(x+3.2,x+3.23,y-w-.008,y-w,.62,1.98,dark); box(x+3.3,x+3.46,y-w-.03,y-w,1.12,1.16,dark); box(x+4.78,x+4.9,y-w+.05,y-w+.4,.82,1.02,yel,.03); box(x+4.6,x+4.95,y-w,y+w,.4,.62,dark,.04); box(x+4.3,x+4.42,y-w-.22,y-w-.05,1.35,1.62,dark,.03)
    box(x,x+4.7,y-.5,y+.5,.42,.6,dark); box(x,x+2.6,y-w-.03,y+w+.03,.68,.78,bblue,.02)
    for z in(.95,1.3,1.65): box(x,x+2.55,y-w-.04,y-w,z,z+.16,bblue,.01)
    for px in(0,.62,1.25,1.87,2.49): box(x+px,x+px+.06,y-w-.055,y-w+.01,.78,1.95,bblue,.01); box(x+px,x+px+.06,y+w-.01,y+w+.05,.78,1.95,bblue)
    panel(x+.72,x+1.83,.99,1.42,y-w-.062,pic("tr","truck.png")); box(x+.7,x+1.85,y-w-.06,y-w-.04,.97,1.44,wht)
    for px in(.75,3.9):
        for s in(-1,1): cyl((x+px,y+s*(w-.24),.4),(x+px,y+s*(w+.01),.4),.4,rub,32); cyl((x+px,y+s*(w-.02),.4),(x+px,y+s*(w+.03),.4),.22,steel,24)
    r=random.Random(3)
    if ST==1: heap(x+1.28,y,1.15,.72,1.15,.8,60,77); return
    if ST==0:
        r=random.Random(6)
        for i in range(210): a,b=r.uniform(.15,2.4),r.uniform(-.8,.75); can((x+a,y+b,.95+r.random()*(1.35*math.exp(-((a-1.28)/1.3)**2*1.3))),(r.random()*6,r.random()*6,r.random()*6),r.randrange(6),r.choice([0,.4,.9]),i)
        return
    for i,(bx,bz,sx,sz,m) in enumerate([(.12,.8,.78,.72,card),(.95,.8,.78,.7,card),(1.76,.8,.72,.72,card),(.2,1.54,.8,.62,card),(1.1,1.54,.85,.55,card)]): box(x+bx,x+bx+sx,y-.8,y+.7,bz,bz+sz,m,.03,(0,r.uniform(-.03,.03),r.uniform(-.04,.04))); [box(x+bx+sx*k,x+bx+sx*k+.03,y-.83,y+.72,bz-.0,bz+sz+.01,bblue) for k in(.28,.7)]
    for i in range(16): bottle(x+1.95+r.uniform(-.1,.45),y+r.uniform(-.7,.5),1.5+r.uniform(0,.35),.42,r.choice([pet,glassg,pet]),bblue,(r.uniform(-1.6,1.6),r.uniform(-1.6,1.6),r.random()*6))
if VIEW in('truck','r1','strip-truck'): before=set(bpy.data.objects); truck(-3.0,-4.35) if VIEW=='truck' else globals().update(ST=2) or truck(-3.0,-4.35) or globals().update(ST=4); TR=set(bpy.data.objects)-before
# ---- 4. the drop-off point
O=(2.0,6.0,.15,3.0); wall(1.0,7,0,5.7,[O],white); parapet(1.0,7,5.7,white); box(1.0,1.3,.3,5,0,5.7,white); box(6.7,7,.3,5,0,5.7,white); box(1.35,6.65,.3,4.98,5.5,5.68,white); box(1.2,6.8,3.4,3.5,0,3.4,cream); box(1.2,6.8,.3,3.5,3.2,3.3,warm); box(1.9,2,.3,3.5,0,3.3,cream); box(6,6.1,.3,3.5,0,3.3,cream)

if ST>1: box(1.35,6.65,-.16,-.02,3.12,3.98,bblue,.02); panel(1.42,6.58,3.13,3.97,-.165,pic("dr","drop.png",.45))
else: shutter(O)
box(O[0],O[1],-.05,.25,2.82,3.0,steel,.02)
def crate(x,y,z,m): 
    for a in((x,x+.95,y,y+.05),(x,x+.95,y+.6,y+.65),(x,x+.05,y,y+.65),(x+.9,x+.95,y,y+.65)): [box(*a,z+k*.17,z+k*.17+.13,m,.01) for k in range(3)]
    box(x,x+.95,y,y+.65,z-.02,z+.02,m)
if ST>2:
    for i in range(3): box(2.15+i*1.3,3.25+i*1.3,2.5,3.3,.15,.2,wood)
    r=random.Random(12)
    for (x,y,z,m,kind) in[(2.1,1.3,.2,green,glassg),(2.1,1.35,.78,green,glassg),(3.12,1.3,.2,bblue,pet),(3.12,1.35,.78,bblue,pet),(4.9,1.7,.2,yel,steel),(4.9,1.75,.78,yel,steel)]:
        crate(x,y,z,m)
        for i in range(9): bottle(x+.14+(i%5)*.17,y+.15+(i//5)*.3,z+.04,.62,kind,wht if kind!=steel else steel)
    for i in range(6): box(4.95+R.uniform(-.03,.03),5.9,2.4,3.2,1.5+i*.16,1.64+i*.16,card,.01)
    cx=4.2; box(cx-.6,cx+.6,-1.35,-.35,.15,.24,steel,.02); box(cx-.55,cx+.55,-1.3,-.4,.24,.31,dark,.02); cyl((cx+.5,-.42,.3),(cx+.5,-.42,1.45),.035,steel); box(cx+.12,cx+.88,-.56,-.4,1.4,1.78,dark,.03); panel(cx+.17,cx+.83,1.45,1.725,-.565,pic("kg","kg.png",.3,1.6)); crate(cx-.5,-1.2,.33,green)
    for i in range(10): bottle(cx-.36+(i%5)*.17,-1.02+(i//5)*.28,.37,.72,[glassg,pet,glassg,glassc][i%4],[gold,bblue,wht][i%3])
    coin(2.55,-1.0,.15,.36,.25); coin(2.95,-.75,.15,.26,-.2)
window(2.5,4.1,1.0,1.1,False); window(5.4,4.1,1.0,1.1,False); L=bpy.data.lights.new("k","AREA"); L.energy=110; L.color=(1,.84,.62); L.size=2.5; o=bpy.data.objects.new("k",L); col.objects.link(o); o.location=(4,1.6,3.1)
dish(2.2,1.4,5.8,.46,.5); dish(6.2,1.0,5.8,.4,.2)
# ---- 5. the café
Q=(7.9,10.2,.15,2.9); wall(7,13.4,0,6.6,[Q],cream); parapet(7,13.4,6.6,cream); box(7,7.3,.3,5,0,6.6,cream); box(13.1,13.4,.3,5,0,6.6,cream); box(7.35,13.05,.3,4.98,6.4,6.58,cream); box(7.3,13,3.2,3.3,0,3.4,warm); box(7.3,13,.3,3.3,3.2,3.3,warm); box(7.8,7.9,.3,3.3,0,3.3,warm); box(10.2,10.3,.3,3.3,0,3.3,warm)
box(7.95,10.15,2.0,2.5,.15,1.25,wood,.02); box(7.9,10.2,1.9,2.55,1.25,1.31,stone); box(8.3,9.2,2.05,2.45,1.31,1.85,steel,.04); [box(7.95,10.15,2.95,3.2,1.9+i*.5,1.94+i*.5,wood) for i in range(2)]; [bottle(8.05+i*.19,3.05,1.94+(i%2)*.5,.38,[glassg,glassc,terra][i%3],gold) for i in range(11)]
panel(7.75,12.75,3.75,4.58,-.13,pic("cf","cafe.png",.5)); box(7.68,12.82,-.12,-.0,3.68,4.65,wood,.02)
if ST<3: shutter(Q)
# striped awning
bm=bmesh.new(); x0,x1,n=7.5,13.0,22
for i in range(n):
    a=x0+(x1-x0)*i/n; b=x0+(x1-x0)*(i+1)/n; v=[bm.verts.new(p) for p in((a,-.02,3.55),(b,-.02,3.55),(b,-1.7,2.95),(a,-1.7,2.95))]; f=bm.faces.new(v); f.material_index=i%2; v2=[bm.verts.new(p) for p in((a,-1.7,2.95),(b,-1.7,2.95),(b,-1.71,2.72),((a+b)/2,-1.71,2.66),(a,-1.71,2.72))]; f=bm.faces.new(v2); f.material_index=i%2
ob("awn",bm,[red,mat("aw",(246,238,222),.85,var=.03)] if ST>1 else [mat("ro",(150,92,80),.9,var=.2,scale=3),mat("ao",(188,178,160),.9,var=.2,scale=3)]); [cyl((x,-.02,2.9),(x,-1.7,2.93),.018,steel) for x in(x0+.05,x1-.05)]
window(11.9,.95,1.5,1.45,True); window(8.9,4.95,1.0,1.1); window(11.6,4.95,1.0,1.1)
def table(x,y): cyl((x,y,.15),(x,y,.92),.035,ink); lathe([(.3,0),(.3,.03),(.05,.06)],ink,(x,y,.15),24); lathe([(.46,0),(.48,.015),(.48,.04),(.46,.05)],[bblue],(x,y,.9),36)
def chair(x,y,a):
    M=Matrix.Translation((x,y,.15))@Matrix.Rotation(a,4,'Z'); P=lambda *v:(M@Vector(v))[:]
    for sx in(-.2,.2): cyl(P(sx,-.2,0),P(sx,-.18,.46),.018,blue); line([P(sx,.22,0),P(sx,.2,.46),P(sx,.27,.95)],.018,blue)
    for k in range(6): cyl(P(-.21,-.2+k*.08,.47),P(.21,-.2+k*.08,.47),.02,yel,8)
    for k in range(4): cyl(P(-.21,.215+k*.017,.6+k*.1),P(.21,.215+k*.017,.6+k*.1),.018,yel,8)
def cup(x,y,z): lathe([(.14,0),(.15,.01),(.17,.025)],wht,(x,y,z),24); lathe([(.05,.02),(.075,.05),(.09,.14),(.084,.14),(.07,.115)],[wht,mat("cof",(70,40,22),.2,var=0)],(x,y,z),24,(0,0,0),1,[0,0,0,0]); lathe([(.079,.118),(.079,.12)],MM["cof"],(x,y,z),24)
if ST==4:
    table(10.95,-1.35); chair(10.15,-1.3,1.45); chair(11.8,-1.25,-1.5); cup(10.72,-1.5,.95); coin(11.1,-1.4,.95,.27,-.12); table(8.4,-1.5); chair(7.75,-1.35,1.2); cup(8.3,-1.6,.95); cup(8.62,-1.4,.95)
    box(9.1,9.7,-.6,-.52,.15,1.1,wood,.02); o=panel(9.15,9.65,.22,1.03,-.61,pic("me","menu.png")); o.rotation_euler=(.0,0,0)
if ST>2: lathe([(.2,0),(.27,.42),(.3,.43),(.3,.5),(.25,.5)],terra,(13.0,-.7,.15),24); leaves((13.0,-.7,1.25),(.42,.42,.6),700,.17,lf,21); dish(8.2,1.3,6.7,.46,.6); dish(12.4,1.6,6.7,.5,.1)
# next houses at both ends
box(-21,-14,-.0,5,0,5.4,cream); parapet(-21,-14,5.4,cream); box(13.5,34,0,5,0,5.6,white); parapet(13.5,34,5.6,white); 
door(-15.6,.31,1.1,2.5); window(-18.2,1.3,1.2,1.4); window(-15.6,3.7,1.0,1.1,False); window(-18.2,3.7,1.0,1.1,False); window(15.3,1.3,1.2,1.4); window(15.3,3.8,1.0,1.1,False); window(18,3.8,1.0,1.1,False); door(17.9,.31,1.1,2.5); dish(-16.4,1.2,5.5,.46,.4); dish(15.6,1.2,5.7,.44,.6)
# lamp posts and wires
def pole(x): cyl((x,-2.1,.15),(x,-2.1,7.6),.07,mat("pole",(150,140,128),.8,var=.15)); box(x-.6,x+.6,-2.15,-2.05,7.1,7.2,wood)
pole(-6.78); pole(7.25)
for k in(-.5,0,.5): wire((-6.78+k,-2.1,7.22),(7.25+k,-2.1,7.22),.55); wire((-24,-2.1,7.2),(-6.78+k,-2.1,7.22),.5); wire((7.25+k,-2.1,7.22),(24,-2.1,7.2),.5)
wire((-7,-.1,5.9),(1.0,-.1,5.3),.5,.014)
r=random.Random(8); cl=[red,wht,teal,yel,bblue,wht,green] if ST>2 else []   # washing on the line
for i,m in enumerate(cl):
    t=.12+i*.115; x=-7+8*t; z=5.9-.6*t-.5*4*t*(1-t); bm=bmesh.new(); w,h=.62,(.95,.7,.8,1.0,.72,.9,.7)[i]; G=[[bm.verts.new((x+w*(a/8-.5),-.1+.07*math.sin(a*1.4+b*.5+i)*b/8+.06*noise.noise(Vector((a*.4,b*.4,i))),z-h*b/8+.015*abs(a-4)/4)) for a in range(9)] for b in range(9)]
    [bm.faces.new((G[b][a],G[b][a+1],G[b+1][a+1],G[b+1][a])) for a in range(8) for b in range(8)]; ob("cloth",bm,m,True)
# ---- the mess, less of it at each step: first the cans and bottles go, then the clothes, then the last bits
CANS=[1,.22,.05,0,0][ST]; CLOTH=[1,1,.16,0,0][ST]
def bag(x,y,z,s,seed): # black bin bag, tied
    P=[(.001,0),(.3,.02),(.44,.16),(.48,.34),(.42,.52),(.24,.66),(.07,.72),(.05,.76),(.12,.86),(.02,.84)]; o=lathe(P,mat("bag",(26,27,30),.28,var=0),(x,y,z),40,(0,0,seed),s)
    for v in o.data.vertices: w=v.co*(5/s); f=noise.noise(w+Vector((seed,0,0)))*.10+abs(noise.noise(w*2.2))*.07; v.co+=Vector((v.co.x,v.co.y,0)).normalized()*f*s if v.co.z<.7*s else Vector((0,0,0))
def litter(p,q,flat=0):
    t=q.random(); rot=(pi/2+q.uniform(-.25,.25),q.uniform(-.3,.3),q.random()*6.28) if flat else (q.random()*6.28,q.random()*6.28,q.random()*6.28)
    if t<.66: can(p,rot,q.randrange(6),q.choice([0,.3,.7,1]),q.random()*9)
    elif t<.9: bottle(*p,q.uniform(.6,.8),q.choice([pet,pet,glassg,glassc]),q.choice([bblue,wht,red]),rot)
    else: a=q.uniform(.25,.45); box(p[0]-a,p[0]+a,p[1]-a*.7,p[1]+a*.7,p[2]-.15,p[2]+a*.8,card,.01,(q.uniform(-.4,.4),q.uniform(-.4,.4),q.random()*3))
CP=[(3.9,-1.45,2.4,.85,1.75,230),(9.3,-1.5,2.1,.8,1.35,170),(.3,-5.0,2.5,1.0,1.05,190),(-12.0,-4.6,1.9,.9,.85,110),(12.6,-4.9,1.8,.9,.9,110),(16.6,-1.5,1.9,.8,1.2,130),(-17.6,-1.5,2.0,.8,1.3,140)]   # cans and bottles
TP=[(-1.6,-1.35,1.9,.75,1.75,62),(-9.9,-1.5,2.2,.7,.75,46),(-6.4,-4.8,2.3,.9,1.0,56),(6.9,-4.7,2.5,.95,1.15,62),(12.4,-1.2,1.2,.6,1.0,30),(-16.2,-4.8,2.0,.9,.9,46),(16.8,-4.8,2.0,.9,.9,46)]   # clothes
def pile(x,y,rx,ry,H,n,seed,k):
    q=random.Random(seed); g=ground(x,y); H*=k**.45; rx*=k**.25; ry*=k**.25; n=int(n*k); m=[(x,y,rx,ry,H)]; bm=bmesh.new(); N=26; G=[[bm.verts.new((x+(i/N-.5)*3.4*rx,y+(j/N-.5)*3.4*ry,g-.06+mound(x+(i/N-.5)*3.4*rx,y+(j/N-.5)*3.4*ry,m)*.86)) for j in range(N+1)] for i in range(N+1)]
    [bm.faces.new((G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1])) for i in range(N) for j in range(N)]; ob("core",bm,mat("core",(74,66,58),.95,var=.2),True)
    for i in range(n): d=q.random()**.6*1.35; t=q.random()*6.28; a,b=x+rx*d*math.cos(t),y+ry*d*math.sin(t); litter((a,b,max(ground(a,b)+.17,g+mound(a,b,m)+q.uniform(-.02,.12))),q)
if CANS>.1: [pile(*c[:5],c[5],100+i,CANS) for i,c in enumerate(CP)]
if CLOTH>.5: [heap(*c[:4],c[4],ground(c[0],c[1]),c[5],300+i) for i,c in enumerate(TP)]
elif CLOTH: [heap(c[0],c[1],c[2]*.6,c[3]*.6,c[4]*.3,ground(c[0],c[1]),9,300+i) for i,c in enumerate(TP) if i in(1,3)]
q=random.Random(40)
for i in range(340):
    x,y=q.uniform(-18.5,18.5),q.uniform(-7.6,-.35); u=q.random(); st=q.getstate()
    if u<CANS: litter((x,y,ground(x,y)+.17),q,1)
    q.setstate(st); q.random()
for i in range(58):
    x,y=q.uniform(-18,18),q.uniform(-7.4,-.6)
    if q.random()<CLOTH: cloth(x,y,ground,.9,900+i,q.choice(CL))
if ST==0:
    for i,(x,y,z,k) in enumerate([(-6.7,-1.9,.15,1.1),(-3.1,-2.0,.15,1.2),(1.2,-1.6,.15,1.25),(1.9,-2.0,.15,1.0),(6.7,-1.3,.15,1.25),(7.5,-1.9,.15,1.05),(-13.2,-1.3,.15,1.2),(-3.4,-5.6,0,1.1),(3.9,-5.7,0,1.2),(9.8,-5.5,0,1.15),(-9.6,-5.8,0,1.1),(-4.6,-2.0,.15,.9),(10.9,-1.9,.15,.9)]): bag(x,y,z,k,i*1.7)
    for i,(x,k) in enumerate([(-5.9,0),(-4.95,1),(-3.95,2)]):  # the bins overflow
        for j in range(16): litter((x+q.uniform(-.36,.36),-1.35+q.uniform(-.3,.3),1.52+q.uniform(0,.32)),q)
    for i,x in enumerate((-2.2,-.9,.2)): cloth(x,.4,lambda a,b:2.88-max(0,.22-b)*4.2,1.0,60+i,CL[(i*3+1)%10])  # thrown over the wall
# ---- light: late morning sun and a clear sky
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; tc=n.new("ShaderNodeTexCoord"); sp=n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"],sp.inputs[0]); cr=n.new("ShaderNodeValToRGB"); E=cr.color_ramp.elements; E[0].position=0; E[0].color=(.86,.80,.70,1); E[1].position=.42; E[1].color=(.06,.25,.66,1); q=E.new(.05); q.color=(.72,.82,.90,1); q=E.new(.18); q.color=(.20,.48,.84,1); l.new(sp.outputs[2],cr.inputs[0]); l.new(cr.outputs[0],n["Background"].inputs[0]); n["Background"].inputs[1].default_value=[.8,.85,.9,.95,.95][ST]; k=[0,.3,.6,.9,1][ST]
for e in E: a=Vector((.62,.55,.44))*(1-.25*e.position); e.color=(*[a[i]*(1-k)+e.color[i]*k for i in range(3)],1)
sl=bpy.data.lights.new("sun","SUN"); sl.energy=[3.2,3.8,4.6,5.2,5.4][ST]; sl.color=(1,.90,.74); sl.angle=[.12,.06,.03,.012,.012][ST]; o=bpy.data.objects.new("sun",sl); col.objects.link(o); o.rotation_euler=Vector((.55,.62,-.66)).to_track_quat('-Z','Y').to_euler()
if VIEW=='truck': # the truck alone, with its shadow on the road
    for o in list(bpy.data.objects):
        if o not in TR and o.name!='sun': bpy.data.objects.remove(o)
    o=box(-40,40,-9,-2.6,-.2,0,road); o.is_shadow_catcher=True; S.render.film_transparent=True; sl.energy=5; n["Background"].inputs[1].default_value=.9
KIND=int(sys.argv[5]) if len(sys.argv)>5 else 0
def big(objs,k,at): # makes a group larger, around the ground under it
    for o in objs: o.location=Vector(at)+(o.location-Vector(at))*k; o.scale=o.scale*k
if VIEW=="calc":
    for o in list(bpy.data.objects):
        if o.type=="CURVE" and o.data.bevel_depth<.015 and max(p.co.z for sp in o.data.splines for p in sp.points)>4.8: bpy.data.objects.remove(o) # wires
    x,y,z=-1.5,-1.5,.15; old=set(bpy.data.objects); q=random.Random(4)
    if KIND==0: [water(x+a,y+b,z,h,c) for a,b,h,c in((-.46,.1,1.05,bblue),(-.05,-.05,1.25,red),(.38,.12,1.0,wht))]; water(x+.45,y-.42,z+.14,.9,bblue,(pi/2,0,1.25))
    if KIND==1: [can((x+a,y+b,z+c),e,k,sq,i) for i,(a,b,c,e,k,sq) in enumerate([(-.5,0,.29,(0,0,1),1,0),(0,.12,.29,(0,0,2),0,0),(.48,0,.29,(0,0,.4),3,.25),(-.24,.06,.87,(0,0,.6),2,0),(.26,.06,.87,(0,.04,2.6),5,.3),(.72,-.5,.19,(pi/2,0,.8),4,.9),(-.62,-.55,.19,(pi/2,0,2.2),0,.7)])]
    if KIND==2: [bottle(x+a,y+b,z,h,m,c) for a,b,h,m,c in((-.45,.05,1.15,glassg,wht),(-.1,-.15,.9,glassc,wht),(.25,.08,1.1,glassg,red))]; lathe([(.16,0),(.18,.03),(.18,.42),(.13,.5),(.13,.56)],glassc,(x+.62,y-.1,z),28)
    if KIND==3: [box(x+a-w,x+a+w,y+b-.3,y+b+.3,z+c,z+c+h,card,.015,(0,0,t)) for a,b,c,w,h,t in((-.42,0,0,.42,.5,.06),(.42,.05,0,.38,.42,-.08),(-.3,.02,.51,.36,.36,-.1),(.4,.04,.43,.3,.32,.12),(-.05,.05,.88,.26,.24,.2))]; box(x+.75,x+1.35,y-.75,y-.35,z,z+.09,card,.01,(0,0,.3))
    if KIND==4: heap(x,y,.85,.5,.72,z,40,36)
    if KIND==5:
        oil=mat("oil2",(250,214,70),.05,var=0,trans=.8)
        for a,b,h in((-.5,.05,1.0),(.52,.05,.95)): bottle(x+a,y+b,z,h,oil,yel)
        lathe([(.30,0),(.33,.03),(.33,.56),(.30,.62),(.14,.68),(.14,.76)],oil,(x,y-.05,z),36); lathe([(.15,0),(.15,.09),(.13,.1)],red,(x,y-.05,z+.76),24); line([(x-.13,y-.05,z+.7),(x-.24,y-.05,z+.9),(x+.24,y-.05,z+.9),(x+.13,y-.05,z+.7)],.022,red)
    if KIND==6:
        g1=mat("plg",(206,202,190),.55,var=.05); box(x-.5,x+.42,y-.1,y+.45,z+.2,z+.95,g1,.05); box(x-.42,x+.34,y-.13,y-.08,z+.3,z+.87,ink,.02); box(x-.25,x+.17,y-.05,y+.35,z,z+.2,g1,.03); box(x-.55,x+.4,y-.75,y-.35,z,z+.07,g1,.02,(.05,0,0))
        [box(x-.5+i*.072,x-.445+i*.072,y-.71+j*.09,y-.645+j*.09,z+.05+j*.006,z+.095+j*.006,wht,.008) for i in range(12) for j in range(4)]; box(x+.62,x+.98,y-.05,y+.45,z,z+.92,g1,.03); box(x+.67,x+.93,y-.07,y-.04,z+.66,z+.76,dark,.01); lathe([(.03,0),(.03,.02)],green,(x+.8,y-.06,z+.5),14,(pi/2,0,0)); box(x+.6,x+.8,y-.7,y-.32,z,z+.035,ink,.015,(0,0,.4)); line([(x+.42,y+.1,z+.06),(x+.55,y-.25,z+.03),(x+.62,y-.1,z+.03)],.014,ink)
    big(set(bpy.data.objects)-old,1.65,(x,y,z))
if VIEW=="beach":
    for o in list(bpy.data.objects):
        if o.name!="sun": bpy.data.objects.remove(o)
    sand=mat("sand",(232,206,160),.95,var=.07,scale=2,bump=.6,bs=35); sea=mat("sea",(10,120,158),.42,var=.16,scale=.25,bump=.35,bs=2.2,c2=(6,84,136)); foam=mat("foam",(246,250,250),.7,var=0)
    h=lambda a,b: .16*noise.noise(Vector((a*.35,b*.5,2)))+.05*noise.noise(Vector((a*1.6,b*1.9,5)))+max(0,-b-1)*.02
    bm=bmesh.new(); G=[[bm.verts.new((-22+i*.3,-15+j*.3,h(-22+i*.3,-15+j*.3)-max(0,-12+j*.3)*.0-max(0,(-15+j*.3)-1.6)*.16)) for j in range(64)] for i in range(148)]; [bm.faces.new((G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1])) for i in range(147) for j in range(63)]; ob("sand",bm,sand,True)
    box(-300,300,1.0,900,-.6,-.09,sea)
    for k,(yy,w) in enumerate(((2.0,.16),(3.6,.08),(6.5,.07))): 
        bm=bmesh.new(); P=[(-20+i*.25,yy+.35*math.sin(i*.09+k)+.25*noise.noise(Vector((i*.12,k,0))),w*(1+noise.noise(Vector((i*.3,k,9))))) for i in range(161)]; [bm.faces.new([bm.verts.new(p) for p in((a[0],a[1]-a[2],-.07),(b[0],b[1]-b[2],-.07),(b[0],b[1]+b[2],-.07),(a[0],a[1]+a[2],-.07))]) for a,b in zip(P,P[1:])]; ob("foam",bm,foam)
    def boat(cx,cy,a): # small blue fishing boat, pulled on the sand
        n=24; bm=bmesh.new(); rows=[]
        for i in range(n+1):
            u=-1+2*i/n; w=.72*max(.02,1-abs(u)**2.6); top=.72+.34*u*u; bot=.05+.38*abs(u)**4
            rows.append([bm.verts.new((u*2.1,math.cos(pi*j/12)*w*(1-.0*j),top-(top-bot)*math.sin(pi*j/12)**.55)) for j in range(13)])
        for i in range(n):
            for j in range(12): f=bm.faces.new((rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1])); f.material_index=1 if j in(0,1,10,11) else 0
        o=ob("boat",bm,[bblue,wht],True,(cx,cy,h(cx,cy)-.05),(.10,0,a)); q=o.modifiers.new("s","SOLIDIFY"); q.thickness=.06; M=Matrix.Translation(o.location)@o.rotation_euler.to_matrix().to_4x4()
        for u in(-.8,.1,.9): p=M@Vector((u,0,.62)); box(p.x-.12,p.x+.12,p.y-.6,p.y+.6,p.z-.03,p.z+.03,wood,.01,(.1,0,a))
    boat(-3.7,-.4,.16)
    cyl((4.7,-1.0,-.1),(4.7,-1.0,2.5),.05,wood); lathe([(1.45,0),(1.4,.06),(.75,.42),(.1,.78),(.02,.86)],mat("straw",(204,168,104),.95,var=.25,scale=14,bump=.9,bs=60),(4.7,-1.0,1.95),40)
    q=random.Random(23)
    for i in range(190):
        a=q.uniform(-9,9); b=q.uniform(-9.5,1.4) if i%3 else q.uniform(.2,1.6); f=h(a,b)-max(0,b-1.6)*.16
        if math.hypot(a+3.7,(b+.4)*1.6)<2.3: continue
        if q.random()<.85: water(a,b,f+.12,q.uniform(.65,.95),q.choice([bblue,wht,red,green]),(pi/2+q.uniform(-.2,.2),0,q.random()*6.28))
        else: can((a,b,f+.15),(pi/2,0,q.random()*6.28),q.randrange(6),.5,i)
if VIEW=="yard": # a long garden wall, with room for the seven bins of the site
    for o in list(bpy.data.objects):
        if o.name!="sun": bpy.data.objects.remove(o)
    box(-40,40,-14,12,-.2,.15,pave); joint=mat('joint',(158,148,134),.95,var=0); [box(i-.008,i+.008,-14,0,.148,.1515,joint) for i in range(-16,17,2)]; [box(-40,40,j-.008,j+.008,.148,.1515,joint) for j in range(-13,0,2)]
    wall(-20,20,0,2.75,[],cream,0,.25); box(-20,20,-.08,.33,2.75,2.88,stone,.02); door(-8.1,.31,1.1,2.3); box(-9.0,-7.2,-.02,.27,2.6,3.25,cream,.03); box(-9.1,-7.1,-.1,.35,3.25,3.37,stone,.02)
    for x,k in((-8.3,7),(7.9,17)): # flowers over the wall, low enough to leave the sky to the title
        leaves((x,.05,2.95),(1.5,.5,.42),2000,.15,fl,k); leaves((x,.25,2.9),(1.6,.55,.46),1100,.15,lf,k+1); leaves((x+(1.25 if x>0 else -1.2),-.15,2.1),(.42,.25,.7),520,.14,fl,k+2)
    palm(9.3,2.6,4.6,4)
    for q,c in((.0,(.40,.63,.84,1)),(.05,(.27,.52,.80,1)),(.18,(.18,.44,.78,1))): # clear blue down to the wall
        for e in E:
            if abs(e.position-q)<.01: e.color=c
    for x in(-9.3,-6.9): lathe([(.17,0),(.23,.36),(.26,.37),(.26,.43),(.21,.43)],terra,(x,-.45,.15),24); leaves((x,-.45,1.0),(.33,.3,.45),480,.14,lf+fl[:1],31)
if VIEW in("login","register"):
    for o in list(bpy.data.objects):
        if o.location.y>14: bpy.data.objects.remove(o) # the minaret would stand behind the words
# ---- cameras
VI={**{"strip-"+k:((x,-34,3),(x,0,3),34,2400/340) for k,x in(("cafe",10.2),("truck",-.6),("depot",4))},"yard":((0,-22,6),(0,0,6),36*22/19,1.5),"login":((13.4,-30,3.6),(13.4,0,4.75),45,2.2),"register":((-5,-30,3.6),(-5,0,4.75),45,2.2),"calc":((-1.5,-16,2.6),(-1.5,0,2.55),40,2400/1080),"beach":((0,-13.5,2.5),(0,0,2.35),38,2400/1080),"r0":((-10.9,-12,2.3),(-10.9,0,1.75),72,1.5),"r1":((-.8,-17,2.3),(-.8,-4,1.35),80,1.5),"r2":((10.4,-13,2.4),(10.4,0,1.9),70,1.5),"r3":((3.9,-12,2.2),(3.9,0,1.5),78,1.5),"wide":((-.2,-34,4.6),(-.2,0,5.35),44*1920/2400,2400/1080),"all":((-.2,-34,4.6),(-.2,0,5.35),44,16/9),"start":((-9.0,-19,3.0),(-8.8,0,3.0),62,16/9),"end":((9.6,-19,3.1),(9.4,0,2.95),62,16/9),"mid":((1.2,-19,3.1),(1.2,0,2.95),62,16/9)}
p,t,lens,asp=VI['all' if VIEW=='truck' else VIEW]; cd=bpy.data.cameras.new("c"); cam=bpy.data.objects.new("c",cd); col.objects.link(cam); S.camera=cam; cd.lens=lens; cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cd.shift_y=-.2317 if VIEW=='yard' else -.0225 if VIEW[:5]=='strip' else 0; S.render.resolution_x=W; S.render.resolution_y=round(W/asp); S.render.use_persistent_data=False; S.render.filepath=os.path.abspath(f"{VIEW}{ST}.png" if VIEW!="calc" else f"calc{KIND}.png"); bpy.ops.render.render(write_still=True)
