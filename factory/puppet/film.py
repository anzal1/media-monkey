import bpy, bmesh, math, random, sys, time
from mathutils import Vector as V, Matrix as M, noise
import os
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.getcwd()+'/'; W=bpy.utils.resource_path('LOCAL')+'/datafiles/studiolights/world/'
A=dict(x.split('=') for x in sys.argv[sys.argv.index('--')+1:]); R=random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
# ---------- materials ----------
def mat(name,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 else v
    return m,nt,b
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,v in k.items():
        if a in n.inputs: n.inputs[a].default_value=v
        else: setattr(n,a,v)
    return n
def co(nt): return N(nt,'ShaderNodeTexCoord').outputs['Object']
def ns(nt,s,d=8,r=.6,vec=None):
    n=N(nt,'ShaderNodeTexNoise',Scale=s,Detail=d,Roughness=r); nt.links.new(vec or co(nt),n.inputs['Vector']); return n.outputs[0]
def rng(nt,f,a,b,c=0.,d=1.):
    n=N(nt,'ShaderNodeMapRange'); nt.links.new(f,n.inputs[0]); [setattr(n.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; return n.outputs[0]
def bump(nt,b,h,s,dist):
    n=N(nt,'ShaderNodeBump',Strength=s,Distance=dist); nt.links.new(h,n.inputs['Height'])
    if b.inputs['Normal'].links: nt.links.new(b.inputs['Normal'].links[0].from_socket,n.inputs['Normal'])
    nt.links.new(n.outputs[0],b.inputs['Normal'])
def mix(nt,f,a,b):
    n=N(nt,'ShaderNodeMix',data_type='RGBA'); s=[i for i in n.inputs if i.type=='RGBA']
    nt.links.new(f,n.inputs[0])
    for i,v in zip(s,(a,b)):
        if isinstance(v,tuple): i.default_value=(*v,1)
        else: nt.links.new(v,i)
    return [o for o in n.outputs if o.type=='RGBA'][0]
def dusty(m,nt,b,col,amt=.5,sc_=.9):
    """dust settles on faces that look up, thicker in patches"""
    g=N(nt,'ShaderNodeNewGeometry'); s=N(nt,'ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Normal'],s.inputs[0])
    up=rng(nt,s.outputs[2],.3,1); p=rng(nt,ns(nt,sc_*14,10,.75,g.outputs['Position']),.42,.72); q=rng(nt,ns(nt,sc_,4,.6,g.outputs['Position']),.3,.7)
    a=N(nt,'ShaderNodeMath',operation='MULTIPLY'); nt.links.new(p,a.inputs[0]); nt.links.new(q,a.inputs[1])
    c=N(nt,'ShaderNodeMath',operation='MULTIPLY'); nt.links.new(a.outputs[0],c.inputs[0]); nt.links.new(up,c.inputs[1])
    e=N(nt,'ShaderNodeMath',operation='MULTIPLY'); nt.links.new(c.outputs[0],e.inputs[0]); e.inputs[1].default_value=amt
    nt.links.new(mix(nt,e.outputs[0],col,(.36,.33,.29)),b.inputs['Base Color'])
    return e.outputs[0]
def board():
    m,nt,b=mat('board',IOR=1.5,Coat_Weight=.6,Coat_Roughness=.16)
    t=N(nt,'ShaderNodeTexImage'); t.image=bpy.data.images.load(D+'board.png'); t.image.colorspace_settings.name='Non-Color'
    uv=N(nt,'ShaderNodeTexCoord'); nt.links.new(uv.outputs['UV'],t.inputs[0]); s=N(nt,'ShaderNodeSeparateColor'); nt.links.new(t.outputs[0],s.inputs[0])
    g=mix(nt,s.outputs[0],(.0035,.030,.014),(.010,.082,.030)); g=mix(nt,s.outputs[1],g,(.62,.64,.58)); g=mix(nt,s.outputs[2],g,(.74,.66,.50))
    dusty(m,nt,b,g,.34,.35); nt.links.new(s.outputs[2],b.inputs['Metallic'])
    nt.links.new(rng(nt,ns(nt,1.7,8,.7),.3,.75,.22,.5),b.inputs['Roughness'])
    bump(nt,b,s.outputs[0],.9,.012); bump(nt,b,ns(nt,38,3),.05,.01); return m
def plastic(name,c,r=.42,grain=60,dust=.4):
    m,nt,b=mat(name,Roughness=r,Base_Color=c); dusty(m,nt,b,c,dust); bump(nt,b,ns(nt,grain,4),.16,.006); nt.links.new(rng(nt,ns(nt,2.2,8,.7),.3,.7,r-.1,r+.16),b.inputs['Roughness']); return m
def metal(name,c,r=.25,scratch=True):
    m,nt,b=mat(name,Metallic=1.,Roughness=r,Base_Color=c); nt.links.new(rng(nt,ns(nt,3.4,10,.75),.3,.72,r-.09,r+.22),b.inputs['Roughness'])
    if scratch:
        mp=N(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(2,90,90); mp.inputs['Rotation'].default_value=(0,0,.5); nt.links.new(co(nt),mp.inputs[0]); bump(nt,b,ns(nt,1.2,6,.7,mp.outputs[0]),.10,.006)
    bump(nt,b,ns(nt,5,3),.06,.03); return m
def felt(name,c,var=.35):
    m,nt,b=mat(name,Roughness=.95,Sheen_Weight=.35,Sheen_Roughness=.6,Specular_IOR_Level=.15); o=N(nt,'ShaderNodeHairInfo')
    d=tuple(x*(1-var) for x in c); l=tuple(min(1,x*(1+var)+.01) for x in c); nt.links.new(mix(nt,o.outputs['Random'],d,l),b.inputs['Base Color']); return m
TIN=metal('tin',(.72,.71,.69),.24); GOLD=metal('gold',(.92,.60,.22),.2); LID=metal('lidgold',(.98,.66,.25),.34)
for n in LID.node_tree.nodes:
    if n.type=='MAP_RANGE': n.inputs[3].default_value,n.inputs[4].default_value=.29,.42; ALU=metal('alu',(.80,.80,.80),.28); COP=metal('copper',(.85,.36,.16),.2)
BLK=plastic('blk',(.012,.012,.013),.46,90); TAN=plastic('tan',(.40,.27,.15),.4,40); WHT=plastic('socket',(.62,.58,.47),.5,30,.5); CER=plastic('ceramic',(.105,.095,.115),.55,70,.5)
ETCH=plastic('etch',(.55,.55,.52),.7,40,.2); INK=plastic('ink',(.010,.006,.003),.6,40,0)
# ---------- shapes ----------
def ob(name,bm,m,loc=(0,0,0),rz=0,bev=0,smooth=False):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); o.location=loc; o.rotation_euler[2]=rz
    if bev: b=o.modifiers.new('b','BEVEL'); b.width,b.segments,b.limit_method=bev,3,'ANGLE'
    if smooth or bev: me.shade_smooth()
    return o
def box(s,loc,m,bev=.02,rz=0,name='box'):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1,matrix=M.Diagonal((*s,1))); return ob(name,bm,m,loc,rz,bev)
def lathe(pr,m,loc,seg=48,name='lathe'):
    bm=bmesh.new(); vs=[bm.verts.new((r,0,z)) for r,z in pr]; es=[bm.edges.new(p) for p in zip(vs,vs[1:])]
    bmesh.ops.spin(bm,geom=vs+es,cent=(0,0,0),axis=(0,0,1),angle=2*math.pi,steps=seg); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); return ob(name,bm,m,loc,0,0,True)
