"""Offline only. A profile is a user declaration, never a CAN fingerprint."""
import argparse
import csv
import json
import math
from collections import Counter
from statistics import median
from trx import RAM

TRX = "RAM_1500_TRX_2023"
PROFILES = {RAM: "Ram 1500 DT, trim unknown", TRX: "2023 Ram 1500 TRX"}
REQUIRED = {"route_s", "avg_offset_deg", "total_offset_deg", "total_valid",
            "avg_valid", "steering_temp_fault", "lat_active", "alert"}

def num(x):
    if x == "":
        return None
    v = float(x)
    if not math.isfinite(v):
        raise ValueError("Nonfinite measurement")
    return v

def summary(values):
    if not values:
        return None
    return dict(min=min(values), median=round(median(values),3), max=max(values))

def inspect(rows, profile=RAM):
    if profile not in PROFILES:
        raise ValueError("Unknown profile")
    counts = Counter()
    averages, totals, first = [], [], {}
    prev = None
    invalidated = None
    for row in rows:
        if not REQUIRED.issubset(row):
            raise ValueError("Expected CYBERTRX replay CSV columns")
        t = num(row["route_s"])
        if t is None or (prev is not None and t < prev):
            raise ValueError("Expected chronological timestamps")
        prev = t
        counts["samples"] += 1
        a, b = num(row["avg_offset_deg"]), num(row["total_offset_deg"])
        if a is not None:
            averages.append(a)
        if b is not None:
            totals.append(b)
        def mark(label):
            counts[label] += 1
            first.setdefault(label, t)
        if b is None:
            invalidated = None
        elif abs(b) >= 10:
            mark("total_at_or_above_10")
            invalidated = True
        elif abs(b) < 8:
            invalidated = False
        if b is not None and invalidated and 8 <= abs(b) < 10 and row["total_valid"] == "False":
            mark("invalid_in_recovery_band_after_peak")
        if row["avg_valid"] == "True" and row["total_valid"] == "False":
            mark("average_valid_total_invalid")
        if row["steering_temp_fault"] == "True":
            mark("temporary_fault")
        if row["lat_active"] == "True":
            mark("lateral_active")
        alert = row["alert"].lower()
        if "angle offset" in alert:
            mark("angle_alert")
        if "steering assist temporarily unavailable" in alert:
            mark("temporary_alert")
    if not counts:
        raise ValueError("Empty input")
    return dict(profile=profile, label=PROFILES[profile], source="manual", parent=RAM,
                average_deg=summary(averages), total_deg=summary(totals),
                samples=dict(counts), first_s=first, calibrated_trim_parameters=None)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", choices=PROFILES, default=RAM)
    p.add_argument("csv", nargs="+")
    opt = p.parse_args()
    for path in opt.csv:
        with open(path, encoding="utf-8-sig", newline="") as f:
            print(json.dumps(inspect(csv.DictReader(f), opt.profile), indent=2))
