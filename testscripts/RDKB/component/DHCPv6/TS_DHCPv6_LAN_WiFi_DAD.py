##########################################################################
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
##########################################################################

from functools import partial
from time import sleep

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from tdkbE2EUtility import (
    clientConnect as connect_client,
    clientDisconnect as disconnect_client,
    wlanConnectWifiSsid as connect_wifi_client,
    wlanDisconnectWifiSsid as disconnect_wifi_client,
)
from dhcpv6_support import (
    create_result_step as initialize_result_step,
    analyze_capture,
    capture_paths,
    cleanup_analyzer_capture,
    cleanup_client_capture,
    client_flush_global_addresses,
    client_global_addresses,
    client_ipv6_settings,
    client_router_solicit,
    client_sysctl_set,
    fetch_to_analyzer,
    start_client_capture,
    stop_client_capture,
)

sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
create_result_step = partial(initialize_result_step, sysobj)
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
ip = <ipaddress>
port = <port>
test_name = "TS_DHCPv6_LAN_WiFi_DAD"
for library in (sysobj, e2eobj):
    library.configureTestCase(ip,port,test_name)
load_results = [sysobj.getLoadModuleResult(), e2eobj.getLoadModuleResult()]
for load_result in load_results:
    print(f"[LIB LOAD STATUS] : {load_result}")

