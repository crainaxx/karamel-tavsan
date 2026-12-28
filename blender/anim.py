from rabbit import *
def rot(p,c,ax,ang):
    ax=nrm(A(ax)); c=A(c); q=p-c; ang=np.broadcast_to(ang,len(p))[:,None]
    return c+q*np.cos(ang)+np.cross(ax,q)*np.sin(ang)+ax*(q@ax)[:,None]*(1-np.cos(ang))
Y_=(0,1,0);X_=(1,0,0);Z_=(0,0,1)
NOSE=A(H(1.075,0,1.105)); MOUTH=A(H(1.03,0,1.035)); PIV=(.38,0,.82)
def deform(p,g,kind,ear=None,u=None,t=None):
    P0=p; hd=np.ones(len(p)) if kind=='head' else ss(-.12,.42,(p-A(.36,0,.80))@nrm(A(.62,0,.78)))
    if ear:
        w=ss(0,.75,u); b=EARS[ear][0][0]; k='up' if ear=='up' else 'lop'
        p=rot(p,b,Y_,-g[k+'_back']*w); p=rot(p,b,X_,g[k+'_side']*w)
    dn=np.linalg.norm(P0-NOSE,axis=1); wn=ss(.17,.03,dn)*(0 if ear else 1)
    p=p+wn[:,None]*A(.006,0,.022)*g['nose']
    if not ear:
        wj=ss(.24,.05,np.linalg.norm((P0-(MOUTH-A(.05,0,.05)))*A(1,.9,1),axis=1))*ss(MOUTH[2]+.05,MOUTH[2]-.03,P0[:,2])
        p=p+wj[:,None]*(A(-.01,0,-.045)*g['jaw']+A(0,.03,0)*g['jawy'])
    # breathing
    bw=(1-hd)*ss(.1,.5,P0[:,2]); q=(P0-A(-.2,0,.55)); p=p+(bw*g['breath']*.022)[:,None]*q
    # head
    p=rot(p,PIV,Y_,-g['pitch']*hd); p=rot(p,PIV,Z_,g['yaw']*hd); p=rot(p,PIV,X_,g['roll']*hd); p=p+hd[:,None]*A(g['hx'],0,g['hz'])
    if kind!='head':
        ay=np.abs(P0[:,1]); x,z=P0[:,0],P0[:,2]
        wf=ss(.50,.18,z)*ss(.26,.42,x)*(1-ss(.29,.35,ay)); p=rot(p,(.48,0,.46),Y_,g['tuck']*wf)
        wh=ss(.29,.36,ay)*ss(.30,.12,z)*ss(-.35,-.1,x); p=rot(p,(-.15,0,.12),Y_,g['toe']*wh); p=p+wh[:,None]*A(-.10,0,-.04)*g['toe']
    s=g['sq']; k=1/math.sqrt(s); p=(p-A(-.05,0,0))*A(k,k,s)+A(-.05,0,0)
    p=rot(p,(-.15,0,.45),Y_,-g['bpitch']); p=p+A(0,0,g['z'])
    if g['turn'] or g['fwd']: p=rot(p,(-.02,0,0),Z_,-g['turn']*math.radians(38))+g['fwd']*A(math.cos(math.radians(38)),-math.sin(math.radians(38)),0)*.55
    if t is not None: p=p+(t*t)[:,None]*A(0,0,-g['vz']*(.016 if kind=='body' else .004))*(1-.8*hd)[:,None]
    return p
