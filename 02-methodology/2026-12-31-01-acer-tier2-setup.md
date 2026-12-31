# Acer Linux Mint Tier-2 host setup

**Date:** 2026-12-31  
**Host:** `farzam-Server`, Linux Mint 22.3 (Ubuntu 24.04 base), kernel `7.0.0-38-generic`, 4 vCPU / 15 GB RAM  
**LAN IP:** `192.168.1.77` (root SSH, passwordless)  
**Wi-Fi:** `wlp3s0` must remain DOWN during Mininet-WiFi runs; with it up, station association failed.

## Fixed/installed

- Removed broken `nvidia-driver-470`/`nvidia-dkms-470` and `amneziawg`/`amneziawg-dkms`; NVIDIA 580 remains active (`nvidia-smi` OK).
- Cleaned dpkg/apt; switched Ubuntu security source to `ir.archive.ubuntu.com` to avoid hangs.
- Installed OVS, `hostapd`, `xvfb`, Mininet deps, `mac80211_hwsim`, `hwsim_mgmt`, `wmediumd`.
- Built patched Mininet `2.3.1b4` + Mininet-WiFi `2.7`; `/usr/local/bin/mn`.
- Ryu `4.34` in `/opt/ryu-venv`; `/usr/local/bin/ryu-manager`; patched `ryu/app/wsgi.py` for current eventlet.
- Sleep disabled: sleep targets masked; XFCE inactivity/lid/blank = 0; logind drop-in `/etc/systemd/logind.conf.d/99-no-sleep.conf`.

## Verified commands

```bash
mn --test pingall
# 0% dropped

mn --wifi --controller ovsc --switch ovs --ap ovs --test pingall
# 0% dropped

/opt/ryu-venv/bin/ryu-manager ryu.app.simple_switch_13 &
mn --wifi --controller remote,ip=127.0.0.1 \
   --switch ovs,protocols=OpenFlow13 --ap ovs,protocols=OpenFlow13 --test pingall
# 0% dropped
```

**Key gotchas:** use `xvfb-run -a` for headless CLI tests; `--ap ovs` not `--ap default`; OVS must use `protocols=OpenFlow13` with Ryu `simple_switch_13`; unload `mac80211_hwsim` between tests.
