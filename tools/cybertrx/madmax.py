"""Offline following-distance experiments. Units are SI. No truck interface."""
from baseline import TEST_GAPS
import math
from collections import deque

CASES = ('cruise','cut-in','hard brake','planner dropout','combined')
DT = .05


def simulate(case, headway=2., lag=.45):
    if case not in CASES or not (1 <= headway <= 4 and .05 <= lag <= 2):
        raise ValueError("Invalid test scenario")
    v = lead = 27.
    gap = 5 + v*headway
    a = 0.
    queue = deque([0.] * round(lag/DT))
    rows = []
    for i in range(401):
        t = i * DT
        event = ''
        if i == 60 and case in ('cut-in','combined'):
            gap, lead, event = 24., 21., 'cut-in'
        hard = case in ('hard brake','planner dropout','combined') and 100 <= i < 160
        lost = case in ('planner dropout','combined') and 100 <= i < 124
        if hard:
            event = 'lead braking'
        if lost:
            event = 'plan lost + lead braking'
        rows.append(dict(t=round(t,2),ego=v,lead=lead,gap=gap,accel=a,event=event))
        if gap <= 0:
            break
        # A fictional comfort-limited follower, purely for exposing failure cases.
        desired = 5 + headway*v
        request = min(1.4, .45*(27-v), .26*(gap-desired)+.92*(lead-v))
        queue.append(0. if lost else max(-4., request))
        a = queue.popleft()
        v1 = max(0., v+a*DT)
        l1 = max(0., lead-(6.*DT if hard else 0.))
        gap += .5*DT*(lead+l1-v-v1)
        v, lead = v1, l1
    return rows


if __name__ == '__main__':
    import json
    from pathlib import Path
    root = Path(__file__).parent
    traces = {str(h): {str(lag): {c:simulate(c,h,lag) for c in CASES}
              for lag in (.2,.45,.8)} for h in TEST_GAPS}
    for case, rows in traces['2.0']['0.45'].items():
        print(case, round(min(r['gap'] for r in rows),2), 'm')
    data = json.dumps(traces, separators=(',',':'))
    from passing import CASES as traffic_cases, trace
    traffic = {c:list(trace(c)) for c in traffic_cases}
    panel = (root/'pass.inc').read_text().replace('PASS_DATA',json.dumps(traffic))
    template = (root/'template.html').read_text().replace('TRACES_HERE', data)
    (root/'MadMax.html').write_text(template.replace('PASS_PANEL',panel))
