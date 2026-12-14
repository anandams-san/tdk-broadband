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
# <test_case_id>: TC_ETHWAN_25
# Traceability ID: TC-WAN-POLICY-PERSIST-REBOOT
# Title: WAN policy persistence across reboot
import os
import re
import tdklib
import tdkbE2EUtility
from tdkbE2EUtility import *
from tdkutility import doRebootDUT
from ethwan_test_utils import isUsableIPv4Gateway, runRoutedClientCommand, runRoutedPing

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_WiFiPersist")
sysobj.configureTestCase(ip,port,"TS_Ethwan_WiFiPersist")
loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = sysobj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)
print("[LIB LOAD STATUS] : %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
    sysobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 0
    tdkTestObj = None
    PING_TARGET_IPV4 = "8.8.8.8"
    DNS_TEST_NAME = "www.google.com"
    DNS_SERVER_IPV4 = "8.8.8.8"
    POLICY_TEST_PRIORITY = "222"
    POLICY_TEST_TIMEOUT = "30"
    config_status = parseDeviceConfig(obj)
    if expectedresult in config_status:
        required_values = [PING_TARGET_IPV4, DNS_TEST_NAME, DNS_SERVER_IPV4,
                           POLICY_TEST_PRIORITY, POLICY_TEST_TIMEOUT,
                           tdkbE2EUtility.wlan_interface, tdkbE2EUtility.ssid_name,
                           tdkbE2EUtility.ssid_pwd]
        step += 1
        print("\nTEST STEP %d: Validate policy, network and WLAN inputs" % step)
        print("EXPECTED RESULT %d: Required POLICY_TEST_*, connectivity and WLAN configuration values are present" % step)
        if all(required_values):
            print("ACTUAL RESULT %d: Required configuration is available" % step)
            print("[TEST EXECUTION RESULT] : SUCCESS")
        else:
            finalStatus = "FAILURE"
            print("ACTUAL RESULT %d: One or more required inputs are missing" % step)
            print("[TEST EXECUTION RESULT] : FAILURE")

        if finalStatus == "SUCCESS":
            baseline = {}
            baseline_specs = [("Selection.Status", "Selected"),
                              ("Selection.Enable", "true"),
                              ("Selection.Priority", ""),
                              ("Selection.Timeout", "")]
            for leaf, expected_value in baseline_specs:
                param = "Device.X_RDK_WanManager.Interface.1." + leaf
                step += 1
                print("\nTEST STEP %d: GET and capture %s" % (step, leaf))
                print("EXPECTED RESULT %d: GET returns a value%s" % (step, " equal to " + expected_value if expected_value else ""))
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", param)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult and " VALUE:" in details:
                    value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                    if value and (not expected_value or value.lower() == expected_value.lower()):
                        baseline[leaf] = value
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s=%s" % (step, leaf, value))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Unexpected value: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            policy_changed = False
            policy_set_ok = len(baseline) == 4
            if policy_set_ok:
                for leaf, set_value, set_type in [("Selection.Priority", POLICY_TEST_PRIORITY, "int"),
                                      ("Selection.Timeout", POLICY_TEST_TIMEOUT, "unsignedint")]:
                    param = "Device.X_RDK_WanManager.Interface.1." + leaf
                    step += 1
                    print("\nTEST STEP %d: Set %s to configured value %s" % (step, leaf, set_value))
                    print("EXPECTED RESULT %d: SET succeeds and read-back matches the configured value" % step)
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                    tdkTestObj.addParameter("paramName", param)
                    tdkTestObj.addParameter("paramValue", set_value)
                    tdkTestObj.addParameter("paramType", set_type)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    if actualresult == expectedresult:
                        policy_changed = True
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: SET accepted: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                        step += 1
                        print("\nTEST STEP %d: Verify pre-reboot %s" % (step, leaf))
                        print("EXPECTED RESULT %d: Value=%s" % (step, set_value))
                        tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                        tdkTestObj.addParameter("paramName", param)
                        tdkTestObj.executeTestCase(expectedresult)
                        actualresult = tdkTestObj.getResult()
                        details = tdkTestObj.getResultDetails()
                        if actualresult == expectedresult and " VALUE:" in details:
                            value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                            if value == set_value:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: %s=%s" % (step, leaf, value))
                                print("[TEST EXECUTION RESULT] : SUCCESS")
                            else:
                                finalStatus = "FAILURE"
                                policy_set_ok = False
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Read-back mismatch: %s" % (step, details))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            finalStatus = "FAILURE"
                            policy_set_ok = False
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        finalStatus = "FAILURE"
                        policy_set_ok = False
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: SET failed: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

            if policy_set_ok:
                step += 1
                print("\nTEST STEP %d: Reboot DUT using doRebootDUT" % step)
                print("EXPECTED RESULT %d: DUT reboots and helper waits 300 seconds" % step)
                try:
                    doRebootDUT(sysobj)
                    print("ACTUAL RESULT %d: Reboot helper completed" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                except Exception as reboot_error:
                    finalStatus = "FAILURE"
                    print("ACTUAL RESULT %d: Reboot helper failed: %s" % (step, reboot_error))
                    print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    post_specs = [("Selection.Status", baseline["Selection.Status"]),
                                  ("Selection.Enable", baseline["Selection.Enable"]),
                                  ("Selection.Priority", POLICY_TEST_PRIORITY),
                                  ("Selection.Timeout", POLICY_TEST_TIMEOUT)]
                    for leaf, expected_value in post_specs:
                        param = "Device.X_RDK_WanManager.Interface.1." + leaf
                        step += 1
                        print("\nTEST STEP %d: Verify persisted %s after reboot" % (step, leaf))
                        print("EXPECTED RESULT %d: GET succeeds and %s=%s, unchanged from its pre-reboot value" % (step, leaf, expected_value))
                        tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                        tdkTestObj.addParameter("paramName", param)
                        tdkTestObj.executeTestCase(expectedresult)
                        actualresult = tdkTestObj.getResult()
                        details = tdkTestObj.getResultDetails()
                        if actualresult == expectedresult and " VALUE:" in details:
                            value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                            if value.lower() == expected_value.lower():
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: %s=%s" % (step, leaf, value))
                                print("[TEST EXECUTION RESULT] : SUCCESS")
                            else:
                                finalStatus = "FAILURE"
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Persistence validation failed: %s" % (step, details))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            finalStatus = "FAILURE"
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                            print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    param = "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress"
                    print("\nTEST STEP %d: Read DUT LAN gateway" % step)
                    print("EXPECTED RESULT %d: GET returns a usable unicast IPv4 gateway" % step)
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", param)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    if actualresult == expectedresult and " VALUE:" in details:
                        gateway_ip = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                        if isUsableIPv4Gateway(gateway_ip):
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Gateway=%s" % (step, gateway_ip))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                        else:
                            finalStatus = "FAILURE"
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Invalid gateway=%s" % (step, gateway_ip))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Gateway GET failed: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    print("\nTEST STEP %d: Verify post-reboot WLAN association and routed IPv4 connectivity" % step)
                    print("EXPECTED RESULT %d: Configured MLO SSID association is verified; interface-bound ping receives 3/3 replies with 0%% loss; temporary route is removed and SSH session closes" % step)
                    ping_passed, ping_details = runRoutedPing(
                        "WLAN", tdkbE2EUtility.wlan_interface, gateway_ip,
                        PING_TARGET_IPV4, tdkbE2EUtility.wlan_interface,
                        tdkbE2EUtility.ssid_name, tdkbE2EUtility.ssid_pwd,
                        tdkbE2EUtility.lan_interface,
                    )
                    if ping_passed:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s" % (step, ping_details))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: WLAN connectivity or cleanup failed: %s" % (step, ping_details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    print("\nTEST STEP %d: Resolve DNS name from Wi-Fi" % step)
                    print("EXPECTED RESULT %d: DNS response has a valid A/AAAA answer from %s through the DUT gateway; temporary route is removed and SSH session closes" % (step, DNS_SERVER_IPV4))
                    dns_passed, dns_output = runRoutedClientCommand(
                        "WLAN", tdkbE2EUtility.wlan_interface, gateway_ip,
                        DNS_SERVER_IPV4, "nslookup %s %s" % (DNS_TEST_NAME, DNS_SERVER_IPV4),
                    )
                    answer_section = str(dns_output).split("Name:", 1)[1] if "Name:" in str(dns_output) else ""
                    valid_dns = bool(dns_passed and answer_section and (re.search(r"Address:\s*\d{1,3}(?:\.\d{1,3}){3}", answer_section, re.IGNORECASE)
                                      or re.search(r"Address \d+:\s*[0-9A-Fa-f:]+", answer_section))
                                      and "can't find" not in str(dns_output).lower() and "servfail" not in str(dns_output).lower())
                    if valid_dns:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s" % (step, dns_output))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: DNS answer not validated: %s" % (step, dns_output))
                        print("[TEST EXECUTION RESULT] : FAILURE")

            if policy_changed and len(baseline) == 4:
                for leaf, restore_type in [("Selection.Priority", "int"),
                                           ("Selection.Timeout", "unsignedint")]:
                    param = "Device.X_RDK_WanManager.Interface.1." + leaf
                    restore_value = baseline[leaf]
                    step += 1
                    print("\nTEST STEP %d: Restore original %s" % (step, leaf))
                    print("DESCRIPTION %d: Set %s to its captured pre-test value %s using type %s" % (step, leaf, restore_value, restore_type))
                    print("EXPECTED RESULT %d: SET succeeds and GET returns VALUE=%s" % (step, restore_value))
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                    tdkTestObj.addParameter("paramName", param)
                    tdkTestObj.addParameter("paramValue", restore_value)
                    tdkTestObj.addParameter("paramType", restore_type)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    if actualresult == expectedresult:
                        tdkTestObj.setResultStatus("SUCCESS")
                        tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                        tdkTestObj.addParameter("paramName", param)
                        tdkTestObj.executeTestCase(expectedresult)
                        get_result = tdkTestObj.getResult()
                        get_details = tdkTestObj.getResultDetails()
                        if get_result == expectedresult and " VALUE:" in get_details:
                            restored_value = get_details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                        else:
                            restored_value = ""
                        if restored_value == restore_value:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Original %s=%s restored" % (step, leaf, restored_value))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                        else:
                            finalStatus = "FAILURE"
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Restore verification failed: %s" % (step, get_details))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Restore SET failed: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

        step += 1
        print("\nTEST STEP %d: Disconnect WLAN and close client SSH session" % step)
        print("EXPECTED RESULT %d: WLAN disconnects when configured; SSH session closes without changing wired LAN configuration" % step)
        cleanup_status = "Not required: WLAN interface is not configured"
        if tdkbE2EUtility.wlan_interface:
            cleanup_status = wlanDisconnectWifiSsid(tdkbE2EUtility.wlan_interface)
        session_cleanup_status = clientDisconnect()
        cleanup_passed = (
            (not tdkbE2EUtility.wlan_interface or "SUCCESS" in str(cleanup_status).upper())
            and session_cleanup_status in ("SUCCESS", "No active session")
        )
        if tdkTestObj is not None:
            tdkTestObj.setResultStatus("SUCCESS" if cleanup_passed else "FAILURE")
        if cleanup_passed:
            print("ACTUAL RESULT %d: WLAN cleanup=%s; session=%s" % (step, cleanup_status, session_cleanup_status))
            print("[TEST EXECUTION RESULT] : SUCCESS")
        else:
            finalStatus = "FAILURE"
            print("ACTUAL RESULT %d: WLAN cleanup/session close failed: %s / %s" % (step, cleanup_status, session_cleanup_status))
            print("[TEST EXECUTION RESULT] : FAILURE")
        print("\n[TEST CASE RESULT] : %s" % finalStatus)
    else:
        obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")
else:
    print("Required test module load failed")
    if "SUCCESS" in loadmodulestatus.upper():
        obj.setLoadModuleStatus("SUCCESS")
    else:
        obj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" in loadmodulestatus1.upper():
        sysobj.setLoadModuleStatus("SUCCESS")
    else:
        sysobj.setLoadModuleStatus("FAILURE")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
if "SUCCESS" in loadmodulestatus1.upper():
    sysobj.unloadModule("sysutil")
