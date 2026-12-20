"""Offline screening. Never derives or applies a calibration correction."""
from collections import defaultdict
from statistics import median
from trx import finite, PARAMS, RAM


def screen(events):
    state, bins, alerts, engage, estimates = {}, defaultdict(list), [], [], []
    zero = last = None
    platform = None
    for e in events:
        t,k = e['t'],e['topic']
        if last is not None and t < last:
            raise ValueError("Nonchronological logs")
        if zero is None:
            zero = t
        last = t
        if k=='carParams':
            platform=e.get('platform')
            if platform!=RAM:
                raise ValueError('Not Ram DT')
        if not e.get('valid'):
            state.pop(k,None)
            continue
        if k in PARAMS:
            estimates.append((t,e))
        if k=='carControl' and e['lateral'] and not state.get(k,{}).get('lateral'):
            engage.append(round(t-zero,2))
        if k=='selfdriveState' and e.get('offsetAlert') and not state.get(k,{}).get('offsetAlert'):
            alerts.append(round(t-zero,2))
        state[k]=e
        if k!='carState' or not e.get('can') or e.get('gear')!='drive':
            continue
        c=state.get('carControl',{})
        if not all(finite(e.get(f)) for f in ('angle','rate','speed')):
            continue
        if e['speed']<.1 and abs(e['rate'])<1:
            bins['stationary_unverified_center'].append(e['angle'])
        yaw=state.get('deviceMotion',{})
        if (e['speed']>=12 and abs(e['rate'])<2 and not e.get('blink') and
            yaw.get('reliable') and t-yaw['t']<=.2 and abs(yaw['yaw'])<.005 and
            c and t-c['t']<=.25):
            bins['low_yaw_lateral_on' if c['lateral'] else 'low_yaw_lateral_off'].append(e['angle'])
    def stats(xs):
        if not xs:
            return None
        m=median(xs)
        return dict(n=len(xs),median_deg=round(m,3),median_abs_deviation_deg=round(median(abs(x-m) for x in xs),3))
    averages=[e['average'] for _,e in estimates if finite(e.get('average'))]
    return dict(platform=platform,recorded_seconds=round(last-zero,2) if last is not None else 0,
                lateral_onsets_s=engage,offset_alert_onsets_s=alerts,
                average_first_last_deg=[averages[0],averages[-1]] if averages else None,
                average_flagged_samples=sum(e.get('offsetOK') is False for _,e in estimates),
                raw_angle={k:stats(v) for k,v in bins.items()},
                caution='Low yaw is a proxy. A parked wheel may be turned. No calibration inferred.')


if __name__=='__main__':
    from trx import route
    import json,sys
    print(json.dumps(screen(route(sys.argv[1:])),indent=2))
