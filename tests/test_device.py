import os
import unittest
from unittest.mock import MagicMock, patch

import requests

from ncclient.transport.errors import SSHError

from envdash.device import DeviceError, fetch_device, fetch_restconf, parse, settings, state
from tests.helpers import response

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
        self.assertEqual(device["method"], "NETCONF")


RESTCONF = {
    "Cisco-IOS-XE-native:native/hostname": {"Cisco-IOS-XE-native:hostname": "edge-rtr-01"},
    "Cisco-IOS-XE-native:native/version": {"Cisco-IOS-XE-native:version": "17.12"},
    "Cisco-IOS-XE-interfaces-oper:interfaces/interface": {"Cisco-IOS-XE-interfaces-oper:interface": [
        {"name": "GigabitEthernet1", "description": "WAN", "ipv4": "10.10.20.48",
         "admin-status": "if-state-up", "oper-status": "if-oper-state-ready"},
        {"name": "GigabitEthernet2", "ipv4": "0.0.0.0",
         "admin-status": "if-state-up", "oper-status": "if-oper-state-no-pass"},
    ]},
}


def restconf_reply(url, **kwargs):
    for path, data in RESTCONF.items():
        if url.endswith(path):
            return response(200, data)
    return response(404)


class RestconfTest(unittest.TestCase):
    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.requests.get", side_effect=restconf_reply)
    def test_parses_json(self, get):
        device = fetch_restconf(settings())
        self.assertEqual(device["hostname"], "edge-rtr-01")
        self.assertEqual(device["version"], "17.12")
        self.assertEqual(device["method"], "RESTCONF")
        first, second = device["interfaces"]
        self.assertEqual(first["oper"], "up")
        self.assertEqual(second["ipv4"], "")
        self.assertEqual(second["oper"], "down")
        url = get.call_args_list[0].args[0]
        self.assertTrue(url.startswith("https://router.example.com:443/restconf/data/"))
        self.assertEqual(get.call_args.kwargs["auth"], ("admin", "secret"))
        self.assertEqual(get.call_args.kwargs["headers"]["Accept"], "application/yang-data+json")

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.requests.get", return_value=response(401))
    def test_bad_login(self, get):
        with self.assertRaisesRegex(DeviceError, "401"):
            fetch_restconf(settings())


class FetchTest(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_missing_host(self):
        with self.assertRaisesRegex(DeviceError, "NETCONF_HOST"):
            fetch_device()

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.requests.get")
    @patch("envdash.device.manager.connect")
    def test_uses_netconf_first(self, connect, get):
        conn = MagicMock()
        conn.get.return_value.data_xml = REPLY
        connect.return_value.__enter__.return_value = conn
        device = fetch_device()
        self.assertEqual(device["method"], "NETCONF")
        self.assertEqual(connect.call_args.kwargs["port"], 830)
        self.assertEqual(connect.call_args.kwargs["host"], "router.example.com")
        get.assert_not_called()

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.requests.get", side_effect=restconf_reply)
    @patch("envdash.device.manager.connect", side_effect=SSHError("Could not open socket"))
    def test_falls_back_to_restconf(self, connect, get):
        device = fetch_device()
        self.assertEqual(device["method"], "RESTCONF")
        self.assertEqual(device["hostname"], "edge-rtr-01")

    @patch.dict(os.environ, ENV, clear=True)
    @patch("envdash.device.requests.get", side_effect=requests.ConnectionError("refused"))
    @patch("envdash.device.manager.connect", side_effect=TimeoutError("timed out"))
    def test_both_fail(self, connect, get):
        with self.assertRaisesRegex(DeviceError, "NETCONF .* RESTCONF"):
            fetch_device()
