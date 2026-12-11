import os
import unittest
from unittest.mock import MagicMock, patch

from ncclient.transport.errors import SSHError

from envdash.device import DeviceError, fetch_device, parse, state

REPLY = """
<data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native">
    <version>17.12</version>
    <hostname>edge-rtr-01</hostname>
  </native>
  <interfaces xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper">
    <interface>
      <name>GigabitEthernet1</name>
      <description>WAN</description>
      <ipv4>10.10.20.48</ipv4>
      <admin-status>if-state-up</admin-status>
      <oper-status>if-oper-state-ready</oper-status>
    </interface>
    <interface>
      <name>GigabitEthernet2</name>
      <ipv4>0.0.0.0</ipv4>
      <admin-status>if-state-up</admin-status>
      <oper-status>if-oper-state-no-pass</oper-status>
    </interface>
  </interfaces>
</data>
"""
ENV = {"NETCONF_HOST": "router.example.com", "NETCONF_USER": "admin", "NETCONF_PASS": "secret"}


class ParseTest(unittest.TestCase):
    def test_state(self):
        self.assertEqual(state("if-oper-state-ready"), "up")
        self.assertEqual(state("if-state-up"), "up")
        self.assertEqual(state("if-oper-state-no-pass"), "down")
        self.assertEqual(state(None), "down")

    def test_parse_reply(self):
        device = parse(REPLY)
        self.assertEqual(device["hostname"], "edge-rtr-01")
        self.assertEqual(device["version"], "17.12")
        self.assertEqual(len(device["interfaces"]), 2)
        first, second = device["interfaces"]
        self.assertEqual(first["ipv4"], "10.10.20.48")
        self.assertEqual(first["oper"], "up")
        self.assertEqual(second["ipv4"], "")
        self.assertEqual(second["admin"], "up")
        self.assertEqual(second["oper"], "down")


class FetchTest(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_missing_host(self):
        with self.assertRaisesRegex(DeviceError, "NETCONF_HOST"):
            fetch_device()

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.manager.connect")
    def test_fetch(self, connect):
        conn = MagicMock()
        conn.get.return_value.data_xml = REPLY
        connect.return_value.__enter__.return_value = conn
        device = fetch_device()
        self.assertEqual(device["hostname"], "edge-rtr-01")
        self.assertEqual(connect.call_args.kwargs["port"], 830)
        self.assertEqual(connect.call_args.kwargs["host"], "router.example.com")

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.manager.connect", side_effect=SSHError("connection refused"))
    def test_unreachable(self, connect):
        with self.assertRaisesRegex(DeviceError, "Could not reach"):
            fetch_device()

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.manager.connect", side_effect=TimeoutError("timed out"))
    def test_timeout(self, connect):
        with self.assertRaises(DeviceError):
            fetch_device()
