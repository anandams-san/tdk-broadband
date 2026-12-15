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
from dhcpv6_support import (
    run_dut_command, get_tr181_value, evaluate_bounce_report,
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    dut_capture_check_command, dut_capture_cleanup_command,
    dut_capture_start_command, dut_link_up_command, dut_stop_capture_command,
    fetch_to_analyzer, run_simulator_command,
    read_prefix_metrics,
)


test_name = "TS_DHCPv6_WAN_PD_Bounce"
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
    config_loaded = False
    sim = None
    dut = None
    sim_started = False
    dut_started = False
    dut_capture_attempted = False
    link_down = False
    link_up = True
    bounce_start_epoch = None
    wan_interface = ""
    before = {}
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
        captures = capture_paths(test_name, "SIMULATOR", "DUT")
        sim = captures["SIMULATOR"]
        dut = captures["DUT"]

        # Step 1: resolve the WAN interface
        print(f"\nTEST STEP {step}: Resolve active WAN interface.")
        print(f"EXPECTED RESULT {step}: Active WAN interface is available at runtime.")
        interface_result, wan_interface = get_tr181_value(
            interface_obj, "Device.X_RDK_WanManager.CurrentActiveInterface"
        )
        wan_interface = wan_interface.strip()
        interface_ok = interface_result == "SUCCESS" and bool(wan_interface)
        print(f"ACTUAL RESULT {step}: {interface_result} ({wan_interface})")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if interface_ok else 'FAILURE'}\n")
        interface_obj.setResultStatus("SUCCESS" if interface_ok else "FAILURE")
        test_failed = not interface_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Start capture on the Simulator interface connected to the DUT WAN.")
            print(f"EXPECTED RESULT {step}: Capture starts and its PID is saved.")
            sim_ok, sim_details = run_simulator_command(
                "capture_start", tdkbE2EUtility.simulator_lan_interface,
                sim["pcap"], sim["pid"], "(udp port 546 or udp port 547) or icmp6",
            )
            sim_started = sim_ok
            print(f"ACTUAL RESULT {step}: {'Capture started' if sim_ok else sim_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if sim_ok else 'FAILURE'}\n")
            test_failed = not sim_ok

        if not test_failed:
            step += 1
            dut_capture_attempted = True
            print(f"\nTEST STEP {step}: Start DUT WAN capture.")
            print(f"EXPECTED RESULT {step}: Capture starts on the resolved WAN interface.")
            run_dut(dut_capture_start_command(wan_interface, dut["pcap"]))
            sleep(1)
            dut_obj, dut_result, dut_details = run_dut(dut_capture_check_command(dut["pcap"]))
            dut_started = dut_result == "SUCCESS" and dut_details.startswith("RUNNING")
            print(f"ACTUAL RESULT {step}: {dut_result} ({dut_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if dut_started else 'FAILURE'}\n")
            dut_obj.setResultStatus("SUCCESS" if dut_started else "FAILURE")
            test_failed = not dut_started

        if not test_failed:
            step += 1
            before_valid, before, step = read_prefix_metrics(
                tr181obj, "before the link bounce", step,
            )
            print(f"\nTEST STEP {step}: Validate delegated prefix before link bounce.")
            print(f"EXPECTED RESULT {step}: Prefix is valid and preferred/valid lifetimes are positive.")
            print(
                f"ACTUAL RESULT {step}: {before.get('prefix', '')}; preferred="
                f"{before.get('preferred lifetime', '')}; valid={before.get('valid lifetime', '')}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if before_valid else 'FAILURE'}\n")
            test_failed = test_failed or not before_valid

        if not test_failed:
            step += 1
            link_up = False
            print(f"\nTEST STEP {step}: Bring WAN interface down.")
            print(f"EXPECTED RESULT {step}: Active WAN link goes down.")
            down_obj, down_result, down_details = run_dut(f"ip link set dev {wan_interface} down")
            link_down = down_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {down_result} ({down_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if link_down else 'FAILURE'}\n")
            down_obj.setResultStatus("SUCCESS" if link_down else "FAILURE")
            test_failed = not link_down

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Restore WAN interface.")
            print(f"EXPECTED RESULT {step}: Active WAN link is up and the DUT capture time boundary is recorded.")
            sleep(5)
            up_obj, up_result, up_details = run_dut(dut_link_up_command(wan_interface))
            try:
                if up_result == "SUCCESS" and up_details.strip().startswith("LINK_UP:"):
                    bounce_start_epoch = float(up_details.strip().split(":", 1)[1])
            except ValueError:
                bounce_start_epoch = None
            link_up = up_result == "SUCCESS" and bounce_start_epoch is not None
            link_down = link_down and not link_up
            print(f"ACTUAL RESULT {step}: {up_result} ({up_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if link_up else 'FAILURE'}\n")
            up_obj.setResultStatus("SUCCESS" if link_up else "FAILURE")
            test_failed = not link_up

        if not test_failed:
            sleep(60)
            after_valid, after, step = read_prefix_metrics(
                tr181obj, "after the link bounce", step,
            )
            print(f"\nTEST STEP {step}: Verify prefix and lifetimes after link bounce.")
            print(f"EXPECTED RESULT {step}: Delegated prefix and positive preferred/valid lifetimes are unchanged.")
            prefix_same = after_valid and after["network"] == before["network"]
            lifetimes_same = (
                after_valid
                and after["preferred lifetime"] == before["preferred lifetime"]
                and after["valid lifetime"] == before["valid lifetime"]
            )
            bounce_ok = prefix_same and lifetimes_same
            print(
                f"ACTUAL RESULT {step}: before={before['prefix']} "
                f"(preferred={before['preferred lifetime']}, valid={before['valid lifetime']}); "
                f"after={after.get('prefix', '')} "
                f"(preferred={after.get('preferred lifetime', '')}, valid={after.get('valid lifetime', '')}); "
                f"prefix_same={prefix_same}, lifetimes_same={lifetimes_same}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if bounce_ok else 'FAILURE'}\n")
            test_failed = not bounce_ok
            step += 1

        if dut_started:
            print(f"\nTEST STEP {step}: Stop DUT WAN capture.")
            print(f"EXPECTED RESULT {step}: Capture stops and closes the pcap.")
            stop_dut, stop_result, stop_details = run_dut(dut_stop_capture_command(dut["pcap"]))
            stop_dut_ok = stop_result == "SUCCESS" and stop_details.startswith("STOPPED")
            dut_started = not stop_dut_ok
            print(f"ACTUAL RESULT {step}: {stop_result} ({stop_details})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_dut_ok else 'FAILURE'}\n")
            stop_dut.setResultStatus("SUCCESS" if stop_dut_ok else "FAILURE")
            test_failed = test_failed or not stop_dut_ok
            step += 1

        if sim_started:
            print(f"\nTEST STEP {step}: Stop capture on the Simulator interface connected to the DUT WAN.")
            print(f"EXPECTED RESULT {step}: Capture stops and closes the pcap.")
            stop_sim, stop_sim_details =             run_simulator_command("capture_stop", sim["pid"])
            sim_started = not stop_sim
            print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_sim else stop_sim_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_sim else 'FAILURE'}\n")
            test_failed = test_failed or not stop_sim
            step += 1

        if not test_failed:
            print(f"\nTEST STEP {step}: Resolve DUT LAN gateway for Analyzer capture retrieval.")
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
            test_failed = not gateway_ok
            step += 1

        if not test_failed:
            for source, capture, source_ip in (
                ("SIMULATOR", sim, ""),
                ("DUT", dut, gateway_ip),
            ):
                print(f"\nTEST STEP {step}: Fetch {source} capture to the Packet Analyzer.")
                print(f"EXPECTED RESULT {step}: {capture['pcap']} is copied to {capture['analyzer']}.")
                fetch_ok, fetch_details = fetch_to_analyzer(
                    source, capture["pcap"], capture["analyzer"], source_ip
                )
                print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else fetch_details}")
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
                test_failed = test_failed or not fetch_ok
                step += 1
                if not fetch_ok:
                    break

        if not test_failed:
            for source, capture in (("SIMULATOR", sim), ("DUT", dut)):
                is_dut = source == "DUT"
                expected = (
                    f"After WAN link-up, the ordered DHCPv6 exchange returns the "
                    f"pre-bounce prefix {before['prefix']} with positive lifetimes; "
                    "the DUT capture contains no Release."
                    if is_dut else
                    f"The Simulator capture contains the DHCPv6 exchange returning "
                    f"the pre-bounce prefix {before['prefix']} with positive lifetimes."
                )
                print(f"\nTEST STEP {step}: Analyze {source} DHCPv6 capture.")
                print(f"EXPECTED RESULT {step}: {expected}")
                analyzer_ok, analyzer_report = analyze_capture(
                    capture["analyzer"],
                    "dhcp_pd",
                    expected_prefix=before["prefix"],
                    forbid_release=is_dut,
                    after_epoch=bounce_start_epoch if is_dut else None,
                )
                report_ok, report = evaluate_bounce_report(
                    analyzer_report, require_no_release=is_dut
                )
                analysis_ok = analyzer_ok and report_ok
                print(
                    f"ACTUAL RESULT {step}: {source} capture validation "
                    f"(including the no-Release check when applicable):\n{report}"
                )
                print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
                test_failed = test_failed or not analysis_ok
                step += 1
        execution_complete = True
    finally:
        test_failed = test_failed or not execution_complete
        if config_loaded:
            if link_down or not link_up:
                print("Restoring the WAN interface.")
                restore_obj, restore_result, restore_details = run_dut(
                    f"ip link set dev {wan_interface} up"
                )
                restored = restore_result == "SUCCESS"
                restore_obj.setResultStatus("SUCCESS" if restored else "FAILURE")
                test_failed = test_failed or not restored
            if dut_capture_attempted:
                if dut_started:
                    print("Stopping the DUT packet capture.")
                    _, stop_result, stop_details = run_dut(dut_stop_capture_command(dut["pcap"]))
                    stop_ok = stop_result == "SUCCESS" and stop_details.startswith("STOPPED")
                    test_failed = test_failed or not stop_ok
                print("Cleaning up the DUT packet capture files.")
                _, clean_result, clean_details = run_dut(dut_capture_cleanup_command(dut["pcap"]))
                clean_ok = clean_result == "SUCCESS" and clean_details.startswith("CLEANED")
                test_failed = test_failed or not clean_ok
            if sim is not None:
                if sim_started:
                    print("Stopping the simulator packet capture.")
                    stop_ok, stop_details =                     run_simulator_command("capture_stop", sim["pid"])
                    test_failed = test_failed or not stop_ok
                print("Cleaning up the packet capture files on the simulator.")
                for remote_path in (sim["pcap"], sim["pid"], sim["log"]):
                    clean_ok, clean_details = run_simulator_command("cleanup_file", remote_path)
                    test_failed = test_failed or not clean_ok
            for capture in (sim, dut):
                if capture is None:
                    continue
                print("Cleaning up the packet capture files on the analyzer.")
                clean_ok, clean_details = cleanup_analyzer_capture(capture["analyzer"])
                test_failed = test_failed or not clean_ok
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
