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
from tdkbE2EUtility import parseDeviceConfig, wlanDisconnectWifiSsid
from ethwan_test_utils import (
    _verifyNetworkConnectivity,
    extractGetValue,
    isUsableIPv4Gateway,
)


obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_WanManagerVirInterfaceReset")
tr181obj.configureTestCase(ip,port,"TS_Ethwan_WanManagerVirInterfaceReset")
loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)
print("[LIB LOAD STATUS] : %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 0
    PING_TARGET_IPV4 = "8.8.8.8"
    STABILIZATION_INTERVAL_SEC = 60
    POST_RESET_INITIAL_WAIT_SEC = 150
    POST_RESET_SETTLE_SEC = 30
    config_status = parseDeviceConfig(obj)

    if "SUCCESS" in str(config_status).upper():
        required_config = [
            tdkbE2EUtility.wlan_interface,
            tdkbE2EUtility.lan_interface,
            tdkbE2EUtility.ssid_name,
            tdkbE2EUtility.ssid_pwd,
        ]
        if all(required_config):
            state_paths = [
                (
                    "VirtualInterfaceCount",
                    "Device.X_RDK_WanManager.Interface.1.VirtualInterfaceNumberOfEntries",
                ),
                (
                    "Status",
                    "Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.Status",
                ),
                (
                    "IPv4Status",
                    "Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status",
                ),
                (
                    "LanGateway",
                    "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress",
                ),
            ]
            baseline = {}
            for key, parameter in state_paths:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Get baseline %s" % (step, parameter))
                if key == "VirtualInterfaceCount":
                    expected_value = "GET succeeds and returns a positive VIF count"
                elif key in ("Status", "IPv4Status"):
                    expected_value = "GET succeeds and %s=Up" % key
                else:
                    expected_value = "GET succeeds and returns a usable unicast IPv4 gateway"
                print("EXPECTED RESULT %d: %s" % (step, expected_value))
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", parameter)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                value = extractGetValue(details)
                if actualresult == expectedresult and value:
                    baseline[key] = value
                    try:
                        if key == "VirtualInterfaceCount":
                            value_valid = int(value) >= 1
                        elif key in ("Status", "IPv4Status"):
                            value_valid = value == "Up"
                        else:
                            value_valid = isUsableIPv4Gateway(value)
                    except ValueError:
                        value_valid = False
                    if value_valid:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s=%s" % (step, key, value))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: %s has unexpected value: %s" % (step, key, value))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Baseline GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            for client_type, interface in [
                ("WLAN", tdkbE2EUtility.wlan_interface),
                ("LAN", tdkbE2EUtility.lan_interface),
            ]:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Verify baseline routed ping from %s" % (step, client_type))
                print("EXPECTED RESULT %d: verifyNetworkConnectivity reports SUCCESS and removes its temporary host route" % step)
                ping_passed, ping_details = _verifyNetworkConnectivity(
                    client_type,
                    baseline.get("LanGateway", ""),
                    PING_TARGET_IPV4,
                    tdkbE2EUtility.wlan_interface,
                    tdkbE2EUtility.ssid_name,
                    tdkbE2EUtility.ssid_pwd,
                )
                if ping_passed:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s" % (step, ping_details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Baseline ping/cleanup failed: %s" % (step, ping_details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            recovered_status = ""
            recovered_ipv4_status = ""
            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Trigger VirtualInterface.1.Reset" % step)
                print("EXPECTED RESULT %d: One-shot Reset=true SET succeeds without read-back; wait %d seconds before polling"
                      % (step, POST_RESET_INITIAL_WAIT_SEC))
                tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                tdkTestObj.addParameter(
                    "paramName", "Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.Reset"
                )
                tdkTestObj.addParameter("paramValue", "true")
                tdkTestObj.addParameter("paramType", "boolean")
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult and details:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Reset action requested: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                    print("Waiting %d seconds before checking for recovery" % POST_RESET_INITIAL_WAIT_SEC)
                    time.sleep(POST_RESET_INITIAL_WAIT_SEC)
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Reset action failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Poll VIF Status and IPv4Status for recovery" % step)
                print("EXPECTED RESULT %d: Both named status leaves return to Up within %d seconds" % (step, STABILIZATION_INTERVAL_SEC))
                recovery_deadline = time.time() + STABILIZATION_INTERVAL_SEC
                while time.time() < recovery_deadline:
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter(
                        "paramName",
                        "Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.Status",
                    )
                    tdkTestObj.executeTestCase(expectedresult)
                    status_result = tdkTestObj.getResult()
                    status_details = tdkTestObj.getResultDetails()
                    recovered_status = extractGetValue(status_details)
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter(
                        "paramName",
                        "Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status",
                    )
                    tdkTestObj.executeTestCase(expectedresult)
                    ipv4_result = tdkTestObj.getResult()
                    ipv4_details = tdkTestObj.getResultDetails()
                    recovered_ipv4_status = extractGetValue(ipv4_details)
                    if (
                        status_result == expectedresult
                        and ipv4_result == expectedresult
                        and recovered_status == "Up"
                        and recovered_ipv4_status == "Up"
                    ):
                        break
                    time.sleep(5)
                if recovered_status == "Up" and recovered_ipv4_status == "Up":
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Status=%s; IPv4Status=%s" % (step, recovered_status, recovered_ipv4_status))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: VIF did not return to Up: %s / %s" % (step, status_details, ipv4_details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if recovered_status == "Up" and recovered_ipv4_status == "Up":
                print("Waiting %d seconds for WAN/LAN services to settle after reset" % POST_RESET_SETTLE_SEC)
                time.sleep(POST_RESET_SETTLE_SEC)

            recovered = {}
            for key, parameter in state_paths:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Get post-reset %s" % (step, parameter))
                if key == "VirtualInterfaceCount":
                    expected_value = "VirtualInterfaceCount is a positive count"
                elif key in ("Status", "IPv4Status"):
                    expected_value = "%s=Up" % key
                else:
                    expected_value = "LanGateway is a usable unicast IPv4 address"
                print(
                    "EXPECTED RESULT %d: GET succeeds; %s; %s equals baseline value %s"
                    % (step, expected_value, key, baseline.get(key, "<unavailable>"))
                )
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", parameter)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                value = extractGetValue(details)
                if actualresult == expectedresult and value:
                    recovered[key] = value
                    if value == baseline.get(key):
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s=%s" % (step, key, value))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: %s changed from baseline %s to %s" % (step, key, baseline.get(key), value))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Post-reset GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            for client_type, interface in [
                ("WLAN", tdkbE2EUtility.wlan_interface),
                ("LAN", tdkbE2EUtility.lan_interface),
            ]:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Verify post-reset ping from %s" % (step, client_type))
                if client_type == "WLAN":
                    print("EXPECTED RESULT %d: verifyNetworkConnectivity reports SUCCESS; retry once after 60 seconds if WLAN connectivity fails" % step)
                else:
                    print("EXPECTED RESULT %d: verifyNetworkConnectivity reports SUCCESS and removes its temporary host route" % step)
                ping_passed, ping_details = _verifyNetworkConnectivity(
                    client_type,
                    recovered.get("LanGateway", baseline.get("LanGateway", "")),
                    PING_TARGET_IPV4,
                    tdkbE2EUtility.wlan_interface,
                    tdkbE2EUtility.ssid_name,
                    tdkbE2EUtility.ssid_pwd,
                )
                if client_type == "WLAN" and not ping_passed:
                    print("WLAN connectivity check failed; waiting 60 seconds before one retry")
                    time.sleep(60)
                    retry_passed, retry_details = _verifyNetworkConnectivity(
                        client_type,
                        recovered.get("LanGateway", baseline.get("LanGateway", "")),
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
                    print("ACTUAL RESULT %d: Post-reset ping/cleanup failed: %s" % (step, ping_details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            step += 1
            print("\nTEST STEP %d: Disconnect WLAN and close client session" % step)
            print("EXPECTED RESULT %d: WLAN disconnects; wired LAN remains available" % step)
            cleanup_status = wlanDisconnectWifiSsid(tdkbE2EUtility.wlan_interface)
            session_status = tdkbE2EUtility.clientDisconnect()
            if "SUCCESS" in str(cleanup_status).upper() and session_status in ("SUCCESS", "No active session"):
                tdkTestObj.setResultStatus(
                    "SUCCESS" if finalStatus == "SUCCESS" else "FAILURE"
                )
                print("ACTUAL RESULT %d: WLAN cleanup=%s; session=%s" % (step, cleanup_status, session_status))
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                finalStatus = "FAILURE"
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: WLAN cleanup/session close failed: %s / %s" % (step, cleanup_status, session_status))
                print("[TEST EXECUTION RESULT] : FAILURE")

            print("\n[TEST CASE RESULT] : %s" % finalStatus)
        else:
            
            obj.setLoadModuleStatus("FAILURE")
            tr181obj.setLoadModuleStatus("FAILURE")
            print("Required configured WLAN/LAN interface or MLO SSID values are missing")
            print("[TEST CASE RESULT] : FAILURE")
    else:
        obj.setLoadModuleStatus("FAILURE")
        tr181obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")
else:
    obj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    print("Failed to load required test module(s)")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
if "SUCCESS" in loadmodulestatus1.upper():
    tr181obj.unloadModule("tdkbtr181")