def dup(o,loc,rz=0):
    n=o.copy(); n.location=loc; n.rotation_euler[2]=rz; sc.collection.objects.link(n); return n
def tube(pts,r,m,name='tube',radii=None,cyc=False,res=6):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True; s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1); s.use_cyclic_u=cyc
    for i,(p,q) in enumerate(zip(s.bezier_points,pts)): p.co=q; p.handle_left_type=p.handle_right_type='AUTO'; p.radius=radii[i] if radii else 1
    c.materials.append(m); o=bpy.data.objects.new(name,c); sc.collection.objects.link(o); return o
def text(s,size,m,loc,rz=0,ext=.004,font='Inter'):
    import os; F=HERE+'/../../assets/fonts/film/'; f=[x for x in sorted(os.listdir(F)) if font.lower() in x.lower()] or sorted(os.listdir(F))
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=size; c.align_x='CENTER'; c.extrude=ext; c.font=bpy.data.fonts.load(F+f[0]); c.materials.append(m); o=bpy.data.objects.new('t',c); sc.collection.objects.link(o); o.location=loc; o.rotation_euler[2]=rz; return o
# ---------- the board ----------
bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=1,y_segments=1,size=20,calc_uvs=False); uv=bm.loops.layers.uv.new('u')
for f in bm.faces:
    for l in f.loops: l[uv].uv=((l.vert.co.x+20)/40,(l.vert.co.y+20)/40)
