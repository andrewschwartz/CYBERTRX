# CYBERTRX | Mad Max Mode 0.4

Offline simulation and longitudinal replay for the Ram DT project. Run these commands from this directory with Python 3.10+ and Node.

    python3 -m unittest -v
    python3 demo.py > synthetic.jsonl
    python3 madmax.py
    node check.cjs

Open MadMax.html and press Play. The simulated truck passes a slower lead and returns in an open lane. Compare fast rear traffic, blocked lanes and loss of rear coverage during the initial check. Scripted mid-move conflicts end the trace without assuming a recovery. It cannot control a vehicle or infer lane clearance from real sensors.

## Baselines

* [StarPilot 7.0 testing](https://github.com/StarPilotHQ/StarPilot/tree/9aafb49cf7b5af3853bdeee62a3821cec83b6e18) is the parent. This directory leaves the driving stack and safety firmware unchanged.
* [Openpilot 1.0 time gaps](https://github.com/commaai/openpilot/blob/8773a6b3f7a92479638e2e97829a10d067f61e27/openpilot/selfdrive/controls/lib/longitudinal_mpc_lib/long_mpc.py) supply two numerical comparison inputs. They apply to the following panel only. No MPC, driving model or Autospeed integration is implied.
* [Vehicle support](https://github.com/commaai/openpilot/blob/8773a6b3f7a92479638e2e97829a10d067f61e27/docs/CARS.md) lists stock ACC for the 2019–24 Ram 1500. Historical [oplongclean](https://github.com/tdb0021/openpilot/tree/4b38dce7e5f55c131dd913a2290e52000f61a013) uses different interfaces. Treat its control code as unvalidated for the TRX and comma four.


An offline development branch for the 2023 Ram 1500 TRX (DT) and Comma 4. This is independent experimental software. It has no CAN transmitter, vehicle installation target, or openpilot control hook. Do not install on a driving device.

## Mad Max

Open MadMax.html locally. Compare the combined case with hard braking, then scrub the timeline. The red line marks the first sample at or below zero separation. Contact ends a run. A lead swap at 3 seconds resets the gap and lead speed. A plan outage substitutes zero acceleration after the configured delay. This assumption illustrates a failure case, not a fallback strategy. All 75 traces use the illustrative controller in madmax.py. They are unrelated to the synthetic route below. No real TRX measurements were used for the dynamics.

## Route replay

Python 3.10 or newer. No additional packages for synthetic data.

    python3 -m unittest -v
    python3 trx.py synthetic.jsonl --out replay.csv
    python3 madmax.py
    node check.cjs

The last two commands rebuild the dashboard and test its logic with simulated DOM and canvas objects. Node is optional. Use a fresh output filename each run. demo.py regenerates synthetic.jsonl on standard output.

For real logs, use the Python environment of an openpilot checkout matching the recording with openpilot.tools.lib.logreader available. Pass existing local rlog files from one drive in order starting with segment 0. Avoid mixing forks, routes or duplicate segments.

    python3 trx.py --logs 0/rlog.zst 1/rlog.zst --out drive.csv

Prefer full rlogs. Downsampled qlogs may have missing topics or gaps. The native adapter expects carParams, carState, carControl, longitudinalPlan with aTarget and shouldStop, and optionally liveParameters or vehicleParameters. A schema mismatch needs a matching decoder. No raw log has been tested in this release.

Each carState produces a CSV row. Only stock ACC records with fresh plan/control, enabled assistance, drive gear, valid CAN, no pedal input and vehicle in motion enter the illustrative acceleration model. Stop requests are tagged separately. Rejected rows reset the model. The gap and freshness limits are offline data filters. Residual is a first-order lag of recorded plan acceleration minus measured acceleration. The lag defaults to 0.5 s and is uncalibrated. The first modeled sample after a reset copies observed acceleration. A recorded plan under factory cruise does not predict closed-loop performance.

Use angle_deg, offset_deg and average_deg with lateral, params_valid and average_valid. The summary range includes flagged estimates so failures remain visible. A missing validity field is unknown. Never subtract an inferred offset from the sensor. Compare to synchronized EPS and ABS measurements and verify mechanical center separately.

## Next evidence

Capture existing stock-ACC cruise, deceleration, driver override and a segment containing the offset alert. Compare data completeness, clock alignment and steering estimates before identifying model parameters on one route and evaluating on another. The generic platform identifier cannot distinguish a TRX from other DT trims. A measured vehicle model, independent safety review, bench validation of overrides and OEM emergency braking, and controlled proving-ground validation remain outstanding.

Upstream references for the adapter are [LogReader](https://github.com/commaai/openpilot/blob/master/openpilot/tools/lib/logreader.py), [plan schema](https://github.com/commaai/openpilot/blob/master/openpilot/cereal/log.capnp) and [vehicle schema](https://github.com/commaai/opendbc/blob/master/opendbc/car/car.capnp). The lab runs independently of the parent repository.

## Release 0.2 | Passing and steering diagnostics

Open MadMax.html. Choose one of ten scripted scenarios and press Play or drag the passing timeline. The slower lead and neighboring vehicles follow fixed trajectories. The left lane and return lane are screened separately before initiating each move. The model has full synthetic visibility except in the unknown-coverage case. The three interrupted maneuvers stop at the failed recheck. It does not estimate a clear lane from route data, blind spot flags or cameras. This is a two-lane teaching simulation with no outputs for steering, throttle or braking. The stress tests below it remain independent.

Run the stock replay as above. Also run the following from the same environment.

    python3 angle.py 0/rlog.zst 1/rlog.zst

The angle report flags recorded English messages containing both angle and offset. It reports first observations of lateral activity and alerts in seconds relative to the first selected topic. A missing event is not proof that an alert never occurred. Sensor screening uses deviceMotion with valid angular velocity, sensors and inputs, absolute device yaw under 0.005 rad/s, at least 12 m/s road speed, under 2 degrees/s steering rate and indicators off. These are analysis filters. Curves, banking, device orientation and driver input can bias the results. A missing category means insufficient qualifying data. Sample counts are correlated. For forks using a different motion topic the low-yaw category may be unavailable. Compare both directions of travel and look for agreement across independent routes. A stable raw angle bias merits verification of mechanical center and vehicle calibration. A changing learned offset with stable raw readings warrants checking the estimator, motion data and vehicle profile. Neither is a diagnosis. Never treat these numbers as an offset to enter.

Testing used synthetic data including a compressed Cap'n Proto round trip, Python unit tests and JS control checks with stub DOM elements. The native openpilot LogReader and real route playback still require a matching local checkout and logs. No vehicle deployment or roadway testing.

## TRX designation and steering

Use the separate RAM_1500_TRX_2023 analysis profile for a known 2023 TRX. Without an explicit selection the trim is unknown. The simulator does not infer trim from an offset or change the upstream RAM_1500_5TH_GEN fingerprint. No TRX-specific steering ratio, allowable bias or correction has been validated.

    python3 profiles.py --profile RAM_1500_TRX_2023 drive.csv

Supply a private exported replay CSV with route_s, avg_offset_deg, total_offset_deg, avg_valid, total_valid, steering_temp_fault, lat_active and alert. Use True/False or blank for flags. This is the Mad Max replay export format, distinct from the illustrative trx.py output. Each file is independent. Counts represent sampled rows, not events. Absent counters mean no observed match. Gaps or downsampling may hide crossings. The report separates temporary faults from learned-offset validity, with no changes to the readings.

The [testing estimator](https://github.com/StarPilotHQ/StarPilot/blob/9aafb49cf7b5af3853bdeee62a3821cec83b6e18/openpilot/selfdrive/locationd/paramsd.py) checks average and total separately. Absolute readings at or above 10 degrees invalidate the corresponding estimate. Recovery requires below 8. These are software validation thresholds, not alignment specifications. Compare mechanical center, EPS and ABS readings with representative stock TRX drives before attributing bias to trim.

## Stock 35-inch TRX model

[Ram 2023 specifications, Crew Cab steering table, p. 14](https://s3.amazonaws.com/chryslermedia.iconicweb.com/mediasite/specs/2023_RAM_1500_SP2hm4pmdjg37oougooiugcoqvmm.pdf#page=14). Requires NumPy for model analysis and model tests. Keep decoded events outside the repository. Each input contains a chronologically sorted JSON array from trx.decode with calibrated deviceMotion and carState. Explicitly select known TRX drives only.

    python3 steering_model.py /path/to/first.json /path/to/second.json

The offline low-speed bicycle approximation regresses wheel angle against negative atan(wheelbase × device yaw rate / speed), in degrees. Seven Huber reweightings with a 2-degree transition separate effective turn gain from an intercept. Check sensitivity by dropping one drive at a time. Repeated samples are correlated. The 4–10 m/s screen limits steering rate, lateral acceleration and curvature. The separate near-straight comparison uses 12 m/s or faster, yaw below 0.005 rad/s and steering rate below 2 degrees/s. No installed profile, trim recognition or safety limits change. The fit includes tire compliance, speed scaling, road effects and motion timing. It cannot identify mechanical ratio or sensor zero independently.

## 0.4 offline review

Run from this directory with NumPy installed. Keep private inputs and redirected output outside the checkout. The report includes file stems. Local ignores also cover JSON, archives and private/report folders.

    python3 compare_drives.py /private/path/*.json
    python3 upstream.py
    python3 -m unittest -q
    python3 madmax.py
    node check.cjs

Use one ordered decoded array per known TRX drive. The near-straight screen follows steering_model.py. Each carState uses prior motion within 150 ms, lateral state within 250 ms and parameter messages within 500 ms. Missing assist stays unknown. Average and total include flagged estimates. False/known counts use offsetOK and totalOK independently when supplied. Covered time sums adjacent qualifying intervals up to 250 ms. Blocks split at longer gaps or 10 seconds. Their median residuals give descriptive 10th–90th percentiles with at least three blocks, including short fragments. This spread is not a confidence interval.

The TRX residual is measured angle minus the factory yaw prediction. Held-out predictions use the gain fitted on other drives without centering. The tighter screen limits motion age to 75 ms. Match within a drive by 1 m/s speed bin, yaw sign and 50 ms motion age bin. Compare equally weighted cell medians and the median paired on-minus-off difference. Dense cells require five rows per state. Dashes indicate missing evidence. Road geometry, driver input, timing and hardware remain uncontrolled.

The dashboard rechecks destination traffic during lane transitions. Two scripted cut-ins and one loss of coverage terminate at the first failed check. Timeline length follows each trace. No emergency maneuver is modeled. The combined following regression intentionally preserves simulated contact at 7.95 s for 2 s headway and 450 ms delay.

### Upstream and longitudinal review, 2026-12-20

upstream.py compares public refs to the last reviewed snapshot and exits 1 on drift. Network errors raise separately. It does not merge or install updates. [StarPilot testing advanced one commit](https://github.com/StarPilotHQ/StarPilot/compare/9aafb49cf7b5af3853bdeee62a3821cec83b6e18...fe2b7d289c14d2c12674b3ad40e96f9506caea0e) covering stop expiry, malformed launches, tests and paired firmware tracking. The checkout retains the earlier parent. The v1.0 tag remains pinned. Master is tracked separately for future drift.

The [v1.0 planner](https://github.com/commaai/openpilot/blob/8773a6b3f7a92479638e2e97829a10d067f61e27/openpilot/selfdrive/controls/lib/longitudinal_planner.py) and this branch publish aTarget and shouldStop. These support replay field comparison only. The local Chrysler interface declares radar unavailable and does not enable Ram longitudinal actuation. Its controller takes CC, CS and now_nanos. The historical donor takes CC and CS, uses a different platform ID and has separate safety code. A direct port is unsupported. Require synchronized plan, lead, cruise, brake and override evidence before evaluating response. Exclude active longitudinal commands from stock comparisons. No changes to runtime identification, firmware, safety checks or controls.
