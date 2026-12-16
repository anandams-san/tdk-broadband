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
from time import sleep

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from dhcpv6_support import (
    run_dut_command, get_tr181_value as getTR181Value,
    set_tr181_value as setTR181Value, evaluate_pd_capture_report,
    analyze_capture, capture_paths, cleanup_analyzer_captures,
    dut_capture_check_command, dut_capture_cleanup_command,
    dut_capture_start_command, dut_stop_capture_command, dut_trace_command,
    fetch_to_analyzer, run_simulator_command,
    status_text,
)


test_name = "TS_DHCPv6_WAN_PD_Acquire"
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
    configuration_ready = True
    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        sysobj.setLoadModuleStatus("FAILURE")
        tr181obj.setLoadModuleStatus("FAILURE")
        sysobj.unloadModule("sysutil")
        tr181obj.unloadModule("tdkbtr181")
        print("TEST CASE EXECUTION STATUS : FAILURE")
        configuration_ready = False
    if configuration_ready:
        print("Parsed the device configuration file successfully")
        captures = capture_paths(test_name, "SIMULATOR", "DUT")
        sim_pcap = captures["SIMULATOR"]["pcap"]
        sim_pid = captures["SIMULATOR"]["pid"]
        analyzer_sim_pcap = captures["SIMULATOR"]["analyzer"]
        dut_pcap = captures["DUT"]["pcap"]
        analyzer_dut_pcap = captures["DUT"]["analyzer"]
        sim_started = False
        dut_started = False
        test_failed = False
        step = 1
        request_param = "Device.DHCPv6.Client.1.RequestPrefixes"
        renew_param = "Device.DHCPv6.Client.1.Renew"
        prefix_param = tdkbE2EUtility.dhcpv6_pd_prefix_param
        print(f"\nTEST STEP {step}: Resolve active WAN interface.")
        print(f"EXPECTED RESULT {step}: Active WAN interface is available at runtime.")
        interface_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
        interface_result, wan_interface = getTR181Value(
            interface_obj, "Device.X_RDK_WanManager.CurrentActiveInterface"
        )
        print(f"ACTUAL RESULT {step}: {interface_result} ({wan_interface})")
        print(f"[TEST EXECUTION RESULT] : {status_text(interface_result == 'SUCCESS' and wan_interface.strip())}\n")
        if interface_result == "SUCCESS" and wan_interface.strip():
            interface_obj.setResultStatus("SUCCESS")
            step += 1
            print(f"\nTEST STEP {step}: Read original RequestPrefixes setting.")
            print(f"EXPECTED RESULT {step}: Original setting is available for restoration.")
            original_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            original_result, original_request = getTR181Value(original_obj, request_param)
            print(f"ACTUAL RESULT {step}: {original_result} ({original_request})")
            print(f"[TEST EXECUTION RESULT] : {status_text(original_result == 'SUCCESS' and original_request.strip())}\n")
            if original_result == "SUCCESS" and original_request.strip():
                step += 1
                print(f"\nTEST STEP {step}: Start capture on the Simulator interface connected to the DUT WAN.")
                print(f"EXPECTED RESULT {step}: Capture starts and its PID is saved.")
                sim_ok, sim_details = run_simulator_command(
                    "capture_start", tdkbE2EUtility.simulator_lan_interface,
                    sim_pcap, sim_pid, "(udp port 546 or udp port 547) or icmp6",
                )
                sim_started = sim_ok
                print(f"ACTUAL RESULT {step}: {'Capture started' if sim_ok else 'Capture failed to start: ' + sim_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if sim_ok else 'FAILURE'}\n")
                # Simulator capture failure must fail the overall test result
                original_obj.setResultStatus("SUCCESS" if sim_ok else "FAILURE")
                test_failed = test_failed or not sim_ok
                if sim_ok:
                    step += 1
                    print(f"\nTEST STEP {step}: Start DUT WAN capture.")
                    print(f"EXPECTED RESULT {step}: Capture starts on the resolved WAN interface.")
                    run_dut(dut_capture_start_command(wan_interface.strip(), dut_pcap))
                    sleep(1)
                    dut_obj, dut_result, dut_details = run_dut(dut_capture_check_command(dut_pcap))
                    dut_started = dut_result == "SUCCESS" and dut_details.startswith("RUNNING")
                    print(f"ACTUAL RESULT {step}: {dut_result} ({dut_details})")
                    print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_started else 'FAILURE'}\n")
                    test_failed = test_failed or not dut_started
                    if dut_started:
                        step += 1
                        dut_obj.setResultStatus("SUCCESS")
                        print(f"\nTEST STEP {step}: Enable DHCPv6 prefix requests.")
                        print(f"EXPECTED RESULT {step}: RequestPrefixes is set to true.")
                        set_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
                        set_result, set_details = setTR181Value(
                            set_obj, request_param, "true", "boolean"
                        )
                        print(f"ACTUAL RESULT {step}: {set_result} ({set_details})")
                        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if set_result == 'SUCCESS' else 'FAILURE'}\n")
                        test_failed = test_failed or set_result != "SUCCESS"
                        if set_result == "SUCCESS":
                            step += 1
                            set_obj.setResultStatus("SUCCESS")
                            print(f"\nTEST STEP {step}: Trigger the specified DHCPv6 renew.")
                            print(f"EXPECTED RESULT {step}: Renew SET succeeds.")
                            run_dut(dut_trace_command(dut_pcap, "pre_renew"))
                            renew_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
                            renew_result, renew_details = setTR181Value(
                                renew_obj, renew_param, "true", "boolean"
                            )
                            print(f"ACTUAL RESULT {step}: {renew_result} ({renew_details})")
                            print(f"[TEST EXECUTION RESULT] : {status_text(renew_result == 'SUCCESS')}\n")
                            test_failed = test_failed or renew_result != "SUCCESS"
                            if renew_result == "SUCCESS":
                                step += 1
                                renew_obj.setResultStatus("SUCCESS")
                                print(f"\nTEST STEP {step}: Stop DUT capture.")
                                print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
                                sleep(12)
                                run_dut(dut_trace_command(dut_pcap, "pre_stop"))
                                stop_dut, stop_result, stop_details = run_dut(
                                    dut_stop_capture_command(dut_pcap)
                                )
                                stop_ok = stop_result == "SUCCESS" and stop_details.startswith("STOPPED")
                                dut_started = not stop_ok
                                print(f"ACTUAL RESULT {step}: {stop_result} ({stop_details})")
                                print(f"[TEST EXECUTION RESULT] : {status_text(stop_ok)}\n")
                                test_failed = test_failed or not stop_ok
                                if stop_ok:
                                    step += 1
                                    stop_dut.setResultStatus("SUCCESS")
                                    print(f"\nTEST STEP {step}: Stop Simulator capture.")
                                    print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
                                    stop_sim, stop_sim_details = run_simulator_command(
                                        "capture_stop", sim_pid
                                    )
                                    sim_started = not stop_sim
                                    print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_sim else 'Capture failed to stop: ' + stop_sim_details}")
                                    print(f"[TEST EXECUTION RESULT] : {status_text(stop_sim)}\n")
                                    test_failed = test_failed or not stop_sim
                                    if stop_sim:
                                        gateway_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        gateway_result, gateway_ip = getTR181Value(
                                            gateway_obj,
                                            "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress",
                                        )
                                        gateway_ip = gateway_ip.strip() if gateway_result == "SUCCESS" else ""
                                        gateway_obj.setResultStatus("SUCCESS" if gateway_ip else "FAILURE")
                                        # The Packet Analyzer pulls every applicable capture directly from its source
                                        fetched = {}
                                        for source, remote_pcap, analyzer_pcap, source_ip in (
                                            ("SIMULATOR", sim_pcap, analyzer_sim_pcap, ""),
                                            ("DUT", dut_pcap, analyzer_dut_pcap, gateway_ip),
                                        ):
                                            step += 1
                                            print(f"\nTEST STEP {step}: Fetch {source} capture to the Packet Analyzer.")
                                            print(f"EXPECTED RESULT {step}: {remote_pcap} is copied to {analyzer_pcap}.")
                                            if source == "DUT" and not source_ip:
                                                fetch_ok, fetch_details = False, "Unable to read the DUT LAN gateway IP"
                                            else:
                                                fetch_ok, fetch_details = fetch_to_analyzer(
                                                    source, remote_pcap, analyzer_pcap, source_ip
                                                )
                                            fetched[source] = fetch_ok
                                            test_failed = test_failed or not fetch_ok
                                            print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else 'Copy failed: ' + fetch_details}")
                                            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
                                        expected_pool = tdkbE2EUtility.simulator_pd_pool
                                        for source, analyzer_pcap, title, expectation in (
                                            ("SIMULATOR", analyzer_sim_pcap, "Analyze Simulator IA_PD Reply.",
                                             f"The Reply contains an IA_PD prefix within {expected_pool}; preferred and valid lifetimes are positive."),
                                            ("DUT", analyzer_dut_pcap, "Validate the DHCPv6 exchange on the DUT capture.",
                                             f"The ordered Solicit/Advertise/Request/Reply exchange is present; the Request includes IA_PD and the Reply delegates a prefix within {expected_pool} with positive lifetimes."),
                                        ):
                                            step += 1
                                            print(f"\nTEST STEP {step}: {title}")
                                            print(f"EXPECTED RESULT {step}: {expectation}")
                                            if fetched[source]:
                                                analyzer_ok, analyzer_report = analyze_capture(
                                                    analyzer_pcap, "dhcp_pd", expected_pool=expected_pool,
                                                )
                                                report_ok, report = evaluate_pd_capture_report(
                                                    analyzer_report, source
                                                )
                                                analysis_ok = analyzer_ok and report_ok
                                                report = (
                                                    f"Packet analyzer passed={analyzer_ok}; "
                                                    f"source-specific checks:\n{report}"
                                                )
                                            else:
                                                analysis_ok, report = False, "Capture is not on the Packet Analyzer; analysis skipped."
                                            test_failed = test_failed or not analysis_ok
                                            print(
                                                f"ACTUAL RESULT {step}: {source} capture "
                                                f"analysis and expected-pool checks:\n{report}"
                                            )
                                            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
                                        step += 1
                                        print(f"\nTEST STEP {step}: Verify the DUT delegated prefix.")
                                        print(f"EXPECTED RESULT {step}: DUT reports a valid delegated IPv6 prefix within {expected_pool}.")
                                        prefix_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        prefix_result, prefix_value = getTR181Value(prefix_obj, prefix_param)
                                        try:
                                            prefix = ipaddress.IPv6Network(prefix_value.strip(), strict=False)
                                            pool = ipaddress.IPv6Network(expected_pool, strict=False)
                                            prefix_valid = (
                                                prefix_result == "SUCCESS"
                                                and prefix.prefixlen <= 64
                                                and prefix.subnet_of(pool)
                                            )
                                        except ValueError:
                                            prefix_valid = False
                                        print(f"ACTUAL RESULT {step}: {prefix_result} ({prefix_value})")
                                        print(f"[TEST EXECUTION RESULT] : {status_text(prefix_valid)}\n")
                                        prefix_obj.setResultStatus("SUCCESS" if prefix_valid else "FAILURE")
                                        test_failed = test_failed or not prefix_valid
                                    else:
                                        print("Simulator capture stop failed; pcap analysis skipped.")
                                        test_failed = True
                                else:
                                    stop_dut.setResultStatus("FAILURE")
                                    print("[TEST EXECUTION RESULT] : FAILURE\n")
                            else:
                                renew_obj.setResultStatus("FAILURE")
                                print("[TEST EXECUTION RESULT] : FAILURE\n")
                        else:
                            set_obj.setResultStatus("FAILURE")
                            print("[TEST EXECUTION RESULT] : FAILURE\n")
                    else:
                        dut_obj.setResultStatus("FAILURE")
                        print("[TEST EXECUTION RESULT] : FAILURE\n")
                if original_request.lower() != "true":
                    print("Restoring the RequestPrefixes setting.")
                    restore_obj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
                    restore_result, restore_details = setTR181Value(
                        restore_obj, request_param, original_request, "boolean"
                    )
                    restore_obj.setResultStatus("SUCCESS" if restore_result == "SUCCESS" else "FAILURE")
                    if restore_result != "SUCCESS":
                        print(f"Failed to restore RequestPrefixes: {restore_details}")
                        test_failed = True
                if test_failed:
                    original_obj.setResultStatus("FAILURE")
            else:
                original_obj.setResultStatus("FAILURE")
                test_failed = True
                print("[TEST EXECUTION RESULT] : FAILURE\n")
        else:
            interface_obj.setResultStatus("FAILURE")
            test_failed = True
            print("[TEST EXECUTION RESULT] : FAILURE\n")

        print("Stopping the packet captures and cleaning up the capture files.")
        cleanup_ok = True
        if dut_started:
            cleanup_ok = run_dut(dut_stop_capture_command(dut_pcap))[1] == "SUCCESS" and cleanup_ok
        if sim_started:
            cleanup_ok = run_simulator_command("capture_stop", sim_pid)[0] and cleanup_ok
        for remote_path in (sim_pcap, sim_pid, sim_pcap + ".log"):
            cleanup_ok = run_simulator_command("cleanup_file", remote_path)[0] and cleanup_ok
        cleanup_ok = run_dut(dut_capture_cleanup_command(dut_pcap))[1] == "SUCCESS" and cleanup_ok
        cleanup_ok = cleanup_analyzer_captures(analyzer_sim_pcap, analyzer_dut_pcap) and cleanup_ok
        if not cleanup_ok:
            print("Capture cleanup failed.")
            test_failed = True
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

