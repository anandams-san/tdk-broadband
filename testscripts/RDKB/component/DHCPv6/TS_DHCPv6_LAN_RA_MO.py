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
    create_result_step,
    fetch_to_analyzer,
    read_tr181_parameter,
    start_client_capture,
    stop_client_capture,
    client_router_solicit,
)


test_name = "TS_DHCPv6_LAN_RA_MO"
ip = <ipaddress>
port = <port>
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
for library in (sysobj, e2eobj, tr181obj):
    library.configureTestCase(ip,port,test_name)
load_results = [
    sysobj.getLoadModuleResult(),
    e2eobj.getLoadModuleResult(),
    tr181obj.getLoadModuleResult(),
]
for load_result in load_results:
    print(f"[LIB LOAD STATUS] : {load_result}")

final_status = "FAILURE"
paths = None
client_connected = False
capture_attempted = False
capture_active = False
capture_started = False
analyzer_file_created = False
solicitation_passed = False
step = 1

if all("SUCCESS" in result.upper() for result in load_results):
    sysobj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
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

        print(f"\nTEST STEP {step}: Read the configured LAN Router Advertisement M/O flags.")
        print(f"EXPECTED RESULT {step}: Both DUT flags are true (approved M=1 and O=1).")
        managed_obj, managed_result, managed_value = read_tr181_parameter(
            tr181obj,
            tdkbE2EUtility.dhcpv6_lan_ra_managed_flag_param,
        )
        other_obj, other_result, other_value = read_tr181_parameter(
            tr181obj,
            tdkbE2EUtility.dhcpv6_lan_ra_other_flag_param,
        )
        configured_flags_valid = (
            managed_result == "SUCCESS"
            and other_result == "SUCCESS"
            and managed_value.lower() == "true"
            and other_value.lower() == "true"
        )
        managed_obj.setResultStatus(
            "SUCCESS" if (
                managed_result == "SUCCESS" and managed_value.lower() == "true"
            ) else "FAILURE",
        )
        other_obj.setResultStatus(
            "SUCCESS" if (
                other_result == "SUCCESS" and other_value.lower() == "true"
            ) else "FAILURE",
        )
        print(
            f"ACTUAL RESULT {step}: Managed={managed_value}; Other={other_value}; "
            f"approved values are true/true."
        )
        print(
            f"[TEST EXECUTION RESULT] : "
            f"{'SUCCESS' if configured_flags_valid else 'FAILURE'}"
        )
        step = step + 1

        if configured_flags_valid:
            step_obj = create_result_step(sysobj, "Capture and solicit one LAN RA")
            print(f"\nTEST STEP {step}: Start LAN RA capture and solicit an advertisement.")
            print(f"EXPECTED RESULT {step}: rdisc6 receives an RA with both configuration flags set.")
            client_connected = connect_client("LAN") == "SUCCESS"
            if client_connected:
                capture_attempted = True
                capture_ok, capture_output, capture_rc = start_client_capture(
                    lan_interface, paths, "icmp6",
                )
                capture_started = capture_ok and capture_rc == 0
                capture_active = capture_started
                if capture_started:
                    solicitation_ok, solicitation_output, solicitation_rc = (
                        client_router_solicit(lan_interface)
                    )
                    solicitation_flags_valid = bool(
                        re.search(
                            r"Stateful address conf\.\s*:\s*Yes",
                            solicitation_output, re.IGNORECASE,
                        )
                        and re.search(
                            r"Stateful other conf\.\s*:\s*Yes",
                            solicitation_output, re.IGNORECASE,
                        )
                    )
                    solicitation_passed = (
                        solicitation_ok and solicitation_rc == 0
                        and solicitation_flags_valid
                    )
                    if solicitation_ok and solicitation_rc == 0:
                        time.sleep(1)
                    stop_ok, stop_output, stop_rc = stop_client_capture(paths)
                    capture_active = not (stop_ok and stop_rc == 0)
                    capture_ok = stop_ok and stop_rc == 0
                    step_obj.setResultStatus(
                        "SUCCESS" if (
                            solicitation_passed and capture_ok
                        ) else "FAILURE",
                    )
                    print(
                        f"ACTUAL RESULT {step}: rdisc6={solicitation_output}; "
                        f"capture={capture_output}; stop={stop_output}"
                    )
                    print(
                        f"[TEST EXECUTION RESULT] : "
                        f"{'SUCCESS' if solicitation_passed and capture_ok else 'FAILURE'}"
                    )
                else:
                    step_obj.setResultStatus("FAILURE")
                    print(f"ACTUAL RESULT {step}: Capture failed: {capture_output}")
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                step_obj.setResultStatus("FAILURE")
                print(f"ACTUAL RESULT {step}: LAN client connection failed.")
                print("[TEST EXECUTION RESULT] : FAILURE")

            step = step + 1
            if capture_started and not capture_active:
                step_obj = create_result_step(sysobj, "Decode the captured LAN RA M/O flags")
                print(f"\nTEST STEP {step}: Analyze M/O flags in each captured LAN RA.")
                print(
                    f"EXPECTED RESULT {step}: At least one RA is captured; every RA's "
                    f"M={managed_value.lower()} and O={other_value.lower()} flags match "
                    "the DUT's configured values."
                )
                analyzer_file_created = True
                transfer_ok, transfer_details = fetch_to_analyzer(
                    "LAN", paths["pcap"], paths["analyzer"],
                )
                if transfer_ok:
                    analysis_ok, analysis_details = analyze_capture(
                        paths["analyzer"], "ra_mo",
                        options={
                            "expected-managed": managed_value.lower(),
                            "expected-other": other_value.lower(),
                        },
                    )
                    try:
                        analysis = json.loads(analysis_details)
                    except (TypeError, ValueError):
                        analysis = {}
                    advertisements = analysis.get("advertisements")
                    captured_flags = analysis.get("flags")
                    flags_match = (
                        analysis.get("passed") is True
                        and isinstance(advertisements, int)
                        and advertisements > 0
                        and isinstance(captured_flags, list)
                        and len(captured_flags) == advertisements
                        and all(
                            isinstance(flags, dict)
                            and flags.get("managed") is (managed_value.lower() == "true")
                            and flags.get("other") is (other_value.lower() == "true")
                            for flags in captured_flags
                        )
                        and solicitation_passed
                    )
                    step_obj.setResultStatus(
                        "SUCCESS" if analysis_ok and flags_match else "FAILURE",
                    )
                    print(
                        f"ACTUAL RESULT {step}: pcap transfer="
                        f"{'PASS' if transfer_ok else 'FAIL'}; "
                        f"captured RA count={advertisements}; flags per RA="
                        f"{captured_flags}; RS validation="
                        f"{'PASS' if solicitation_passed else 'FAIL'}; analyzer="
                        f"{dhcpv6_support.summarize_capture_result(analysis_details)}"
                    )
                    print(
                        f"[TEST EXECUTION RESULT] : "
                        f"{'SUCCESS' if analysis_ok and flags_match else 'FAILURE'}"
                    )
                    if analysis_ok and flags_match:
                        final_status = "SUCCESS"
                else:
                    step_obj.setResultStatus("FAILURE")
                    print(f"ACTUAL RESULT {step}: PCAP transfer failed: {transfer_details}")
                    print("[TEST EXECUTION RESULT] : FAILURE")
                step = step + 1
    except Exception as error:
        print(f"TEST EXECUTION ERROR: {error}")
        final_status = "FAILURE"
        sysobj.setLoadModuleStatus("FAILURE")
        e2eobj.setLoadModuleStatus("FAILURE")
        tr181obj.setLoadModuleStatus("FAILURE")
    finally:
        if paths and capture_attempted and not client_connected:
            client_connected = connect_client("LAN") == "SUCCESS"
            if not client_connected:
                final_status = "FAILURE"
                print("Unable to reconnect to LAN client for capture cleanup")
        if paths and capture_attempted and client_connected:
            if capture_active:
                stop_ok, stop_output, stop_rc = stop_client_capture(paths)
                capture_active = not (stop_ok and stop_rc == 0)
                if not stop_ok or stop_rc != 0:
                    final_status = "FAILURE"
                    print(f"Capture cleanup failed: {stop_output}")
            cleanup_ok, cleanup_output, cleanup_rc = cleanup_client_capture(paths)
            if not cleanup_ok or cleanup_rc != 0:
                final_status = "FAILURE"
                print(f"Client capture cleanup failed: {cleanup_output}")
        if paths and analyzer_file_created:
            cleanup_ok, cleanup_output = cleanup_analyzer_capture(
                paths["analyzer"],
            )
            if not cleanup_ok:
                final_status = "FAILURE"
                print(f"Analyzer capture cleanup failed: {cleanup_output}")
        if client_connected:
            if disconnect_client() != "SUCCESS":
                final_status = "FAILURE"
        sysobj.unloadModule("sysutil")
        e2eobj.unloadModule("tdkb_e2e")
        tr181obj.unloadModule("tdkbtr181")
else:
    sysobj.setLoadModuleStatus("FAILURE")
    e2eobj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" in load_results[0].upper():
        sysobj.unloadModule("sysutil")
    if "SUCCESS" in load_results[1].upper():
        e2eobj.unloadModule("tdkb_e2e")
    if "SUCCESS" in load_results[2].upper():
        tr181obj.unloadModule("tdkbtr181")
    for module_name, load_result in zip(
        ("sysutil", "tdkb_e2e", "tdkbtr181"), load_results,
    ):
        if "SUCCESS" not in load_result.upper():
            print(f"Failed to load {module_name} module")
    print("Module loading failed")

print(f"TEST CASE EXECUTION STATUS : {final_status}")
