"""Ryu OF13 learning switch for roaming stations behind client-isolated APs.

Run: ryu-manager --ofp-tcp-listen-port 6653 roam_switch.py
"""
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.lib.packet import ether_types, ethernet, packet
from ryu.ofproto import ofproto_v1_3


class RoamSwitch(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.wlan_ports = {}

    @staticmethod
    def add_flow(dp, priority, match, actions, idle=0):
        parser, ofp = dp.ofproto_parser, dp.ofproto
        inst = [parser.OFPInstructionActions(ofp.OFPIT_APPLY_ACTIONS, actions)]
        dp.send_msg(parser.OFPFlowMod(datapath=dp, priority=priority, match=match,
                                      instructions=inst, idle_timeout=idle))

    @staticmethod
    def delete_flows(dp, match):
        parser, ofp = dp.ofproto_parser, dp.ofproto
        dp.send_msg(parser.OFPFlowMod(datapath=dp, command=ofp.OFPFC_DELETE,
                                      table_id=ofp.OFPTT_ALL, out_port=ofp.OFPP_ANY,
                                      out_group=ofp.OFPG_ANY, match=match))

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def on_features(self, ev):
        dp = ev.msg.datapath
        parser, ofp = dp.ofproto_parser, dp.ofproto
        self.mac_to_port.pop(dp.id, None)
        self.delete_flows(dp, parser.OFPMatch())
        self.add_flow(dp, 0, parser.OFPMatch(),
                      [parser.OFPActionOutput(ofp.OFPP_CONTROLLER, ofp.OFPCML_NO_BUFFER)])
        dp.send_msg(parser.OFPPortDescStatsRequest(dp, 0))

    @set_ev_cls(ofp_event.EventOFPPortDescStatsReply, MAIN_DISPATCHER)
    def on_port_desc(self, ev):
        self.wlan_ports[ev.msg.datapath.id] = {
            p.port_no for p in ev.msg.body if b'-wlan' in p.name}

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def on_packet_in(self, ev):
        msg = ev.msg
        dp = msg.datapath
        parser, ofp = dp.ofproto_parser, dp.ofproto
        in_port = msg.match['in_port']
        eth = packet.Packet(msg.data).get_protocols(ethernet.ethernet)[0]
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        table = self.mac_to_port.setdefault(dp.id, {})
        if table.get(eth.src, in_port) != in_port:
            self.logger.info('s%s: %s moved to port %s', dp.id, eth.src, in_port)
            self.delete_flows(dp, parser.OFPMatch(eth_dst=eth.src))
        table[eth.src] = in_port

        out = table.get(eth.dst)
        if out is None:  # broadcast or unknown destination
            actions = [parser.OFPActionOutput(ofp.OFPP_FLOOD)]
            if in_port in self.wlan_ports.get(dp.id, ()):
                # the AP no longer relays between its own stations, so we must
                actions.append(parser.OFPActionOutput(ofp.OFPP_IN_PORT))
        else:
            port = ofp.OFPP_IN_PORT if out == in_port else out
            actions = [parser.OFPActionOutput(port)]
            self.add_flow(dp, 10, parser.OFPMatch(in_port=in_port, eth_src=eth.src,
                                                  eth_dst=eth.dst), actions, idle=5)

        dp.send_msg(parser.OFPPacketOut(datapath=dp, buffer_id=ofp.OFP_NO_BUFFER,
                                        in_port=in_port, actions=actions, data=msg.data))
