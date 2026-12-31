#!/usr/bin/env python3
"""Minimal Tier-2 Mininet-WiFi + Ryu migration pilot.

Measures ICMP loss and reply gap for a fixed station pinging a second station
before and during a manual AP reassociation.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import time

from mininet.log import setLogLevel, info
from mininet.node import RemoteController
from mn_wifi.net import Mininet_wifi
from mn_wifi.link import wmediumd
from mn_wifi.wmediumdConnector import interference

RYU = "/opt/ryu-venv/bin/ryu-manager"


def build(seed: int, use_wmediumd: bool = False):
    net = (Mininet_wifi(link=wmediumd, wmediumd_mode=interference, autoAssociation=False)
           if use_wmediumd else Mininet_wifi(autoAssociation=False))
    ap1 = net.addAccessPoint("ap1", ssid="ap1", channel="1", position="15,30,0",
                             protocols="OpenFlow13")
    ap2 = net.addAccessPoint("ap2", ssid="ap1", channel="6", position="30,30,0",
                             protocols="OpenFlow13")
    sta1 = net.addStation("sta1", mac=f"00:00:00:00:00:{seed:02x}", position="10,30,0")
    sta2 = net.addStation("sta2", mac=f"00:00:00:00:01:{seed:02x}", position="12,30,0")
    c0 = net.addController("c0", controller=RemoteController, ip="127.0.0.1")
    net.setPropagationModel(model="logDistance", exp=5)
    net.configureNodes()
    net.addLink(sta1, ap1)
    net.addLink(sta2, ap1)
    net.addLink(ap1, ap2)
    net.build()
    c0.start()
    ap1.start([c0])
    ap2.start([c0])
    return net, sta1, sta2, ap1, ap2


def parse_ping(path: pathlib.Path):
    text = path.read_text() if path.exists() else ""
    times, seqs, stamps = [], [], []
    for line in text.splitlines():
        m = re.search(r"\[(\d+\.\d+)\]\s+.*icmp_seq=(\d+)", line)
        if m:
            stamps.append(float(m.group(1)))
            seqs.append(int(m.group(2)))
        m = re.search(r"time=([\d.]+)\s*ms", line)
        if m:
            times.append(float(m.group(1)))
    lost_line = re.search(r"([\d.]+)% packet loss", text)
    loss = float(lost_line.group(1)) if lost_line else (0.0 if times else 100.0)
    if not times:
        return {"replies": 0, "loss_pct": loss, "rtt_mean_ms": None,
                "rtt_max_ms": None, "max_seq_gap": None, "max_reply_gap_s": None}
    gaps = [b - a for a, b in zip(seqs, seqs[1:])]
    tgaps = [b - a for a, b in zip(stamps, stamps[1:])]
    return {
        "replies": len(times),
        "loss_pct": loss,
        "rtt_mean_ms": sum(times) / len(times),
        "rtt_max_ms": max(times),
        "max_seq_gap": max(gaps) if gaps else 0,
        "max_reply_gap_s": max(tgaps) if tgaps else 0.0,
    }


def wait_ready(sta1, timeout: float = 30.0) -> float:
    start = time.time()
    while time.time() - start < timeout:
        out = sta1.cmd("ping -c 1 -W 1 10.0.0.2")
        if "1 received" in out:
            return time.time() - start
        time.sleep(1.0)
    return -1.0


def trial(seed: int, migrate: bool, duration: float, ryu_app: str, deauth: bool,
          static_arp: bool, explicit_handover: bool, use_wmediumd: bool):
    ryu = subprocess.Popen(
        [RYU, ryu_app],
        stdout=open("/tmp/ryu-tier2.log", "a"), stderr=subprocess.STDOUT,
    )
    time.sleep(3.0)
    try:
        net, sta1, sta2, ap1, ap2 = build(seed, use_wmediumd)
        ready_s = wait_ready(sta1)
        if ready_s < 0:
            info("TRIAL_READY_FAILED\n")
        time.sleep(0.5)
        out = f"/tmp/tier2_ping_{seed}_{'mig' if migrate else 'base'}.log"
        link_before = sta2.cmd("iw dev sta2-wlan0 link 2>&1").strip()
        dist_ap2 = sta2.get_distance_to(ap2) if hasattr(sta2, "get_distance_to") else None
        ap2_range = getattr(ap2.wintfs[0], "range", None)
        ap2_ssid = getattr(ap2.wintfs[0], "ssid", None)
        ap2_mac = getattr(ap2.wintfs[0], "mac", None)
        ap2_freq = getattr(ap2.wintfs[0], "freq", None)
        if static_arp:
            mac1 = sta1.wintfs[0].mac
            mac2 = sta2.wintfs[0].mac
            sta1.cmd(f"ip neigh replace 10.0.0.2 lladdr {mac2} nud permanent dev sta1-wlan0")
            sta2.cmd(f"ip neigh replace 10.0.0.1 lladdr {mac1} nud permanent dev sta2-wlan0")
        sta1.cmd(f"rm -f {out}; ping -D -i 0.1 -W 0.2 -c {int(duration * 10)} 10.0.0.2 > {out} 2>&1 &")
        time.sleep(1.0)
        link_after = link_before
        refresh_rc = None
        if migrate:
            if deauth:
                mac2 = sta2.wintfs[0].mac
                ap1.cmd(f"hostapd_cli -i ap1-wlan1 deauthenticate {mac2} 2>&1")
                time.sleep(0.2)
            if explicit_handover:
                sta2.cmd("iw dev sta2-wlan0 disconnect 2>&1")
                sta2.cmd("ip link set sta2-wlan0 up")
                sta2.cmd(f"iw dev sta2-wlan0 connect ap2 {ap2_freq} {ap2_mac} 2>&1")
            else:
                sta2.setAssociation(ap2)
            time.sleep(1.0)
            link_after = sta2.cmd("iw dev sta2-wlan0 link 2>&1").strip()
            if explicit_handover:
                sta2.cmd("arping -U -c 3 -I sta2-wlan0 10.0.0.2 >/tmp/arping-sta2.log 2>&1")
            out2 = sta2.cmd("ping -c 1 -W 1 10.0.0.1 2>&1")
            refresh_rc = "1 received" in out2
        time.sleep(duration)
        sta1.cmd("pkill -f 'ping -D -i 0.1' 2>/dev/null || true")
        result = parse_ping(pathlib.Path(out))
        result.update({"seed": seed, "migrate": migrate, "duration_s": duration,
                       "ready_s": round(ready_s, 2),
                       "link_before": link_before, "link_after": link_after,
                       "refresh_rc": refresh_rc, "deauth": deauth,
                       "explicit_handover": explicit_handover,
                       "dist_ap2": dist_ap2, "ap2_range": ap2_range,
                       "ap2_ssid": ap2_ssid, "ap2_mac": ap2_mac})
        info("TRIAL " + json.dumps(result) + "\n")
        net.stop()
        return result
    finally:
        ryu.terminate()
        try:
            ryu.wait(timeout=5)
        except subprocess.TimeoutExpired:
            ryu.kill()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--duration", type=float, default=5.0)
    ap.add_argument("--ryu-app", default="ryu.app.simple_switch_13")
    ap.add_argument("--deauth", action="store_true")
    ap.add_argument("--static-arp", action="store_true")
    ap.add_argument("--explicit-handover", action="store_true")
    ap.add_argument("--wmediumd", action="store_true")
    ap.add_argument("--output", default="/tmp/tier2_pilot_results.json")
    args = ap.parse_args()
    setLogLevel("warning")
    rows = []
    for i in range(args.trials):
        rows.append(trial(10 + i, False, args.duration, args.ryu_app, args.deauth,
                          args.static_arp, args.explicit_handover, args.wmediumd))
        rows.append(trial(20 + i, True, args.duration, args.ryu_app, args.deauth,
                          args.static_arp, args.explicit_handover, args.wmediumd))
    pathlib.Path(args.output).write_text(json.dumps(rows, indent=2) + "\n")
    print("wrote", args.output, "rows", len(rows))


if __name__ == "__main__":
    main()