ob('board',bm,board())
# ZIF socket and the chip: 5 cm square
box((6.6,7.4,.62),(0,.2,.31),WHT,.06,name='socket')
for sx in (-1,1): box((.26,6.6,.2),(sx*3.05,0,.70),WHT,.04)
tube([(3.55,3.6,.45),(3.62,3.5,.5),(3.62,0,.5),(3.62,-3.2,.5),(3.75,-3.7,.55),(3.85,-3.9,.75)],.075,TIN,'lever')
box((4.95,4.95,.27),(0,0,.80),CER,.035,name='chip')
lid=box((3.1,3.1,.09),(0,0,.965),LID,.03,name='lid')
text('PENTIUM',.66,INK,(0,-.92,1.0105),0,.002,'Bebas'); text('90 MHz   1994',.20,INK,(0,-1.26,1.0105),0,.002,'Courier')
for i in range(21):   # pins' gold feet show at the rim
    for s in (-1,1): lathe([(0,.0),(.05,0),(.05,.02),(0,.02)],GOLD,(s*2.25,-2.2+i*.22,.936),12)
# electrolytic cans
def can(x,y,r,h,c):
    m=plastic('sleeve',c,.28,20,.3); lathe([(0,.02),(r*.93,.02),(r,.06),(r,.16),(r*.95,.22),(r,.28),(r,h-.10),(r*.97,h-.03),(r*.86,h)],m,(x,y,0)); lathe([(r*.86,h-.005),(r*.80,h-.03),(0,h-.03)],ALU,(x,y,0))
    for a in (0,1): box((r*1.3,.018,.02),(x,y,h-.022),BLK,0,a*math.pi/2+.4)
    st=ob('stripe',bmesh.new(),ETCH); 
for x,y,r,h,c in [(-5.2,-3.0,.55,1.7,(.01,.02,.07)),(-5.3,-1.5,.55,1.7,(.01,.02,.07)),(-5.1,1.6,.75,2.6,(.012,.012,.015)),(5.3,2.3,.75,2.6,(.012,.012,.015)),(5.5,4.3,.75,2.6,(.012,.012,.015)),(-2.6,6.3,.5,1.5,(.05,.02,.01)),(-1.2,6.5,.5,1.5,(.05,.02,.01)),(7.4,-.5,.5,1.4,(.01,.02,.07)),(2.0,7.4,.8,3.0,(.012,.012,.015)),(-8,4,.9,3.4,(.01,.02,.07)),(-7.6,7,.9,3.4,(.01,.02,.07)),(4.5,9.5,.9,3.4,(.01,.02,.07))]: can(x,y,r,h,c)
# small parts
cap=[box((.20,.125,.11),(99,0,0),TAN,.012),box((.055,.135,.12),(99,0,0),TIN,.014),box((.055,.135,.12),(99,0,0),TIN,.014)]; res=[box((.20,.125,.06),(99,0,0),BLK,.01),cap[1],cap[2]]
busy=[(0,0,4.3)]
def free(x,y,r):
    if any((x-a)**2+(y-b)**2<(r+c)**2 for a,b,c in busy): return False
    busy.append((x,y,r)); return True
n=0
for _ in range(1500):
    x,y=R.uniform(-9,9),R.uniform(-9,12)
    if abs(x)<3.5 and abs(y)<4.1 or not free(x,y,.17): continue
    rz=R.choice((0,math.pi/2))+R.gauss(0,.02); k=R.choice((cap,cap,res)); c=V((math.cos(rz),math.sin(rz),0)); z=.06
    dup(k[0],(x,y,z),rz); dup(k[1],V((x,y,z))+c*.085,rz); dup(k[2],V((x,y,z))-c*.085,rz); n+=1
    if n>330: break
