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

from time import sleep
from functools import partial

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from tdkbE2EUtility import (
    clientConnect as connect_client,
    clientDisconnect as disconnect_client,
)
from dhcpv6_support import (
    create_result_step as initialize_result_step,
    read_tr181_parameter,
    analyze_capture,
    capture_paths,
    cleanup_analyzer_capture,
    cleanup_client_capture,
    fetch_to_analyzer,
    start_client_capture,
    stop_client_capture,
)

sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
create_result_step = partial(initialize_result_step, sysobj)
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
read_tr181 = partial(read_tr181_parameter, tr181obj, mark_result=False, coerce_value=False)
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
ip = <ipaddress>
port = <port>
test_name = "TS_DHCPv6_LAN_RA_Interval"
for library in (sysobj, tr181obj, e2eobj):
    library.configureTestCase(ip,port,test_name)

load_results = [
    sysobj.getLoadModuleResult(),
    tr181obj.getLoadModuleResult(),
    e2eobj.getLoadModuleResult(),
]
for load_result in load_results:
    print(f"[LIB LOAD STATUS] : {load_result}")

test_failed = True
execution_complete = False
paths = None
first_step_obj = None
client_connected = False
capture_attempted = False
capture_active = False
capture_start_ok = False
step = 1


if all("SUCCESS" in result.upper() for result in load_results):
    sysobj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(e2eobj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")
        lan_interface = tdkbE2EUtility.lan_interface
        max_interval_parameter = tdkbE2EUtility.dhcpv6_lan_ra_max_interval_param
        lifetime_parameter = tdkbE2EUtility.dhcpv6_lan_ra_default_lifetime_param
        paths = capture_paths(test_name, "LAN")["LAN"]

        test_failed = False
        print(f"\nTEST STEP {step}: Read active LAN RA timing parameters")
        print(f"EXPECTED RESULT {step}: MaxRtrAdvInterval and AdvDefaultLifetime are positive configured values")
        max_obj, max_result, max_value = read_tr181(max_interval_parameter)
        first_step_obj = max_obj
        lifetime_obj, lifetime_result, lifetime_value = read_tr181(
            lifetime_parameter,
        )
        try:
            max_interval = float(max_value)
            router_lifetime = float(lifetime_value)
        except ValueError:
            max_interval = router_lifetime = 0.0
        max_valid = max_result == "SUCCESS" and max_interval > 0
        lifetime_valid = lifetime_result == "SUCCESS" and router_lifetime > 0
        bounds_ok = max_valid and lifetime_valid
        max_obj.setResultStatus("SUCCESS" if max_valid else "FAILURE")
        lifetime_obj.setResultStatus(
            "SUCCESS" if lifetime_valid else "FAILURE",
        )
        step_ok = bounds_ok
        print(
            f"ACTUAL RESULT {step}: MaxRtrAdvInterval={max_value}; "
            f"AdvDefaultLifetime={lifetime_value}"
        )
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
        test_failed = not step_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Start passive LAN RA capture")
            print(f"EXPECTED RESULT {step}: Capture starts without generating Router Solicitations")
            step_obj = create_result_step(
                f"Step {step}: Start passive LAN RA capture",
            )
            client_connected = (
                connect_client("LAN") == "SUCCESS"
            )
            if client_connected:
                capture_attempted = True
                capture_ok, capture_details, _ = start_client_capture(
                    lan_interface, paths, "icmp6 and ip6[40]==134",
                )
                capture_start_ok = capture_ok
                capture_active = True
            else:
                capture_ok = False
                capture_details = "LAN client connection failed"
            step_ok = client_connected and capture_ok
            step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
            print(f"ACTUAL RESULT {step}: {capture_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
            test_failed = not step_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Capture unsolicited RAs for 900 seconds")
            print(f"EXPECTED RESULT {step}: At least two RAs are captured with no client Router Solicitations")
            step_obj = create_result_step(
                f"Step {step}: Capture unsolicited RAs",
            )
            sleep(900)
            stop_ok, stop_details, _ = stop_client_capture(paths)
            capture_active = not stop_ok
            step_ok = stop_ok
            step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
            print(f"ACTUAL RESULT {step}: {stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
            test_failed = not step_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Analyze unsolicited multicast Router Advertisements")
            print(
                f"EXPECTED RESULT {step}: At least two RAs target ff02::1, no RS is "
                f"captured, each interval is <= {max_interval}s and shorter than the "
                f"{router_lifetime}s router lifetime, and every RA lifetime is positive "
                "and within the configured bound."
            )
            step_obj = create_result_step(
                f"Step {step}: Analyze unsolicited RAs",
            )
            fetch_ok, _ = fetch_to_analyzer(
                "LAN", paths["pcap"], paths["analyzer"],
            )
            if fetch_ok:
                analysis_ok, _ = analyze_capture(
                    paths["analyzer"],
                    "unsolicited_ra_interval",
                    options={
                        "max-ra-interval": max_interval,
                        "ra-router-lifetime": router_lifetime,
                    },
                )
            else:
                analysis_ok = False
            step_ok = fetch_ok and analysis_ok
            step_obj.setResultStatus("SUCCESS" if step_ok else "FAILURE")
            if not fetch_ok:
                actual_result = "PCAP fetch failed; unsolicited RA analysis was skipped."
            elif analysis_ok:
                actual_result = "PCAP fetched; unsolicited RA interval and lifetime checks passed."
            else:
                actual_result = "PCAP fetched; unsolicited RA interval or lifetime checks failed."
            print(f"ACTUAL RESULT {step}: {actual_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if step_ok else 'FAILURE'}")
            test_failed = not step_ok

        execution_complete = not test_failed
    finally:
        test_failed = test_failed or not execution_complete
        if paths and not client_connected:
            client_connected = (
                connect_client("LAN") == "SUCCESS"
            )
            if not client_connected:
                print("CLEANUP: LAN file cleanup failed: unable to reconnect")
                test_failed = True

        if paths and capture_attempted:
            if client_connected and (
                capture_active or (capture_attempted and not capture_start_ok)
            ):
                print("Stopping the LAN packet capture.")
                stop_ok, stop_details, _ = stop_client_capture(paths)
                capture_active = not stop_ok
                test_failed = test_failed or not stop_ok

        if paths and client_connected:
            print("Cleaning up the LAN packet capture files.")
            remove_ok, remove_details, _ = cleanup_client_capture(paths)
            test_failed = test_failed or not remove_ok

        if paths:
            print("Cleaning up the packet capture files on the analyzer.")
            analyzer_ok, analyzer_details = cleanup_analyzer_capture(
                paths["analyzer"],
            )
            test_failed = test_failed or not analyzer_ok

        if client_connected:
            disconnect_client()
            client_connected = False

        if first_step_obj:
            first_step_obj.setResultStatus(
                "FAILURE" if test_failed else "SUCCESS",
            )
        sysobj.unloadModule("sysutil")
        tr181obj.unloadModule("tdkbtr181")
        e2eobj.unloadModule("tdkb_e2e")
        print(f"TEST CASE EXECUTION STATUS : {'FAILURE' if test_failed else 'SUCCESS'}")
else:
    sysobj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    e2eobj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" in load_results[0].upper():
        sysobj.unloadModule("sysutil")
    if "SUCCESS" in load_results[1].upper():
        tr181obj.unloadModule("tdkbtr181")
    if "SUCCESS" in load_results[2].upper():
        e2eobj.unloadModule("tdkb_e2e")
    for module_name, load_result in zip(
        ("sysutil", "tdkbtr181", "tdkb_e2e"), load_results,
    ):
        if "SUCCESS" not in load_result.upper():
            print(f"Failed to load {module_name} module")
    print("Module loading failed")
    print("TEST CASE EXECUTION STATUS : FAILURE")
