import os
import xml.etree.ElementTree as ET

import requests
import urllib3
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
RESTCONF_PATHS = {
    "hostname": "Cisco-IOS-XE-native:native/hostname",
    "version": "Cisco-IOS-XE-native:native/version",
    "interfaces": "Cisco-IOS-XE-interfaces-oper:interfaces/interface",
}
RESTCONF_HEADERS = {"Accept": "application/yang-data+json"}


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
    return "" if value in ("", "0.0.0.0", None) else value


def interface(name, description, ipv4, admin, oper):
    return {
        "name": name or "",
        "description": description or "",
        "ipv4": address(ipv4),
        "admin": state(admin),
        "oper": state(oper),
    }


def parse(xml):
    root = ET.fromstring(xml)
    interfaces = [
        interface(
            item.findtext("oper:name", "", NS),
            item.findtext("oper:description", "", NS),
            item.findtext("oper:ipv4", "", NS),
            item.findtext("oper:admin-status", "", NS),
            item.findtext("oper:oper-status", "", NS),
        )
        for item in root.iterfind(".//oper:interfaces/oper:interface", NS)
    ]
    return {
        "hostname": root.findtext(".//native:native/native:hostname", "unknown", NS),
        "version": root.findtext(".//native:native/native:version", "", NS),
        "interfaces": interfaces,
        "method": "NETCONF",
    }


def fetch_netconf(cfg):
    try:
        with manager.connect(
            **cfg,
            hostkey_verify=False,
            look_for_keys=False,
            allow_agent=False,
            device_params={"name": "iosxe"},
            timeout=10,
        ) as conn:
            reply = conn.get(filter=FILTER)
    except (NCClientError, OSError) as exc:
        raise DeviceError(f"NETCONF to {cfg['host']}:{cfg['port']} failed: {exc}") from exc
    return parse(reply.data_xml)


def restconf_get(cfg, path):
    port = os.getenv("RESTCONF_PORT", "443")
    url = f"https://{cfg['host']}:{port}/restconf/data/{path}"
    try:
        resp = requests.get(
            url,
            headers=RESTCONF_HEADERS,
            auth=(cfg["username"], cfg["password"]),
            verify=False,
            timeout=20,
        )
    except requests.RequestException as exc:
        raise DeviceError(f"RESTCONF to {cfg['host']} failed: {exc}") from exc
    if resp.status_code != 200:
        raise DeviceError(f"RESTCONF to {cfg['host']} returned {resp.status_code}")
    try:
        return resp.json()
    except ValueError as exc:
        raise DeviceError(f"RESTCONF to {cfg['host']} did not return JSON") from exc


def first_value(data):
    return next(iter(data.values()), "") if isinstance(data, dict) else ""


def fetch_restconf(cfg):
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    hostname = first_value(restconf_get(cfg, RESTCONF_PATHS["hostname"])) or "unknown"
    version = first_value(restconf_get(cfg, RESTCONF_PATHS["version"]))
    items = first_value(restconf_get(cfg, RESTCONF_PATHS["interfaces"])) or []
    interfaces = [
        interface(i.get("name"), i.get("description"), i.get("ipv4"), i.get("admin-status"), i.get("oper-status"))
        for i in items
    ]
    return {"hostname": hostname, "version": version, "interfaces": interfaces, "method": "RESTCONF"}


def fetch_device():
    cfg = settings()
    try:
        return fetch_netconf(cfg)
    except DeviceError as netconf_error:
        try:
            return fetch_restconf(cfg)
        except DeviceError as restconf_error:
            raise DeviceError(f"{netconf_error}; {restconf_error}") from restconf_error
