import bpy, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
rng=np.random.default_rng(3)
A=lambda *a:np.array(a[0] if len(a)==1 and np.ndim(a[0])==1 else a,float)
nrm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
HC=A(.62,0,1.02); HS=1.33
H=lambda x,y,z:tuple(HC+HS*(A(x,y,z)-A(.62,0,1.02)))
# --- body as blended ellipsoids: centre, radii, blend, pitch
E=[((-.30,0,.62),(.60,.56,.61),.12,0),((.20,0,.62),(.46,.42,.52),.2,0),((.46,0,.86),(.36,.32,.36),.2,0)]
E+=[(H(.74,0,1.19),tuple(HS*A(.285,.265,.255)),.10,0),(H(.90,0,1.10),tuple(HS*A(.175,.165,.155)),.12,0)]
for s in(1,-1):
    E+=[(H(.84,.125*s,1.075),tuple(HS*A(.17,.125,.135)),.09,0),(H(1.005,.052*s,1.068),tuple(HS*A(.083,.075,.066)),.05,0)]
    E+=[((-.20,.42*s,.40),(.42,.20,.38),.10,0),((.16,.44*s,.09),(.34,.125,.09),.06,0)]
    E+=[((.50,.18*s,.34),(.135,.125,.34),.09,0),((.60,.18*s,.08),(.17,.115,.08),.05,0)]
E+=[((-.90,0,.48),(.15,.15,.17),.05,0)]
def sdf(p):
    d=None
    for c,r,k,_ in E:
        q=p-A(*c); r=A(*r)
        k0=np.linalg.norm(q/r,axis=-1); k1=np.linalg.norm(q/(r*r),axis=-1)
        e=k0*(k0-1)/np.maximum(k1,1e-6)
        if d is None: d=e
        else:
            h=np.clip(.5+.5*(d-e)/k,0,1); d=d*(1-h)+e*h-k*h*(1-h)
    return d
def grad(p,e=.004):
    return nrm(np.stack([sdf(p+e*np.eye(3)[i])-sdf(p-e*np.eye(3)[i]) for i in range(3)],-1))
def project(p,n=8):
    for _ in range(n): p=p-.8*sdf(p)[:,None]*grad(p)
    return p
REG=[]
def reset():
    REG.clear()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
def link(name,data):
    o=bpy.data.objects.new(name,data); bpy.context.scene.collection.objects.link(o); return o
def mesh(name,v,f,mat=None,smooth=True):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(x) for x in v],[],[tuple(int(i) for i in q) for q in f]); m.update()
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if mat: m.materials.append(mat)
    o=link(name,m); REG.append(dict(ob=o,name=name,rest=np.array(v,float),t=None)); return o
def sphere(c,r,n=32,rot=None):
    v=[];f=[]
    for i in range(n+1):
        for j in range(n):
            a=math.pi*i/n;b=2*math.pi*j/n
            v.append((math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)))
    for i in range(n):
        for j in range(n): f.append((i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n))
    v=A(*v)*A(*np.broadcast_to(r,3))
    if rot is not None: v=v@rot.T
    return v+A(*c),f
