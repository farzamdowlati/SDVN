# Mininet-WiFi handover: model answers and A/B verification

**Date:** 2026-12-31  
**Source files:** `~/Downloads/mnwifiexplore/{claude.md,chatgpt.md,deepseek.md,claude-handover_ab.py,claude-roam_switch.py}`

## Consensus from three models

1. **Stale OpenFlow state on AP1** is the likely persistent-outage cause: Ryu learns `sta2` on AP1 and installs a destination flow; after `sta2` moves to AP2, AP1's old flow remains.
2. **`setAssociation()` is a forced/diagnostic association**, not a seamless-handover primitive. It hides association errors and can leave Mininet-WiFi bookkeeping stale (ChatGPT/DeepSeek cite the `disconnect(ap_intf)` wrong-old-AP bookkeeping bug; PR #611 for stale `associatedTo`).
3. **Mininet-WiFi APs can bridge station-to-station traffic directly**, bypassing OVS (Claude). `client_isolation=True` forces traffic through OVS; the controller must handle `OFPP_IN_PORT` for same-AP traffic.
4. **Correct handover path:** scripted `net.mobility()` with SSF, WPA2 same SSID/passwd + `wpa_supplicant` bgscan `learn` with short intervals, or a controller with network-wide MAC-move invalidation. Do not mix association mechanisms.
5. Claude's working controller is **`claude-roam_switch.py`**; test harness is **`claude-handover_ab.py`**. Fix its `sta2.IP() -> None` issue by using literal `10.0.0.2` (observed on our run).

## Verified on Acer

Run with `roam_switch.py`, `autoAssociation=False`, same SSID, AP1 ch1/AP2 ch6, station move via `setAssociation`; 3 trials per mode.

| Mode | Trials | Recovered | Loss | Max reply gap | stale_on_old |
|---|---:|---:|---:|---:|---|
| Isolated (`client_isolation=True`) | 3 | 3/3 | 0–1.2% | 0.22 / 1.16 / 0.23 s | False |
| Bridged (no client isolation) | 3 | 3/3 | 0–1.3% | 0.23 / 0.21 / 1.15 s | False |

**Result:** the prior 3/5 persistent failures were not reproduced once `roam_switch.py` and `autoAssociation=False` were used. The controller must delete/refresh forwarding state and handle same-port output; radio reassociation itself is not the whole problem.

## Next thesis step

- Port `roam_switch.py` logic into the maintained Tier-2 controller and replace `tier2_controller.py` for pilot runs.
- Add `autoAssociation=False`, same SSID, and explicit `client_isolation` mode to the pilot design.
- Only then run the 3-controller/15-RSU Tier-2 scenario and record migration gap distribution.
