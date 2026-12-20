"""Read-only TRX model identification. NumPy required. No calibration output."""
import argparse
import json
import math
import numpy as np

# 2023 Ram 1500 Specifications, p.14, Crew Cab TRX
FACTORY = dict(profile="RAM_1500_TRX_2023", wheelbase_m=3.6855, ratio=16.3,
               turns_lock_to_lock=3.1, curb_diameter_ft=48.3, tire="325/65R18")

def samples(events):
    motion = None
    for e in events:
        if e['topic']=='carParams' and e.get('platform')!='RAM_1500_5TH_GEN':
            raise ValueError('Expected Ram DT')
        if e['topic']=='deviceMotion':
            motion=e
        if e['topic']!='carState' or not e['valid'] or not e['can'] or e['gear']!='drive':
            continue
        if not motion or not motion['valid'] or not motion['reliable'] or not 0<=e['t']-motion['t']<=.15:
            continue
        row=(e['speed'],e['angle'],e['rate'],motion['yaw'],e['blink'])
        if all(math.isfinite(n) for n in row):
            yield row

def robust(x, a):
    if min(sum(x<-.5),sum(x>.5))<30:
        raise ValueError("Insufficient left/right curvature coverage")
    c=np.polyfit(x,a,1)
    for _ in range(7):
        residual=np.abs(a-np.polyval(c,x))
        c=np.polyfit(x,a,1,w=np.sqrt(np.minimum(1,2/np.maximum(.001,residual))))
    return c

def analyze(groups):
    parts=[np.array(list(samples(g)),dtype=float).reshape(-1,5) for g in groups]
    ids=np.repeat(np.arange(len(parts)),list(map(len,parts)))
    v,a,r,y,b=np.concatenate(parts).T
    def road(w):
        return -np.degrees(np.arctan(w*y/np.maximum(.01,v)))
    x=road(FACTORY['wheelbase_m'])
    m=(v>=4)&(v<10)&(abs(v*y)<2)&(abs(r)<10)&(abs(x)<8)&(b==0)
    slope,center=robust(x[m],a[m])
    out=dict(turn_rows=int(m.sum()),effective_ratio=slope,intercept_deg=center)
    loo=[]
    for i in np.unique(ids[m]):
        k=m&(ids!=i)
        try:
            loo.append(float(robust(x[k],a[k])[0]))
        except ValueError:
            continue
    out['leave_one_drive_out_ratios']=loo
    k=(v>=12)&(abs(y)<.005)&(abs(r)<2)&(b==0)
    out['straight_rows']=int(k.sum())
    if k.any():
        for name,w,s in [('generic',3.88,16.3),('factory',3.6855,16.3),('fit',3.6855,slope)]:
            out[name+'_median_residual_deg']=float(np.median(a[k]-road(w)[k]*s))
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drives',nargs='+',help='One JSON array of time-ordered decoded events per drive')
    args=parser.parse_args()
    def read(path):
        with open(path) as src:
            return json.load(src)
    print(json.dumps(analyze(read(p) for p in args.drives),indent=2))
