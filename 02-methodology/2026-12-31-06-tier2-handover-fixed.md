# Tier-2 handover fixed: roam_switch + autoAssociation=False

**Date:** 2026-12-31  
**Host:** Acer Mint `192.168.1.77`  
**Scripts:** `02-methodology/mn_wifi/tier2_pilot.py`, `tier2_controller.py` (roam_switch logic)  
**Results:** `02-methodology/mn_wifi/tier2-handover-fixed-results.json`

## Fix applied

- Replaced `tier2_controller.py` with Claude's `roam_switch.py` logic:
  - clear MAC/port state on switch features,
  - delete old destination flows on a MAC move,
  - handle `OFPP_IN_PORT` so same-port/bridged delivery works,
  - short idle timeout (5 s).
- Set `autoAssociation=False` in the pilot; both APs use the same SSID `ap1`.
- Kept `sta2.setAssociation(ap2)` as the controlled migration trigger; post-move station link confirms AP2 BSSID.

## Result (5 baseline + 5 migration trials)

| Condition | Loss | RTT mean | RTT max | Max reply gap |
|---|---:|---:|---:|---:|
| Baseline | 0.0% | 0.99 ms | 1.20 ms | 0.108 s |
| Migration | 2.0% | 2.12 ms | 24.09 ms | 0.229 s |

All **5/5** migration trials recovered; `refresh_rc=True` in all; `link_after` confirms AP2 (`02:00:00:00:03:00`) in all.

**Outcome:** the earlier 3/5 persistent outage is resolved by `roam_switch` controller behavior + `autoAssociation=False`. The 2% loss / ~0.23 s reply gap is the measured Wi-Fi reassociation interruption.

## Note

`claude-handover_ab.py` has a `sta2.IP()` bug when stations are added with explicit IPs; use literal `10.0.0.2` or call `sta2.IP()` only after IP is set.
