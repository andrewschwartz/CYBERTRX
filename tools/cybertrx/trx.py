"""Ram DT offline longitudinal replay. No vehicle I/O."""
import argparse, csv, json, math, statistics
from pathlib import Path

RAM = "RAM_1500_5TH_GEN"
PARAMS = ("liveParameters", "vehicleParameters")
TOPICS = ("deviceMotion", "selfdriveState", "carParams", "longitudinalPlan", "carControl", "carState", *PARAMS)


def decode(events):
    """Convert openpilot events to a small local trace, excluding device and GPS data."""
    for m in events:
        k = m.which()
        if k not in TOPICS:
            continue
        x = getattr(m, k)
        r = dict(t=m.logMonoTime * 1e-9, topic=k, valid=bool(m.valid))
        if not m.valid:
            yield r
            continue
        if k == "carParams":
            r.update(platform=x.carFingerprint, opLong=x.openpilotLongitudinalControl)
        elif k == "carState":
            r.update(speed=x.vEgo, measured=x.aEgo, angle=x.steeringAngleDeg,
                     blink=x.leftBlinker or x.rightBlinker, rate=x.steeringRateDeg, brake=x.brakePressed, gas=x.gasPressed,
                     acc=x.cruiseState.enabled, stopped=x.standstill,
                     can=x.canValid, gear=str(x.gearShifter), steering=x.steeringPressed)
        elif k == "deviceMotion":
            w = x.angularVelocityDevice
            r.update(yaw=w.z, reliable=w.valid and x.sensorsOK and x.inputsOK)
        elif k == "selfdriveState":
            text = (x.alertText1+' '+x.alertText2).lower()
            r.update(offsetAlert='offset' in text and 'angle' in text)
        elif k == "longitudinalPlan":
            r.update(target=x.aTarget, stop=x.shouldStop)
        elif k == "carControl":
            r.update(enabled=x.enabled, active=x.longActive, lateral=x.latActive)
        else:
            r.update(offset=x.angleOffsetDeg, average=x.angleOffsetAverageDeg,
                     learned=x.valid, offsetOK=getattr(x, "angleOffsetAverageValid", None))
        yield r


def route(paths):
    from openpilot.tools.lib.logreader import LogReader
    for p in paths:
        path = Path(p).resolve(strict=True)
        if not path.is_file():
            raise ValueError("Expected a local log file")
        yield from decode(LogReader(str(path), sort_by_time=True))


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def replay(events, tau=.5):
    """Illustrative first-order model of acceleration, never a command source."""
    if not finite(tau) or tau <= 0:
        raise ValueError("tau must be positive")
    last, prev, model = {}, None, None
    start = None
    for e in events:
        t, k = e['t'], e['topic']
        if not finite(t) or (prev is not None and t < prev):
            raise ValueError("Input must be chronological and from one drive")
        if start is None:
            start = t
        prev = t
        if k not in TOPICS:
            continue
        if k == 'carParams':
            if e.get('platform') != RAM or e.get('valid') is not True:
                raise ValueError("Expected valid RAM_1500_5TH_GEN carParams")
            last.clear()
            model = None
        if k in PARAMS:
            k = 'params'
        old = last.get(k)
        last[k] = e
        if k != 'carState':
            continue
        dt = t-old['t'] if old else 0
        def fresh(key, age):
            d = last.get(key, {})
            return d if d.get('valid') is True and t-d['t'] <= age else {}
        p, c, a = fresh('longitudinalPlan', .25), fresh('carControl', .25), fresh('params', .5)
        cp = last.get('carParams', {})
        if not cp:
            mode = 'unknown_platform'
        elif cp.get('opLong') is not False:
            mode = 'not_stock_baseline'
        elif e.get('valid') is not True or e.get('can') is not True:
            mode = 'invalid_state'
        elif not all(finite(e.get(f)) for f in ('speed','measured')) or e['speed'] < 0:
            mode = 'bad_motion'
        elif e.get('gear') != 'drive':
            mode = 'not_drive'
        elif e.get('brake') is not False or e.get('gas') is not False:
            mode = 'pedal'
        elif not c or not finite(p.get('target')) or type(p.get('stop')) is not bool:
            mode = 'missing_or_stale'
        elif c.get('active') is not False:
            mode = 'not_stock_baseline'
        elif e.get('acc') is not True or c.get('enabled') is not True:
            mode = 'inactive'
        elif e.get('stopped') is not False:
            mode = 'standstill'
        elif dt <= 0 or dt > .25:
            mode = 'gap'
        else:
            mode = 'stop_plan' if p['stop'] else 'tracking'
        if mode in ('tracking','stop_plan'):
            if model is None:
                model = e['measured']
            else:
                model += (p['target']-model)*(-math.expm1(-dt/tau))
        else:
            model = None
        yield dict(seconds=round(t-start,6), mode=mode, speed_mps=e.get('speed'),
                   observed_mps2=e.get('measured'), plan_mps2=p.get('target'),
                   simulated_mps2=model, residual_mps2=None if model is None else model-e['measured'],
                   angle_deg=e.get('angle'), steering_rate_dps=e.get('rate'),
                   driver_steering=e.get('steering'), lateral=c.get('lateral'),
                   offset_deg=a.get('offset'), average_deg=a.get('average'),
                   params_valid=a.get('learned'), average_valid=a.get('offsetOK'),
                   plan_age_s=round(t-p['t'],6) if p else None)


def report(rows, dest):
    counts, offsets, residuals = {}, [], []
    with Path(dest).open('x',newline='') as f:
        for r in rows:
            if not counts:
                out = csv.DictWriter(f,fieldnames=list(r))
                out.writeheader()
            out.writerow(r)
            k = r['mode']
            counts[k] = counts.get(k,0)+1
            if finite(r['average_deg']):
                offsets.append(r['average_deg'])
            if finite(r['residual_mps2']):
                residuals.append(abs(r['residual_mps2']))
    if not counts:
        raise ValueError('No carState records')
    return dict(samples=counts, modeled_samples=len(residuals),
                mean_absolute_model_difference_mps2=statistics.mean(residuals) if residuals else None,
                reported_average_offset_range_deg=[min(offsets),max(offsets)] if offsets else None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',nargs='+')
    parser.add_argument('--logs',action='store_true',help='Local openpilot logs instead of JSONL')
    parser.add_argument('--out',required=True,help='New CSV filename')
    parser.add_argument('--tau',type=float,default=.5)
    args = parser.parse_args()
    def read():
        for path in args.files:
            with open(path) as f:
                for line in f:
                    yield json.loads(line)
    data = route(args.files) if args.logs else read()
    print(json.dumps(report(replay(data,args.tau),args.out),indent=2))
