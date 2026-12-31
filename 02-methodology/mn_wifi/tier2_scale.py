#!/usr/bin/env python3
"""Tier-2 scale pilot: 15 APs (RSUs) + 15 stations, 3 Ryu controllers.

A "switch migration" = re-pointing one AP's OVS bridge from controller A to B via
`ovs-vsctl set-controller`. Measures the per-station ping reply gap around each
migration (real migration blackout) against non-migrating stations.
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

RYU = "/opt/ryu-venv/bin/ryu-manager"
CTRL_APP = "/tmp/tier2_controller.py"
PORTS = [6653, 6654, 6655]
N_AP = 15
INTERVAL = 0.01


def start_ryu():
    procs = []
    for k, p in enumerate(PORTS):
        procs.append(subprocess.Popen(
            [RYU, "--ofp-tcp-listen-port", str(p), "--wsapi-port", str(8080 + k), CTRL_APP],
            stdout=open(f"/tmp/ryu-scale-{k}.log", "w"), stderr=subprocess.STDOUT))
    time.sleep(4.0)
    return procs


def set_controller(ap_name: str, k: int, flush: bool = True):
    subprocess.run(["ovs-vsctl", "set-controller", ap_name, f"tcp:127.0.0.1:{PORTS[k]}"],
                   check=True)
    if flush:  # new master has no state: drop installed flows so it must relearn
        subprocess.run(["ovs-ofctl", "-O", "OpenFlow13", "del-flows", ap_name], check=False)


def get_controller(ap_name: str) -> str:
    out = subprocess.run(["ovs-vsctl", "get-controller", ap_name],
                         capture_output=True, text=True, check=False)
    return out.stdout.strip()


def parse_ping(path: str):
    rows = []
    for line in pathlib.Path(path).read_text().splitlines():
        m = re.match(r"\[(\d+\.\d+)\].*icmp_seq=(\d+).*time=([\d.]+)", line)
        if m:
            rows.append((float(m.group(1)), int(m.group(2)), float(m.group(3))))
    return rows


def window_gap(rows, t0, t1):
    ts = [r[0] for r in rows if t0 <= r[0] <= t1]
    if len(ts) < 2:
        return None
    return max(b - a for a, b in zip(ts, ts[1:]))


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--migrations", type=int, default=6)
    ap_.add_argument("--spacing", type=float, default=6.0)
    ap_.add_argument("--output", default="/tmp/tier2_scale.json")
    args = ap_.parse_args()
    setLogLevel("warning")
    ryu = start_ryu()
    net = Mininet_wifi(autoAssociation=False)
    try:
        core = net.addSwitch("s0", protocols="OpenFlow13")
        server = net.addHost("srv", ip="10.0.0.200/24", mac="00:00:00:00:02:00")
        aps, stas = [], []
        for i in range(N_AP):
            x = 20 + 40 * (i % 5)
            y = 20 + 40 * (i // 5)
            aps.append(net.addAccessPoint(f"ap{i+1}", ssid="rsu", channel=str(1 + (i % 3) * 5),
                                          position=f"{x},{y},0", protocols="OpenFlow13"))
            stas.append(net.addStation(f"sta{i+1}", ip=f"10.0.0.{i+1}/24",
                                       mac=f"00:00:00:00:01:{i+1:02x}",
                                       position=f"{x+2},{y},0"))
        cs = [net.addController(f"c{k}", controller=RemoteController, ip="127.0.0.1", port=p)
              for k, p in enumerate(PORTS)]
        net.setPropagationModel(model="logDistance", exp=5)
        net.configureNodes()
        net.addLink(core, server)
        for a, s in zip(aps, stas):
            net.addLink(a, core)
            net.addLink(s, a)
        net.build()
        for c in cs:
            c.start()
        core.start([cs[0]])
        owner = {}
        for i, a in enumerate(aps):
            owner[a.name] = i % 3
            a.start([cs[i % 3]])
        time.sleep(3.0)

        ready = 0
        for _ in range(30):
            ready = sum("1 received" in s.cmd("ping -c 1 -W 1 10.0.0.200") for s in stas)
            if ready == N_AP:
                break
            time.sleep(1.0)
        info(f"READY {ready}/{N_AP}\n")

        dur = 5.0 + args.migrations * args.spacing + 5.0
        for i, s in enumerate(stas):
            s.cmd(f"rm -f /tmp/sc_ping_{i}.log; ping -D -i {INTERVAL} -W 0.1 -w {int(dur)} "
                  f"10.0.0.200 > /tmp/sc_ping_{i}.log 2>&1 &")
        time.sleep(5.0)
        events = []
        for m in range(args.migrations):
            i = (m * 4 + 1) % N_AP
            a = aps[i]
            src = owner[a.name]
            dst = (src + 1) % 3
            t = time.time()
            before = get_controller(a.name)
            set_controller(a.name, dst)
            after = get_controller(a.name)
            owner[a.name] = dst
            events.append({"ap": a.name, "idx": i, "src": src, "dst": dst,
                           "t": t, "controller_before": before,
                           "controller_after": after,
                           "controller_changed": f":{PORTS[dst]}" in after})
            time.sleep(args.spacing)
        time.sleep(6.0)
        for s in stas:
            s.cmd("pkill -f 'ping -D' 2>/dev/null || true")

        logs = [parse_ping(f"/tmp/sc_ping_{i}.log") for i in range(N_AP)]
        migrated = {e["idx"] for e in events}
        for e in events:
            rows = logs[e["idx"]]
            e["gap_s"] = window_gap(rows, e["t"] - 0.5, e["t"] + 4.0)
            e["replies"] = len(rows)
        base = [window_gap(logs[i], events[0]["t"] - 0.5, events[-1]["t"] + 4.0)
                for i in range(N_AP) if i not in migrated]
        out = {"ready": ready, "events": events,
               "baseline_gap_s": [b for b in base if b is not None],
               "dur_s": dur, "interval_s": INTERVAL}
        pathlib.Path(args.output).write_text(json.dumps(out, indent=2) + "\n")
        print("wrote", args.output)
    finally:
        net.stop()
        for p in ryu:
            p.terminate()


if __name__ == "__main__":
    main()
