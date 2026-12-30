# Tier-2 Mininet-WiFi preflight on WSL2

**Date:** 2026-12-30

## Findings

- WSL kernel: `6.6.87.2-microsoft-standard-WSL2`.
- `/lib/modules/6.6.87.2-microsoft-standard-WSL2` exists.
- `modprobe mac80211_hwsim` → **FATAL: Module mac80211_hwsim not found**.
- Network namespaces work: `sudo ip netns add thesis_test` succeeded.
- `mininet` 2.3.0 is available from Debian; `ryu`/`python3-ryu` are not in apt.
- No Mininet-WiFi/Ryu installed yet.

## Consequence

Mininet-WiFi's Wi-Fi emulation requires the `mac80211_hwsim` kernel module, which the standard WSL2 kernel lacks. Therefore **Mininet-WiFi cannot run on this WSL2 installation as-is**, even though namespaces work.

## Options

1. Use a proper Linux VM (Hyper-V/VirtualBox/VMware) or bare-metal Linux for Mininet-WiFi + Ryu. Give the VM 2–4 vCPU / 4–8 GB RAM.
2. Build a custom WSL kernel with `mac80211_hwsim` — not recommended for this thesis timeline.
3. Run Ryu controller logic in WSL and use standard Mininet namespaces for a non-Wi-Fi controller/migration check, but label it explicitly as **not Mininet-WiFi** and not a substitute for the Tier-2 Wi-Fi validation.

## Next

- If Linux VM available: install Mininet-WiFi + Ryu there; run minimal 3-controller/15-RSU pilot.
- Meanwhile keep WSL for SUMO/LuST trace extraction.
