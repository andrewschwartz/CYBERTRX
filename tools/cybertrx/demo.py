"""Generate fictional data with a stop request, override, stale plan and offset drift."""
from trx import RAM
import json


def demo():
    yield dict(t=0, topic='carParams', valid=True, platform=RAM, opLong=False)
    for i in range(100):
        t = i/10
        def event(topic, **kw):
            return dict(t=t, topic=topic, valid=True, **kw)
        yield event('carControl', enabled=True, active=False, lateral=i>=20)
        if not 70 <= i < 80:
            yield event('longitudinalPlan', target=.4 if i<30 else -1., stop=30<=i<50)
        yield event('vehicleParameters', offset=7+i*.03, average=7+i*.025,
                    learned=i<80, offsetOK=i<80)
        yield event('carState', speed=21+.3*t if t<3 else 21.9-.8*(t-3),
                    measured=.3 if i<30 else -.8, angle=8., rate=0., steering=False,
                    gas=False, brake=50<=i<55, can=True, acc=True, gear='drive', stopped=False)


if __name__ == '__main__':
    for e in demo():
        print(json.dumps(e))