ZERO=dict(up_back=0,up_side=0,lop_back=0,lop_side=0,nose=0,jaw=0,jawy=0,breath=0,pitch=0,yaw=0,roll=0,hx=0,hz=0,tuck=0,toe=0,sq=1,bpitch=0,z=0,vz=0,blink=0,carrot=None,turn=0,fwd=0)
CARROT=[]
def make_carrot():
    CARROT.clear(); n0=len(REG); L=.46; nu,nv=60,40; v=[];f=[]; r=np.random.default_rng(2)
    ring=r.normal(0,1,nu)
    for i in range(nu):
        x=i/(nu-1); R=.092*(x**.55)*(1-.55*ss(.9,1,x))+.003; R*=1+.018*ring[i]
        for j in range(nv): a=2*math.pi*j/nv; v.append((x*L,R*math.cos(a)*(1+.03*math.sin(3*a+x*4)),R*math.sin(a)))
    for i in range(nu-1):
        for j in range(nv): f.append((i*nv+j,i*nv+(j+1)%nv,(i+1)*nv+(j+1)%nv,(i+1)*nv+j))
    f.append(tuple(range((nu-1)*nv,nu*nv)))
    mesh('carrot',v,f,simple('carrot',(.80,.13,.006),.42,.05))
    pts=[];col=[];t=np.linspace(0,1,K)[:,None]
    for i in range(9):
        a=r.uniform(0,6.28); d=nrm(A(1,.42*math.cos(a),.42*math.sin(a))); LL=r.uniform(.17,.27); st=A(L-.01,.02*math.cos(a),.02*math.sin(a))+d*LL*t+A(0,0,-.05)*t*t
        pts.append(st); col.append((.10,.30,.03))
        for k in range(26):
            q=r.uniform(.25,1); b=A(L-.01,.02*math.cos(a),.02*math.sin(a))+d*LL*q; dd=nrm(d*.6+r.normal(size=3)*.6); pts.append(b+dd*r.uniform(.03,.065)*t); col.append(A(.07,.24,.02)*r.uniform(.7,1.5))
    rad=np.where(np.arange(len(pts))%27==0,.008,.0065)
    hairs('leaf',np.array(pts),np.array(col),rad,simple('leafm',(.08,.26,.03),.5))
    for e in REG[n0:]: CARROT.append(e)
    del REG[n0:]
def setpts(e,p):
    d=e['ob'].data
    if e['t'] is None and isinstance(d,bpy.types.Mesh): d.vertices.foreach_set('co',p.reshape(-1).astype('f')); d.update()
    else: d.attributes['position'].data.foreach_set('vector',p.reshape(-1).astype('f')); d.update_tag()
def pose(**kw):
    g=dict(ZERO,**kw)
    for e in REG:
        p=e['rest']; n=e['name']
        if 'lid' in e: p=e['lid'](g['blink'])
        kind='body' if n in('body','fur_body') else 'head'
        setpts(e,deform(p,g,kind,e.get('ear'),e.get('u'),e['t'] if n!='whiskers' else None))
    c=g['carrot']
    for e in CARROT:
        e['ob'].hide_render=c is None
        if c is None: continue
        p=e['rest']
        if c[0]=='air': # position of centre, spin
            q=rot(p-A(.23,0,0),(0,0,0),Y_,c[2]); q=rot(q,(0,0,0),Z_,-.35)+A(c[1])
        else: # held: c[1] = how far it is inside
            q=p-A(c[1],0,0); q=rot(q,(0,0,0),Y_,.22+c[2]); q=rot(q,(0,0,0),Z_,-.30)+MOUTH+A(-.02,0,.015)
            q=deform(q,dict(g,jaw=0,jawy=0,nose=0),'head')
        setpts(e,q)
# ------- clips (24 fps), all start and end in the neutral pose
FPS=24
bump=lambda x,a,b:float(np.sin(np.pi*np.clip((x-a)/(b-a),0,1))**2)
S=lambda a,b,x:float(ss(a,b,x))
def twitch(f): # nose wiggle bursts
    return .5+.5*math.sin(2*math.pi*f/6)
def idle(f,n=96):
    x=f/n; return dict(breath=math.sin(2*math.pi*3*x),nose=twitch(f)*(.35+.65*bump(x,.05,.45)+.4*bump(x,.55,.95)),blink=max(bump(f,58,66),0),
        pitch=.015*math.sin(2*math.pi*x),yaw=.02*math.sin(2*math.pi*x),up_back=.025*math.sin(2*math.pi*x*2))
def look(f,n=84):
    e=S(4,16,f)*(1-S(56,74,f)); tw=bump(f,20,27)+.8*bump(f,28,35)+bump(f,48,55)
    return dict(breath=math.sin(2*math.pi*3*f/n),nose=twitch(f)*(.4+.6*e),yaw=-.34*e,roll=.10*e,pitch=.05*e,up_back=-.10*e+.30*tw,up_side=.14*tw,lop_side=-.10*bump(f,30,42),blink=bump(f,10,18)+bump(f,58,66))
