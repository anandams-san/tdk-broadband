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
    clientConnect as connect_client,
    clientDisconnect as disconnect_client,
)
from dhcpv6_support import (
    run_dut_command, get_tr181_value,
    start_client_capture, stop_client_capture, cleanup_client_capture,
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    dut_capture_check_command, dut_capture_cleanup_command,
    dut_capture_start_command, dut_stop_capture_command,
    client_sysctl_get, client_sysctl_set, client_router_solicit,
    client_wait_global_address, client_global_addresses, client_default_route,
    client_refresh_network,
    fetch_to_analyzer,
    validate_slaac_state,
)


test_name = "TS_DHCPv6_LAN_SLAAC_Route"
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
    client_connected = False
    client_capture_started = False
    dut_capture_started = False
    dut_capture_attempted = False
    original_accept_ra = ""
    original_autoconf = ""
    client_analysis = ""
    dut_analysis = ""
    test_failed = True
    step = 1
    prefix_obj = None

    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")

        interface = tdkbE2EUtility.lan_interface
        dut_lan = tdkbE2EUtility.dut_lan_interface
        prefix_param = tdkbE2EUtility.dhcpv6_pd_prefix_param
        captures = capture_paths(test_name, "LAN", "DUT")
        client_pcap = captures["LAN"]["pcap"]
        client_pid = captures["LAN"]["pid"]
        analyzer_client_pcap = captures["LAN"]["analyzer"]
        client_log = captures["LAN"]["log"]
        dut_pcap = captures["DUT"]["pcap"]
        analyzer_dut_pcap = captures["DUT"]["analyzer"]
        cleanup_paths_ready = True
        prefix_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
        test_failed = False

        print(f"\nTEST STEP {step}: Read the current delegated prefix.")
        print(f"EXPECTED RESULT {step}: A valid DHCPv6 delegated prefix of /64 or shorter is available.")
        prefix_result, delegated_prefix = get_tr181_value(prefix_obj, prefix_param)
        try:
            prefix_valid = (
                ipaddress.IPv6Network(
                    delegated_prefix.strip(), strict=False
                ).prefixlen <= 64
            )
        except ValueError:
            prefix_valid = False
        prefix_valid = prefix_result == "SUCCESS" and prefix_valid
        print(f"ACTUAL RESULT {step}: {prefix_result} ({delegated_prefix})")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if prefix_valid else 'FAILURE'}\n")
        prefix_obj.setResultStatus("SUCCESS" if prefix_valid else "FAILURE")
        test_failed = test_failed or not prefix_valid
        step += 1

        print(f"\nTEST STEP {step}: Connect the wired LAN client.")
        print(f"EXPECTED RESULT {step}: LAN client SSH session is active.")
        connect_result = connect_client("LAN")
        client_connected = connect_result == "SUCCESS"
        print(f"ACTUAL RESULT {step}: {connect_result}")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_connected else 'FAILURE'}\n")
        test_failed = test_failed or not client_connected
        step += 1

        if prefix_valid and client_connected:
            print(f"\nTEST STEP {step}: Read original accept_ra setting.")
            print(f"EXPECTED RESULT {step}: The original value is available for restoration.")
            read_accept, original_accept_ra, read_accept_rc = client_sysctl_get(
                interface, "accept_ra"
            )
            print(f"ACTUAL RESULT {step}: {original_accept_ra} (rc={read_accept_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if read_accept else 'FAILURE'}\n")
            test_failed = test_failed or not read_accept
            step += 1

            print(f"\nTEST STEP {step}: Read original autoconf setting.")
            print(f"EXPECTED RESULT {step}: The original value is available for restoration.")
            read_autoconf, original_autoconf, read_autoconf_rc = client_sysctl_get(
                interface, "autoconf"
            )
            print(f"ACTUAL RESULT {step}: {original_autoconf} (rc={read_autoconf_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if read_autoconf else 'FAILURE'}\n")
            test_failed = test_failed or not read_autoconf
            step += 1

            settings_snapshot_ok = (
                read_accept and original_accept_ra in ("0", "1", "2")
                and read_autoconf and original_autoconf in ("0", "1")
            )
            print(f"\nTEST STEP {step}: Validate original client IPv6 settings.")
            print(f"EXPECTED RESULT {step}: accept_ra and autoconf are readable and can be restored.")
            print(
                f"ACTUAL RESULT {step}: accept_ra={original_accept_ra} (rc={read_accept_rc}); "
                f"autoconf={original_autoconf} (rc={read_autoconf_rc})"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if settings_snapshot_ok else 'FAILURE'}\n")
            test_failed = test_failed or not settings_snapshot_ok
            step += 1

            sysctl_settings_ok = settings_snapshot_ok
            if settings_snapshot_ok:
                for key, expected_value in (
                    ("accept_ra", "2"),
                    ("autoconf", "1"),
                ):
                    full_key = "net.ipv6.conf." + interface + "." + key
                    print(f"\nTEST STEP {step}: Configure {full_key}.")
                    print(f"EXPECTED RESULT {step}: {full_key} is set to {expected_value}.")
                    setting_ok, setting_output, setting_status = client_sysctl_set(
                        interface, ((key, expected_value),)
                    )
                    print(f"ACTUAL RESULT {step}: {setting_output} (rc={setting_status})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if setting_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not setting_ok
                    step += 1
                    sysctl_settings_ok = sysctl_settings_ok and setting_ok
                    if not setting_ok:
                        break

            refresh_ok = False
            if sysctl_settings_ok:
                print(f"\nTEST STEP {step}: Refresh the wired LAN interface.")
                print(f"EXPECTED RESULT {step}: Interface refresh succeeds.")
                refresh_ok, refresh_output, refresh_status = client_refresh_network(
                    interface, source="LAN",
                )
                print(f"ACTUAL RESULT {step}: {refresh_output} (rc={refresh_status})")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if refresh_ok else 'FAILURE'}\n")
                test_failed = test_failed or not refresh_ok
                step += 1

            if sysctl_settings_ok and refresh_ok:
                print(f"\nTEST STEP {step}: Start LAN-client Router Advertisement capture.")
                print(f"EXPECTED RESULT {step}: Client tcpdump starts and saves its PID.")
                client_capture_started, client_start_output, client_start_status = (
                    start_client_capture(
                        interface, captures["LAN"],
                        "icmp6 and (ip6[40] == 133 or ip6[40] == 134)",
                    )
                )
                print(f"ACTUAL RESULT {step}: {client_start_output} (rc={client_start_status})")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_capture_started else 'FAILURE'}\n")
                test_failed = test_failed or not client_capture_started
                step += 1

                if client_capture_started:
                    dut_capture_attempted = True
                    print(f"\nTEST STEP {step}: Start DUT LAN Router Advertisement capture.")
                    print(f"EXPECTED RESULT {step}: DUT tcpdump starts in an active systemd capture unit.")
                    dut_start_obj, dut_start_result, dut_start_output = run_dut(
                        dut_capture_start_command(
                            dut_lan, dut_pcap, "icmp6 and ip6[40]==134"
                        )
                    )
                    sleep(1)
                    dut_obj, dut_check_result, dut_check_output = run_dut(
                        dut_capture_check_command(dut_pcap)
                    )
                    dut_capture_started = (
                        dut_start_result == "SUCCESS"
                        and dut_check_result == "SUCCESS"
                        and dut_check_output.startswith("RUNNING")
                    )
                    print(
                        f"ACTUAL RESULT {step}: Start={dut_start_result} ({dut_start_output}); "
                        f"check={dut_check_result} ({dut_check_output})"
                    )
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_capture_started else 'FAILURE'}\n")
                    dut_start_obj.setResultStatus("SUCCESS" if dut_capture_started else "FAILURE")
                    dut_obj.setResultStatus("SUCCESS" if dut_capture_started else "FAILURE")
                    test_failed = test_failed or not dut_capture_started
                    step += 1

                rs_result = False
                slaac_wait_result = False
                refresh_result = False
                address_result = False
                address_output = ""
                route_result = False
                route_output = ""
                client_stop_ok = False
                dut_stop_ok = False

                if client_capture_started and dut_capture_started:
                    print(f"\nTEST STEP {step}: Send Router Solicitation with rdisc6.")
                    print(f"EXPECTED RESULT {step}: rdisc6 exits successfully and receives an RA.")
                    rs_result, rs_output, rs_status = client_router_solicit(interface)
                    print(f"ACTUAL RESULT {step}: {rs_output} (rc={rs_status})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if rs_result else 'FAILURE'}\n")
                    test_failed = test_failed or not rs_result
                    step += 1

                    slaac_wait_sec = int(getattr(dhcpv6_support, "slaac_wait_sec", "30"))
                    print(f"\nTEST STEP {step}: Wait for a global SLAAC address.")
                    print(f"EXPECTED RESULT {step}: Address appears within {slaac_wait_sec} seconds.")
                    slaac_wait_result, slaac_wait_output, slaac_wait_status = (
                        client_wait_global_address(interface, slaac_wait_sec)
                    )
                    print(f"ACTUAL RESULT {step}: {slaac_wait_output} (rc={slaac_wait_status})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if slaac_wait_result else 'FAILURE'}\n")
                    test_failed = test_failed or not slaac_wait_result
                    step += 1

                    print(f"\nTEST STEP {step}: Refresh LAN interface before reading addresses.")
                    print(f"EXPECTED RESULT {step}: Wired interface refresh succeeds.")
                    refresh_result, refresh_output, refresh_status = client_refresh_network(
                        interface, source="LAN",
                    )
                    print(f"ACTUAL RESULT {step}: {refresh_output} (rc={refresh_status})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if refresh_result else 'FAILURE'}\n")
                    test_failed = test_failed or not refresh_result
                    step += 1

                    print(f"\nTEST STEP {step}: Read the LAN client's global IPv6 addresses.")
                    print(f"EXPECTED RESULT {step}: At least one global SLAAC address is configured.")
                    address_result, address_output, address_status = client_global_addresses(
                        interface, oneline=True
                    )
                    print(f"ACTUAL RESULT {step}: {address_output} (rc={address_status})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if address_result else 'FAILURE'}\n")
                    test_failed = test_failed or not address_result
                    step += 1

                    print(f"\nTEST STEP {step}: Read the LAN client's IPv6 default route.")
                    print(f"EXPECTED RESULT {step}: A default route via the DUT link-local address is present.")
                    route_result, route_output, route_status = client_default_route(interface)
                    print(f"ACTUAL RESULT {step}: {route_output} (rc={route_status})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if route_result else 'FAILURE'}\n")
                    test_failed = test_failed or not route_result
                    step += 1

                    print(f"\nTEST STEP {step}: Stop LAN-client packet capture.")
                    print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
                    client_stop_result, client_stop_output, client_stop_rc = (
                        stop_client_capture(captures["LAN"])
                    )
                    client_stop_ok = client_stop_result
                    client_capture_started = not client_stop_ok
                    print(f"ACTUAL RESULT {step}: {client_stop_output} (rc={client_stop_rc})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_stop_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not client_stop_ok
                    step += 1

                    print(f"\nTEST STEP {step}: Stop DUT packet capture.")
                    print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
                    dut_stop_obj, dut_stop_result, dut_stop_output = run_dut(
                        dut_stop_capture_command(dut_pcap)
                    )
                    dut_stop_ok = (
                        dut_stop_result == "SUCCESS"
                        and dut_stop_output.startswith("STOPPED")
                    )
                    dut_capture_started = not dut_stop_ok
                    print(f"ACTUAL RESULT {step}: {dut_stop_result} ({dut_stop_output})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_stop_ok else 'FAILURE'}\n")
                    dut_stop_obj.setResultStatus("SUCCESS" if dut_stop_ok else "FAILURE")
                    test_failed = test_failed or not dut_stop_ok
                    step += 1

                    client_fetch_ok = False
                    client_fetch_details = "Client capture was not stopped; fetch skipped."
                    print(f"\nTEST STEP {step}: Fetch LAN-client capture to the Packet Analyzer.")
                    print(f"EXPECTED RESULT {step}: Client pcap is copied to the analyzer.")
                    if client_stop_ok:
                        client_fetch_ok, client_fetch_details = fetch_to_analyzer(
                            "LAN", client_pcap, analyzer_client_pcap
                        )
                    print(
                        f"ACTUAL RESULT {step}: "
                        + ("Capture copied" if client_fetch_ok else f"Fetch failed: {client_fetch_details}")
                    )
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_fetch_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not client_fetch_ok
                    step += 1

                    client_analysis_ok = False
                    client_analysis = "Client capture was not fetched; analysis skipped."
                    print(f"\nTEST STEP {step}: Analyze LAN-client Router Advertisements.")
                    print(
                        f"EXPECTED RESULT {step}: The LAN-client capture includes an RS and "
                        "an RA with an autonomous, on-link /64 PIO inside the delegated "
                        "prefix, positive ordered PIO lifetimes, and a positive router lifetime."
                    )
                    if client_fetch_ok:
                        client_analysis_ok, client_analysis = analyze_capture(
                            analyzer_client_pcap,
                            "ra",
                            expected_prefix=delegated_prefix.strip(),
                            require_rs=True,
                        )
                    print(
                        f"ACTUAL RESULT {step}: LAN-client capture analysis: "
                        f"{dhcpv6_support.summarize_capture_result(client_analysis) if client_fetch_ok else client_analysis}"
                    )
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_analysis_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not client_analysis_ok
                    step += 1

                    print(f"\nTEST STEP {step}: Resolve DUT LAN gateway for capture retrieval.")
                    print(f"EXPECTED RESULT {step}: DUT LAN gateway IP is available.")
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
                    test_failed = test_failed or not gateway_ok
                    step += 1

                    dut_fetch_ok = False
                    dut_fetch_details = "DUT capture was not stopped or gateway is unavailable."
                    print(f"\nTEST STEP {step}: Fetch DUT capture to the Packet Analyzer.")
                    print(f"EXPECTED RESULT {step}: DUT pcap is copied to the analyzer.")
                    if dut_stop_ok and gateway_ok:
                        dut_fetch_ok, dut_fetch_details = fetch_to_analyzer(
                            "DUT",
                            dut_pcap,
                            analyzer_dut_pcap,
                            gateway_ip,
                        )
                    print(
                        f"ACTUAL RESULT {step}: "
                        + ("Capture copied" if dut_fetch_ok else f"Fetch failed: {dut_fetch_details}")
                    )
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_fetch_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not dut_fetch_ok
                    step += 1

                    dut_analysis_ok = False
                    dut_analysis = "DUT capture was not fetched; analysis skipped."
                    print(f"\nTEST STEP {step}: Analyze DUT Router Advertisements.")
                    print(
                        f"EXPECTED RESULT {step}: The DUT capture contains an RA with an "
                        "autonomous, on-link /64 PIO inside the delegated prefix, positive "
                        "ordered PIO lifetimes, and a positive router lifetime."
                    )
                    if dut_fetch_ok:
                        dut_analysis_ok, dut_analysis = analyze_capture(
                            analyzer_dut_pcap,
                            "ra",
                            expected_prefix=delegated_prefix.strip(),
                        )
                    print(
                        f"ACTUAL RESULT {step}: DUT capture analysis: "
                        f"{dhcpv6_support.summarize_capture_result(dut_analysis) if dut_fetch_ok else dut_analysis}"
                    )
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_analysis_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not dut_analysis_ok
                    step += 1

                    try:
                        ra_result = json.loads(client_analysis) if client_analysis_ok else {}
                    except ValueError:
                        ra_result = {}
                    slaac_valid, slaac_details = validate_slaac_state(
                        address_output,
                        route_output,
                        ra_result,
                        delegated_prefix.strip(),
                    )
                    state_ok = (
                        sysctl_settings_ok and refresh_ok and rs_result
                        and slaac_wait_result and refresh_result and address_result
                        and route_result and client_stop_ok and dut_stop_ok
                        and client_analysis_ok and dut_analysis_ok and slaac_valid
                    )
                    print(f"\nTEST STEP {step}: Validate SLAAC address and default route.")
                    print(
                        f"EXPECTED RESULT {step}: Client has a global SLAAC address within "
                        "the advertised /64; its default route uses the RA source."
                    )
                    print(
                        f"ACTUAL RESULT {step}: route={route_output}; {slaac_details}; "
                        f"client analysis={client_analysis}; DUT analysis={dut_analysis}"
                    )
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if state_ok else 'FAILURE'}\n")
                    test_failed = test_failed or not state_ok
                    step += 1

    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        test_failed = True
        sysobj.setLoadModuleStatus("FAILURE")
        tr181obj.setLoadModuleStatus("FAILURE")
    finally:
        if client_capture_started:
            print(f"\nTEST STEP {step}: Stop LAN-client packet capture during cleanup.")
            print(f"EXPECTED RESULT {step}: tcpdump is stopped.")
            stop_result, stop_output, stop_status = stop_client_capture(captures["LAN"])
            print(f"ACTUAL RESULT {step}: {stop_output} (rc={stop_status})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_result else 'FAILURE'}\n")
            test_failed = test_failed or not stop_result
            step += 1
        if client_connected:
            print(f"\nTEST STEP {step}: Remove LAN-client capture files.")
            print(f"EXPECTED RESULT {step}: Client pcap, PID, and log files are removed.")
            remove_result, remove_output, remove_status = cleanup_client_capture(captures["LAN"])
            print(f"ACTUAL RESULT {step}: {remove_output} (rc={remove_status})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if remove_result else 'FAILURE'}\n")
            test_failed = test_failed or not remove_result
            step += 1
            if original_accept_ra in ("0", "1", "2"):
                print(f"\nTEST STEP {step}: Restore original accept_ra setting.")
                print(f"EXPECTED RESULT {step}: Client accept_ra value is restored.")
                restore_accept_result, restore_accept_output, restore_accept_rc = (
                    client_sysctl_set(interface, (("accept_ra", original_accept_ra),))
                )
                print(f"ACTUAL RESULT {step}: {restore_accept_output} (rc={restore_accept_rc})")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if restore_accept_result else 'FAILURE'}\n")
                test_failed = test_failed or not restore_accept_result
                step += 1
            if original_autoconf in ("0", "1"):
                print(f"\nTEST STEP {step}: Restore original autoconf setting.")
                print(f"EXPECTED RESULT {step}: Client autoconf value is restored.")
                restore_autoconf_result, restore_autoconf_output, restore_autoconf_rc = (
                    client_sysctl_set(interface, (("autoconf", original_autoconf),))
                )
                print(f"ACTUAL RESULT {step}: {restore_autoconf_output} (rc={restore_autoconf_rc})")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if restore_autoconf_result else 'FAILURE'}\n")
                test_failed = test_failed or not restore_autoconf_result
                step += 1
            print(f"\nTEST STEP {step}: Disconnect the wired LAN client.")
            print(f"EXPECTED RESULT {step}: LAN client SSH session is closed.")
            disconnect_result = disconnect_client()
            print(f"ACTUAL RESULT {step}: {disconnect_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if disconnect_result == 'SUCCESS' else 'FAILURE'}\n")
            test_failed = test_failed or disconnect_result != "SUCCESS"
            step += 1

        if cleanup_paths_ready:
            if dut_capture_attempted:
                print(f"\nTEST STEP {step}: Stop DUT packet capture during cleanup.")
                print(f"EXPECTED RESULT {step}: tcpdump is stopped.")
                dut_stop_obj, dut_stop_result, dut_stop_details = run_dut(
                    dut_stop_capture_command(dut_pcap)
                )
                dut_cleanup_stop_ok = (
                    dut_stop_result == "SUCCESS" and dut_stop_details.startswith("STOPPED")
                )
                print(f"ACTUAL RESULT {step}: {dut_stop_result} ({dut_stop_details})")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_cleanup_stop_ok else 'FAILURE'}\n")
                dut_stop_obj.setResultStatus("SUCCESS" if dut_cleanup_stop_ok else "FAILURE")
                test_failed = test_failed or not dut_cleanup_stop_ok
                step += 1
            print(f"\nTEST STEP {step}: Remove DUT capture files.")
            print(f"EXPECTED RESULT {step}: DUT pcap is removed.")
            dut_cleanup_obj, dut_cleanup_result, dut_cleanup_details = run_dut(
                dut_capture_cleanup_command(dut_pcap)
            )
            dut_cleanup_ok = (
                dut_cleanup_result == "SUCCESS" and dut_cleanup_details.startswith("CLEANED")
            )
            print(f"ACTUAL RESULT {step}: {dut_cleanup_result} ({dut_cleanup_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_cleanup_ok else 'FAILURE'}\n")
            dut_cleanup_obj.setResultStatus("SUCCESS" if dut_cleanup_ok else "FAILURE")
            test_failed = test_failed or not dut_cleanup_ok
            step += 1
            for source, analyzer_pcap in (
                ("LAN-client", analyzer_client_pcap),
                ("DUT", analyzer_dut_pcap),
            ):
                print(f"\nTEST STEP {step}: Remove {source} capture from the Packet Analyzer.")
                print(f"EXPECTED RESULT {step}: Analyzer capture file is removed.")
                cleanup_ok, cleanup_details = cleanup_analyzer_capture(analyzer_pcap)
                print(f"ACTUAL RESULT {step}: {cleanup_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if cleanup_ok else 'FAILURE'}\n")
                test_failed = test_failed or not cleanup_ok
                step += 1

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

