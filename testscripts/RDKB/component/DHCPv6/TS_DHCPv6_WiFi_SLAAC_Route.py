#########################################################################
# If not stated otherwise in this file or this component's Licenses.txt
# file the following copyright and licenses apply:
#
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
from functools import partial
import json
from time import sleep

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from tdkbE2EUtility import (
    clientDisconnect as disconnect_client,
    wlanConnectWifiSsid as connect_wifi_client,
    wlanDisconnectWifiSsid as disconnect_wifi_client,
)
from dhcpv6_support import (
    run_dut_command, get_tr181_value,
    start_client_capture, stop_client_capture, cleanup_client_capture,
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    dut_capture_check_command, dut_capture_cleanup_command,
    dut_capture_start_command, dut_stop_capture_command,
    client_sysctl_get, client_router_solicit, client_wait_global_address,
    client_global_addresses, client_default_route, client_tool_available,
    wifi_link_status, wifi_profile_uuid, wifi_profile_ipv6_method,
    fetch_to_analyzer,
    validate_slaac_state,
)


test_name = "TS_DHCPv6_WiFi_SLAAC_Route"
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
run_dut = partial(run_dut_command, sysobj)
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
ip = <ipaddress>
port = <port>
sysobj.configureTestCase(ip,port,test_name)
tr181obj.configureTestCase(ip,port,test_name)
sys_status = sysobj.getLoadModuleResult()
tr181_status = tr181obj.getLoadModuleResult()
print(f"[LIB LOAD STATUS] sysutil: {sys_status}")
print(f"[LIB LOAD STATUS] tdkbtr181: {tr181_status}")

