"""Offline comparison for known TRX drives. Print aggregate Markdown only."""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np
from steering_model import FACTORY, analyze
from trx import PARAMS, RAM, finite


def screen(events, age=.15):
    last = {}
    previous = -math.inf
    for e in events:
        t, topic = e['t'], e['topic']
        if not finite(t) or t < previous:
            raise ValueError('Expected ordered timestamps')
        previous = t
        if topic == 'carParams' and e.get('platform') != RAM:
            raise ValueError('Expected Ram DT')
        last['params' if topic in PARAMS else topic] = e
        if topic != 'carState' or not e['valid'] or not e['can'] or e['gear'] != 'drive':
            continue

        def recent(key, limit):
            item = last.get(key, {})
            return item if item.get('valid') and t-item['t'] <= limit else {}

        motion = recent('deviceMotion', age)
        yaw = motion.get('yaw')
        speed = e['speed']
        if not motion.get('reliable') or not all(map(finite, (yaw, speed, e['rate'], e['angle']))):
            continue
        if speed < 12 or abs(yaw) >= .005 or abs(e['rate']) >= 2 or e['blink']:
            continue
        assist = recent('carControl', .25).get('lateral')
        params = recent('params', .5)
        road = -math.degrees(math.atan(FACTORY['wheelbase_m']*yaw/speed))
        yield dict(t=t, assist=assist, angle=e['angle'], road=road,
                   residual=e['angle']-road*FACTORY['ratio'],
                   cell=(int(speed), np.sign(yaw), int((t-motion['t'])*20)),
                   average=params.get('average'), total=params.get('offset'),
                   avg_ok=params.get('offsetOK'), total_ok=params.get('totalOK'))


def matched(rows, minimum=1):
    cells = defaultdict(lambda: ([], []))
    for r in rows:
        if type(r['assist']) is bool:
            cells[r['cell']][int(r['assist'])].append(r['residual'])
    return [(median(off), median(on)) for off, on in cells.values() if min(len(off), len(on)) >= minimum]


def blocks(rows):
    groups = []
    for r in rows:
        t = r['t']
        if not groups or t-prev > .25 or t-start >= 10:
            groups.append([])
            start = t
        groups[-1].append(r['residual'])
        prev = t
    return [median(g) for g in groups]


def mid(values):
    clean = [x for x in values if x is not None and math.isfinite(x)]
    return f'{median(clean):.2f}' if clean else '—'


def report(paths):
    drives = [json.loads(p.read_text()) for p in paths]
    print('|Drive|Span s|Assist|Rows|Covered s|Raw°|Avg°|Total°|Avg false/known|Total false/known|TRX residual°|Blocks|Block P10–90°|≤75 ms rows / residual°|Held-out residual°|')
    print('|' + '---|'*15)
    comparisons = []
    for i, events in enumerate(drives):
        rows = list(screen(events))
        strict = list(screen(events, .075))
        try:
            gain = analyze(drives[:i]+drives[i+1:])['effective_ratio'] if len(drives)>1 else None
        except ValueError:
            gain = None
        for state in (False, True, None):
            sub = [r for r in rows if r['assist'] is state]
            if state is None and not sub:
                continue
            tight = [r['residual'] for r in strict if r['assist'] is state]
            b = blocks(sub)
            spread = '–'.join(f'{v:.2f}' for v in np.percentile(b,[10,90])) if len(b)>=3 else '—'
            duration = sum(y['t']-x['t'] for x,y in zip(sub,sub[1:]) if y['t']-x['t']<=.25)
            def flags(key):
                return f"{sum(r[key] is False for r in sub)}/{sum(type(r[key]) is bool for r in sub)}"
            print('', paths[i].stem, round(events[-1]['t']-events[0]['t'],1),
                  {True:'on',False:'off',None:'unknown'}[state], len(sub), round(duration,1),
                  *(mid(r[k] for r in sub) for k in ('angle','average','total')),
                  flags('avg_ok'), flags('total_ok'), mid(r['residual'] for r in sub),
                  len(b), spread, f'{len(tight)} / {mid(tight)}',
                  mid(r['angle']-gain*r['road'] for r in sub) if gain else '—', '', sep='|')
        pairs = matched(rows)
        dense = matched(rows, 5)
        comparisons.append((paths[i].stem,len(pairs),mid(a for a,b in pairs),
                            mid(b for a,b in pairs),mid(b-a for a,b in pairs),
                            len(dense),mid(b-a for a,b in dense)))
    print('\n|Drive|Shared cells|Off°|On°|Paired Δ°|≥5 each|Dense Δ°|\n|---|---|---|---|---|---|---|')
    for row in comparisons:
        print('',*row,'',sep='|')


if __name__ == '__main__':
    if len(sys.argv)<2:
        sys.exit('Supply decoded JSON arrays for known TRX drives')
    report([Path(p) for p in sys.argv[1:]])
