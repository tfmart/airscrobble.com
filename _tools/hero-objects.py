"""Source for the 3D objects in the home hero (assets/site/objects).

Needs Blender's Python module (pip install bpy, tested with 5.3.1 on Python 3.13):
    python _tools/hero-objects.py 640 256 [vinyl airpods coffee radio video siri]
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
    lathe([(0.05,.075),(.315,.075)]+arc(.315,.06,.015,90,0,5)+[(.33,.0)],lab,R)
    lathe([(0.05,.083),(.20,.083),(.207,.076),(.207,.06)],coral,R)
    lathe([(.0,.07),(.045,.07),(.05,.086),(.085,.092),(.092,.084),(.092,.06)],cream,R)
    R.rotation_euler=Euler((math.radians(62),math.radians(-16),math.radians(20)),'XYZ'); return 1.0

def airpods():
    R=empty(); white=mat('w','#f6f6f8',.16,0,.8); sil=mat('sil','#e6e7ec',.5,0,0); dark=mat('d','#1a1b20',.45,0,.2); metal=mat('m','#b9bcc4',.22,1,0)
    def bud(s):
        B=empty(); B.parent=R
        # body: union of head + neck + stem, remeshed and smoothed
        parts=[]
        def cap(p,q,r0,r1,n=14):
            for i in range(n+1):
                t=i/n; parts.append((Vector(p).lerp(Vector(q),t),r0+(r1-r0)*t))
        mb=bpy.data.meshes.new('bud'); bm=bmesh.new()
        def ball(c,r,sc=(1,1,1)):
            bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=20,radius=1,matrix=Matrix.Translation(c)@Matrix.Diagonal((r*sc[0],r*sc[1],r*sc[2],1)))
        ball((0,0,.50),.36,(1.0,.86,.92)); ball((-.10*s,-.12,.46),.27); ball((-.2*s,-.17,.45),.215)
        cap((.17*s,.06,.50),(.21*s,.06,-.62),.165,.135,26)
        for c,r in parts: ball(c,r)
        bm.to_mesh(mb); bm.free(); o=add(mb,'bud',white,B)
        rm=o.modifiers.new('r','REMESH'); rm.mode='VOXEL'; rm.voxel_size=.014; rm.use_smooth_shade=True
        sm=o.modifiers.new('s','SMOOTH'); sm.factor=.6; sm.iterations=26
        # ear tip: lathed mushroom, aimed inward/forward
        T=lathe([(.09,-.02),(.115,.03),(.2,.02),(.235,.05),(.225,.12),(.185,.185),(.12,.215),(.095,.2),(.085,.12),(0,.12)],sil,B,96)
        sb=T.modifiers.new('s','SUBSURF'); sb.levels=sb.render_levels=2
        d=Vector((-.80*s,-.60,-.06)).normalized(); T.rotation_euler=d.to_track_quat('Z','Y').to_euler(); T.location=Vector((-.2*s,-.17,.45))+d*.17
        g=lathe([(0,.0),(.083,.0)],dark,B,48); g.rotation_euler=T.rotation_euler; g.location=T.location+d*.145
        # outer mic grille on the head, stem slot and metal tip
        G=sphere(1,dark,B,(.10*s,-.245,.655),(.085,.035,.04)); G.rotation_euler=(math.radians(-32),0,math.radians(8*s))
        lathe([(0,-.765),(.07,-.765),(.10,-.752),(.118,-.72),(.128,-.68),(.133,-.655)],metal,B,64).location=(.21*s,.06,.02)
        sphere(1,dark,B,(.21*s,.06,-.748),(.06,.06,.012))
        return B
    a=bud(1); a.location=(.48,.12,.16); a.rotation_euler=(math.radians(8),math.radians(16),math.radians(26))
    b=bud(-1); b.location=(-.36,-.12,-.16); b.rotation_euler=(math.radians(8),math.radians(-12),math.radians(-30))
    R.rotation_euler=(0,math.radians(8),0); return 1.0

def coffee():
    R=empty(); cup=mat('cup','#ff8a24',.22); cream=mat('cream','#fff4e4',.25); cof=mat('cof','#3b1a0c',.3,0,.25)
    out=[(0,.0),(.30,.0),(.335,.015),(.35,.05),(.36,.075)]
    for i in range(1,25):
        t=i/24; out.append((.36+.31*math.sin(t*PI/2)**.85,.075+.80*t))
    rim=arc(.64,.875,.03,0,180,10); inn=[(.60,.80),(.585,.72)]
    lathe(out+rim[:6],cup,R)
    lathe(rim[5:]+inn+[(.50,.45),(.3,.2),(0,.16)],cream,R)
    nt=cof.node_tree; b=nt.nodes['Principled BSDF']
    tc=nt.nodes.new('ShaderNodeTexCoord'); ln=nt.nodes.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=5; nz.inputs['Detail'].default_value=3
    ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.10; rp=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Object'],ln.inputs[0]); nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs[0],ad.inputs[0]); nt.links.new(ln.outputs['Value'],ad.inputs[2]); nt.links.new(ad.outputs[0],rp.inputs[0]); nt.links.new(rp.outputs[0],b.inputs['Base Color'])
    e=rp.color_ramp.elements; e[0].position=.50; e[0].color=hexc('#4a210f'); e[1].position=.64; e[1].color=hexc('#c98245')
    c=lathe([(0,0),(.3,0),(.585,0),(.605,.006)],cof,R); c.location=(0,0,.755)
    tube([(.60,0,.70),(.86,0,.74),(.98,0,.52),(.84,0,.28),(.50,0,.24)],.062,cup,R)
    lathe([(0,-.02),(.36,-.02),(.42,.0),(.75,.055),(.98,.13)]+arc(.985,.112,.022,90,-90,8)+[(.75,.0),(.45,-.06),(.40,-.085),(0,-.085)],cream,R)
    # heart of foam
    hp=[]; 
    for i in range(72):
        t=2*PI*i/72; hp.append((16*math.sin(t)**3/60,(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/60))
    h=slab(hp,.03,.012,cream,R,(0,0,0),'heart',5); h.rotation_euler=(math.radians(-90),0,math.radians(30)); h.location=(0,-.02,.775); h.scale=(1.1,1,1.1)
    R.rotation_euler=(math.radians(27),math.radians(-9),math.radians(-28)); return 1.0

def radio():
    R=empty(); y=mat('y','#ffc812',.24); cream=mat('cream','#fff4e0',.3); dark=mat('dark','#2a1d12',.5,0,.1); coral=mat('coral','#ff4a36',.25); metal=mat('m','#d9dbe0',.18,1,0)
    slab(rrect(2.1,1.32,.30),.72,.10,y,R,(0,-.36,0),seg=10)
    slab(rrect(1.84,1.06,.20),.06,.025,cream,R,(0,-.395,0))
    # speaker
    sx=-.40; disc_y(.415,.05,.02,y,R,(sx,-.43,-.02)); disc_y(.36,.03,.008,dark,R,(sx,-.438,-.02))
    holes=mat('grill','#ffc812',.3)
    disc_y(.030,.03,.010,holes,R,(sx,-.452,-.02),18)
    for q in range(1,4):
        for a in range(6*q): t=2*PI*a/(6*q); disc_y(.030,.03,.010,holes,R,(sx+.092*q*math.cos(t),-.452,-.02+.092*q*math.sin(t)),18)
    # tuning window
    slab(rrect(.66,.24,.07),.03,.01,dark,R,(.50,-.415,.27)); 
    tick=mat('tick','#fff4e0',.4,0,0,Emission_Strength=.0)
    for k in range(9): slab(rrect(.012,.10 if k%2==0 else .06,.005,3),.01,0,tick,R,(.24+k*.065,-.423,.27))
    slab(rrect(.026,.19,.012,4),.02,.004,coral,R,(.56,-.432,.27))
    # knobs
    for kx,kr in((.32,.135),(.68,.135)):
        disc_y(kr+.03,.03,.01,y,R,(kx,-.415,-.17)); disc_y(kr,.14,.03,coral,R,(kx,-.52,-.17)); slab(rrect(.026,.10,.012,4),.02,.004,cream,R,(kx,-.53,-.12))
    # handle + antenna + feet
    tube([(-.74,0,.60),(-.70,0,.86),(-.45,0,.95),(.45,0,.95),(.70,0,.86),(.74,0,.60)],.062,coral,R)
    tube([(.84,.22,.60),(1.0,.22,1.02),(1.18,.22,1.50)],.024,metal,R); sphere(.062,coral,R,(1.19,.22,1.53)); sphere(.07,metal,R,(.84,.22,.64))
    for fx in(-.7,.7): slab(rrect(.30,.12,.05),.42,.03,dark,R,(fx,-.2,-.69))
    R.rotation_euler=(math.radians(9),math.radians(7),math.radians(27)); return 1.0

def video():
    R=empty(); blue=mat('blue','#1f6bff',.22); deep=mat('deep','#0b2f9e',.35,0,.3); white=mat('w','#ffffff',.2); 
    slab(rrect(2.1,1.62,.36),.42,.10,blue,R,(0,-.21,0),seg=10)
    slab(rrect(1.80,.94,.16),.05,.02,deep,R,(0,-.235,0))
    for zz in(.63,-.63):
        for k in range(6): slab(rrect(.17,.155,.05),.05,.02,white,R,(-.70+k*.28,-.235,zz))
    # rounded play triangle
    r=.12; pts=[]; V=[(-.30,-.36),(.40,0),(-.30,.36)]
    c=Vector((sum(v[0] for v in V)/3,sum(v[1] for v in V)/3))
    for i in range(3):
        p=Vector(V[i]); a=(Vector(V[i-1])-p).normalized(); b=(Vector(V[(i+1)%3])-p).normalized(); ang=a.angle(b)/2; ctr=p+(a+b).normalized()*(r/math.sin(ang))
        s=ctr+Vector((-0,0)); ta=p+a*(r/math.tan(ang)); tb=p+b*(r/math.tan(ang)); a0=math.atan2(*(ta-ctr).yx); a1=math.atan2(*(tb-ctr).yx)
        while a1-a0>PI: a1-=2*PI
        while a1-a0<-PI: a1+=2*PI
        for k in range(13): t=a0+(a1-a0)*k/12; pts.append((ctr.x+r*math.cos(t),ctr.y+r*math.sin(t)))
    slab(pts,.30,.07,white,R,(0,-.50,0),'play',8)
    R.rotation_euler=(math.radians(10),math.radians(-9),math.radians(-30)); return 1.0

def siri():
    import numpy as np
    R=empty(); n=1024; ax=np.linspace(-1,1,n); X,Z=np.meshgrid(ax,ax); rr=np.sqrt(X*X+Z*Z)
    lin=lambda h: np.array(hexc(h)[:3])
    img=np.zeros((n,n,3)); t=np.clip((Z+1)/2,0,1)[...,None]
    img+=lin('#1a0f6e')*(1-t)+lin('#3a1fd0')*t                      # deep body
    img+=np.exp(-((X+.45)**2+(Z-.5)**2)/.30)[...,None]*lin('#1c8dff')*.9
    img+=np.exp(-((X-.55)**2+(Z+.45)**2)/.28)[...,None]*lin('#ff2a86')*1.0
    img+=np.exp(-((X+.55)**2+(Z+.5)**2)/.16)[...,None]*lin('#00d6c8')*.55
    env=np.clip(1-(X/1.0)**2,0,1)
    for col,A,f,ph,w,k in(('#19d3ff',.34,2.3,.2,.15,1.0),('#ff4fa8',.36,2.1,2.5,.15,1.0),('#8d5bff',.24,2.9,4.2,.13,.8),('#ffffff',.14,2.4,1.2,.085,1.25)):
        c=A*env*np.sin(f*X+ph); ww=w*(.25+.75*env); img+=(np.exp(-((Z-c)/ww)**2)*env**.6)[...,None]*lin(col)*k
    px=np.ones((n,n,4),dtype=np.float32); px[...,:3]=img
    im=bpy.data.images.new('siri',n,n,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(px.ravel()); im.update()
    m=mat('orb','#ffffff',.12,0,1); nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links.new; N=nt.nodes.new
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); cb=N('ShaderNodeCombineXYZ'); L(tc.outputs['Object'],sp.inputs[0])
    for src,dst in(('X',0),('Z',1)):
        ma=N('ShaderNodeMath'); ma.operation='MULTIPLY_ADD'; ma.inputs[1].default_value=.5; ma.inputs[2].default_value=.5; L(sp.outputs[src],ma.inputs[0]); L(ma.outputs[0],cb.inputs[dst])
    tx=N('ShaderNodeTexImage'); tx.image=im; tx.extension='EXTEND'; L(cb.outputs[0],tx.inputs[0])
    b.inputs['Base Color'].default_value=(.01,.01,.03,1); L(tx.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.95
    b.inputs['Coat Roughness'].default_value=.12
    o=sphere(1,m,R); R.rotation_euler=(math.radians(-13),math.radians(-18),0); return 1.0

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
    sc.render.filepath=os.path.abspath(f'hero-objects-out/{name}.png'); bpy.ops.render.render(write_still=True)
args=sys.argv[1:]; size=int(args[0]); smp=int(args[1])
for n in args[2:] or ['vinyl','airpods','coffee','radio','video','siri']: go(n,size,smp); print('done',n,flush=True)