def soic(x,y,w,l,rz=0,label='74LS245'):
    c,s=math.cos(rz),math.sin(rz); box((w,l,.26),(x,y,.20),BLK,.03,rz)
    k=int(l/.127)-1
    for i in range(k):
        for sd in (-1,1):
            px,py=sd*(w/2+.02),(i-(k-1)/2)*.127; q=[(0,0,.22),(sd*.06,0,.21),(sd*.085,0,.06),(sd*.17,0,.03)]
            tube([(x+c*(px+a)-s*py,y+s*(px+a)+c*py,z) for a,_,z in q],.024,TIN,'leg',res=2)
    text(label,.15,ETCH,(x,y,.3315),rz+math.pi/2,.0006,'Mono')
soic(-4.5,-5.6,.75,1.8,.0,'SN74F245'); soic(4.9,-4.4,.75,1.8,math.pi/2,'82C59A'); soic(-3.0,-5.5,.75,1.8,0,'74ALS00'); soic(1.5,-5.9,1.1,2.4,math.pi/2,'W24257'); soic(7.2,5.5,1.1,2.4,0,'W24257'); soic(-7.3,-.6,1.1,2.4,0,'82437FX')
lathe([(0,0),(.22,0),(.22,.4),(.19,.45),(0,.45)],ALU,(4.6,-1.9,0))
# ---------- felt puppet ----------
def blobs(name,bl,m,vox=.03,it=8):
    bm=bmesh.new()
    for c,r,s in bl: bmesh.ops.create_icosphere(bm,subdivisions=4,radius=r,matrix=M.Translation(c)@M.Diagonal((*s,1)))
    o=ob(name,bm,m,smooth=True); q=o.modifiers.new('r','REMESH'); q.mode,q.voxel_size,q.use_smooth_shade='VOXEL',vox,True; z=o.modifiers.new('s','SMOOTH'); z.iterations,z.factor=it,.6
    bpy.context.view_layer.objects.active=o
    for k in list(o.modifiers): bpy.ops.object.modifier_apply({'object':o} if False else {},modifier=k.name) if False else None
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
    for v in me.vertices: v.co+=v.normal*(noise.noise(v.co*3.1)*.030+noise.noise(v.co*9)*.014)   # hand-made lumps
    me.shade_smooth(); return o
def limb(a,b,ra,rb,n=14): a,b=V(a),V(b); return [(a.lerp(b,i/n),ra+(rb-ra)*i/n,(1,1,1)) for i in range(n+1)]
def wool(o,count,ln,m,curl=.05,th=.0045,seed=1):
    o.data.materials.append(m); p=o.modifiers.new('wool','PARTICLE_SYSTEM').particle_system; s=p.settings; p.seed=seed; s.type='HAIR'; s.count=count; s.hair_length=ln; s.hair_step=4; s.render_step=4; s.use_advanced_hair=True
    s.normal_factor=.012; s.factor_random=.016; s.tangent_factor=.0; s.brownian_factor=.0; s.length_random=.7; s.material=len(o.data.materials)
    s.root_radius,s.tip_radius,s.radius_scale=1.,.35,th; s.child_type='SIMPLE'; s.rendered_child_count=6; s.child_length=1; s.child_radius=.09; s.child_roundness=1; s.roughness_1=.05; s.roughness_1_size=.25; s.roughness_2=.06; s.roughness_endpoint=.07; s.kink='CURL'; s.kink_amplitude=curl; s.kink_frequency=2.2
BR,CR,DK=felt('brown',(.155,.062,.024)),felt('cream',(.60,.40,.24)),felt('dark',(.05,.022,.012)); RED=felt('yarn',(.55,.035,.025),.25)
P=V((float(A.get('px',.15)),float(A.get('py',.95)),1.01)); S=.92; parts=[]
def at(l): return [(c,r,s) for c,r,s in l]
body=blobs('body',[((0,0,1.05),.62,(1,.86,1.1)),((0,-.02,.75),.64,(1.02,.9,.85)),((0,0,1.5),.42,(1,.85,1))]+limb((-.25,-.03,.45),(-.30,-.10,.10),.24,.20)+limb((.25,-.03,.45),(.30,-.10,.10),.24,.20)+[((-.31,-.24,.13),.20,(.95,1.35,.7)),((.31,-.24,.13),.20,(.95,1.35,.7))]
   +limb((-.42,-.02,1.48),(-.80,-.22,1.10),.19,.165)+limb((-.80,-.22,1.10),(-.62,-.62,.96),.165,.15),BR)
