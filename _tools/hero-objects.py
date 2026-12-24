"""Source for the 3D objects in the home hero (assets/site/objects).

Needs Blender's Python module (pip install bpy, tested with 5.3.1 on Python 3.13):
    python _tools/hero-objects.py 640 256 [vinyl airpods coffee stereo music tv siri disco dumbbell]
Writes transparent PNGs to ./hero-objects-out; convert them to 480px WebP for the site.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler
PI=math.pi
def hexc(h,a=1):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(a,)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,color,rough=.28,metal=0,coat=.6,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=hexc(color); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    for n,v in k.items(): b.inputs[n.replace('_',' ')].default_value=v
    return m
def add(me,name,m,parent=None,smooth=True):
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if parent: o.parent=parent
    return o
def empty(): 
    o=bpy.data.objects.new('root',None); bpy.context.collection.objects.link(o); return o
def lathe(prof,m,parent,seg=160,name='lathe'):
    vs=[];fs=[];n=len(prof)
    for i in range(seg):
        a=2*PI*i/seg
        for r,z in prof: vs.append((max(r,1e-5)*math.cos(a),max(r,1e-5)*math.sin(a),z))
    for i in range(seg):
        j=(i+1)%seg
        for k in range(n-1): fs.append((i*n+k,j*n+k,j*n+k+1,i*n+k+1))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); me.validate()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    return add(me,name,m,parent)
def arc(cx,cz,r,a0,a1,n=10): return [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)),cz+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def rrect(w,h,r,n=14):
    pts=[]
    for sx,sy,a in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n+1):
            t=math.radians(a+90*i/n); pts.append((sx*(w/2-r)+r*math.cos(t),sy*(h/2-r)+r*math.sin(t)))
    return pts
def slab(pts,depth,bev,m,parent,loc=(0,0,0),name='slab',seg=8):
    """outline in XZ plane, facing -Y (camera), depth along Y, bevelled"""
    bm=bmesh.new(); vs=[bm.verts.new((x,0,z)) for x,z in pts]; f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,verts=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)],vec=(0,depth,0))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=add(me,name,m,parent); o.location=loc
    if bev:
        b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(50)
    w=o.modifiers.new('wn','WEIGHTED_NORMAL'); w.keep_sharp=False
    return o
def tube(pts,r,m,parent,name='tube',closed=False):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=12; c.resolution_u=24; c.use_fill_caps=True
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for p,q in zip(s.bezier_points,pts): p.co=q; p.handle_left_type=p.handle_right_type='AUTO'
    s.use_cyclic_u=closed; c.materials.append(m); o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); o.parent=parent; return o
def sphere(r,m,parent,loc=(0,0,0),scale=(1,1,1),name='s'):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=96,v_segments=64,radius=r); bm.to_mesh(me); bm.free()
    o=add(me,name,m,parent); o.location=loc; o.scale=scale; return o
def disc_y(r,depth,bev,m,parent,loc,n=72): return slab([(r*math.cos(2*PI*i/n),r*math.sin(2*PI*i/n)) for i in range(n)],depth,bev,m,parent,loc,'disc',5)

def vinyl():
    R=empty()
    black=mat('black','#0c0c0f',.24,0,.12)
    nt=black.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Anisotropic'].default_value=.9; b.inputs['Roughness'].default_value=.30; b.inputs['Specular IOR Level'].default_value=.55
    t=nt.nodes.new('ShaderNodeTangent'); t.direction_type='RADIAL'; t.axis='Z'; nt.links.new(t.outputs[0],b.inputs['Tangent'])
    th=.045; prof=[(.30,th)]
    r=.36
    while r<.93:
        big=abs(r-.55)<.012 or abs(r-.74)<.012
        d=.012 if big else .006
        prof+=[(r,th),(r+.004,th-d),(r+.011,th-d),(r+.015,th)]; r+=.019
    prof+=[(.95,th+.012)]+arc(.965,.0,.045,80,-80,14)+[(.95,-th-.012),(.30,-th)]
    lathe(prof,black,R,256)
    lab=mat('label','#ffc91f',.3); coral=mat('coral','#ff4d3a',.3); cream=mat('cream','#fff3e2',.3)
    H=.058   # spindle hole, open all the way through
    top=[(H,.075),(.315,.075)]+arc(.315,.06,.015,90,0,5)+[(.33,.0)]
    lathe(top+[(r,-z) for r,z in reversed(top)]+[(H,.075)],lab,R)
    lathe([(H,.081),(.20,.083),(.207,.076),(.207,.06)],coral,R)
    lathe([(H,.060),(H,.086),(.085,.092),(.105,.084),(.105,.06)],cream,R)
    R.rotation_euler=Euler((math.radians(62),math.radians(-16),math.radians(20)),'XYZ'); return 1.0

def stereo():
    """2000s shelf system: black centre unit with a blue display, two speakers."""
    R=empty(); silver=mat('silver','#c9ced8',.28,.9,.3); gun=mat('gun','#2c2f36',.42,.3,.3); dark=mat('dark','#121318',.5,0,.1)
    glow=mat('lcd','#3fd8ff',.3,0,.2,Emission_Color=hexc('#4fe0ff'),Emission_Strength=2.2); ring=mat('ring','#dfe3ea',.22,1,0)
    slab(rrect(1.05,1.40,.15),.95,.08,gun,R,(0,-.48,-.08))   # same height and finish as the speakers
    slab(rrect(.86,.30,.09),.03,.012,dark,R,(0,-.505,.34)); slab(rrect(.78,.22,.07),.02,.008,glow,R,(0,-.52,.34))
    slab(rrect(.66,.05,.02),.02,.006,dark,R,(0,-.505,.10))
    disc_y(.20,.05,.02,ring,R,(-.18,-.53,-.24)); disc_y(.15,.06,.02,silver,R,(-.18,-.58,-.24))
    for k in range(3): disc_y(.045,.04,.012,gun,R,(.16+k*.11,-.52,-.20))
    for k in range(2): slab(rrect(.12,.05,.02),.03,.01,dark,R,(.21+k*.15,-.51,-.36))
    for sx in(-1,1):
        x=sx*1.02; slab(rrect(.78,1.40,.15),.85,.08,gun,R,(x,-.42,-.08))
        disc_y(.29,.05,.02,ring,R,(x,-.46,-.30)); disc_y(.24,.05,.02,dark,R,(x,-.49,-.30)); sphere(.09,gun,R,(x,-.50,-.30),(1,.45,1))
        disc_y(.12,.05,.02,ring,R,(x,-.46,.30)); disc_y(.085,.05,.02,dark,R,(x,-.49,.30)); sphere(.04,gun,R,(x,-.50,.30),(1,.5,1))
    R.rotation_euler=(math.radians(9),math.radians(-6),math.radians(24)); return 1.0

def disco():
    """Mirror ball on a short chain, catching coloured light."""
    R=empty(); mirror=mat('mirror','#e9edf3',.06,1,0); grout=mat('grout','#3a3d45',.6,.2,0)
    me=bpy.data.meshes.new('ball'); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=16,radius=1)
    tiles=bmesh.ops.inset_individual(bm,faces=list(bm.faces),thickness=.014,depth=-.012)
    for f in bm.faces: f.material_index=1
    for f in tiles['faces']: f.material_index=0
    bm.to_mesh(me); bm.free(); me.materials.append(grout); me.materials.append(mirror)
    o=add(me,'ball',None,R,smooth=False)
    for f in me.polygons: f.material_index=1-f.material_index
    lathe([(0,1.18),(.09,1.18),(.12,1.10),(.12,.97),(0,.97)],mat('cap','#c9ced8',.2,1,0),R,48)
    tube([(0,0,1.18),(0,0,1.62)],.018,mat('chain','#c9ced8',.3,1,0),R)
    for loc,col,e in(((-2.6,-3.0,1.2),(1,.30,.72),2600),((2.4,-2.8,-.4),(.25,.85,1),2300),((.3,-3.4,2.6),(1,.82,.30),1400)):
        l=bpy.data.lights.new('p','POINT'); l.color=col; l.energy=e; l.shadow_soft_size=.15; lo=bpy.data.objects.new('p',l); bpy.context.collection.objects.link(lo); lo.location=loc
    R.rotation_euler=(math.radians(8),0,math.radians(14)); return 1.0

def tv():
    """Rounded TV with rabbit ears, playing a video."""
    R=empty(); body=mat('tvbody','#22c08a',.26); bez=mat('bez','#17181d',.35,0,.4); screen=mat('scr','#2c5cff',.22,0,.9,Emission_Color=hexc('#2f63ff'),Emission_Strength=.35)
    white=mat('w','#ffffff',.2); metal=mat('m','#d9dbe0',.18,1,0); dark=mat('dark','#2a1d12',.5,0,.1)
    slab(rrect(2.1,1.55,.34),.85,.10,body,R,(0,-.42,0),seg=10)
    slab(rrect(1.62,1.18,.22),.04,.02,bez,R,(-.10,-.445,0)); slab(rrect(1.48,1.04,.18),.03,.012,screen,R,(-.10,-.46,0))
    r=.08; pts=[]; V=[(-.17,-.22),(.26,0),(-.17,.22)]
    for i in range(3):
        p=Vector(V[i]); a=(Vector(V[i-1])-p).normalized(); b=(Vector(V[(i+1)%3])-p).normalized(); ang=a.angle(b)/2; c=p+(a+b).normalized()*(r/math.sin(ang))
        ta=p+a*(r/math.tan(ang)); tb=p+b*(r/math.tan(ang)); a0=math.atan2(*(ta-c).yx); a1=math.atan2(*(tb-c).yx)
        while a1-a0>PI: a1-=2*PI
        while a1-a0<-PI: a1+=2*PI
        for k in range(13): t=a0+(a1-a0)*k/12; pts.append((c.x+r*math.cos(t),c.y+r*math.sin(t)))
    slab(pts,.10,.035,white,R,(-.08,-.52,0),'play',6)
    for k in range(2): disc_y(.075,.06,.02,dark,R,(.90,-.45,.30-k*.24))
    for sx in(-1,1):
        tube([(.10*sx,-.05,.74),(.42*sx,-.05,1.18),(.62*sx,-.05,1.46)],.022,metal,R); sphere(.05,metal,R,(.63*sx,-.05,1.48))
    sphere(.13,bez,R,(0,-.05,.78),(1.4,1,.7))
    for sx in(-1,1): slab(rrect(.26,.14,.06),.40,.03,bez,R,(.72*sx,-.20,-.83))
    R.rotation_euler=(math.radians(9),math.radians(5),math.radians(-24)); return 1.0

def dumbbell():
    """Chunky gym dumbbell with rubber plates."""
    R=empty(); rub=mat('rub','#2f6bff',.32,0,.5); steel=mat('steel','#dfe2e8',.2,1,0); grip=mat('grip','#9aa0aa',.45,1,0)
    prof=[(0,-1.32),(.40,-1.32)]+arc(.40,-1.22,.10,-90,0,6)+arc(.40,-.88,.10,0,90,6)+[(.20,-.78),(.20,-.70),(.12,-.70),(.12,.70),(.20,.70),(.20,.78)]+arc(.40,.88,.10,-90,0,6)+arc(.40,1.22,.10,0,90,6)+[(0,1.32)]
    lathe(prof,rub,R,96)
    lathe([(0,-1.40),(.17,-1.40),(.20,-1.37),(.20,-1.31),(.0,-1.31)],steel,R,64)          # end caps
    lathe([(0,1.31),(.20,1.31),(.20,1.37),(.17,1.40),(0,1.40)],steel,R,64)
    for zz in(-.74,.74): lathe([(.0,zz-.05),(.15,zz-.05),(.16,zz),(.15,zz+.05),(.0,zz+.05)],steel,R,64)   # collars
    lathe([(0,-.70),(.105,-.70),(.105,.70),(0,.70)],grip,R,64)
    for i in range(-5,6): lathe([(.10,i*.11-.025),(.117,i*.11),(.10,i*.11+.025)],steel,R,48)
    R.rotation_euler=(math.radians(70),math.radians(-8),math.radians(58)); return 1.0

def music():
    R=empty(); tile=mat('tile','#f7f7f9',.2,0,.8); ink=mat('ink','#040405',.3,0,.35,Specular_IOR_Level=.15)
    n=4.8; sq=[(math.copysign(abs(math.cos(t))**(2/n),math.cos(t)),math.copysign(abs(math.sin(t))**(2/n),math.sin(t))) for t in(2*PI*k/200 for k in range(200))]
    slab(sq,.46,.11,tile,R,(0,-.23,0),'tile',10)
    slab([tuple(map(float,p.split(','))) for p in NOTE.split()],.12,.016,ink,R,(0,-.262,0),'note',6)
    R.rotation_euler=(math.radians(10),math.radians(-9),math.radians(-30)); return 1.0

def paint_siri(size, path):
    """Siri on iOS 27, as a round orb: light + transparency, so the page shows through the glass.
    Glass density comes from a capture over white (black on top, half tinted under the light, clear at the
    bottom); the wave and the rainbow rim follow Apple's animation."""
    import numpy as np
    n=size*2; ax=(np.arange(n)+.5)/n*2-1; X,Y=np.meshgrid(ax,-ax); A=.74; CY=.07
    u=X/A; v=(Y-CY)/A; r=np.hypot(u,v); an=np.arctan2(v,u); inside=np.clip((1-r)*A*n/2/1.3+.5,0,1)
    S=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    G=lambda x,w: np.exp(-(x/w)**2)
    out=np.zeros((n,n,3)); al=np.zeros((n,n))                     # premultiplied, display-referred
    def over(col,a):
        nonlocal out,al
        a=np.clip(a,0,1); out=np.asarray(col)*a[...,None]+out*(1-a[...,None]); al=a+al*(1-a)
    def light(c):
        nonlocal out,al
        c=np.clip(c,0,1)*inside[...,None]; out=1-(1-out)*(1-c); al=np.maximum(1-(1-al)*(1-c.max(-1)),out.max(-1))
    def blur(x,sig):
        q=np.arange(-int(3*sig),int(3*sig)+1); g=np.exp(-.5*(q/sig)**2); g/=g.sum(); f=lambda a: np.convolve(a,g,'same')
        return np.apply_along_axis(f,1,np.apply_along_axis(f,0,x))
    # soft shadow at the sides and below, with light focused through the glass right under it
    edge=np.minimum(1-np.abs(X),1-np.abs(Y)); r2=np.hypot(u,v+.16)
    over((.28,.02,.01),.36*np.exp(-(np.clip(r2-.90,0,9)/.20)**2)*(1-.95*G(u,.42)*G(v+1.02,.20))*S(.6,-.2,v)*S(0,.12,edge))
    over((1,.80,.76),.34*G(u,.38)*G(v+1.03,.10)*(r>1))
    # glass density
    Z0=-.03; au=np.abs(u)
    top=(.52+.48*S(Z0+.02,Z0+.46,v))*(1-.30*S(.70,1,r)*S(.75,.10,v)); low=.56*S(-.92,-.12,v)*(1-.60*au**3); t=S(Z0-.05,Z0+.05,v)
    over((.006,.004,.008),(top*t+low*(1-t))*inside)
    over((1,.93,.91),inside*.20*S(-.45,-1.0,v)*(1-.5*au**2))
    # the wave: three curves with sheets of light between them, traced for 13 wavelengths so the edges split like a prism
    x=u/.90; env=np.clip(1-x*x,0,1)**1.5; W=1.0
    swing=np.sin(2.25*x)
    T=lambda: env*(-.150+.135*np.sin(2.05*x+.12))                 # faint sheet underneath
    M=lambda: env*(.000+.190*swing)
    B=lambda: env*(.165+.165*np.sin(2.15*x-.10))                  # bright crest
    tri=[T()*W,M()*W,B()*W]; K=13; lam=np.linspace(0,1,K)
    wt=np.stack([np.exp(-((lam-c)/.26)**2) for c in(.14,.5,.84)],-1); wt/=wt.sum(0)
    wave=np.zeros((n,n,3)); sp=env**.35; px=1/(A*n/2)
    st=lambda q: np.clip(q/(3*px)+.5,0,1)
    for l,wl in zip(lam,wt):
        d=(l-.5)*.044*sp; a,m,b=[c+Z0+d*k for c,k in zip(tri,(.75,1.15,1.0))]
        hi=np.maximum(m,b); lo=np.minimum(m,b); h1=np.maximum(hi-lo,0); in1=st(v-lo)*st(hi-v)
        hi2=np.maximum(a,m); lo2=np.minimum(a,m); h2=np.maximum(hi2-lo2,0); in2=st(v-lo2)*st(hi2-v)
        # light packs together where a sheet narrows, and along its folds
        f1=in1*(G(x-.04,.50)*(.030/(h1+.030))**.5*1.05 + 1.7*G(x-.06,.27) + .16*env + .55*(np.exp(-np.abs(v-hi)/.030)+np.exp(-np.abs(v-lo)/.030))*G(x,.50))
        f2=in2*(.20*env**.6*(1-.25*x) + .60*np.exp(-np.abs(v-m)/.040)*G(x-.10,.42) + .16*np.exp(-np.abs(v-a)/.022)*env)
        rim=.22*(np.exp(-((v-a)/.0055)**2)*.8+np.exp(-((v-b)/.0055)**2)+np.exp(-((v-m)/.0055)**2))*env**.5
        wave+=(f1+f2+rim)[...,None]*wl
    wave*=(S(1.0,.42,np.abs(x))**.8)[...,None]                        # ends melt into the dark
    wave=1-np.exp(-1.55*wave)
    lum=np.clip(wave.mean(-1),0,1)**1.5; nr=blur(lum,size*.012); md=blur(lum,size*.035); fr=blur(lum,size*.10)
    cool=S(-.05,.06,v-(Z0+M()))[...,None]; tint=cool*np.array((.62,.84,1.0))+(1-cool)*np.array((1.0,.80,.60))
    light((nr*.48+md*.60+fr*.48)[...,None]*tint); light(wave)
    light((.10*G(v-Z0,.016)*S(.62,.86,au)*S(.99,.90,au))[...,None]*np.ones(3))          # thread running out to the glass
    # glass edge: soft crescents where the light meets the sides, then a hairline with a prism split
    eq=np.abs(np.cos(an))
    light((.46*G(r-.930,.026)*eq**18+.20*G(r-.960,.032)*eq**5+.20*G(r-.850,.011)*eq**80)[...,None]*np.array((.97,.98,1)))
    hue=np.zeros((n,n,3))
    for l,wl in zip(lam,wt): hue+=G(r-(.989+(l-.5)*.013*np.cos(an)),.0045)[...,None]*wl*K/4.2
    sat=.5+.5*np.stack([np.cos(an-q) for q in(math.radians(165),math.radians(255),math.radians(-35))],-1)
    k=(.14+.46*eq**4+.50*S(-.10,-.85,np.sin(an)))[...,None]
    sat=.8+(sat-.8)*eq[...,None]**.7; light(np.clip(hue*(.35+.80*sat)*k,0,1))
    light((.16*G(r-.95,.045)*S(.1,-.8,np.sin(an)))[...,None]*np.array((1,.97,.95)))
    pm=np.concatenate([out,al[...,None]],-1).reshape(size,2,size,2,4).mean((1,3)); p=np.concatenate([pm[...,:3]/np.maximum(pm[...,3:],1e-4),pm[...,3:]],-1)
    im=bpy.data.images.new('siri',size,size,alpha=True); im.alpha_mode='STRAIGHT'
    im.pixels.foreach_set(np.clip(p[::-1],0,1).astype(np.float32).ravel()); im.filepath_raw=path; im.file_format='PNG'; im.save()