def body_mesh():
    vs=[];fs=[];o=0
    for c,r,k,_ in E:
        v,f=sphere(c,r,24); vs.append(v); fs+=[tuple(i+o for i in q) for q in f]; o+=len(v)
    ob=mesh('tmp',np.concatenate(vs),fs)
    md=ob.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.028
    dg=bpy.context.evaluated_depsgraph_get(); me=ob.evaluated_get(dg).to_mesh()
    v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)
    f=[tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(ob,do_unlink=True); REG.pop()
    return project(v),f
# --- ears
def bez(P,u):
    P=A(*P);u=u[:,None]; return (1-u)**3*P[0]+3*(1-u)**2*u*P[1]+3*(1-u)*u*u*P[2]+u**3*P[3]
EARS={ # control points, front vector start/end, width
 'up':([H(.68,.10,1.27),H(.63,.17,1.54),H(.58,.24,1.68),H(.60,.31,1.83)],(.85,-.10,.1),(.88,-.25,-.1),.165*HS),
 'lop':([H(.70,-.08,1.24),H(.66,-.24,1.62),H(.74,-.45,1.42),H(.77,-.385,.97)],(.9,-.2,.1),(.40,.88,0),.160*HS)}
def ear(key,nu=60,nv=24,th=.016):
    P,f0,f1,W=EARS[key]; u=np.linspace(0,1,nu); c=bez(P,u)
    T=nrm(np.gradient(c,axis=0)); e=ss(.2,.75,u)[:,None]
    F=(1-e)*A(*f0)+e*A(*f1); F=nrm(F-(F*T).sum(-1,keepdims=True)*T); S=np.cross(T,F)
    w=W*(.50+.50*ss(0,.42,u))*np.sqrt(np.clip(1-np.clip((u-.45)/.55,0,1)**2.3,0,1))+.004
    tm=np.radians(115*(1-ss(0,.5,u))+48*ss(0,.5,u))
    v=np.linspace(-1,1,nv); outs=[]
    for off in(0,-th):
        th_=tm[:,None]*v[None]; R=(w/np.sin(np.minimum(tm,np.pi/2)))[:,None]*(1)
        R=R+off
        outs.append(c[:,None]+S[:,None]*(R*np.sin(th_))[...,None]+F[:,None]*((w/np.sin(np.minimum(tm,np.pi/2)))[:,None]*1-R*np.cos(th_))[...,None])
    V=np.concatenate([outs[0].reshape(-1,3),outs[1].reshape(-1,3)]); n=nu*nv; f=[];side=[]
    for i in range(nu-1):
        for j in range(nv-1):
            a=i*nv+j; f.append((a,a+1,a+nv+1,a+nv)); side.append(0); f.append((n+a,n+a+nv,n+a+nv+1,n+a+1)); side.append(1)
        for a,b in((i*nv,0),(i*nv+nv-1,1)): f.append((a,a+nv,n+a+nv,n+a) if b==0 else (a,n+a,n+a+nv,a+nv)); side.append(2)
    U=np.tile(np.repeat(u,nv),2); VV=np.tile(np.tile(v,nu),2)
    N=np.concatenate([(outs[0]-outs[1]).reshape(-1,3),(outs[1]-outs[0]).reshape(-1,3)]); 
    TT=np.tile(np.repeat(T,nv,0),(2,1))
    return V,f,np.array(side),U,VV,nrm(N),TT
# --- materials
def mat(name): 
    m=bpy.data.materials.new(name); m.use_nodes=True; return m,m.node_tree
def simple(name,col,rough=.5,sss=0,coat=0,spec=.5):
    m,t=mat(name); b=t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.05
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.03; b.inputs['Specular IOR Level'].default_value=spec
    return m
def skinmat():
    m,t=mat('skin'); b=t.nodes['Principled BSDF']; a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='col'
    t.links.new(a.outputs['Color'],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.8; b.inputs['Specular IOR Level'].default_value=.1
    return m
def furmat():
    m,t=mat('fur'); n=t.nodes; b=n['Principled BSDF']; o=n['Material Output']; n.remove(b)
    h=n.new('ShaderNodeBsdfHairPrincipled'); h.parametrization='COLOR'
    a=n.new('ShaderNodeAttribute'); a.attribute_name='col'; t.links.new(a.outputs['Color'],h.inputs['Color'])
    h.inputs['Roughness'].default_value=.42; h.inputs['Radial Roughness'].default_value=.55; h.inputs['Coat'].default_value=.0
    if 'Random Roughness' in h.inputs: h.inputs['Random Roughness'].default_value=.3
    t.links.new(h.outputs[0],o.inputs['Surface']); return m
# --- colour (linear)
CAR=A(.36,.118,.028); DEEP=A(.20,.055,.013); CREAM=A(.72,.46,.24); WHITE=A(.93,.84,.70)
def mix(a,b,t): t=np.asarray(t)[...,None]; return a*(1-t)+b*t
def noise(p,s,seed=0):
    r=np.random.default_rng(seed); o=0
    for i in range(6):
        k=r.normal(size=3)*s; o=o+np.sin(p@k+r.uniform(0,6.28))
    return o/3.5
EYE=[]
def eyes():
    EYE.clear()
    for s in(1,-1):
        p=project(A(H(.935,.33*s,1.19))[None],20)[0]; n=grad(p[None])[0]
        EYE.append((p-n*.054,n,.090))
def regions(p,n):
    ed=np.min([np.linalg.norm((p-c)*A(1,1,1.12),axis=-1) for c,_,_ in EYE],0)
    nose=A(H(1.075,0,1.105)); nd=np.linalg.norm((p-nose)*A(1,1.1,1.3),axis=-1)
    head=ss(.50,.75,p[:,0]+.55*(p[:,2]-1.0))*ss(.80,.95,p[:,2])
    return ed,nd,head
def bodycol(p,n):
    ed,nd,head=regions(p,n)
    c=mix(CAR,DEEP,ss(.1,1,n[:,2])*.35*(1-head)+.15*noise(p,5,1).clip(0,1))
    under=ss(.15,-.55,n[:,2])*(1-head*.4); c=mix(c,CREAM,under*.7)
    chest=ss(.35,.95,n[:,0])*ss(.95,.6,p[:,2])*(1-head); c=mix(c,CREAM,chest*.35)
    c=mix(c,CREAM,ss(.17,.10,ed)*.65)
    mz=ss(.27,.10,nd)*ss(H(0,0,1.15)[2],H(0,0,1.03)[2],p[:,2]); c=mix(c,WHITE,mz*.8)
    c=mix(c,CREAM,ss(.24,.10,p[:,2])*.75)
    tail=ss(-.83,-.95,p[:,0]); c=mix(c,WHITE,tail*ss(.4,-.2,n[:,2])*.9)
    return c
def flow(p,n):
    ed,nd,head=regions(p,n)
    f=np.tile(A(-1,0,-.28),(len(p),1))
    legs=ss(.45,.2,p[:,2])*ss(.3,.45,p[:,0]); f=f*(1-legs)[:,None]+legs[:,None]*A(.15,0,-1)
    feet=ss(.2,.1,p[:,2]); f=f*(1-feet)[:,None]+feet[:,None]*A(1,0,-.25)
    ch=ss(.3,.8,n[:,0])*(1-head)*(1-legs); f=f*(1-ch)[:,None]+ch[:,None]*A(-.15,0,-1)
    # face: away from nose
    r=nrm(p-A(H(1.12,0,1.10))); f=f*(1-head)[:,None]+head[:,None]*r
    f=f+.35*np.stack([noise(p,4,s) for s in(2,3,4)],-1)*(1-.7*head)[:,None]
    return nrm(f-(f*n).sum(-1,keepdims=True)*n)
def length(p,n):
    ed,nd,head=regions(p,n)
    L=.19*(1-head)+.08*head
    L=L*(1-.6*ss(.28,.12,p[:,2])); L=L+.05*ss(.3,.9,n[:,0])*(1-head)*ss(.5,.7,p[:,2])
    L=np.where(p[:,0]<-.83,.17,L)
    L=L*(.28+.72*ss(.05,.32,nd))*(.30+.70*ss(.08,.20,ed))
    return L
def closing(P,c,x,y,z,r,k,cl):
    # rotate lid points toward the lid seam around the eye's horizontal axis
    if cl<=0: return np.zeros_like(P)
    q=P-c; X=q@x; Yy=q@y; Z=q@z; ph=np.arctan2(Yy,Z); seam=-.16
    w=(1-ss(0,.45,k))*cl; hw=np.sqrt(np.clip(1-(X/(r*.98))**2,0,1)); w=w*ss(0,.25,hw)
    n=ph+(seam-ph)*w; R_=np.hypot(Yy,Z)*(1+.05*w)
    return (R_*np.sin(n)-Yy)[:,None]*y+(R_*np.cos(n)-Z)[:,None]*z
def sample(V,f,n):
    F=np.array([(q[0],q[1],q[2]) for q in f]+[(q[0],q[2],q[3]) for q in f if len(q)==4]); idx=np.concatenate([np.arange(len(f)),[i for i,q in enumerate(f) if len(q)==4]]).astype(int)
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    t=rng.choice(len(F),n,p=ar/ar.sum()); r1=np.sqrt(rng.random(n));r2=rng.random(n)
    W=np.stack([1-r1,r1*(1-r2),r1*r2],1); return F[t],W,idx[t]
K=6
def strands(p,n,fl,L,lift,clump=.35,seed=5):
    m=len(p); r=np.random.default_rng(seed)
    d=nrm(n*lift[:,None]+fl+r.normal(size=(m,3))*.16+.25*np.stack([noise(p,22,s) for s in(7,8,9)],-1)*.6)
    L=L*r.uniform(.65,1.12,m); t=np.linspace(0,1,K)[None,:,None]
    root=p-n*.006; bend=fl*.35-n*.22*lift[:,None]+A(0,0,-.06)
    return root[:,None]+L[:,None,None]*(d[:,None]*t+bend[:,None]*t*t)
def hairs(name,pts,col,rad,m):
    n=len(pts); c=bpy.data.hair_curves.new(name); c.add_curves([K]*n)
    c.attributes['position'].data.foreach_set('vector',pts.reshape(-1).astype('f'))
    t=np.linspace(0,1,K); ra=(rad[:,None]*(1-.85*t**1.6)[None]).reshape(-1)
    (c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT')).data.foreach_set('value',ra.astype('f'))
    a=c.attributes.new('col','FLOAT_COLOR','CURVE'); a.data.foreach_set('color',np.concatenate([col.clip(.01,.97),np.ones((n,1))],1).reshape(-1).astype('f'))
    c.materials.append(m); o=link(name,c); REG.append(dict(ob=o,name=name,rest=pts.reshape(-1,3).copy(),t=np.tile(t,n))); return o
def setcol(ob,c):
    a=ob.data.attributes.new('col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.concatenate([c,np.ones((len(c),1))],1).reshape(-1).astype('f'))
def build(nb=380000,ne=30000):
    reset(); eyes(); fur=furmat(); sk=skinmat()
    V,f=body_mesh(); ob=mesh('body',V,f,sk); N=grad(V); setcol(ob,bodycol(V,N)*.55)
    F,W,_=sample(V,f,nb*2); p=project((V[F]*W[...,None]).sum(1),2); n=grad(p); ed,nd,head=regions(p,n)
    hd=np.random.default_rng(1).random(len(p)); keep=(ed>.080)&(nd>.045)&(hd<.5+.5*head)&(p[:,2]>.012); p,n=p[keep],n[keep]
    head=head[keep]; r=np.random.default_rng(2); c=bodycol(p,n)*r.normal(1,.13,(len(p),1)); tick=(r.random(len(p))<.10)&(n[:,2]>-.1)&(head<.5); c[tick]*=.45
    lift=.34-.12*head; lift=np.where(p[:,0]<-.83,1.2,lift)
    hairs('fur_body',strands(p,n,flow(p,n),length(p,n),lift),c,np.where(head>.5,.0015,.0018),fur)
    for key in EARS:
        V,f,side,U,VV,N,T=ear(key); o=mesh('ear_'+key,V,f,simple('ear_'+key,(.72,.36,.27),.6,.35)); REG[-1].update(ear=key,u=U)
        F,W,fi=sample(V,f,ne); g=lambda a:(a[F]*(W[...,None] if a.ndim>1 else W)).sum(1)
        p,n,t,u,v=g(V),nrm(g(N)),nrm(g(T)),g(U),np.abs(g(VV)); sd=side[fi]; r=np.random.default_rng(4)
        inn=sd==1; keep=~inn|(r.random(ne)<.10+.75*ss(.62,1,v)+.4*ss(.25,0,u)); 
        p,n,t,u,v,inn=[a[keep] for a in(p,n,t,u,v,inn)]
        col=mix(np.tile(CAR,(len(p),1)),DEEP,.25+.45*ss(.7,1,u)); col[inn]=mix(np.tile(CREAM,(inn.sum(),1)),CAR,.25)
        col=mix(col,CREAM,ss(.9,1,v)*.5)*r.normal(1,.12,(len(p),1))
        L=(.058+.05*ss(.25,0,u))*np.where(inn,.8,1); hairs('fur_'+key,strands(p,n,t,L,np.full(len(p),.28)),col,np.full(len(p),.0019),fur); REG[-1].update(ear=key,u=np.repeat(u,K))
    em=simple('eye',(.012,.005,.003),.06,0,1,.6); lid=simple('lid',(.045,.018,.012),.45)
    for i,(c,n,r) in enumerate(EYE):
        v,f=sphere(c,r,40); mesh(f'eye{i}',v,f,em)
        # almond lids: a shell just over the eyeball, open in the middle
        z=n; fw=A(1,0,-.16); x=nrm(fw-(fw@z)*z); y=np.cross(z,x); y=y if y[2]>0 else -y
        a=96;b=18; q=np.linspace(0,2*math.pi,a,endpoint=False); X=np.cos(q);Y=np.sin(q)
        ha,hu,hl=.88,.52,.40; hh=np.where(Y>0,hu,hl)
        rr=1/((np.abs(X)/ha)**1.35+(np.abs(Y)/hh)**1.35)**(1/1.35); p0=np.arcsin(rr.clip(0,.97))
        k=np.linspace(0,1,b)[None]; ph=p0[:,None]*(1-k)+1.9*k; R_=r*(1.035+.05*np.sin(np.pi*np.clip(k*4,0,1))*0+.075*ss(0,.25,k)-.02*k); R_=np.where(k==0,r*.99,R_)
        V=c+(R_*np.sin(ph)*X[:,None])[...,None]*x+(R_*np.sin(ph)*Y[:,None])[...,None]*y+(R_*np.cos(ph))[...,None]*z
        N=nrm(V-c); f=[(j*b+m,((j+1)%a)*b+m,((j+1)%a)*b+m+1,j*b+m+1) for j in range(a) for m in range(b-1)]
        V=V.reshape(-1,3);N=N.reshape(-1,3); KK=np.tile(k[0],a); o=mesh(f'lid{i}',V,f,sk)
        setcol(o,mix(np.tile(A(.03,.012,.008),(len(V),1)),CAR*.6,ss(.10,.28,KK)))
        REG[-1]['lid']=lambda cl,V=V,x=x,y=y,z=z,c=c,r=r,Y=Y,KK=KK: V+closing(V,c,x,y,z,r,KK,cl)
        F,W,_=sample(V,f,9000); p=(V[F]*W[...,None]).sum(1); hn=nrm((N[F]*W[...,None]).sum(1)); kk=(KK[F]*W).sum(1)
        kp=(kk>.10)&(kk<.75); p,hn,kk=p[kp],hn[kp],kk[kp]; e=p-c; rad=e-(e@z)[:,None]*z; fl=nrm(nrm(rad)+A(-.7,0,-.1)); fl=nrm(fl-(fl*hn).sum(-1,keepdims=True)*hn)
        lc=mix(np.tile(CREAM,(len(p),1)),CAR,.45+.35*ss(-.2,.6,(e@y)/r))*np.random.default_rng(3).normal(1,.1,(len(p),1))
        hairs(f'fur_lid{i}',strands(p,hn,fl,.022+.045*ss(.1,.5,kk),np.full(len(p),.22)),lc,np.full(len(p),.0015),fur); REG[-1]['lid']=lambda cl,P=REG[-1]['rest'],kk=np.repeat(kk,K),x=x,y=y,z=z,c=c,r=r: P+closing(P,c,x,y,z,r,kk,cl)
    nm=simple('nose',(.62,.25,.20),.38,.3); c=project(A(H(1.15,0,1.105))[None],20)[0]
    v,f=sphere((0,0,0),1,24); v=v*A(.030,.050,.034); v[:,1]*=(.45+.55*ss(-.034,.02,v[:,2])); v[:,0]-=v[:,2]*.35; mesh('nose',v+c-A(.004,0,0),f,nm)
    r=np.random.default_rng(8); ws=[]
    for s in(1,-1):
        for i in range(13):
            q=project(A(H(1.02+r.uniform(-.04,.03),.10*s,1.075+r.uniform(-.035,.035)))[None],10)[0]
            d=nrm(A(r.uniform(-.25,.45),s,r.uniform(-.28,.3))); L=r.uniform(.28,.5); t=np.linspace(0,1,K)[:,None]
            ws.append(q+d*L*t+A(-.10,0,-.10)*L*t*t*1.5)
    hairs('whiskers',np.array(ws),np.full((26,3),.85),np.full(26,.0026),fur)
def stage(res=(512,560),samples=48,az=-38,el=9,ortho=2.9,look=(-.02,-.06,1.12),dev='CPU'):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device=dev; s.cycles.samples=samples; s.cycles.use_denoising=True
    s.cycles.max_bounces=10; s.cycles.transparent_max_bounces=8
    s.render.film_transparent=True; s.render.resolution_x,s.render.resolution_y=res; s.render.resolution_percentage=100
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=.45
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    a,e=map(math.radians,(az,el)); d=Vector((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)))
    cam=link('cam',bpy.data.cameras.new('cam')); s.camera=cam; cam.data.lens=85
    cam.location=Vector(look)+d*(85/36*ortho*max(res[0]/res[0],1)); cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    right=Vector((-math.sin(a),math.cos(a),0))
    def area(n,loc,sz,pw,col):
        l=bpy.data.lights.new(n,'AREA'); l.size=sz; l.energy=pw; l.color=col; o=link(n,l); o.location=loc; o.rotation_euler=(Vector((0,0,.9))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    area('key',Vector((0,0,4.6))+d*3.2-right*2.6,1.8,330,(1,.95,.88)); area('fill',d*4.5+right*3.5+Vector((0,0,1.5)),4,90,(.85,.92,1))
    area('rim',-d*3.5+right*1.5+Vector((0,0,3)),1.8,150,(1,.93,.82))
    w=s.world or bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; bg=w.node_tree.nodes.get('Background'); bg.inputs[0].default_value=(.75,.82,.95,1); bg.inputs[1].default_value=.35