arm=blobs('arm',limb((.40,-.02,1.46),(.84,-.46,1.34),.19,.165)+limb((.84,-.46,1.34),(.50,-1.02,1.80),.165,.14),BR)
fist=blobs('fist',[((.45,-1.08,1.88),.17,(1,1,1)),((.36,-1.18,1.90),.075,(1,1,1))],CR)
hands=blobs('hands',[((-.58,-.70,.95),.17,(1,1,.95)),((-.47,-.78,1.0),.07,(1,1,1))],CR)
belly=blobs('belly',[((0,-.30,1.0),.42,(.95,.66,1.15))],CR)
H=V((0,-.06,2.42))
head=blobs('head',[(H,.80,(1.02,.92,.94)),(H+V((-.34,-.12,-.18)),.42,(1,1,1)),(H+V((.34,-.12,-.18)),.42,(1,1,1))],BR)
face=blobs('face',[(H+V((-.25,-.52,.10)),.31,(1,.62,1.08)),(H+V((.25,-.52,.10)),.31,(1,.62,1.08)),(H+V((0,-.60,-.26)),.40,(1.16,.72,.76)),(H+V((0,-.58,-.05)),.3,(1.2,.7,1))],CR,.025)
ears=blobs('ears',[(H+V((s*.88,.02,.02)),.33,(.62,.45,1)) for s in (-1,1)],BR); earin=blobs('earin',[(H+V((s*.92,-.10,.0)),.22,(.6,.34,1)) for s in (-1,1)],CR)
tail=tube([(0,.45,.55),(.2,.9,.35),(.75,1.05,.5),(1.05,.85,1.0),(.95,.7,1.45),(.65,.75,1.5),(.62,.8,1.2)],.115,BR,'tail'); dg=bpy.context.evaluated_depsgraph_get(); tm=bpy.data.meshes.new_from_object(tail.evaluated_get(dg)); tail2=bpy.data.objects.new('tail2',tm); sc.collection.objects.link(tail2); bpy.data.objects.remove(tail)
for i,(o,c,l,m) in enumerate([(body,10000,.11,BR),(arm,3000,.10,BR),(fist,1300,.07,CR),(hands,2400,.07,CR),(belly,3000,.09,CR),(head,13000,.12,BR),(face,6500,.045,CR),(ears,2600,.10,BR),(earin,1300,.07,CR),(tail2,3000,.09,BR)]): wool(o,c,l,m,.03 if m is CR else .045,seed=i); parts.append(o)
for i,(x,h,lean) in enumerate([(-.10,.26,-.16),(.0,.38,.02),(.10,.30,.20)]): # tuft
    t=tube([H+V((x,-.16,.66)),H+V((x+lean*.35,-.24,.74+h*.45)),H+V((x+lean,-.36,.74+h*.9)),H+V((x+lean*1.5,-.50,.70+h*.85))],.065,BR,'tuft',[1,.9,.6,.15]); dg=bpy.context.evaluated_depsgraph_get(); tm=bpy.data.meshes.new_from_object(t.evaluated_get(dg)); o=bpy.data.objects.new('tuft',tm); sc.collection.objects.link(o); bpy.data.objects.remove(t); wool(o,320,.05,BR,.02,seed=40+i); parts.append(o)
