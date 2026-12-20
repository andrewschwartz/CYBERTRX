"""Offline comparison inputs. No device or actuation interface."""
# openpilot v1.0 long_mpc.get_T_FOLLOW. Only the time gap is compared.
FOLLOW_SECONDS = {"relaxed": 1.45, "standard": 1.45, "aggressive": 1.25}
TEST_GAPS = sorted(set(FOLLOW_SECONDS.values()) | {1.5, 2., 3.})
