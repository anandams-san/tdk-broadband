#########################################################################
# If not stated otherwise in this file or this component's Licenses.txt
# file the following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#########################################################################

import ipaddress
import json
import re
import time

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from tdkbE2EUtility import (
    clientConnect as connect_client,
    clientDisconnect as disconnect_client,
)
from dhcpv6_support import (
    analyze_capture,
    capture_paths,
    cleanup_analyzer_capture,
    cleanup_client_capture,
    client_flush_global_addresses,
    client_global_addresses,
    client_refresh_network,
    client_router_solicit,
    client_sysctl_get,
    client_sysctl_set,
    client_wait_global_address,
    create_result_step,
    fetch_to_analyzer,
    start_client_capture,
    stop_client_capture,
)


test_name = "TS_DHCPv6_LAN_Temp_Life"
ip = <ipaddress>
port = <port>
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
for library in (sysobj, e2eobj):
    library.configureTestCase(ip,port,test_name)
load_results = [sysobj.getLoadModuleResult(), e2eobj.getLoadModuleResult()]
for load_result in load_results:
    print(f"[LIB LOAD STATUS] : {load_result}")

final_status = "FAILURE"
paths = None
client_connected = False
capture_attempted = False
capture_active = False
analyzer_file_created = False
privacy_change_attempted = False
original_sysctls = {}
step = 1

