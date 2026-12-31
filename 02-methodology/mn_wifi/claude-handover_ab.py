#!/usr/bin/env python3
"""A/B handover test for Mininet-WiFi 2.7 + OVS + Ryu (start roam_switch.py first).

sudo python3 handover_ab.py --bridged   # APs relay between stations (default hostapd)
sudo python3 handover_ab.py             # ap_isolate=1, all traffic goes through OVS
Run `sudo mn -c` between the two. Needs arping.
"""
import re
import shutil
import sys
import time

from mininet.log import setLogLevel
from mininet.node import RemoteController
from mn_wifi.net import Mininet_wifi
from mn_wifi.node import OVSKernelAP

TRIALS = 10
ISOLATE = '--bridged' not in sys.argv


def wait_link(sta, bssid, timeout=3.0):
    """iw connect returns before association finishes, so poll for it."""
    end = time.time() + timeout
    while time.time() < end:
        out = sta.cmd('iw dev %s link' % sta.wintfs[0].name)
        if bssid.lower() in out.lower():
            return True
        time.sleep(0.05)
    return False


def has_station(ap, mac):
    out = ap.cmd('iw dev %s station dump' % ap.wintfs[0].name)
    return mac.lower() in out.lower()


def loss_of(ping_output):
    found = re.search(r'([\d.]+)% packet loss', ping_output)
    return float(found.group(1)) if found else 100.0


def trial(number, sta1, sta2, old, new):
    mac = sta2.wintfs[0].mac
    ping = sta1.popen(['ping', '-D', '-i', '0.1', '-W', '0.2', '-w', '8', sta2.IP()])
    time.sleep(1)
    sta2.setAssociation(new)
    joined = wait_link(sta2, new.wintfs[0].mac)
    sta2.cmd('arping -c 1 -U -I %s %s' % (sta2.wintfs[0].name, sta2.IP()))
    out = ping.communicate()[0].decode()

    stamps = [float(t) for t in re.findall(r'\[([\d.]+)\] \d+ bytes from', out)]
    gap = max((b - a for a, b in zip(stamps, stamps[1:])), default=float('nan'))
    loss, stale = loss_of(out), has_station(old, mac)
    print('trial %2d %s->%s joined=%s loss=%.1f%% max_gap=%.2fs stale_on_old=%s'
          % (number, old.name, new.name, joined, loss, gap, stale))

    if loss > 50 and stale:  # decisive check: remove only the old AP's entry
        print('  ', old.cmd('hostapd_cli -i %s disassociate %s'
                            % (old.wintfs[0].name, mac)).strip())
        time.sleep(0.3)
        retest = sta1.cmd('ping -c 5 -i 0.2 -W 1 %s' % sta2.IP())
        print('   after removing stale entry: loss=%.0f%%' % loss_of(retest))


def main():
    if not shutil.which('arping'):
        sys.exit('install arping first (apt install iputils-arping)')
    net = Mininet_wifi(controller=RemoteController, accessPoint=OVSKernelAP,
                       autoAssociation=False)
    sta1 = net.addStation('sta1', mac='00:00:00:00:00:01', ip='10.0.0.1/24',
                          position='10,30,0')
    sta2 = net.addStation('sta2', mac='00:00:00:00:00:02', ip='10.0.0.2/24',
                          position='12,30,0')
    ap_args = dict(ssid='ap1', mode='g', range=35, protocols='OpenFlow13',
                   client_isolation=ISOLATE)
    ap1 = net.addAccessPoint('ap1', channel='1', position='15,30,0', **ap_args)
    ap2 = net.addAccessPoint('ap2', channel='6', position='30,30,0', **ap_args)
    c0 = net.addController('c0', controller=RemoteController,
                           ip='127.0.0.1', port=6653)

    net.configureNodes()
    net.addLink(ap1, ap2)
    net.addLink(sta1, ap1)
    net.addLink(sta2, ap1)
    try:
        net.build()
        c0.start()
        ap1.start([c0])
        ap2.start([c0])
        time.sleep(3)
        print('mode:', 'isolated' if ISOLATE else 'bridged')
        sta1.cmd('ping -c 3 -W 1 %s' % sta2.IP())
        old, new = ap1, ap2
        for number in range(1, TRIALS + 1):
            trial(number, sta1, sta2, old, new)
            old, new = new, old
            time.sleep(3)
    finally:
        net.stop()


if __name__ == '__main__':
    setLogLevel('warning')
    main()
