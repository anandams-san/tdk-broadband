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
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    cleanup_simulator_capture, cleanup_analyzer_captures,
    dut_iana_address_command, evaluate_wan_ra_state, fetch_to_analyzer,
    run_simulator_command, validate_radvd_profile,
)


test_name = "TS_DHCPv6_WAN_RA_Processing"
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
    paths = None
    capture_started = False
    capture_attempted = False
    capture_ok = False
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
        simulator_interface = tdkbE2EUtility.simulator_lan_interface
        dib_conf = tdkbE2EUtility.simulator_dib_conf
        radvd_conf = tdkbE2EUtility.simulator_radvd_conf
        iana_pool = tdkbE2EUtility.simulator_ia_na_pool
        pd_pool = tdkbE2EUtility.simulator_pd_pool
        expected_prefix = tdkbE2EUtility.simulator_ra_prefix
        expected_lifetime = int(tdkbE2EUtility.simulator_ra_router_lifetime)
        pool = ipaddress.IPv6Network(tdkbE2EUtility.simulator_ia_na_pool, strict=False)
        paths = capture_paths(test_name, "SIMULATOR")["SIMULATOR"]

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
            print(f"\nTEST STEP {step}: Verify DHCPv6 client precondition.")
            print(f"EXPECTED RESULT {step}: The DHCPv6 client is enabled.")
            enable_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            enable_result, enabled = getTR181Value(enable_obj, "Device.DHCPv6.Client.1.Enable")
            enable_ok = enable_result == "SUCCESS" and enabled.strip().lower() == "true"
            print(f"ACTUAL RESULT {step}: {enable_result} ({enabled})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if enable_ok else 'FAILURE'}\n")
            enable_obj.setResultStatus("SUCCESS" if enable_ok else "FAILURE")
            test_failed = not enable_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify the Simulator's DHCPv6/RA services and configured RA profile.")
            print(f"EXPECTED RESULT {step}: Dibbler and radvd are active; M=1/O=1, configured lifetime, /64 PIO and A=0.")
            service_ok, service_details = run_simulator_command(
                "service_config", dib_conf, iana_pool, pd_pool
            )
            profile_ok, profile_details = run_simulator_command(
                "radvd_profile", radvd_conf, simulator_interface
            )
            profile_valid, profile_result = validate_radvd_profile(
                profile_details, simulator_interface, expected_prefix, expected_lifetime
            )
            preconditions_ok = service_ok and profile_ok and profile_valid
            print(f"ACTUAL RESULT {step}: Dibbler: {service_details}; radvd: {profile_details}; checks: {profile_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if preconditions_ok else 'FAILURE'}\n")
            test_failed = not preconditions_ok

        if not test_failed:
            step += 1
            capture_attempted = True
            print(
                f"\nTEST STEP {step}: Start WAN-side Router Advertisement capture "
                "on the Simulator interface connected to the DUT WAN."
            )
            print(f"EXPECTED RESULT {step}: tcpdump starts and saves its process ID.")
            capture_ok, capture_details = run_simulator_command(
                "capture_start", simulator_interface, paths["pcap"],
                paths["pid"], "ip6 and icmp6",
            )
            capture_started = capture_ok
            print(f"ACTUAL RESULT {step}: {'Capture started' if capture_ok else capture_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if capture_ok else 'FAILURE'}\n")
            test_failed = not capture_ok

        if not test_failed:
            sleep(30)
            step += 1
            print(f"\nTEST STEP {step}: Stop WAN RA capture after 30 seconds.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_ok, stop_details = run_simulator_command("capture_stop", paths["pid"])
            capture_started = not stop_ok
            print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_ok else stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = not stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Fetch Simulator capture to the Packet Analyzer.")
            print(f"EXPECTED RESULT {step}: {paths['pcap']} is copied directly to {paths['analyzer']}.")
            fetch_ok, fetch_details = fetch_to_analyzer(
                "SIMULATOR", paths["pcap"], paths["analyzer"]
            )
            print(f"ACTUAL RESULT {step}: {'Capture copied' if fetch_ok else fetch_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
            test_failed = not fetch_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Analyze the WAN Router Advertisement profile.")
            print(
                f"EXPECTED RESULT {step}: Every captured RA has M=1 and O=1, a "
                f"router lifetime of {expected_lifetime}s, a link-local router source, "
                f"and the configured /64 PIO {expected_prefix} with A=0."
            )
            analysis_ok, analysis_report = analyze_capture(
                paths["analyzer"], "wan_ra_profile",
                expected_prefix=expected_prefix, expected_router_lifetime=expected_lifetime,
            )
            print(
                f"ACTUAL RESULT {step}: "
                f"{dhcpv6_support.summarize_capture_result(analysis_report)}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if analysis_ok else 'FAILURE'}\n")
            test_failed = not analysis_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify WAN address and RA-derived default route.")
            print(f"EXPECTED RESULT {step}: A usable DHCPv6-pool /128 is installed, no SLAAC address from the A=0 PIO, and a proto ra default route uses the captured router link-local address.")
            address_obj, address_result, address_output = run_dut(
                dut_iana_address_command(dut_interface)
            )
            route_obj, route_result, route_output = run_dut(
                "ip -6 route show default | tr '\\n' ';'"
            )
            state_ok, state_details = evaluate_wan_ra_state(
                address_output, route_output, analysis_report, pool, expected_prefix, dut_interface
            )
            state_ok = address_result == "SUCCESS" and route_result == "SUCCESS" and state_ok
            print(f"ACTUAL RESULT {step}: Addresses: {address_output}; routes: {route_output}\n{state_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if state_ok else 'FAILURE'}\n")
            address_obj.setResultStatus("SUCCESS" if state_ok else "FAILURE")
            route_obj.setResultStatus("SUCCESS" if state_ok else "FAILURE")
            test_failed = not state_ok
        execution_complete = True
    finally:
        test_failed = test_failed or not execution_complete
        if paths:
            stop_capture = capture_started or (capture_attempted and not capture_ok)
            test_failed = not cleanup_simulator_capture(
                paths["pid"], (paths["pcap"], paths["pid"], paths["log"]),
                stop=stop_capture,
            ) or test_failed
            test_failed = not cleanup_analyzer_captures(paths["analyzer"]) or test_failed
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
