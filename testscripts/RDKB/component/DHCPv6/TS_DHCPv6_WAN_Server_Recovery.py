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

import ipaddress
from functools import partial
from time import sleep

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from dhcpv6_support import (
    run_dut_command, get_tr181_value as getTR181Value,
    set_tr181_value as setTR181Value, evaluate_outage_report,
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    cleanup_simulator_capture, cleanup_analyzer_captures,
    dut_iana_address_command, evaluate_iana_report, fetch_to_analyzer,
    installed_iana_addresses, run_simulator_command,
)


test_name = "TS_DHCPv6_WAN_Server_Recovery"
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
    service_name = "dibbler-server"
    enable_param = "Device.DHCPv6.Client.1.Enable"
    status_param = "Device.DHCPv6.Client.1.Status"
    capture_filter = "ip6 and (udp port 546 or udp port 547)"
    config_loaded = False
    outage = None
    recovery = None
    outage_capture_started = False
    recovery_capture_started = False
    outage_capture_attempted = False
    recovery_capture_attempted = False
    server_stopped = False
    client_changed = False
    original_enable = ""
    test_failed = False
    execution_complete = False
    step = 1
    interface_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")

    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")
        config_loaded = True
        outage_seconds = int(tdkbE2EUtility.dhcpv6_outage_observe_sec)
        recovery_seconds = int(tdkbE2EUtility.dhcpv6_recovery_observe_sec)
        dib_conf = tdkbE2EUtility.simulator_dib_conf
        iana_pool = tdkbE2EUtility.simulator_ia_na_pool
        pd_pool = tdkbE2EUtility.simulator_pd_pool
        simulator_interface = tdkbE2EUtility.simulator_lan_interface
        pool = ipaddress.IPv6Network(tdkbE2EUtility.simulator_ia_na_pool, strict=False)
        outage = capture_paths(test_name, "SIMULATOR")["SIMULATOR"]
        recovery = capture_paths(test_name, "SIMULATOR")["SIMULATOR"]

        # Step 1: resolve the WAN interface
        print(f"\nTEST STEP {step}: Resolve active WAN interface.")
        print(f"EXPECTED RESULT {step}: Active WAN interface is available at runtime.")
        interface_result, dut_interface = getTR181Value(
            interface_obj, "Device.X_RDK_WanManager.CurrentActiveInterface"
        )
        dut_interface = dut_interface.strip()
        interface_ok = interface_result == "SUCCESS" and bool(dut_interface)
        print(f"ACTUAL RESULT {step}: {interface_result} ({dut_interface})")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if interface_ok else 'FAILURE'}\n")
        interface_obj.setResultStatus("SUCCESS" if interface_ok else "FAILURE")
        test_failed = not interface_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify DHCPv6 Client Enable before the outage.")
            print(f"EXPECTED RESULT {step}: The client is enabled, as required by the precondition.")
            enable_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            get_result, original_enable = getTR181Value(enable_obj, enable_param)
            original_enable = original_enable.strip().lower()
            original_ok = get_result == "SUCCESS" and original_enable == "true"
            print(f"ACTUAL RESULT {step}: {get_result} ({original_enable})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if original_ok else 'FAILURE'}\n")
            enable_obj.setResultStatus("SUCCESS" if original_ok else "FAILURE")
            test_failed = not original_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify Dibbler server and configured address pools.")
            print(f"EXPECTED RESULT {step}: Dibbler is active and both configured pools are present.")
            service_ok, service_details = run_simulator_command(
                "service_config", dib_conf, iana_pool, pd_pool
            )
            print(f"ACTUAL RESULT {step}: {'Server and pools verified' if service_ok else service_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if service_ok else 'FAILURE'}\n")
            test_failed = not service_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Record the DUT WAN addresses before the outage.")
            print(f"EXPECTED RESULT {step}: The WAN address state is readable.")
            base_obj, base_result, base_output = run_dut(dut_iana_address_command(dut_interface))
            base_addresses = set(base_output.split())
            base_ok = base_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {base_result} ({base_output})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if base_ok else 'FAILURE'}\n")
            base_obj.setResultStatus("SUCCESS" if base_ok else "FAILURE")
            test_failed = not base_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Record the DUT WAN routes before the outage.")
            print(f"EXPECTED RESULT {step}: The WAN route state is readable.")
            base_route_obj, base_route_result, base_routes = run_dut(
                f"ip -6 route show dev {dut_interface} | awk '{{print $1}}' | tr '\\n' ' '"
            )
            base_route_set = set(base_routes.split())
            base_route_ok = base_route_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {base_route_result} ({base_routes})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if base_route_ok else 'FAILURE'}\n")
            base_route_obj.setResultStatus("SUCCESS" if base_route_ok else "FAILURE")
            test_failed = not base_route_ok

        if not test_failed:
            step += 1
            server_stopped = True
            print(f"\nTEST STEP {step}: Stop the DHCPv6 server on the Simulator.")
            print(f"EXPECTED RESULT {step}: dibbler-server reports inactive.")
            stop_ok, stop_details = run_simulator_command("service_stop", service_name)
            stop_ok = stop_ok and "inactive" in stop_details
            print(f"ACTUAL RESULT {step}: {stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = not stop_ok

        if not test_failed:
            step += 1
            outage_capture_attempted = True
            print(f"\nTEST STEP {step}: Start the outage capture on the Simulator interface connected to the DUT WAN.")
            print(f"EXPECTED RESULT {step}: tcpdump starts and saves its process ID.")
            capture_ok, capture_details = run_simulator_command(
                "capture_start", simulator_interface,
                outage["pcap"], outage["pid"], capture_filter,
            )
            outage_capture_started = capture_ok
            print(f"ACTUAL RESULT {step}: {'Capture started' if capture_ok else capture_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if capture_ok else 'FAILURE'}\n")
            test_failed = not capture_ok

        if not test_failed:
            step += 1
            client_changed = True
            print(f"\nTEST STEP {step}: Disable the DHCPv6 client during the outage.")
            print(f"EXPECTED RESULT {step}: Enable is set to false.")
            set_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            set_result, set_details = setTR181Value(set_obj, enable_param, "false", "boolean")
            disable_ok = set_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {set_result} ({set_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if disable_ok else 'FAILURE'}\n")
            set_obj.setResultStatus("SUCCESS" if disable_ok else "FAILURE")
            test_failed = not disable_ok

        if not test_failed:
            sleep(3)
            step += 1
            print(f"\nTEST STEP {step}: Re-enable the DHCPv6 client during the outage.")
            print(f"EXPECTED RESULT {step}: Enable is set to true.")
            enable_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            enable_result, enable_details = setTR181Value(enable_obj, enable_param, "true", "boolean")
            enable_ok = enable_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {enable_result} ({enable_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if enable_ok else 'FAILURE'}\n")
            enable_obj.setResultStatus("SUCCESS" if enable_ok else "FAILURE")
            test_failed = not enable_ok

        if not test_failed:
            sleep(outage_seconds)
            step += 1
            print(f"\nTEST STEP {step}: Verify the DHCPv6 client status during the outage.")
            print(f"EXPECTED RESULT {step}: Client Status is Enabled and the client keeps running.")
            status_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            status_result, client_status = getTR181Value(status_obj, status_param)
            status_ok = status_result == "SUCCESS" and client_status.strip().lower() == "enabled"
            print(f"ACTUAL RESULT {step}: {status_result} ({client_status})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if status_ok else 'FAILURE'}\n")
            status_obj.setResultStatus("SUCCESS" if status_ok else "FAILURE")
            test_failed = not status_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify no new WAN address or PD route during the outage.")
            print(f"EXPECTED RESULT {step}: No new WAN address or route is installed while the server is down.")
            addr_obj, addr_result, addr_output = run_dut(dut_iana_address_command(dut_interface))
            route_obj, route_result, route_output = run_dut(
                f"ip -6 route show dev {dut_interface} | awk '{{print $1}}' | tr '\\n' ' '"
            )
            new_addresses = set(addr_output.split()) - base_addresses
            new_routes = set(route_output.split()) - base_route_set
            state_ok = (
                addr_result == "SUCCESS" and route_result == "SUCCESS"
                and not new_addresses and not new_routes
            )
            print(f"ACTUAL RESULT {step}: new addresses={sorted(new_addresses)}; new routes={sorted(new_routes)}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if state_ok else 'FAILURE'}\n")
            addr_obj.setResultStatus("SUCCESS" if state_ok else "FAILURE")
            route_obj.setResultStatus("SUCCESS" if state_ok else "FAILURE")
            test_failed = not state_ok

        if outage_capture_started:
            step += 1
            print(f"\nTEST STEP {step}: Stop the outage capture.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_ok, stop_details = run_simulator_command("capture_stop", outage["pid"])
            outage_capture_started = not stop_ok
            print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_ok else stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = test_failed or not stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Fetch the outage capture to the Packet Analyzer.")
            print(f"EXPECTED RESULT {step}: {outage['pcap']} is copied directly to {outage['analyzer']}.")
            fetch_ok, fetch_details = fetch_to_analyzer(
                "SIMULATOR", outage["pcap"], outage["analyzer"]
            )
            print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else fetch_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
            test_failed = not fetch_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify DHCPv6 server silence during the outage.")
            print(
                f"EXPECTED RESULT {step}: The outage capture contains at least two "
                "client Solicit messages and no server Advertise or Reply."
            )
            analyzer_ok, analyzer_report = analyze_capture(
                outage["analyzer"], "dhcp_server_outage"
            )
            report_ok, report = evaluate_outage_report(analyzer_report)
            analysis_ok = analyzer_ok and report_ok
            print(f"ACTUAL RESULT {step}: Outage packet checks:\n{report}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
            test_failed = not analysis_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Restore the DHCPv6 server on the Simulator.")
            print(f"EXPECTED RESULT {step}: dibbler-server reports active.")
            start_ok, start_details =             run_simulator_command("service_start", service_name)
            server_stopped = not start_ok
            start_ok = start_ok and "active" in start_details
            print(f"ACTUAL RESULT {step}: {start_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if start_ok else 'FAILURE'}\n")
            test_failed = not start_ok

        if not test_failed:
            step += 1
            recovery_capture_attempted = True
            print(
                f"\nTEST STEP {step}: Start the recovery capture on the Simulator "
                "interface connected to the DUT WAN."
            )
            print(f"EXPECTED RESULT {step}: tcpdump starts and saves its process ID.")
            capture_ok, capture_details = run_simulator_command(
                "capture_start", simulator_interface,
                recovery["pcap"], recovery["pid"], capture_filter,
            )
            recovery_capture_started = capture_ok
            print(f"ACTUAL RESULT {step}: {'Capture started' if capture_ok else capture_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if capture_ok else 'FAILURE'}\n")
            test_failed = not capture_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Disable the DHCPv6 client for recovery.")
            print(f"EXPECTED RESULT {step}: Enable is set to false.")
            set_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            set_result, set_details = setTR181Value(set_obj, enable_param, "false", "boolean")
            disable_ok = set_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {set_result} ({set_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if disable_ok else 'FAILURE'}\n")
            set_obj.setResultStatus("SUCCESS" if disable_ok else "FAILURE")
            test_failed = not disable_ok

        if not test_failed:
            sleep(3)
            step += 1
            print(f"\nTEST STEP {step}: Re-enable the DHCPv6 client for recovery.")
            print(f"EXPECTED RESULT {step}: Enable is set to true.")
            enable_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            enable_result, enable_details = setTR181Value(enable_obj, enable_param, "true", "boolean")
            enable_ok = enable_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {enable_result} ({enable_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if enable_ok else 'FAILURE'}\n")
            enable_obj.setResultStatus("SUCCESS" if enable_ok else "FAILURE")
            test_failed = not enable_ok

        if not test_failed:
            sleep(recovery_seconds)
            step += 1
            print(f"\nTEST STEP {step}: Verify the DHCPv6 client status after recovery.")
            print(f"EXPECTED RESULT {step}: Client Status is Enabled.")
            status_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            status_result, client_status = getTR181Value(status_obj, status_param)
            status_ok = status_result == "SUCCESS" and client_status.strip().lower() == "enabled"
            print(f"ACTUAL RESULT {step}: {status_result} ({client_status})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if status_ok else 'FAILURE'}\n")
            status_obj.setResultStatus("SUCCESS" if status_ok else "FAILURE")
            test_failed = not status_ok

            step += 1
            print(f"\nTEST STEP {step}: Verify the recovered WAN IA_NA address.")
            print(f"EXPECTED RESULT {step}: A usable /128 address from {iana_pool} is installed.")
            addr_obj, addr_result, addr_output = run_dut(dut_iana_address_command(dut_interface))
            installed_addresses = installed_iana_addresses(addr_output, pool)
            address_ok = addr_result == "SUCCESS" and bool(installed_addresses)
            print(f"ACTUAL RESULT {step}: {addr_result} ({addr_output})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if address_ok else 'FAILURE'}\n")
            addr_obj.setResultStatus("SUCCESS" if address_ok else "FAILURE")
            test_failed = test_failed or not address_ok

        if recovery_capture_started:
            step += 1
            print(f"\nTEST STEP {step}: Stop the recovery capture.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_ok, stop_details = run_simulator_command("capture_stop", recovery["pid"])
            recovery_capture_started = not stop_ok
            print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_ok else stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = test_failed or not stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Fetch the recovery capture to the Packet Analyzer.")
            print(f"EXPECTED RESULT {step}: {recovery['pcap']} is copied directly to {recovery['analyzer']}.")
            fetch_ok, fetch_details = fetch_to_analyzer(
                "SIMULATOR", recovery["pcap"], recovery["analyzer"]
            )
            print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else fetch_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
            test_failed = not fetch_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Validate DHCPv6 IA_NA service after recovery.")
            print(
                f"EXPECTED RESULT {step}: The recovery capture contains an ordered "
                "Solicit/Advertise/Request/Reply exchange, requests IA_NA, and returns "
                f"an address from {iana_pool} with positive lifetimes that is installed "
                "on the DUT WAN interface."
            )
            analyzer_ok, analyzer_report = analyze_capture(
                recovery["analyzer"], "dhcp_iana", expected_pool=iana_pool
            )
            report_ok, report = evaluate_iana_report(analyzer_report, installed_addresses)
            analysis_ok = analyzer_ok and report_ok
            print(f"ACTUAL RESULT {step}: Analyzer and installed-address checks:\n{report}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
            test_failed = not analysis_ok
        execution_complete = True
    finally:
        test_failed = test_failed or not execution_complete
        if config_loaded:
            if server_stopped:
                print(f"Restoring the {service_name} service.")
                restore_ok, restore_details = run_simulator_command("service_start", service_name)
                test_failed = test_failed or not restore_ok
            if client_changed:
                print("Restoring the DHCPv6 Enable setting.")
                restore_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
                restore_result, restore_details = setTR181Value(
                    restore_obj, enable_param, original_enable or "true", "boolean"
                )
                restore_ok = restore_result == "SUCCESS"
                restore_obj.setResultStatus("SUCCESS" if restore_ok else "FAILURE")
                test_failed = test_failed or not restore_ok
            for capture, started, attempted in (
                (outage, outage_capture_started, outage_capture_attempted),
                (recovery, recovery_capture_started, recovery_capture_attempted),
            ):
                if capture is None or not attempted:
                    continue
                test_failed = not cleanup_simulator_capture(
                    capture["pid"], (capture["pcap"], capture["pid"], capture["log"]),
                    stop=started,
                ) or test_failed
                test_failed = not cleanup_analyzer_captures(capture["analyzer"]) or test_failed
        if test_failed:
            interface_obj.setResultStatus("FAILURE")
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
