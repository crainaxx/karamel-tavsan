import sys,os,time; D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
import bpy,addon_utils; addon_utils.enable('cycles')
from anim import *
pr=bpy.context.preferences.addons['cycles'].preferences; dev='CPU'
try:
    pr.compute_device_type='METAL'; pr.get_devices()
    for d in pr.devices: d.use=d.type=='METAL'
    dev='GPU'
except Exception as e: print(e)
a=sys.argv[sys.argv.index('--')+1:]; O=os.path.join(D,'kareler'); os.makedirs(O,exist_ok=True)
log=open(os.path.join(D,'durum.txt'),'a'); say=lambda *x:(log.write(' '.join(map(str,x))+'\n'),log.flush())
say('start',dev,time.time())
try:
    setup(20,dev); s=bpy.context.scene; s.render.image_settings.color_depth='8'; s.cycles.denoiser='OPENIMAGEDENOISE'
    jobs=[(q.split(':')[0],int(q.split(':')[1])) for q in a] or [(c,f) for c in('idle','jump','toFront','front','eat','jumpBack','look') for f in range(0,CLIPS[c][1],2 if c in('idle','look','front') else 1)]
    for c,f in jobs:
        p=os.path.join(O,f'{c}_{f:03d}.png')
        if os.path.exists(p): continue
        t=time.time(); frame(c,f,p+'.tmp.png'); os.replace(p+'.tmp.png',p); say(c,f,round(time.time()-t,1))
    say('done',time.time())
except Exception as e:
    import traceback; say('ERR',traceback.format_exc())
