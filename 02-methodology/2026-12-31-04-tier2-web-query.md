# Web-research query: Mininet-WiFi 2.7 handover/reassociation bimodal outage

**Date:** 2026-12-31  
**Purpose:** Paste-ready query for other models/people with web access.

---

## Query

I need targeted web research on a **Mininet-WiFi 2.7 handover/reassociation problem** in a thesis SDVN Tier-2 pilot. Please search the Mininet-WiFi Google Community (`mininet-wifi-discuss`), GitHub issues/commits (`intrig-unicamp/mininet-wifi`), and docs/examples. Return concrete fixes, config/commands/code, and links/citations.

### Setup

- Host: Linux Mint 22.3 (Ubuntu 24.04 base), kernel `7.0.0-38-generic`, 4 vCPU/15 GB.
- Mininet-WiFi 2.7 built from `intrig-unicamp/mininet-wifi`; patched Mininet 2.3.1b4; `mac80211_hwsim` + `hwsim_mgmt` + `wmediumd` + hostapd installed.
- Ryu 4.34 (OF13) on `127.0.0.1:6653`; OVS switches/APs with `protocols=OpenFlow13`.
- Real Wi-Fi interface `wlp3s0` is DOWN; LAN cable is used.
- Topology: 2 APs (`ap1` channel 1 at 15,30; `ap2` channel 6 at 30,30; range ~31 m), 2 stations (`sta1` at 10,30; `sta2` at 12,30), wired link `ap1-ap2`.
- Both APs now use the same SSID `ap1` (also tested different SSIDs), open network (no WPA).
- Measurement: `sta1` pings `sta2` with `ping -D -i 0.1 -W 0.2`, 8 s window.
- Handover call: `sta2.setAssociation(ap2)` after 1 s; post-move `iw dev sta2-wlan0 link` confirms `Connected to 02:00:00:00:03:00` (AP2).

### Observed result

- Baseline (no migration): 0% loss, mean RTT ~1.04 ms, max reply gap 0.108 s.
- Migration: **bimodal**:
  - 2/5 trials recover with ~1.17 s max reply gap and max RTT ~1.06 s;
  - 3/5 trials stay at 87.5% loss and no recovery within 8 s.
- A post-move ping from `sta2` to `sta1` succeeds only in recovered trials.
- Same behavior with:
  - stock Ryu `simple_switch_13`;
  - custom Ryu controller that always updates MAC→port on packet-in;
  - proactive flood flows;
  - `wmediumd`.
- Failed attempts:
  - `hostapd_cli -i ap1-wlan1 deauthenticate <sta2mac>` before move (5/5 failed);
  - AP1 ch1/AP2 ch6 split;
  - same SSID on both APs (1/3 recovered);
  - 2.5 s settle before refresh ping (3/3 failed);
  - static ARP entries (3/3 failed);
  - flood + static ARP (2/3 failed);
  - explicit `iw disconnect` → `iw connect ap2 <freq> <bssid>` + gratuitous ARP (3/3 ended `Not connected`).

### Related community clue

A Mininet-WiFi Google Community thread says:
- station `DORMANT` / no connectivity can be fixed with WPA2 + `wpa_supplicant` + `bgscan`;
- sampled config: `encrypt='wpa2'`, same `passwd`, `wpa_supplicant -B -i car1-wlan0 -c /tmp/car1.conf`, `key_mgmt=WPA-PSK`, `bgscan="simple:30:-70:300"`;
- Ramon Fontes: **“The SSID must be the same if you want to have seamless handover.”**

### Questions to answer

1. What is the known correct way in Mininet-WiFi 2.7 to perform a reliable station handover/roaming between two APs: `net.mobility()` API, `setAssociation()`, WPA2 + `wpa_supplicant` `bgscan`, `wireless`/`wmediumd` config, or something else?
2. Why does `sta2.setAssociation(ap2)` report associated to AP2 BSSID but leave the data path dead in 3/5 trials?
3. What exact code/config fixes or upstream commits/issues address this bimodal reassociation failure?
4. Does the mobility API require `net.startMobility(time=0)` + `net.mobility(...)` before `net.build()`; what are correct start/stop timing semantics and known bugs with nodes starting at final position?
5. Provide a minimal working handover example (same SSID, WPA2 or open) for Mininet-WiFi 2.7 + OVS + Ryu OF13, plus expected ping/loss behavior.

### Search terms

`Mininet-WiFi handover setAssociation`, `mininet-wifi station not connected after handover`, `mininet-wifi mobility starts at final position`, `mininet-wifi WPA bgscan handover`, `mininet-wifi mac80211_hwsim reassociation timeout`, `intrig-unicamp mininet-wifi handover issue`.
