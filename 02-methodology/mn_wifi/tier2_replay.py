#!/usr/bin/env python3
"""Replay a B4 migration schedule on the 15-AP/3-controller Tier-2 topology."""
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
from tier2_scale import PORTS, RYU, CTRL_APP, N_AP, INTERVAL, start_ryu, set_controller, get_controller, parse_ping, window_gap

ap_ = argparse.ArgumentParser()
ap_.add_argument("--schedule", required=True)
ap_.add_argument("--output", default="/tmp/tier2_replay.json")
ap_.add_argument("--max-events", type=int, default=0)
args = ap_.parse_args()
setLogLevel("warning")
ryu = start_ryu()
net = Mininet_wifi(autoAssociation=False)
try:
    core = net.addSwitch("s0", protocols="OpenFlow13")
    server = net.addHost("srv", ip="10.0.0.200/24", mac="00:00:00:00:02:00")
    aps, stas = [], []
    for i in range(N_AP):
        x = 20 + 40 * (i % 5); y = 20 + 40 * (i // 5)
        aps.append(net.addAccessPoint(f"ap{i+1}", ssid="rsu", channel=str(1 + (i % 3) * 5),
                                      position=f"{x},{y},0", protocols="OpenFlow13"))
        stas.append(net.addStation(f"sta{i+1}", ip=f"10.0.0.{i+1}/24",
                                   mac=f"00:00:00:00:01:{i+1:02x}", position=f"{x+2},{y},0"))
    cs = [net.addController(f"c{k}", controller=RemoteController, ip="127.0.0.1", port=p)
          for k, p in enumerate(PORTS)]
    net.setPropagationModel(model="logDistance", exp=5)
    net.configureNodes(); net.addLink(core, server)
    for a, s in zip(aps, stas):
        net.addLink(a, core); net.addLink(s, a)
    net.build()
    for c in cs: c.start()
    core.start([cs[0]])
    for i, a in enumerate(aps): a.start([cs[i % 3]])
    time.sleep(3)
    ready = 0
    for _ in range(30):
        ready = sum("1 received" in s.cmd("ping -c 1 -W 1 10.0.0.200") for s in stas)
        if ready == N_AP: break
        time.sleep(1)
    info(f"READY {ready}/{N_AP}\n")
    sched = json.loads(pathlib.Path(args.schedule).read_text())
    events = sched["events"][:args.max_events] if args.max_events else sched["events"]
    dur = (events[-1]["time_s"] + 8) if events else 10
    for i, s in enumerate(stas):
        s.cmd(f"rm -f /tmp/rp_ping_{i}.log; ping -D -i {INTERVAL} -W 0.1 -w {int(dur) + 2} "
              f"10.0.0.200 > /tmp/rp_ping_{i}.log 2>&1 &")
    t0 = time.time() + 2.0
    done = []
    for e in events:
        delay = t0 + float(e["time_s"]) - time.time()
        if delay > 0: time.sleep(delay)
        a = aps[int(e["ap_index"])]
        before = get_controller(a.name)
        set_controller(a.name, int(e["to_ctrl"]))
        after = get_controller(a.name)
        done.append({"ap": a.name, "tick": e["tick"], "time_s": e["time_s"],
                     "src": e["from_ctrl"], "dst": e["to_ctrl"], "t": time.time(),
                     "before": before, "after": after,
                     "changed": f":{PORTS[int(e['to_ctrl'])]}" in after})
    time.sleep(5)
    for s in stas: s.cmd("pkill -f 'ping -D' 2>/dev/null || true")
    logs = [parse_ping(f"/tmp/rp_ping_{i}.log") for i in range(N_AP)]
    for e in done:
        e["gap_s"] = window_gap(logs[int(e["ap"].replace("ap", "")) - 1], e["t"] - 0.5, e["t"] + 2.0)
    out = {"schedule": args.schedule, "ready": ready, "events": done,
           "n_events": len(done), "duration_s": dur}
    pathlib.Path(args.output).write_text(json.dumps(out, indent=2) + "\n")
    print("wrote", args.output)
finally:
    net.stop()
    for p in ryu: p.terminate()
