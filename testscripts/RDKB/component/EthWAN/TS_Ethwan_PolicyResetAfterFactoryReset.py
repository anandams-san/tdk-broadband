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
import time
import tdklib
import tdkbE2EUtility
from tdkbE2EUtility import *
from ethwan_test_utils import _verifyNetworkConnectivity, isUsableIPv4Gateway

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_PolicyResetAfterFactoryReset")
loadmodulestatus = obj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)

if "SUCCESS" in loadmodulestatus.upper():
    obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 0
    tdkTestObj = None
    PING_TARGET_IPV4 = "8.8.8.8"
    POLICY_TEST_PRIORITY = "222"
    POLICY_TEST_TIMEOUT = "30"
    config_status = parseDeviceConfig(obj)
    if expectedresult in config_status:
        required_values = [PING_TARGET_IPV4, POLICY_TEST_PRIORITY, POLICY_TEST_TIMEOUT,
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
            for leaf, default_value in [("Selection.Status", "Selected"),
                    ("Selection.Enable", "true"), ("Selection.Priority", "1"),
                    ("Selection.Timeout", "20")]:
                if finalStatus != "SUCCESS":
                    break
                param = "Device.X_RDK_WanManager.Interface.1." + leaf
                step += 1
                print("\nTEST STEP %d: GET and capture initial %s" % (step, leaf))
                print("EXPECTED RESULT %d: GET succeeds; current value is captured as the pre-test baseline; factory default is %s" % (step, default_value))
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", param)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult and " VALUE:" in details:
                    value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                    if value:
                        baseline[leaf] = value
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s=%s" % (step, leaf, value))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Empty value returned: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            custom_set_ok = finalStatus == "SUCCESS" and len(baseline) == 4
            policy_changed = False
            factory_reset_completed = False
            if custom_set_ok:
                if POLICY_TEST_PRIORITY == baseline["Selection.Priority"]:
                    POLICY_TEST_PRIORITY = "223"
                if POLICY_TEST_TIMEOUT == baseline["Selection.Timeout"]:
                    POLICY_TEST_TIMEOUT = "31"
                for leaf, set_value, set_type in [("Selection.Priority", POLICY_TEST_PRIORITY, "int"),
                                      ("Selection.Timeout", POLICY_TEST_TIMEOUT, "unsignedint")]:
                    if finalStatus != "SUCCESS":
                        break
                    param = "Device.X_RDK_WanManager.Interface.1." + leaf
                    step += 1
                    print("\nTEST STEP %d: Set custom %s to %s" % (step, leaf, set_value))
                    print("EXPECTED RESULT %d: SET succeeds and the read-back differs from captured baseline" % step)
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
                        print("ACTUAL RESULT %d: Custom SET succeeded: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                        step += 1
                        print("\nTEST STEP %d: Verify custom %s before reset" % (step, leaf))
                        print("EXPECTED RESULT %d: Value=%s and differs from %s" % (step, set_value, baseline[leaf]))
                        tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                        tdkTestObj.addParameter("paramName", param)
                        tdkTestObj.executeTestCase(expectedresult)
                        actualresult = tdkTestObj.getResult()
                        details = tdkTestObj.getResultDetails()
                        if actualresult == expectedresult and " VALUE:" in details:
                            value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                            if value == set_value and value != baseline[leaf]:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: Custom value %s verified" % (step, value))
                                print("[TEST EXECUTION RESULT] : SUCCESS")
                            else:
                                finalStatus = "FAILURE"
                                custom_set_ok = False
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Custom read-back mismatch: %s" % (step, details))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            finalStatus = "FAILURE"
                            custom_set_ok = False
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        finalStatus = "FAILURE"
                        custom_set_ok = False
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Custom SET failed: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

            if custom_set_ok:
                step += 1
                print("\nTEST STEP %d: Factory reset with Router,Wifi scope" % step)
                print("EXPECTED RESULT %d: FactoryReset SET succeeds" % step)
                obj.saveCurrentState()
                tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                tdkTestObj.addParameter("paramName", "Device.X_CISCO_COM_DeviceControl.FactoryReset")
                tdkTestObj.addParameter("paramValue", "Router,Wifi")
                tdkTestObj.addParameter("paramType", "string")
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult:
                    factory_reset_completed = True
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Factory reset requested: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                    step += 1
                    print("\nTEST STEP %d: Wait for recovery and stabilization" % step)
                    print("EXPECTED RESULT %d: DUT services recover after fixed 300 second wait" % step)
                    time.sleep(300)
                    obj.restorePreviousStateAfterReboot()
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: 300 second wait completed; saved state restored" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Factory reset failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if factory_reset_completed:
                for leaf, default_value in [("Selection.Status", "Selected"),
                        ("Selection.Enable", "true"), ("Selection.Priority", "1"),
                        ("Selection.Timeout", "20")]:
                    if finalStatus != "SUCCESS":
                        break
                    param = "Device.X_RDK_WanManager.Interface.1." + leaf
                    step += 1
                    print("\nTEST STEP %d: Verify factory-default %s after reset" % (step, leaf))
                    print("EXPECTED RESULT %d: GET succeeds and %s=%s (factory default)" % (step, leaf, default_value))
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", param)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    if actualresult == expectedresult and " VALUE:" in details:
                        value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                        custom_value = POLICY_TEST_PRIORITY if leaf == "Selection.Priority" else POLICY_TEST_TIMEOUT if leaf == "Selection.Timeout" else ""
                        if value.lower() == default_value.lower() and (not custom_value or value != custom_value):
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: %s=%s" % (step, leaf, value))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                        else:
                            finalStatus = "FAILURE"
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Default/custom comparison failed: %s" % (step, details))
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
                            step += 1
                            print("\nTEST STEP %d: Verify post-reset WLAN association and routed IPv4 connectivity" % step)
                            print("EXPECTED RESULT %d: verifyNetworkConnectivity reports SUCCESS; retry once after 60 seconds if WLAN connectivity fails" % step)
                            ping_passed, ping_details = _verifyNetworkConnectivity(
                                "WLAN",
                                gateway_ip,
                                PING_TARGET_IPV4,
                                tdkbE2EUtility.wlan_interface,
                                tdkbE2EUtility.ssid_name,
                                tdkbE2EUtility.ssid_pwd,
                            )
                            if not ping_passed:
                                print("WLAN connectivity check failed; waiting 60 seconds before one retry")
                                time.sleep(60)
                                retry_passed, retry_details = _verifyNetworkConnectivity(
                                    "WLAN",
                                    gateway_ip,
                                    PING_TARGET_IPV4,
                                    tdkbE2EUtility.wlan_interface,
                                    tdkbE2EUtility.ssid_name,
                                    tdkbE2EUtility.ssid_pwd,
                                )
                                ping_passed = retry_passed
                                ping_details = "first attempt=%s; retry=%s" % (
                                    ping_details,
                                    retry_details,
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

            if policy_changed and not factory_reset_completed:
                for leaf, restore_type in [("Selection.Priority", "int"), ("Selection.Timeout", "unsignedint")]:
                    if leaf in baseline:
                        param = "Device.X_RDK_WanManager.Interface.1." + leaf
                        step += 1
                        print("\nTEST STEP %d: Restore original %s after reset did not complete" % (step, leaf))
                        print("EXPECTED RESULT %d: Captured value %s is restored" % (step, baseline[leaf]))
                        tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                        tdkTestObj.addParameter("paramName", param)
                        tdkTestObj.addParameter("paramValue", baseline[leaf])
                        tdkTestObj.addParameter("paramType", restore_type)
                        tdkTestObj.executeTestCase(expectedresult)
                        actualresult = tdkTestObj.getResult()
                        details = tdkTestObj.getResultDetails()
                        if actualresult == expectedresult:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Original %s restored" % (step, leaf))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                        else:
                            finalStatus = "FAILURE"
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Restore failed: %s" % (step, details))
                            print("[TEST EXECUTION RESULT] : FAILURE")

        step += 1
        print("\nTEST STEP %d: Disconnect WLAN and close client SSH session" % step)
        print("EXPECTED RESULT %d: WLAN disconnects when configured; SSH session closes; factory-default policy and wired LAN configuration are unchanged" % step)
        cleanup_status = "Not required: WLAN interface is not configured"
        if tdkbE2EUtility.wlan_interface:
            cleanup_status = wlanDisconnectWifiSsid(tdkbE2EUtility.wlan_interface)
        session_cleanup_status = clientDisconnect()
        cleanup_passed = (
            (not tdkbE2EUtility.wlan_interface or "SUCCESS" in str(cleanup_status).upper())
            and session_cleanup_status in ("SUCCESS", "No active session")
        )
        if tdkTestObj is not None:
            tdkTestObj.setResultStatus(
                "SUCCESS" if cleanup_passed and finalStatus == "SUCCESS" else "FAILURE"
            )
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
    obj.setLoadModuleStatus("FAILURE")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