bead,nt,b=mat('bead',Base_Color=(.006,.004,.003),Roughness=.03,IOR=1.52,Coat_Weight=1.,Coat_Roughness=.01)
# glass eyes: a black pupil in amber, under a clear dome
g=N(nt,'ShaderNodeSeparateXYZ'); vm=N(nt,'ShaderNodeCombineXYZ'); nt.links.new(co(nt),g.inputs[0]); nt.links.new(g.outputs[0],vm.inputs[0]); nt.links.new(g.outputs[2],vm.inputs[1]); ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH'); nt.links.new(vm.outputs[0],ln.inputs[0]); d=ln.outputs['Value']
fib=mix(nt,rng(nt,ns(nt,26,4),.35,.65),(.20,.060,.010),(.62,.26,.045)); iris=mix(nt,rng(nt,d,.150,.185),fib,(.03,.010,.004)); nt.links.new(mix(nt,rng(nt,d,.098,.112),(.002,.002,.002),iris),b.inputs['Base Color'])
eyes=[]
for s in (-1,1):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=.225); e=ob('eye',bm,bead,H+V((s*.275,-.755,.12)),smooth=True); parts.append(e); eyes.append(e)
    l=blobs('lid',[(H+V((s*.27,-.685,.265)),.215,(1.06,.80,.36))],BR,.018,4); lc=H+V((s*.275,-.72,.24)); [setattr(v,'co',v.co-lc) for v in l.data.vertices]; l.location=lc; wool(l,420,.05,BR,.02,.004,seed=60+s); parts.append(l)
    br=blobs('brow',limb(H+V((s*.17,-.80,.58)),H+V((s*.45,-.70,.50)),.030,.018,6),DK,.018,3); wool(br,260,.04,DK,.02,.0045,seed=70+s); parts.append(br)
thr,_,_=mat('thread',Base_Color=(.03,.015,.01),Roughness=.8)
parts.append(tube([H+V((-.25,-.90,-.25)),H+V((-.13,-.955,-.345)),H+V((.05,-.965,-.355)),H+V((.25,-.90,-.22))],.022,thr,'mouth')); nz=blobs('nose',[(H+V((0,-.925,-.10)),.075,(1.35,.6,.8))],DK,.015,3); wool(nz,250,.03,DK,.01,.004); parts.append(nz)
# knitted scarf: real stitches, each a pair of leaning loops of yarn
def knit(path,width_dir,rows,step,m,name):
    bm=bmesh.new()
    for i in range(len(path)-1):
        p,q=V(path[i]),V(path[i+1]); t=(q-p).normalized(); w=width_dir(p,t); nrm=t.cross(w).normalized()
        for r in range(rows):
            c=p.lerp(q,.5)+w*(r-(rows-1)/2)*step
            for s in (-1,1):
                d=(t*.9+w*s*.55).normalized(); y=nrm.cross(d); rot=M((d,y,nrm)).transposed().to_4x4(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1,matrix=M.Translation(c+w*s*step*.24+nrm*.01)@rot@M.Diagonal((step*.78,step*.24,step*.36,1)))
    o=ob(name,bm,m,smooth=True); wool(o,5000,.022,m,.008,.0022); o.modifiers[0].particle_system.settings.rendered_child_count=2; return o
ring=[(math.cos(a)*(.62+.03*math.sin(3*a)),math.sin(a)*.55-.03,1.72+.05*math.sin(a*2+1)) for a in [i/46*2*math.pi for i in range(47)]]
parts.append(knit(ring,lambda p,t:V((p.x*.55,p.y*.55,1)).normalized(),4,.088,RED,'scarf')); ring2=[(x*1.06,y*1.07-.02,z+.13) for x,y,z in ring]; parts.append(knit(ring2,lambda p,t:V((p.x*-.4,p.y*-.4,1)).normalized(),3,.088,RED,'scarf2'))
parts.append(knit([(.26+.05*i/9+.02*math.sin(i*.8),-.58-.10*math.sin(i/9*2.2),1.66-i*.088) for i in range(11)],lambda p,t:V((1,-.15,0)),4,.088,RED,'end'))
# a brass loupe in his raised hand
loupe=[]; c=V((.31,-1.28,2.50)); cir=[c+V((math.cos(a)*.34,.10*math.sin(a),math.sin(a)*.34)) for a in [i/12*2*math.pi for i in range(12)]]
parts.append(tube(cir,.035,GOLD,'rim',cyc=True)); parts.append(tube([c+V((0,0,-.36)),c+V((.10,.12,-.66))],.032,GOLD,'h')); gl,_,_=mat('glass',Base_Color=(1.,1.,1.),Roughness=0.,IOR=1.45,Transmission_Weight=1.); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=.325,matrix=M.Diagonal((1,.10,1,1))); parts.append(ob('glass',bm,gl,c,smooth=True))
root=bpy.data.objects.new('puppet',None); sc.collection.objects.link(root)
def piv(n,at): e=bpy.data.objects.new(n,None); sc.collection.objects.link(e); e.parent=root; e.location=at; return e
neck,shoulder=piv('neck',(0,0,1.85)),piv('shoulder',(.40,-.02,1.46))
hd={'head','face','ears','earin','tuft','eye','lid','brow','mouth','nose'}; am={'arm','fist','rim','h','glass'}; lids=[]
for o in parts:
    k=o.name.split('.')[0]; o.parent=neck if k in hd else shoulder if k in am else root; o.matrix_parent_inverse=M.Translation(-V(o.parent.location)) if k in hd|am else M()
    if k=='lid': lids.append(o)