def jump(f,n=34):
    cr=S(0,5,f)*(1-S(5,8,f)); x=np.clip((f-7)/13,0,1); air=1.0 if 0<x<1 else 0
    z=.62*4*x*(1-x); vz=(1-2*x)*air*2.2; st=bump(f,5.5,11)
    ld=bump(f,19.5,27) if f>=19.5 else 0; rb=bump(f,25,34)
    lag=math.sin(math.pi*np.clip((f-7)/14,0,1)*1)*(1-2*np.clip((f-9)/14,0,1))
    return dict(sq=1-.17*cr+.10*st-.15*ld+.03*rb,z=float(z),vz=float(vz),bpitch=.20*bump(f,5,15)-.17*bump(f,13,21),pitch=-.12*cr+.10*bump(f,7,16)-.14*ld,
        tuck=.95*S(7,11,f)*(1-S(16,20,f)),toe=.75*S(7,10,f)*(1-S(15,20,f)),up_back=.45*lag-.20*bump(f,20,27)+.1*rb,up_side=.05*lag,
        lop_side=-.75*bump(f,11,23)-.12*bump(f,25,33),lop_back=.15*lag,blink=.9*bump(f,18,27),nose=twitch(f)*S(24,34,f)*.35,breath=0)
def eat(f,n=140):
    up=S(0,8,f)*(1-S(12,19,f)); g=dict(breath=math.sin(2*math.pi*4*f/n),pitch=.26*up-.13*bump(f,14,24),hz=-.03*bump(f,14,22),up_back=.22*up,blink=bump(f,15,22)+bump(f,70,78)+bump(f,122,130))
    c=None
    if 3<=f<14:
        t=(f-3)/11; m=MOUTH+A(.27,-.09,.17); c=('air',(m[0],m[1],m[2]+2.05*(1-t*t)),.2+2*math.pi*(1-t))
    ch=S(20,25,f)*(1-S(128,138,f)); ph=2*math.pi*(f-20)/7
    if 14<=f<112:
        ins=.02+.70*np.clip((f-22)/88,0,1)+.012*math.sin(ph)*ch; c=('held',float(ins),.10*math.sin(ph)*ch)
    g.update(jaw=ch*(.5-.5*math.cos(ph))+bump(f,11,17),jawy=ch*.8*math.sin(ph/1),nose=twitch(f)*.6*ch+.35*twitch(f)*(1-ch),carrot=c,up_side=.03*math.sin(ph)*ch,lop_side=-.05*math.sin(ph)*ch)
    g['pitch']+=.02*math.sin(ph)*ch-.05*S(24,40,f)*(1-S(112,136,f)); return g
def front(f,n=120): # facing the viewer
    x=f/n; tl=S(40,52,f)*(1-S(84,98,f)); tw=bump(f,58,66)+.7*bump(f,68,75)
    return dict(turn=1,fwd=1,breath=math.sin(2*math.pi*4*x),nose=twitch(f)*(.4+.5*bump(x,.02,.4)+.5*bump(x,.5,.95)),blink=bump(f,18,26)+bump(f,28,35)+bump(f,100,108),
        roll=.17*tl,pitch=.03*tl,up_side=.22*tw,up_back=.03*math.sin(2*math.pi*2*x),lop_side=-.08*tw)
def toFront(f,n=22): # two small hops round to the viewer (played backwards to return)
    u=0;z=0;vz=0;sq=1;tuck=0
    for a,b in((2,10),(12,20)):
        x=np.clip((f-a)/(b-a),0,1); u+=.5*float(ss(0,1,x)); z+=.15*4*x*(1-x); sq+=.06*bump(f,a-1,a+4)-.07*bump(f,b-2,b+2)
        tuck+=.45*math.sin(math.pi*x)
    return dict(turn=u,fwd=u,z=float(z),sq=float(sq),tuck=tuck,toe=.35*tuck,up_back=.5*float(z)/.15*.3,lop_side=-1.2*float(z),nose=.2,yaw=-.22*bump(f,0,14),blink=.8*bump(f,3,10))
def jumpBack(f,n=34):
    g=jump(f); g['turn']=g['fwd']=1-S(8,20,f); return g
CLIPS=dict(front=(front,120),toFront=(toFront,22),jumpBack=(jumpBack,34),idle=(idle,96),look=(look,84),jump=(jump,34),eat=(eat,140))
def setup(samples=32,dev='CPU',res=640,nb=380000):
    build(nb=nb); make_carrot(); stage(res=(res,res),samples=samples,dev=dev,ortho=3.37,look=(-.02,-.06,1.27))
def frame(clip,f,path):
    pose(**CLIPS[clip][0](f)); bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)
