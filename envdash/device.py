import os
import xml.etree.ElementTree as ET

from ncclient import NCClientError, manager

NS = {
    "native": "http://cisco.com/ns/yang/Cisco-IOS-XE-native",
    "oper": "http://cisco.com/ns/yang/Cisco-IOS-XE-interfaces-oper",
}
FILTER = f"""
<filter type="subtree">
  <native xmlns="{NS['native']}">
    <hostname/>
    <version/>
  </native>
  <interfaces xmlns="{NS['oper']}">
    <interface>
      <name/>
      <description/>
      <ipv4/>
      <admin-status/>
      <oper-status/>
    </interface>
  </interfaces>
</filter>
"""


class DeviceError(Exception):
    pass


def settings():
    host = os.getenv("NETCONF_HOST")
    if not host:
        raise DeviceError("NETCONF_HOST is not set")
    return {
        "host": host,
        "port": int(os.getenv("NETCONF_PORT", "830")),
        "username": os.getenv("NETCONF_USER"),
        "password": os.getenv("NETCONF_PASS"),
    }


def state(value):
    value = (value or "").lower()
    return "up" if value.endswith(("ready", "up")) else "down"


def address(value):
    return "" if value in ("", "0.0.0.0") else value


def parse(xml):
    root = ET.fromstring(xml)
    interfaces = []
    for item in root.iterfind(".//oper:interfaces/oper:interface", NS):
        interfaces.append({
            "name": item.findtext("oper:name", "", NS),
            "description": item.findtext("oper:description", "", NS),
            "ipv4": address(item.findtext("oper:ipv4", "", NS)),
            "admin": state(item.findtext("oper:admin-status", "", NS)),
            "oper": state(item.findtext("oper:oper-status", "", NS)),
        })
    return {
        "hostname": root.findtext(".//native:native/native:hostname", "unknown", NS),
        "version": root.findtext(".//native:native/native:version", "", NS),
        "interfaces": interfaces,
    }


def fetch_device():
    cfg = settings()
    try:
        with manager.connect(
            **cfg,
            hostkey_verify=False,
            look_for_keys=False,
            allow_agent=False,
            device_params={"name": "iosxe"},
            timeout=20,
        ) as conn:
            reply = conn.get(filter=FILTER)
    except (NCClientError, OSError) as exc:
        raise DeviceError(f"Could not reach {cfg['host']}: {exc}") from exc
    return parse(reply.data_xml)