def studio():
    sc=bpy.context.scene; sc.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=True
    sc.cycles.device='GPU'; sc.cycles.samples=int(globals().get('SAMPLES',96)); sc.cycles.use_denoising=True; sc.render.film_transparent=True
    sc.view_settings.view_transform='Khronos PBR Neutral'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; L=nt.links.new
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-1; rp=nt.nodes.new('ShaderNodeValToRGB')
    L(tc.outputs['Generated'],sp.inputs[0]); L(sp.outputs['Z'],mr.inputs[0]); L(mr.outputs[0],rp.inputs[0]); L(rp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.55
    e=rp.color_ramp.elements; e[0].position=.12; e[0].color=hexc('#c9604f'); e[1].position=.55; e[1].color=hexc('#f4f3f6')
    def area(loc,size,power,col=(1,1,1),sy=None):
        l=bpy.data.lights.new('a','AREA'); l.energy=power; l.color=col; l.size=size; l.shape='DISK'
        if sy: l.shape='RECTANGLE'; l.size_y=sy
        o=bpy.data.objects.new('a',l); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    area((-3.2,-3.4,4.6),2.6,520); area((4.4,-2.2,1.4),2.0,70); area((2.2,3.6,3.2),2.4,300); area((.4,-2.5,-3.8),3,22,(1,.5,.4))
    cam=bpy.data.cameras.new('c'); cam.lens=95; co=bpy.data.objects.new('c',cam); bpy.context.collection.objects.link(co); co.location=(0,-11.5,2.6); co.rotation_euler=(Vector((0,0,.05))-co.location).to_track_quat('-Z','Y').to_euler(); sc.camera=co
def go(name,size,samples):
    os.makedirs('hero-objects-out',exist_ok=True)
    if name=='siri': return paint_siri(800,os.path.abspath('hero-objects-out/siri.png'))
    globals()['SAMPLES']=samples; reset(); globals()[name](); studio(); sc=bpy.context.scene
    bpy.context.view_layer.update()
    # frame the object: shift/zoom the lens so it fills the render
    from bpy_extras.object_utils import world_to_camera_view as w2c
    dg=bpy.context.evaluated_depsgraph_get(); X=[];Y=[]
    sc.render.resolution_x=sc.render.resolution_y=size
    for o in bpy.context.scene.objects:
        if o.type in('MESH','CURVE'):
            ev=o.evaluated_get(dg); me=ev.to_mesh()
            for v in me.vertices: c=w2c(sc,sc.camera,ev.matrix_world@v.co); X.append(c.x);Y.append(c.y)
            ev.to_mesh_clear()
    s=max(max(X)-min(X),max(Y)-min(Y)); cam=sc.camera.data; k=.94/s
    cam.lens*=k; cam.shift_x=((max(X)+min(X))/2-.5)*k; cam.shift_y=((max(Y)+min(Y))/2-.5)*k
    sc.render.filepath=os.path.abspath(f'hero-objects-out/{name}.png')
    bpy.ops.render.render(write_still=True)
args=sys.argv[1:]; size=int(args[0]); smp=int(args[1])
for n in args[2:] or ['vinyl','stereo','music','tv','siri','disco','dumbbell']: go(n,size,smp); print('done',n,flush=True)