root.location=P; root.scale=(S,)*3; root.rotation_euler[2]=float(A.get('turn',.12))
# dust motes and lint
dm,_,_=mat('lint',Base_Color=(.55,.52,.48),Roughness=.9)
for i in range(34):
    x,y=R.uniform(-4,4),R.uniform(-5,3); z=.005 if abs(x)>3.4 or abs(y)>3.9 else (1.012 if abs(x)<1.5 and abs(y)<1.5 else .945 if abs(x)<2.4 and abs(y)<2.4 else .63); a=R.uniform(0,6.3); l=R.uniform(.05,.25)
    tube([(x,y,z),(x+math.cos(a)*l*.5+R.gauss(0,.03),y+math.sin(a)*l*.5,z+.012),(x+math.cos(a)*l,y+math.sin(a)*l,z)],.0032,dm,'lint',res=1)
# ---------- light ----------
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND'); e=N(nt,'ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(W+A.get('hdr','interior')+'.exr'); mp=N(nt,'ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2]=float(A.get('rot',2.2)); nt.links.new(N(nt,'ShaderNodeTexCoord').outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=float(A.get('env',.55))
def area(loc,to,size,pw,col):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=pw; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler()
area((7,-5,11),(0,-1,2),2.2,2600,(1,.80,.56)); area((-9,7,7),(0,-1,2.4),4,1900,(.55,.72,1)); area((-5,-12,5),(0,-1,2),6,260,(1,.93,.85))
LR=random.Random(11)
def glowball(x,y,z,rad,col,st):
    m,nt,b=mat('glow',Base_Color=(0.,0.,0.)); b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=st
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=rad); ob('glow',bm,m,(x,y,z),smooth=True)
for i in range(22): glowball(LR.uniform(-12,12),LR.uniform(13,26),LR.uniform(-.5,10),LR.uniform(.05,.12),LR.choice([(1,.42,.10),(1,.62,.26),(1,.30,.08),(.15,.8,.55),(.25,.5,1)]),LR.uniform(50,150))
for x,y in ((-3.9,5.2),(4.1,6.3),(6.2,1.2)): glowball(x,y,.14,.07,(.1,1,.25),40)     # status lights on the board itself
# ---------- lens ----------
cam=bpy.data.cameras.new('c'); co_=bpy.data.objects.new('c',cam); sc.collection.objects.link(co_); sc.camera=co_; cam.sensor_fit='VERTICAL'; cam.sensor_height=36; cam.lens=float(A.get('lens',60)); loc=V([float(x) for x in A.get('cam','-1.5,-12.2,3.3').split(',')]); to=V([float(x) for x in A.get('to','0,-.6,2.15').split(',')]); cam.dof.use_dof=True; cam.dof.aperture_fstop=float(A.get('f',.075)); cam.dof.aperture_blades=8
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; gpu=sys.platform=='darwin'
if gpu:
    pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
    for d in pr.devices: d.use=d.type=='METAL'
    cy.device='GPU'
r.resolution_x,r.resolution_y,r.resolution_percentage=1080,1920,int(A.get('scale',50)); cy.samples=int(A.get('n',48)); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.02; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=8; cy.caustics_reflective=cy.caustics_refractive=False; cy.sample_clamp_indirect=6
r.hair_type='STRAND' if hasattr(r,'hair_type') else None
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(A.get('ev',0)); r.image_settings.file_format='PNG'; r.filepath=D+A['out']; bpy.context.view_layer.update()

