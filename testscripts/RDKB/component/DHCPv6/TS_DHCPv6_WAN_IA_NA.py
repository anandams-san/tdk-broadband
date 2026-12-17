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
##########################################################################

import ipaddress
from functools import partial
from time import sleep

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from dhcpv6_support import (
    run_dut_command, get_tr181_value as getTR181Value,
    set_tr181_value as setTR181Value,
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    cleanup_simulator_capture, cleanup_analyzer_captures,
    dut_iana_address_command, evaluate_iana_report, fetch_to_analyzer,
    installed_iana_addresses, run_simulator_command,
)


test_name = "TS_DHCPv6_WAN_IA_NA"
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
    capture_started = False
    capture_attempted = False
    capture_ok = False
    client_changed = False
    test_failed = True
    execution_complete = False
    enable_param = "Device.DHCPv6.Client.1.Enable"
    step = 1
    original_enable = ""
    interface_obj = None

    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")

        captures = capture_paths(test_name, "SIMULATOR")
        pcap = captures["SIMULATOR"]["pcap"]
        pid_file = captures["SIMULATOR"]["pid"]
        analyzer_pcap = captures["SIMULATOR"]["analyzer"]
        cleanup_paths_ready = True
        dib_conf = tdkbE2EUtility.simulator_dib_conf
        iana_pool = tdkbE2EUtility.simulator_ia_na_pool
        pd_pool = tdkbE2EUtility.simulator_pd_pool
        simulator_interface = tdkbE2EUtility.simulator_lan_interface
        pool = ipaddress.IPv6Network(tdkbE2EUtility.simulator_ia_na_pool, strict=False)
        test_failed = False
        interface_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")

        print(f"\nTEST STEP {step}: Resolve active WAN interface.")
        print(f"EXPECTED RESULT {step}: Active WAN interface is available at runtime.")
        interface_result, dut_interface = getTR181Value(
            interface_obj, "Device.X_RDK_WanManager.CurrentActiveInterface"
        )
        interface_ok = interface_result == "SUCCESS" and bool(dut_interface.strip())
        print(f"ACTUAL RESULT {step}: {interface_result} OUTPUT: Success Details: {dut_interface}")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if interface_ok else 'FAILURE'}\n")
        interface_obj.setResultStatus("SUCCESS" if interface_ok else "FAILURE")
        test_failed = not interface_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify DHCPv6 Client Enable before restart.")
            print(f"EXPECTED RESULT {step}: The client is enabled, as required by the precondition.")
            original_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            get_result, original_enable = getTR181Value(original_obj, enable_param)
            original_enable = original_enable.strip().lower()
            original_ok = get_result == "SUCCESS" and original_enable == "true"
            print(f"ACTUAL RESULT {step}: {get_result} OUTPUT: Success Details: {original_enable}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if original_ok else 'FAILURE'}\n")
            original_obj.setResultStatus("SUCCESS" if original_ok else "FAILURE")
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
            capture_attempted = True
            print(f"\nTEST STEP {step}: Start DHCPv6 capture on the Simulator interface connected to the DUT WAN.")
            print(f"EXPECTED RESULT {step}: tcpdump starts and saves its process ID.")
            capture_ok, capture_details = run_simulator_command(
                "capture_start", simulator_interface, pcap, pid_file,
                "(udp port 546 or udp port 547)",
            )
            capture_started = capture_ok
            print(f"ACTUAL RESULT {step}: {'Capture started' if capture_ok else capture_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if capture_ok else 'FAILURE'}\n")
            test_failed = not capture_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Disable the DHCPv6 client before restart.")
            print(f"EXPECTED RESULT {step}: Enable is set to false.")
            set_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            client_changed = True
            set_result, set_details = setTR181Value(
                set_obj, enable_param, "false", "boolean"
            )
            disable_ok = set_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {set_result} OUTPUT: Success Details: {set_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if disable_ok else 'FAILURE'}\n")
            set_obj.setResultStatus("SUCCESS" if disable_ok else "FAILURE")
            test_failed = not disable_ok

        if not test_failed:
            sleep(3)
            step += 1
            print(f"\nTEST STEP {step}: Re-enable the DHCPv6 client.")
            print(f"EXPECTED RESULT {step}: Enable is set to true.")
            enable_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            enable_result, enable_details = setTR181Value(
                enable_obj, enable_param, "true", "boolean"
            )
            enable_ok = enable_result == "SUCCESS"
            client_changed = not enable_ok
            print(f"ACTUAL RESULT {step}: {enable_result} OUTPUT: Success Details: {enable_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if enable_ok else 'FAILURE'}\n")
            enable_obj.setResultStatus("SUCCESS" if enable_ok else "FAILURE")
            test_failed = not enable_ok

        if not test_failed:
            sleep(12)
            step += 1
            print(f"\nTEST STEP {step}: Verify DHCPv6 client status after acquisition.")
            print(f"EXPECTED RESULT {step}: Client Status is Enabled.")
            status_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            status_result, client_status = getTR181Value(
                status_obj, "Device.DHCPv6.Client.1.Status"
            )
            status_ok = status_result == "SUCCESS" and client_status.strip().lower() == "enabled"
            print(f"ACTUAL RESULT {step}: {status_result} OUTPUT: Success Details: {client_status}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if status_ok else 'FAILURE'}\n")
            status_obj.setResultStatus("SUCCESS" if status_ok else "FAILURE")
            test_failed = not status_ok

            step += 1
            print(f"\nTEST STEP {step}: Verify the installed WAN IA_NA address.")
            print(f"EXPECTED RESULT {step}: A usable /128 address from {iana_pool} is installed.")
            addr_obj, addr_result, addr_details = run_dut(
                dut_iana_address_command(dut_interface.strip())
            )
            installed_addresses = installed_iana_addresses(addr_details, pool)
            address_ok = addr_result == "SUCCESS" and bool(installed_addresses)
            print(f"ACTUAL RESULT {step}: {addr_result} OUTPUT: Success Details: {addr_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if address_ok else 'FAILURE'}\n")
            addr_obj.setResultStatus("SUCCESS" if address_ok else "FAILURE")
            test_failed = test_failed or not address_ok

        if capture_started:
            step += 1
            print(f"\nTEST STEP {step}: Stop Simulator capture.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_ok, stop_details = run_simulator_command(
                "capture_stop", pid_file
            )
            capture_started = not stop_ok
            print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_ok else stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = test_failed or not stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Fetch Simulator capture to the Packet Analyzer.")
            print(f"EXPECTED RESULT {step}: {pcap} is copied directly to {analyzer_pcap}.")
            fetch_ok, fetch_details = fetch_to_analyzer(
                "SIMULATOR", pcap, analyzer_pcap
            )
            print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else fetch_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
            test_failed = not fetch_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Validate the DHCPv6 IA_NA exchange and installed WAN address.")
            print(
                f"EXPECTED RESULT {step}: The capture has an ordered Solicit/Advertise/"
                "Request/Reply exchange; the Request includes IA_NA; the Reply assigns "
                f"an address from {iana_pool} with positive lifetimes; and that address "
                "is installed on the DUT WAN interface as /128."
            )
            analyzer_ok, analyzer_report = analyze_capture(
                analyzer_pcap, "dhcp_iana", expected_pool=iana_pool
            )
            report_ok, report = evaluate_iana_report(analyzer_report, installed_addresses)
            analysis_ok = analyzer_ok and report_ok
            print(f"ACTUAL RESULT {step}: Analyzer and DUT address checks:\n{report}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
            test_failed = not analysis_ok
        execution_complete = True
    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        test_failed = True
        sysobj.setLoadModuleStatus("FAILURE")
        tr181obj.setLoadModuleStatus("FAILURE")
    finally:
        test_failed = test_failed or not execution_complete
        if client_changed:
            print("Restoring the DHCPv6 Enable setting.")
            restore_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
            restore_result, restore_details = setTR181Value(
                restore_obj, enable_param, original_enable, "boolean"
            )
            restore_ok = restore_result == "SUCCESS"
            restore_obj.setResultStatus("SUCCESS" if restore_ok else "FAILURE")
            test_failed = test_failed or not restore_ok
        if cleanup_paths_ready:
            stop_capture = capture_started or (capture_attempted and not capture_ok)
            test_failed = not cleanup_simulator_capture(
                pid_file, (pcap, pid_file, pcap + ".log"), stop=stop_capture
            ) or test_failed
            test_failed = not cleanup_analyzer_captures(analyzer_pcap) or test_failed
        if test_failed and interface_obj is not None:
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

