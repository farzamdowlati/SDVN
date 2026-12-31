# Tier-2 Ryu port-move follow-up

**Date:** 2026-12-31  
**Host:** Acer Mint `192.168.1.77`

## What was tested

- Stock Ryu `simple_switch_13`: bimodal (2/5 recover ~1.17 s gap; 3/5 >8 s loss).
- Custom `tier2_controller.py` always-updating MAC on packet-in: same bimodal; confirms stale MAC alone is not the only cause.
- Proactive flood flow policy (`tier2_flood_controller.py`): 1/3 or 2/3 recover; no fix.
- `hostapd_cli deauthenticate` on AP1 before `setAssociation`: 5/5 failed.
- AP1 channel 1 / AP2 channel 6: same bimodal.
- 2.5 s settle before refresh ping: 3/3 failed.
- Static ARP on both stations: 3/3 failed.
- Flood + static ARP: 2/3 failed (one recovered with 0.21 s gap).
- Explicit `iw disconnect` → `iw connect ap2 <freq> <bssid>` + gratuitous ARP: 3/3 ended `Not connected`; worse than `setAssociation`.
- `wmediumd` (`link=wmediumd`, `wmediumd_mode=interference`) 3 trials: baseline RTT 1.58 ms; migration 1/3 recovered (0.237 s gap), 2/3 failed (72–80% loss).
- Same SSID on both APs (`ssid=ap1`), custom controller, 3 trials: baseline clean; migration 1/3 recovered (1.167 s gap), 2/3 failed (80% loss). Google Community thread confirms same SSID is required for seamless handover and suggests WPA2 + `wpa_supplicant` `bgscan`; open-network `setAssociation` remains bimodal.

## Conclusion

Ryu is not the remaining bottleneck. The persistent outage and bimodality are in **Mininet-WiFi / mac80211_hwsim / hostapd reassociation**, not controller MAC learning or ARP. The custom controller remains the correct Ryu-side policy (update MAC/port on move), but it cannot fix a station that has not become data-ready on AP2.

## Next

1. Try `Mininet_wifi` mobility API handover (`startMobility` / `mobility`) instead of `setAssociation`.
2. Try `link=wmediumd` with clean LAN, or a single AP + port/flow migration for the first Tier-2 policy pilot.
3. If neither stabilizes, record Tier-2 as a scope-limited pilot and rely on Tier-1 + held-out LuST for the thesis claim.