test_failed = True
execution_complete = False
clients = []
first_step_obj = None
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
        wlan_interface = tdkbE2EUtility.wlan_interface
        wlan_ssid = tdkbE2EUtility.ssid_name
        wlan_password = tdkbE2EUtility.ssid_pwd
        lan_paths = capture_paths(test_name, "LAN")["LAN"]
        wlan_paths = capture_paths(test_name, "WLAN")["WLAN"]
        clients = [
            {
                "type": "LAN",
                "source": "LAN",
                "interface": lan_interface,
                "paths": lan_paths,
                "touched": False,
                "connected": False,
                "capture_attempted": False,
                "capture_active": False,
                "settings": [],
                "settings_changed": False,
                "settings_restored": True,
            },
            {
                "type": "WLAN",
                "source": "WLAN",
                "interface": wlan_interface,
                "paths": wlan_paths,
                "touched": False,
                "connected": False,
                "capture_attempted": False,
                "capture_active": False,
                "settings": [],
                "settings_changed": False,
                "settings_restored": True,
            },
        ]
        test_failed = False

        for client in clients:
            if test_failed:
                break

            client["touched"] = True
            client_type = client["type"]
            interface = client["interface"]
            paths = client["paths"]
            step += 1
            print(f"\nTEST STEP {step}: Validate the {client_type} client and inspect DAD settings")
            print(f"EXPECTED RESULT {step}: The interface is connected and accept_dad is enabled")
            step_obj = create_result_step(
                f"Step {step}: {client_type} client validation",
            )
            if first_step_obj is None:
                first_step_obj = step_obj
            if client_type == "WLAN":
                connection_result = connect_wifi_client(
                    wlan_ssid, wlan_password, client["interface"],
                )
                client["connected"] = connection_result == "SUCCESS"
            else:
                connection_result = connect_client("LAN")
                client["connected"] = connection_result == "SUCCESS"

            if client["connected"]:
                settings_ok, settings_output, _ = client_ipv6_settings(
                    interface, source=client_type,
                )
                settings_values = settings_output.split(",") if settings_ok else []
                if len(settings_values) == 3:
                    client["settings"] = settings_values
                    try:
                        dad_enabled = int(settings_values[0]) >= 1
                    except ValueError:
                        dad_enabled = False
                else:
                    dad_enabled = False
            else:
                settings_ok = False
                settings_output = connection_result
                dad_enabled = False
            step_ok = client["connected"] and settings_ok and dad_enabled
            step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
            print(f"ACTUAL RESULT {step}: {settings_output}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
            test_failed = not step_ok

            if not test_failed:
                step += 1
                print(f"\nTEST STEP {step}: Set RA autoconfiguration and start the {client_type} capture")
                print(f"EXPECTED RESULT {step}: RA/autoconf are enabled and ICMPv6/DHCPv6 capture starts")
                step_obj = create_result_step(
                    f"Step {step}: {client_type} capture setup",
                )
                client["settings_changed"] = True
                client["settings_restored"] = False
                set_ok, set_details, _ = client_sysctl_set(
                    interface, (("accept_ra", "2"), ("autoconf", "1")),
                    source=client_type,
                )
                if set_ok:
                    client["capture_attempted"] = True
                    capture_ok, capture_details, _ = start_client_capture(
                        client["interface"],
                        client["paths"],
                        "icmp6",
                        source=client_type,
                    )
                    client["capture_active"] = capture_ok
                else:
                    capture_ok = False
                    capture_details = "Sysctl setup failed"
                step_ok = set_ok and capture_ok
                step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
                print(
                    f"ACTUAL RESULT {step}: settings={set_details}; "
                    f"capture={capture_details}"
                )
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
                test_failed = not step_ok

            if not test_failed:
                step += 1
                print(f"\nTEST STEP {step}: Clear addresses and solicit an RA on {client_type}")
                print(f"EXPECTED RESULT {step}: A usable global SLAAC address is acquired")
                step_obj = create_result_step(
                    f"Step {step}: {client_type} SLAAC validation",
                )
                flush_ok, flush_details, _ = client_flush_global_addresses(
                    interface, source=client_type,
                )
                if flush_ok:
                    solicit_ok, solicit_details, _ = client_router_solicit(
                        interface, source=client_type,
                    )
                    if solicit_ok:
                        sleep(10 if client_type == "WLAN" else 2)
                        address_ok, address_output, _ = client_global_addresses(
                            interface, source=client_type,
                        )
                    else:
                        address_ok = False
                        address_output = solicit_details
                else:
                    solicit_ok = address_ok = False
                    solicit_details = address_output = flush_details
                usable_address = (
                    address_ok
                    and "inet6 " in address_output
                    and "tentative" not in address_output
                    and "dadfailed" not in address_output
                )
                step_ok = flush_ok and solicit_ok and usable_address
                step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
                print(
                    f"ACTUAL RESULT {step}: flush={flush_details}; "
                    f"solicit={solicit_details}; addresses={address_output}"
                )
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
                test_failed = not step_ok

            if not test_failed:
                step += 1
                print(f"\nTEST STEP {step}: Stop the {client_type} capture")
                print(f"EXPECTED RESULT {step}: The capture process stops and closes the PCAP")
                step_obj = create_result_step(
                    f"Step {step}: {client_type} capture stop",
                )
                stop_ok, stop_details, _ = stop_client_capture(paths, source=client_type)
                client["capture_active"] = not stop_ok
                step_ok = stop_ok
                step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
                print(f"ACTUAL RESULT {step}: {stop_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
                test_failed = not step_ok

            if not test_failed:
                step += 1
                print(f"\nTEST STEP {step}: Analyze {client_type} DAD and DHCPv6 capture contents")
                print(
                    f"EXPECTED RESULT {step}: At least one DAD Neighbor Solicitation "
                    "is present, no probed address is defended by a Neighbor Advertisement, "
                    "and no IA_PD option appears in the capture."
                )
                step_obj = create_result_step(
                    f"Step {step}: {client_type} capture analysis",
                )
                fetch_ok, fetch_details = fetch_to_analyzer(
                    client["source"], paths["pcap"], paths["analyzer"],
                )
                if fetch_ok:
                    analysis_ok, analysis_details = analyze_capture(
                        paths["analyzer"], "dad_and_no_ia_pd",
                    )
                else:
                    analysis_ok = False
                    analysis_details = fetch_details
                step_ok = fetch_ok and analysis_ok
                step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
                print(
                    f"ACTUAL RESULT {step}: Capture transfer to Packet Analyzer="
                    f"{'PASS' if fetch_ok else 'FAIL'}; "
                    f"{dhcpv6_support.summarize_capture_result(analysis_details) if fetch_ok else 'Analysis skipped because fetch failed: ' + fetch_details}"
                )
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
                test_failed = not step_ok

            if not test_failed:
                step += 1
                print(f"\nTEST STEP {step}: Restore {client_type} RA/autoconf settings")
                print(f"EXPECTED RESULT {step}: The original accept_ra and autoconf values are restored")
                step_obj = create_result_step(
                    f"Step {step}: {client_type} settings restoration",
                )
                original_ra, original_autoconf = client["settings"][1:]
                restore_ok, restore_details, _ = client_sysctl_set(
                    interface,
                    (("accept_ra", original_ra), ("autoconf", original_autoconf)),
                    source=client_type,
                )
                client["settings_restored"] = restore_ok
                step_ok = restore_ok
                step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
                print(f"ACTUAL RESULT {step}: {restore_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
                test_failed = not step_ok

            if not test_failed:
                if client_type == "WLAN":
                    disconnect_result = disconnect_wifi_client(
                        client["interface"],
                    )
                    disconnect_client()
                else:
                    disconnect_result = disconnect_client()
                client["connected"] = False
                if disconnect_result not in (None, "SUCCESS"):
                    test_failed = True
                    print(f"{client_type} disconnect failed: {disconnect_result}")
            step += 1

        execution_complete = not test_failed
    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        test_failed = True
        sysobj.setLoadModuleStatus("FAILURE")
        e2eobj.setLoadModuleStatus("FAILURE")
    finally:
        test_failed = test_failed or not execution_complete
        for client in clients:
            paths = client["paths"]
            needs_client_cleanup = client["touched"] and (
                client["capture_attempted"]
                or client["settings_changed"]
                or paths.get("pcap")
            )
            if needs_client_cleanup and not client["connected"]:
                if client["type"] == "WLAN":
                    reconnect_result = connect_wifi_client(
                        wlan_ssid, wlan_password, client["interface"],
                    )
                    client["connected"] = reconnect_result == "SUCCESS"
                else:
                    client["connected"] = (
                        connect_client("LAN") == "SUCCESS"
                    )
                if not client["connected"]:
                    print(f"CLEANUP: Unable to reconnect {client['type']} client")
                    test_failed = True

            if client["connected"] and client["capture_active"]:
                print(f"Stopping the {client['type']} packet capture.")
                stop_ok, stop_details, _ = stop_client_capture(paths, source=client["type"])
                client["capture_active"] = not stop_ok
                test_failed = test_failed or not stop_ok

            if client["connected"] and client["settings"] and not client["settings_restored"]:
                interface = client["interface"]
                original_ra, original_autoconf = client["settings"][1:]
                print(f"Restoring the {client['type']} RA/autoconf settings.")
                restore_ok, restore_details, _ = client_sysctl_set(
                    interface,
                    (("accept_ra", original_ra), ("autoconf", original_autoconf)),
                    source=client["type"],
                )
                client["settings_restored"] = restore_ok
                test_failed = test_failed or not restore_ok

            if client["connected"] and needs_client_cleanup:
                print(f"Cleaning up the {client['type']} packet capture files.")
                remove_ok, remove_details, _ = cleanup_client_capture(paths, source=client["type"])
                test_failed = test_failed or not remove_ok

            if client["touched"]:
                print("Cleaning up the packet capture files on the analyzer.")
                analyzer_ok, analyzer_details = cleanup_analyzer_capture(
                    paths["analyzer"],
                )
                test_failed = test_failed or not analyzer_ok

            if client["connected"]:
                if client["type"] == "WLAN":
                    disconnect_result = disconnect_wifi_client(
                        client["interface"],
                    )
                    if disconnect_result != "SUCCESS":
                        print(f"CLEANUP: WLAN disconnect failed: {disconnect_result}")
                        test_failed = True
                disconnect_client()
                client["connected"] = False

        if first_step_obj:
            first_step_obj.setResultStatus(
                "FAILURE" if test_failed else "SUCCESS",
            )
        sysobj.unloadModule("sysutil")
        e2eobj.unloadModule("tdkb_e2e")
        print(f"TEST CASE EXECUTION STATUS : {'FAILURE' if test_failed else 'SUCCESS'}")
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
    print("TEST CASE EXECUTION STATUS : FAILURE")
