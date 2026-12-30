# Hardware requirements — measured Tier-1 plus SUMO/Mininet planning

**Date:** 2026-12-29  
**Purpose:** firm hardware sizing for the actual thesis simulator, the real-map SUMO step, and the Tier-2 Mininet-WiFi/Ryu vignette.

## Measured facts

- Local Mac: 8 CPU cores, 8 GB RAM, arm64; `.venv` is 651 MB.
- Tier-1 baseline run (B1, 250 vehicles, 200 ticks, one eval seed): `0.19 s`, `35.9 MB` peak RSS.
- Tier-1 DQN run (250v, 5 training episodes, torch import included): `3.9 s`, `319.7 MB` peak RSS.
- Earlier 250v stress run: 20 training seeds × 50 episodes (B4) for one blackout cell took about `2.5 min` plus baselines; ≈0.15 s per training episode on the 8-core Mac, single process.
- Remote `tr`: 1 vCPU, 957 MiB RAM (348 MiB available), 6.1 GB free disk, Ubuntu 22.04; no `sumo`, `traci`, `mininet`, or `ryu`.
- Pink 3B+ (user device): 4× Cortex-A53 1.4 GHz, 1 GB LPDDR2, microSD. `pi` SSH was unreachable during this check, so specs are device specs, not a measured run.
- No local SUMO/Mininet/Ryu installation; Homebrew has no `sumo` formula.

## Firm tiers

| Workload | CPU | RAM | Disk | Works on Pi 3B+? | Works on tr? |
|---|---:|---:|---:|---|---|
| Tier-1 baselines / metric evaluation | 1 core | <0.2 GB | <0.2 GB | Yes | Yes |
| Tier-1 DQN/LSTM training (single process) | 1 core | 0.5 GB headroom | 1 GB | Tight; swap/slow | Tight (1 GB total) |
| Tier-1 multi-seed stress sweep | 1 core/process; parallelize across cores | 0.5 GB/process | 1–2 GB | Slow | Slow; 1 core |
| SUMO real-map Tier-1.5, 250 vehicles, one window | 2 cores recommended; SUMO is mostly single-core | 2–4 GB conservative | 5–10 GB map/traces/results | Not recommended (1 GB) | Not recommended (957 MB) |
| Mininet-WiFi + Ryu minimal vignette (3 controllers, 15 RSUs, ~10–20 vehicles) | 4 vCPU minimum; 8 vCPU comfortable | 8 GB minimum; 16 GB comfortable | 10–20 GB | No | No |
| Mininet-WiFi with hundreds of vehicle stations | 8+ vCPU | 16–32+ GB | 20+ GB | No | No |

## Practical recommendation

- **Pi 3B+:** use for Tier-1 baseline checks and small single-seed runs only. Do not plan SUMO+Mininet-WiFi or large training sweeps on it.
- **tr:** keep for bots/light Tier-1; its 1 vCPU / 957 MiB RAM is too small for Mininet-WiFi and not comfortable for SUMO+Tier-2.
- **Temporary higher-resource Linux machine:** ask for **4 vCPU / 8 GB RAM / 20–30 GB disk minimum**; **8 vCPU / 16 GB / 30–40 GB** is comfortable for SUMO real-map and a minimal Mininet-WiFi/Ryu vignette.
- **Do not emulate 250 vehicles in Mininet-WiFi.** Use SUMO for the hundreds-of-vehicles real-map trace; use Mininet-WiFi/Ryu only for a small Tier-2 fidelity vignette.

## Toolchain note

- SUMO real-map requires SUMO + TraCI + a Linux environment with enough RAM; a temporary Linux host is the right place.
- Mininet-WiFi/Ryu requires Linux namespaces/kernel support; it should not be attempted on the Pi or `tr`.
- Tier-1 itself is lightweight; the hardware bottleneck is exclusively the real-map/Tier-2 toolchain.