if "SUCCESS" in sys_status.upper() and "SUCCESS" in tr181_status.upper():
    sysobj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    captures = None
    cleanup_paths_ready = False
    wifi_connect_attempted = False
    client_connected = False
    client_capture = False
    dut_capture = False
    client_capture_attempted = False
    dut_capture_attempted = False
    test_failed = True
    execution_complete = False
    step = 1
    prefix_obj = None
    client_stop_ok = False
    dut_stop_ok = False

    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")

        wlan_interface = tdkbE2EUtility.wlan_interface
        dut_lan = tdkbE2EUtility.dut_lan_interface
        prefix_param = tdkbE2EUtility.dhcpv6_pd_prefix_param
        ssid = tdkbE2EUtility.ssid_name
        password = tdkbE2EUtility.ssid_pwd
        captures = capture_paths(test_name, "WLAN", "DUT")
        client_pcap = captures["WLAN"]["pcap"]
        client_pid = captures["WLAN"]["pid"]
        client_log = captures["WLAN"]["log"]
        analyzer_client_pcap = captures["WLAN"]["analyzer"]
        dut_pcap = captures["DUT"]["pcap"]
        analyzer_dut_pcap = captures["DUT"]["analyzer"]
        cleanup_paths_ready = True
        prefix_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
        test_failed = False

        print(f"\nTEST STEP {step}: Read the current delegated prefix.")
        print(f"EXPECTED RESULT {step}: A valid DHCPv6 delegated prefix of /64 or shorter is available.")
        prefix_result, delegated_prefix = get_tr181_value(prefix_obj, prefix_param)
        try:
            prefix_valid = ipaddress.IPv6Network(
                delegated_prefix.strip(), strict=False
            ).prefixlen <= 64
        except ValueError:
            prefix_valid = False
        prefix_valid = prefix_result == "SUCCESS" and prefix_valid
        print(f"ACTUAL RESULT {step}: {prefix_result} ({delegated_prefix})")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if prefix_valid else 'FAILURE'}\n")
        prefix_obj.setResultStatus("SUCCESS" if prefix_valid else "FAILURE")
        test_failed = not prefix_valid

        if not test_failed:
            step += 1
            # The connection helper opens the WLAN SSH session used by later steps.
            wifi_connect_attempted = True
            print(f"\nTEST STEP {step}: Connect WLAN client to the configured private SSID.")
            print(f"EXPECTED RESULT {step}: {wlan_interface} connects to {ssid} and its SSH session is active.")
            try:
                connect_status = connect_wifi_client(
                    ssid, password, wlan_interface
                )
            finally:
                client_connected = tdkbE2EUtility.isSessionActive
            connect_ok = connect_status == "SUCCESS" and client_connected
            print(f"ACTUAL RESULT {step}: {connect_status}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if connect_ok else 'FAILURE'}\n")
            test_failed = not connect_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify private Wi-Fi SSID association.")
            print(f"EXPECTED RESULT {step}: {wlan_interface} is associated to {ssid}.")
            link_ok, link_output, link_rc = wifi_link_status(wlan_interface)
            associated = (
                link_ok and "Connected to " in link_output
                and any(line.strip() == "SSID: " + ssid for line in link_output.splitlines())
            )
            print(f"ACTUAL RESULT {step}: {link_output} (rc={link_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if associated else 'FAILURE'}\n")
            test_failed = not associated

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify Wi-Fi IPv6 is enabled.")
            print(f"EXPECTED RESULT {step}: disable_ipv6 is 0.")
            ipv6_status, ipv6_output, ipv6_rc = client_sysctl_get(
                wlan_interface, "disable_ipv6", source="WLAN"
            )
            ipv6_ok = ipv6_status and ipv6_output.strip() == "0"
            print(f"ACTUAL RESULT {step}: {ipv6_output} (rc={ipv6_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if ipv6_ok else 'FAILURE'}\n")
            test_failed = not ipv6_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify the active Wi-Fi profile uses SLAAC.")
            print(f"EXPECTED RESULT {step}: The Wi-Fi interface's active profile has ipv6.method=auto.")
            profile_ok, profile_uuid, profile_rc = wifi_profile_uuid(wlan_interface)
            profile_uuid = profile_uuid.strip()
            profile_ok = profile_ok and bool(profile_uuid) and profile_uuid != "--"
            method_status, method_output, method_rc = False, "No active Wi-Fi profile", profile_rc
            if profile_ok:
                method_status, method_output, method_rc = wifi_profile_ipv6_method(profile_uuid)
            method_ok = profile_ok and method_status and method_output.strip().lower() == "auto"
            print(f"ACTUAL RESULT {step}: profile={profile_uuid}; method={method_output} (rc={method_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if method_ok else 'FAILURE'}\n")
            test_failed = not method_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify Router Solicitation tool availability.")
            print(f"EXPECTED RESULT {step}: rdisc6 is installed on the WLAN client.")
            tool_status, tool_output, tool_rc = client_tool_available("rdisc6", source="WLAN")
            tool_ok = tool_status and bool(tool_output.strip())
            print(f"ACTUAL RESULT {step}: {tool_output} (rc={tool_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if tool_ok else 'FAILURE'}\n")
            test_failed = not tool_ok

        if not test_failed:
            step += 1
            dut_capture_attempted = True
            print(f"\nTEST STEP {step}: Start DUT RS/RA capture.")
            print(f"EXPECTED RESULT {step}: DUT tcpdump starts in an active systemd capture unit.")
            dut_start_obj, dut_start_result, dut_start_output = run_dut(
                dut_capture_start_command(
                    dut_lan, dut_pcap, "icmp6 and (ip6[40]==133 or ip6[40]==134)"
                )
            )
            sleep(1)
            dut_obj, dut_check_result, dut_check_output = run_dut(
                dut_capture_check_command(dut_pcap)
            )
            dut_capture = (
                dut_start_result == "SUCCESS" and dut_check_result == "SUCCESS"
                and dut_check_output.startswith("RUNNING")
            )
            print(
                f"ACTUAL RESULT {step}: Start={dut_start_result} ({dut_start_output}); "
                f"check={dut_check_result} ({dut_check_output})"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_capture else 'FAILURE'}\n")
            dut_start_obj.setResultStatus("SUCCESS" if dut_capture else "FAILURE")
            dut_obj.setResultStatus("SUCCESS" if dut_capture else "FAILURE")
            test_failed = not dut_capture

        if not test_failed:
            step += 1
            client_capture_attempted = True
            print(f"\nTEST STEP {step}: Start WLAN client RA capture.")
            print(f"EXPECTED RESULT {step}: tcpdump starts and saves its PID.")
            capture_ok, cap_output, cap_rc = start_client_capture(
                wlan_interface,
                captures["WLAN"],
                "icmp6 and (ip6[40]==133 or ip6[40]==134)",
                source="WLAN",
            )
            client_capture = capture_ok
            print(f"ACTUAL RESULT {step}: {cap_output} (rc={cap_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_capture else 'FAILURE'}\n")
            test_failed = not client_capture

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Send Router Solicitation.")
            print(f"EXPECTED RESULT {step}: rdisc6 receives an RA and exits successfully, with at most one timeout retry.")
            rs_result, rs_output, rs_rc = client_router_solicit(wlan_interface, source="WLAN")
            print(f"ACTUAL RESULT {step}: {rs_output} (rc={rs_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if rs_result else 'FAILURE'}\n")
            test_failed = not rs_result

        if not test_failed:
            step += 1
            slaac_wait_sec = int(getattr(dhcpv6_support, "slaac_wait_sec", "30"))
            print(f"\nTEST STEP {step}: Wait for WLAN SLAAC address configuration.")
            print(f"EXPECTED RESULT {step}: A global address appears within {slaac_wait_sec} seconds.")
            wait_ok, wait_output, wait_rc = client_wait_global_address(
                wlan_interface, slaac_wait_sec, source="WLAN"
            )
            print(f"ACTUAL RESULT {step}: {wait_output} (rc={wait_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if wait_ok else 'FAILURE'}\n")
            test_failed = not wait_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Read WLAN global IPv6 addresses and default route.")
            print(f"EXPECTED RESULT {step}: Global SLAAC address and link-local default route are present.")
            address_result, address_output, address_rc = client_global_addresses(
                wlan_interface, oneline=True, source="WLAN"
            )
            route_result, route_output, route_rc = client_default_route(
                wlan_interface, source="WLAN"
            )
            state_read_ok = address_result and route_result
            print(f"ACTUAL RESULT {step}: Addresses={address_output} (rc={address_rc}); routes={route_output} (rc={route_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if state_read_ok else 'FAILURE'}\n")
            test_failed = not state_read_ok

        if client_capture:
            step += 1
            print(f"\nTEST STEP {step}: Stop WLAN client capture.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_result, stop_output, stop_rc = stop_client_capture(
                captures["WLAN"], source="WLAN",
            )
            client_stop_ok = stop_result
            client_capture = not client_stop_ok
            print(f"ACTUAL RESULT {step}: {stop_output} (rc={stop_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_stop_ok else 'FAILURE'}\n")
            test_failed = test_failed or not client_stop_ok

        if dut_capture:
            step += 1
            print(f"\nTEST STEP {step}: Stop DUT RS/RA capture.")
            print(f"EXPECTED RESULT {step}: The capture unit stops and closes the pcap.")
            dut_stop_obj, dut_stop_result, dut_stop_output = run_dut(
                dut_stop_capture_command(dut_pcap)
            )
            dut_stop_ok = dut_stop_result == "SUCCESS" and dut_stop_output.startswith("STOPPED")
            dut_capture = not dut_stop_ok
            print(f"ACTUAL RESULT {step}: {dut_stop_result} ({dut_stop_output})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_stop_ok else 'FAILURE'}\n")
            dut_stop_obj.setResultStatus("SUCCESS" if dut_stop_ok else "FAILURE")
            test_failed = test_failed or not dut_stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Resolve DUT LAN gateway for Analyzer retrieval.")
            print(f"EXPECTED RESULT {step}: The DUT LAN gateway IP is available.")
            gateway_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            gateway_result, gateway_ip = get_tr181_value(
                gateway_obj,
                "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress",
            )
            gateway_ip = gateway_ip.strip() if gateway_result == "SUCCESS" else ""
            gateway_ok = bool(gateway_ip)
            print(f"ACTUAL RESULT {step}: {gateway_result} ({gateway_ip})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if gateway_ok else 'FAILURE'}\n")
            gateway_obj.setResultStatus("SUCCESS" if gateway_ok else "FAILURE")
            test_failed = not gateway_ok

        if not test_failed:
            fetched = {}
            for source, remote_pcap, analyzer_pcap, source_ip in (
                ("WLAN", client_pcap, analyzer_client_pcap, ""),
                ("DUT", dut_pcap, analyzer_dut_pcap, gateway_ip),
            ):
                step += 1
                print(f"\nTEST STEP {step}: Fetch {source} capture to the Packet Analyzer.")
                print(f"EXPECTED RESULT {step}: {remote_pcap} is copied directly to {analyzer_pcap}.")
                fetch_ok, fetch_details = fetch_to_analyzer(
                    source, remote_pcap, analyzer_pcap, source_ip
                )
                fetched[source] = fetch_ok
                print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else fetch_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
                test_failed = test_failed or not fetch_ok

            analyses = {}
            for source, analyzer_pcap in (
                ("WLAN", analyzer_client_pcap), ("DUT", analyzer_dut_pcap),
            ):
                step += 1
                analysis_ok, analysis_details = False, "Capture was not fetched; analysis skipped."
                print(f"\nTEST STEP {step}: Analyze {source} Router Advertisement capture.")
                print(
                    f"EXPECTED RESULT {step}: Captured RA PIOs are autonomous, on-link "
                    f"/64s within {delegated_prefix.strip()} with positive ordered "
                    "preferred/valid lifetimes and a positive router lifetime."
                    + (" The DUT capture must also contain an RS." if source == "DUT" else "")
                )
                if fetched[source]:
                    analysis_ok, analysis_details = analyze_capture(
                        analyzer_pcap, "ra",
                        expected_prefix=delegated_prefix.strip(), require_rs=source == "DUT",
                    )
                analyses[source] = (analysis_ok, analysis_details)
                print(
                    f"ACTUAL RESULT {step}: {source} capture analysis: "
                    f"{dhcpv6_support.summarize_capture_result(analysis_details) if fetched[source] else analysis_details}"
                )
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
                test_failed = test_failed or not analysis_ok

            if not test_failed:
                step += 1
                try:
                    ra_result = json.loads(analyses["WLAN"][1])
                except json.JSONDecodeError as error:
                    state_ok, slaac_details = False, f"Analyzer returned invalid JSON: {error}"
                else:
                    if isinstance(ra_result, dict):
                        state_ok, slaac_details = validate_slaac_state(
                            address_output, route_output, ra_result, delegated_prefix.strip()
                        )
                    else:
                        state_ok, slaac_details = False, "Analyzer did not return a JSON object."
                print(f"\nTEST STEP {step}: Validate Wi-Fi SLAAC address and default route.")
                print(f"EXPECTED RESULT {step}: A global dynamic address is within the advertised /64, and the default route uses the RA link-local source.")
                print(f"ACTUAL RESULT {step}: {slaac_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if state_ok else 'FAILURE'}\n")
                test_failed = not state_ok
        execution_complete = True
    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        test_failed = True
        sysobj.setLoadModuleStatus("FAILURE")
        tr181obj.setLoadModuleStatus("FAILURE")
    finally:
        test_failed = test_failed or not execution_complete
        if client_capture_attempted and not client_stop_ok:
            print("Stopping the WLAN packet capture.")
            stop_result, stop_output, stop_rc = stop_client_capture(
                captures["WLAN"], source="WLAN",
            )
            client_stop_ok = stop_result
            test_failed = test_failed or not client_stop_ok
        if dut_capture_attempted:
            print("Stopping the DUT packet capture.")
            stop_obj, stop_result, stop_details = run_dut(dut_stop_capture_command(dut_pcap))
            dut_stop_ok = stop_result == "SUCCESS" and stop_details.startswith("STOPPED")
            stop_obj.setResultStatus("SUCCESS" if dut_stop_ok else "FAILURE")
            test_failed = test_failed or not dut_stop_ok
        if client_connected and (not client_capture_attempted or client_stop_ok):
            print("Cleaning up the WLAN packet capture files.")
            remove_ok, remove_output, remove_rc = cleanup_client_capture(
                captures["WLAN"], "WLAN",
            )
            test_failed = test_failed or not remove_ok
        if cleanup_paths_ready and (not dut_capture_attempted or dut_stop_ok):
            print("Cleaning up the DUT packet capture file.")
            remove_obj, remove_result, remove_details = run_dut(
                dut_capture_cleanup_command(dut_pcap)
            )
            remove_ok = remove_result == "SUCCESS" and remove_details.startswith("CLEANED")
            remove_obj.setResultStatus("SUCCESS" if remove_ok else "FAILURE")
            test_failed = test_failed or not remove_ok
        if cleanup_paths_ready:
            for analyzer_pcap in (analyzer_client_pcap, analyzer_dut_pcap):
                print("Cleaning up the packet capture files on the analyzer.")
                cleanup_ok, cleanup_details = cleanup_analyzer_capture(analyzer_pcap)
                test_failed = test_failed or not cleanup_ok
        if client_connected:
            disconnect_result = disconnect_client()
            print(f"Closed the WLAN SSH session: {disconnect_result}; Wi-Fi association is retained.")
            test_failed = test_failed or disconnect_result != "SUCCESS"
        if wifi_connect_attempted:
            step += 1
            print(f"\nTEST STEP {step}: Disconnect the WLAN client from the configured SSID.")
            print(f"EXPECTED RESULT {step}: {wlan_interface} disconnects from Wi-Fi.")
            wifi_disconnect_result = disconnect_wifi_client(
                wlan_interface
            )
            wifi_disconnect_ok = wifi_disconnect_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {wifi_disconnect_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if wifi_disconnect_ok else 'FAILURE'}\n")
            test_failed = test_failed or not wifi_disconnect_ok
        if test_failed and prefix_obj is not None:
            prefix_obj.setResultStatus("FAILURE")
        sysobj.unloadModule("sysutil")
        tr181obj.unloadModule("tdkbtr181")
    print(f"TEST CASE EXECUTION STATUS : {'FAILURE' if test_failed else 'SUCCESS'}")
else:
    sysobj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" not in sys_status.upper():
        print("Failed to load sysutil module")
    if "SUCCESS" not in tr181_status.upper():
        print("Failed to load tdkbtr181 module")
    print("Module loading failed")
    print("TEST CASE EXECUTION STATUS : FAILURE")

