"""Offline, scripted two-lane traffic. No device inputs or outputs."""
CASES = ['Open passing lane','Fast car from behind','Blocked ahead','Delayed return','Unknown coverage','No slower vehicle','Rear coverage lost during check',
         'Cut-in during pass entry', 'Cut-in during return', 'Coverage lost during return']


def trace(case):
    if case not in CASES:
        raise ValueError(case)
    # SI positions relative to initial ego. Scripted cars have constant speeds.
    cars = [('lead', 90, 29 if case == CASES[5] else 21, 0)]
    if case == CASES[1]:
        cars.append(('rear', -45, 35, 1))
    if case == CASES[2]:
        cars.append(('blocker', 40, 21, 1))
    if case == CASES[3]:
        cars.append(('second', 168, 21, 0))
    x, speed, phase, start, ready = 0., 27., 'Follow', 0, 0
    for i in range(401):
        t = i/10
        traffic = [(k, pos + v*t - x, v, lane) for k,pos,v,lane in cars]
        moving = phase in ('Move left', 'Return')
        destination = int(phase == 'Move left')
        if moving and t-start >= 2 and ((case == CASES[7] and destination == 1) or
                                        (case == CASES[8] and destination == 0)):
            traffic.append(('cut-in', 12., 19., destination))
        blind = (case == CASES[4] or (case == CASES[6] and t >= .5) or
                 (case == CASES[9] and phase == 'Return' and t-start >= 2))

        def clear(lane):
            if blind:
                return False
            for _, dx, v, ln in traffic:
                if ln != lane:
                    continue
                # Reject any constant-velocity conflict over the lane transition.
                front, rear = 6+1.6*speed, 6+1.6*v
                end = dx + (v-speed)*5
                if min(dx,end) < front and max(dx,end) > -rear:
                    return False
            return True
        gap, v = traffic[0][1:3]
        reason = ''
        if phase == 'Follow':
            if v >= 26:
                reason='No slower lead'
            elif not clear(1):
                reason='Unknown coverage' if blind else 'Left lane occupied or closing'
            else:
                reason='Checking left lane'
            ready = ready+1 if reason=='Checking left lane' else 0
            if ready >= 11:
                phase,start,ready='Move left',t,0
        elif phase=='Move left' and t-start>=4:
            phase='Pass'
        elif phase=='Pass':
            ok = gap < 0 and clear(0)
            ready = ready+1 if ok else 0
            reason='Overtaking' if gap>=0 else ('Checking return' if ok else 'Wait for return gap')
            if ready>=11:
                phase,start='Return',t
        elif phase=='Return' and t-start>=4:
            phase='Complete'
        z = min(1.,(t-start)/4)
        y = z*z*z*(10-15*z+6*z*z)
        lane = {'Follow':0,'Move left':y,'Pass':1,'Return':1-y,'Complete':0}[phase]
        # End the experiment at the first failed recheck. No recovery is assumed.
        if moving and not clear(destination):
            reason = ('Coverage lost' if blind else 'Traffic conflict') + ' during ' + phase.lower()
            phase = 'Unresolved'
        yield [t,phase,reason,round(lane,4),round(speed,2),[[k,round(d,1),l] for k,d,_,l in traffic]]
        if phase == 'Unresolved':
            return
        # Smoothly match the slower lead when waiting.
        target = 27 if phase!='Follow' or v>=26 else min(27,v+max(0,gap-55)*.12)
        speed += max(-.14,min(.09,target-speed))
        x += speed*.1