if all("SUCCESS" in result.upper() for result in load_results):
    sysobj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(e2eobj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")
        lan_interface = tdkbE2EUtility.lan_interface
        if not lan_interface:
            raise ValueError("Configure LAN_INTERFACE in the active device config")
        paths = capture_paths(test_name, "LAN")["LAN"]
        client_connected = connect_client("LAN") == "SUCCESS"
        if not client_connected:
            raise RuntimeError("Unable to connect to the LAN client")

        print(f"\nTEST STEP {step}: Save the original privacy-address sysctls.")
        print(f"EXPECTED RESULT {step}: use_tempaddr and both lifetime limits are readable.")
        for key in ("use_tempaddr", "temp_prefered_lft", "temp_valid_lft"):
            ok, value, rc = client_sysctl_get(lan_interface, key)
            value = value.strip()
            valid_value = value.isdigit() or (
                key == "use_tempaddr" and value == "-1"
            )
            if not ok or rc != 0 or not valid_value:
                raise RuntimeError(f"Unable to read {key}: {value}")
            original_sysctls[key] = value
        step_obj = create_result_step(sysobj, "Save original privacy-address sysctls")
        step_obj.setResultStatus("SUCCESS")
        print(f"ACTUAL RESULT {step}: {original_sysctls}")
        print("[TEST EXECUTION RESULT] : SUCCESS")
        step = step + 1

        step_obj = create_result_step(sysobj, "Capture a LAN RA for PIO lifetimes")
        print(f"\nTEST STEP {step}: Analyze the captured LAN Router Advertisement PIO.")
        print(
            f"EXPECTED RESULT {step}: At least one RA has a usable autonomous /64 PIO "
            "with positive preferred and valid lifetimes, and preferred lifetime does "
            "not exceed valid lifetime."
        )
        capture_attempted = True
        capture_ok, capture_output, capture_rc = start_client_capture(
            lan_interface, paths, "icmp6",
        )
        capture_active = capture_ok and capture_rc == 0
        if capture_active:
            solicitation_ok, solicitation_output, solicitation_rc = (
                client_router_solicit(lan_interface)
            )
            if solicitation_ok and solicitation_rc == 0:
                time.sleep(1)
            stop_ok, stop_output, stop_rc = stop_client_capture(paths)
            capture_active = not (stop_ok and stop_rc == 0)
            if solicitation_ok and solicitation_rc == 0 and stop_ok and stop_rc == 0:
                analyzer_file_created = True
                transfer_ok, transfer_details = fetch_to_analyzer(
                    "LAN", paths["pcap"], paths["analyzer"],
                )
                if transfer_ok:
                    pio_ok, pio_details = analyze_capture(
                        paths["analyzer"], "ra_pio",
                    )
                    try:
                        pio_analysis = json.loads(pio_details)
                    except (TypeError, ValueError):
                        pio_analysis = {}
                else:
                    pio_ok = False
                    pio_details = transfer_details
                    pio_analysis = {}
            else:
                pio_ok = False
                pio_details = (
                    f"rdisc6={solicitation_output}; capture stop={stop_output}"
                )
                pio_analysis = {}
        else:
            pio_ok = False
            pio_details = capture_output
            pio_analysis = {}
        usable_prefixes = pio_analysis.get("usable_prefixes", [])
        step_ok = pio_ok and pio_analysis.get("passed") is True and bool(usable_prefixes)
        step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
        print(
            f"ACTUAL RESULT {step}: "
            f"{dhcpv6_support.summarize_capture_result(pio_details) if pio_analysis else pio_details}; "
            f"usable PIO count={len(usable_prefixes)}"
        )
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
        step = step + 1

        if step_ok:
            step_obj = create_result_step(sysobj, "Record a stable SLAAC address")
            print(f"\nTEST STEP {step}: Refresh the LAN interface and record a stable address.")
            print(f"EXPECTED RESULT {step}: A stable global address belongs to the advertised /64.")
            refresh_ok, refresh_details, refresh_rc = client_refresh_network(
                lan_interface, source="LAN",
            )
            wait_seconds = int(tdkbE2EUtility.slaac_wait_sec or "30")
            wait_ok, wait_details, wait_rc = client_wait_global_address(
                lan_interface, wait_seconds,
            )
            address_ok, address_output, address_rc = client_global_addresses(
                lan_interface, oneline=True,
            )
            stable_address = None
            stable_pio = None
            for line in address_output.splitlines():
                fields = line.split()
                if "inet6" not in fields or any(
                    flag in fields for flag in ("temporary", "tentative", "dadfailed")
                ):
                    continue
                try:
                    candidate = ipaddress.IPv6Interface(
                        fields[fields.index("inet6") + 1]
                    ).ip
                except (ValueError, IndexError):
                    continue
                if not candidate.is_global:
                    continue
                for pio in usable_prefixes:
                    if candidate in ipaddress.IPv6Network(pio["prefix"], strict=False):
                        stable_address = candidate
                        stable_pio = pio
                        break
                if stable_address is not None:
                    break
            stable_ok = (
                refresh_ok and refresh_rc == 0
                and wait_ok and wait_rc == 0
                and address_ok and address_rc == 0
                and stable_address is not None
            )
            step_obj.setResultStatus("SUCCESS" if stable_ok else "FAILURE")
            print(
                f"ACTUAL RESULT {step}: stable={stable_address}; PIO="
                f"{stable_pio}; refresh={refresh_details}; "
                f"address wait={wait_details}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stable_ok else 'FAILURE'}")
            step = step + 1

            if stable_ok:
                step_obj = create_result_step(sysobj, "Enable privacy addresses and inspect lifetimes")
                print(f"\nTEST STEP {step}: Enable temporary addresses and regenerate LAN SLAAC.")
                print(f"EXPECTED RESULT {step}: A distinct temporary address uses the PIO and respects both lifetime limits.")
                privacy_change_attempted = True
                enable_ok, enable_details, enable_rc = client_sysctl_set(
                    lan_interface, (("use_tempaddr", "2"),),
                )
                flush_ok, flush_details, flush_rc = client_flush_global_addresses(
                    lan_interface,
                )
                solicitation_ok, solicitation_details, solicitation_rc = (
                    client_router_solicit(lan_interface)
                )
                wait_seconds = int(tdkbE2EUtility.slaac_wait_sec or "30")
                wait_ok, wait_details, wait_rc = client_wait_global_address(
                    lan_interface, wait_seconds,
                )
                address_ok, address_output, address_rc = client_global_addresses(
                    lan_interface, oneline=True,
                )
                temporary_addresses = []
                if address_ok and address_rc == 0:
                    for line in address_output.splitlines():
                        fields = line.split()
                        if "inet6" not in fields or "temporary" not in fields:
                            continue
                        try:
                            address = ipaddress.IPv6Interface(
                                fields[fields.index("inet6") + 1]
                            ).ip
                        except (ValueError, IndexError):
                            continue
                        preferred = re.search(r"\bpreferred_lft\s+(\d+)sec", line)
                        valid = re.search(r"\bvalid_lft\s+(\d+)sec", line)
                        if address.is_global and preferred and valid:
                            temporary_addresses.append({
                                "address": address,
                                "preferred_lft": int(preferred.group(1)),
                                "valid_lft": int(valid.group(1)),
                            })
                pio_network = ipaddress.IPv6Network(
                    stable_pio["prefix"], strict=False,
                )
                max_preferred = min(
                    int(stable_pio["preferred_lifetime"]),
                    int(original_sysctls["temp_prefered_lft"]),
                )
                max_valid = min(
                    int(stable_pio["valid_lifetime"]),
                    int(original_sysctls["temp_valid_lft"]),
                )
                lifetime_ok = any(
                    item["address"] != stable_address
                    and item["address"] in pio_network
                    and item["preferred_lft"] <= max_preferred
                    and item["valid_lft"] <= max_valid
                    for item in temporary_addresses
                )
                result_ok = (
                    enable_ok and enable_rc == 0
                    and flush_ok and flush_rc == 0
                    and solicitation_ok and solicitation_rc == 0
                    and wait_ok and wait_rc == 0
                    and address_ok and address_rc == 0
                    and lifetime_ok
                )
                step_obj.setResultStatus("SUCCESS" if result_ok else "FAILURE")
                print(
                    f"ACTUAL RESULT {step}: addresses={temporary_addresses}; "
                    f"preferred limit={max_preferred}; valid limit={max_valid}; "
                    f"enable={enable_details}; flush={flush_details}; "
                    f"solicitation={solicitation_details}; wait={wait_details}"
                )
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if result_ok else 'FAILURE'}")
                if result_ok:
                    final_status = "SUCCESS"
                step = step + 1
    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        final_status = "FAILURE"
        sysobj.setLoadModuleStatus("FAILURE")
        e2eobj.setLoadModuleStatus("FAILURE")
    finally:
        if (
            (privacy_change_attempted or capture_attempted)
            and not client_connected
        ):
            client_connected = connect_client("LAN") == "SUCCESS"
        if privacy_change_attempted and len(original_sysctls) == 3:
            if client_connected:
                restore_first = client_sysctl_set(
                    lan_interface,
                    (("use_tempaddr", original_sysctls["use_tempaddr"]),
                     ("temp_prefered_lft", original_sysctls["temp_prefered_lft"])),
                )
                restore_last = client_sysctl_set(
                    lan_interface, (("temp_valid_lft", original_sysctls["temp_valid_lft"]),),
                )
                if not (
                    restore_first[0] and restore_first[2] == 0
                    and restore_last[0] and restore_last[2] == 0
                ):
                    final_status = "FAILURE"
                    print(f"Privacy sysctl restoration failed: {restore_first}; {restore_last}")
                restored_values = {}
                for key, expected_value in original_sysctls.items():
                    read_ok, value, read_rc = client_sysctl_get(
                        lan_interface, key,
                    )
                    restored_values[key] = value.strip() if read_ok else value
                    if (
                        not read_ok or read_rc != 0
                        or value.strip() != expected_value
                    ):
                        final_status = "FAILURE"
                if restored_values != original_sysctls:
                    final_status = "FAILURE"
                print(f"Privacy sysctl restoration readback: {restored_values}")
                refresh_ok, refresh_details, refresh_rc = client_refresh_network(
                    lan_interface, source="LAN",
                )
                if not refresh_ok or refresh_rc != 0:
                    final_status = "FAILURE"
                    print(f"LAN refresh after sysctl restoration failed: {refresh_details}")
            else:
                final_status = "FAILURE"
                print("Unable to reconnect and restore privacy sysctls")
        if paths and capture_attempted and client_connected:
            if capture_active:
                stop_ok, stop_details, stop_rc = stop_client_capture(paths)
                if not stop_ok or stop_rc != 0:
                    final_status = "FAILURE"
                    print(f"RA capture stop failed: {stop_details}")
            cleanup_ok, cleanup_details, cleanup_rc = cleanup_client_capture(paths)
            if not cleanup_ok or cleanup_rc != 0:
                final_status = "FAILURE"
                print(f"Client capture cleanup failed: {cleanup_details}")
        elif paths and capture_attempted:
            final_status = "FAILURE"
            print("Unable to reconnect to LAN client for capture cleanup")
        if paths and analyzer_file_created:
            cleanup_ok, cleanup_details = cleanup_analyzer_capture(
                paths["analyzer"],
            )
            if not cleanup_ok:
                final_status = "FAILURE"
                print(f"Analyzer capture cleanup failed: {cleanup_details}")
        if client_connected and disconnect_client() != "SUCCESS":
            final_status = "FAILURE"
        sysobj.unloadModule("sysutil")
        e2eobj.unloadModule("tdkb_e2e")
else:
    sysobj.setLoadModuleStatus("FAILURE")
    e2eobj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" in load_results[0].upper():
        sysobj.unloadModule("sysutil")
    if "SUCCESS" in load_results[1].upper():
        e2eobj.unloadModule("tdkb_e2e")
    for module_name, load_result in zip(("sysutil", "tdkb_e2e"), load_results):
        if "SUCCESS" not in load_result.upper():
            print(f"Failed to load {module_name} module")
    print("Module loading failed")

print(f"TEST CASE EXECUTION STATUS : {final_status}")