ez=lambda x:(lambda x:x*x*x*(x*(6*x-15)+10))(max(0,min(1,x)))
def key(t,ks):
    if t<=ks[0][0]: return ks[0][1]
    for (a,u),(b,v) in zip(ks,ks[1:]):
        if t<=b:
            k=ez((t-a)/(b-a)); return tuple(p+(q-p)*k for p,q in zip(u,v)) if isinstance(u,tuple) else u+(v-u)*k
    return ks[-1][1]
def spl(t,ks):   # one smooth camera move, no stops
    n=len(ks); i=max(0,min(n-2,sum(t>k[0] for k in ks[1:]))); a,b=ks[i],ks[i+1]; u=max(0,min(1,(t-a[0])/(b[0]-a[0]))); p0,p3=ks[max(0,i-1)][1],ks[min(n-1,i+2)][1]
    return V([.5*((2*q)+(-o+w_)*u+(2*o-5*q+4*w_-x)*u*u+(-o+3*q-3*w_+x)*u**3) for o,q,w_,x in zip(p0,a[1],b[1],p3)])
CAM=[(0,(-4.0,-10.6,.95)),(1.3,(-2.6,-9.6,2.0)),(2.8,(-.9,-8.3,3.3)),(5.,(.35,-6.7,3.45))]; TO=[(0,(.2,.2,2.1)),(1.3,(.1,.3,2.2)),(2.8,(.15,.4,2.35)),(5.,(.22,.5,2.75))]
LH=[(o,o.location.copy()) for o in lids]; jit=random.Random(3); wob=[(jit.gauss(0,1),jit.gauss(0,1),jit.gauss(0,1)) for _ in range(400)]
def pose(t):
    k=int(t*12+1e-6)/12; w3=wob[int(k*12)%400]     # the puppet moves on twos, like stop motion, with a hand-placed tremble
    root.location=P; root.rotation_euler=(key(k,[(0,.10),(1.7,.12),(2.5,.02),(3.3,.05)])+w3[0]*.003,key(k,[(0,.03),(1.8,-.03),(2.6,.03)]),key(k,[(0,.10),(1.5,-.05),(2.4,-.02)])+w3[1]*.003)
    neck.rotation_euler=(key(k,[(0,.34),(1.5,.36),(2.2,-.02),(3.,.02),(3.9,.08)])+w3[2]*.006,key(k,[(.3,-.10),(1.0,.14),(1.6,.10),(2.4,-.07),(3.6,-.07),(4.1,.10)]),key(k,[(.1,.28),(.9,-.22),(1.7,-.15),(2.4,-.02)]))
    shoulder.rotation_euler=(key(k,[(0,1.05),(1.5,1.0),(2.35,-.05),(2.6,0)]),0,key(k,[(0,-.25),(1.5,-.2),(2.4,0)]))
    bl=max([1-abs(k-b)/.10 if abs(k-b)<.10 else 0 for b in (.75,2.0,3.25,3.5)]); op=key(k,[(2.15,0.),(2.6,1.)])
    eyes[1].scale=(1+.62*ez((op-.0)),1+.10*op,1+.62*ez(op))
    for i,(o,l) in enumerate(LH): q=bl*(1-op*i); o.location=l+V((0,-.13*q,-.12*q+.05*op)); o.scale=(1.06+.08*q,1+.45*q,1+2.1*q)
    loc,to=spl(t,CAM),spl(t,TO); co_.location=loc; co_.rotation_euler=(to-loc).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
    e=neck.matrix_world@V((.1,-.95,.55)); cam.dof.focus_distance=(e-loc).dot((to-loc).normalized())
cam.lens=45; r.use_persistent_data=True
if 'samples_only' in A: pass
ts=[float(x) for x in A['t'].split(',')] if 't' in A else [i/24 for i in range(int(A.get('lo',0)),int(A['hi']),int(A.get('step',1)))]
import os; os.makedirs(D+A['out'],exist_ok=True)
for t in ts:
    p=D+A['out']+'/%04d.png'%round(t*24)
    if os.path.exists(p): continue
    pose(t); r.filepath=p; q=time.time(); bpy.ops.render.render(write_still=True); print('FRAME %.1fs'%(time.time()-q),flush=True)
