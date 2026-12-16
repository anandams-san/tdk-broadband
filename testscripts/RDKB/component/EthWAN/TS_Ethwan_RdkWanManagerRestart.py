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
from ethwan_test_utils import extractGetValue, isUsableIPv4Gateway, runRoutedPing

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_RdkWanManagerRestart")
sysobj.configureTestCase(ip,port,"TS_Ethwan_RdkWanManagerRestart")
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
    PING_TARGET_IPV4 = "8.8.8.8"
    STABILIZATION_INTERVAL_SEC = 60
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
                ("Enable", "Device.X_RDK_WanManager.Enable"),
                ("InterfaceCount", "Device.X_RDK_WanManager.InterfaceNumberOfEntries"),
                (
                    "VirtualInterfaceCount",
                    "Device.X_RDK_WanManager.Interface.1.VirtualInterfaceNumberOfEntries",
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
                if key == "Enable":
                    expected_value = "GET succeeds and Enable=true"
                elif key in ("InterfaceCount", "VirtualInterfaceCount"):
                    expected_value = "GET succeeds and returns a positive count"
                elif key == "IPv4Status":
                    expected_value = "GET succeeds and IPv4Status=Up"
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
                        if key == "Enable":
                            value_valid = value.lower() == "true"
                        elif key in ("InterfaceCount", "VirtualInterfaceCount"):
                            value_valid = int(value) >= 1
                        elif key == "IPv4Status":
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

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Verify RdkWanManager.service installation/enabled state" % step)
                print("EXPECTED RESULT %d: systemctl reports the service enabled with exit status 0" % step)
                service_state_command = (
                    "state=$(systemctl is-enabled RdkWanManager.service 2>&1); "
                    "status=$?; "
                    "printf 'SERVICE_STATE=%s; EXIT_STATUS=%s\\n' \"$state\" \"$status\""
                )
                tdkTestObj = sysobj.createTestStep("ExecuteCmd")
                tdkTestObj.addParameter("command", service_state_command)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if (
                    actualresult == expectedresult
                    and "SERVICE_STATE=enabled; EXIT_STATUS=0" in details
                ):
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: RdkWanManager.service is installed and enabled" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Service is not enabled or check failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            for client_type, interface in [
                ("WLAN", tdkbE2EUtility.wlan_interface),
                ("LAN", tdkbE2EUtility.lan_interface),
            ]:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Verify baseline routed ping from %s" % (step, client_type))
                print("EXPECTED RESULT %d: 3/3 replies and 0%% loss through a temporary gateway route" % step)
                ping_passed, ping_details = runRoutedPing(
                    client_type,
                    interface,
                    baseline.get("LanGateway", ""),
                    PING_TARGET_IPV4,
                    tdkbE2EUtility.wlan_interface,
                    tdkbE2EUtility.ssid_name,
                    tdkbE2EUtility.ssid_pwd,
                    tdkbE2EUtility.lan_interface,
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

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Restart RdkWanManager.service" % step)
                print("EXPECTED RESULT %d: systemctl restart exits with status 0" % step)
                restart_command = (
                    "systemctl restart RdkWanManager.service >/dev/null 2>&1; "
                    "status=$?; "
                    "printf 'RESTART_EXIT_STATUS=%s\\n' \"$status\""
                )
                tdkTestObj = sysobj.createTestStep("ExecuteCmd")
                tdkTestObj.addParameter("command", restart_command)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult and "RESTART_EXIT_STATUS=0" in details:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: WAN Manager restart completed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Restart failed or returned non-zero status: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Poll WAN Manager VIF IPv4Status for recovery" % step)
                print("EXPECTED RESULT %d: IPv4Status returns to Up within %d seconds" % (step, STABILIZATION_INTERVAL_SEC))
                recovery_deadline = time.time() + STABILIZATION_INTERVAL_SEC
                recovered_status = ""
                while time.time() < recovery_deadline:
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter(
                        "paramName",
                        "Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status",
                    )
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    recovered_status = extractGetValue(details)
                    if actualresult == expectedresult and recovered_status == "Up":
                        break
                    time.sleep(5)
                if recovered_status == "Up":
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: IPv4Status=%s" % (step, recovered_status))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: VIF did not return to Up: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            recovered = {}
            for key, parameter in state_paths:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Get post-restart %s" % (step, parameter))
                if key == "Enable":
                    expected_value = "Enable=true"
                elif key in ("InterfaceCount", "VirtualInterfaceCount"):
                    expected_value = "%s is a positive count" % key
                elif key == "IPv4Status":
                    expected_value = "IPv4Status=Up"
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
                        print("ACTUAL RESULT %d: %s=%s unchanged" % (step, key, value))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: %s changed from baseline %s to %s" % (step, key, baseline.get(key), value))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Post-restart GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            for client_type, interface in [
                ("WLAN", tdkbE2EUtility.wlan_interface),
                ("LAN", tdkbE2EUtility.lan_interface),
            ]:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Verify post-restart routed ping from %s" % (step, client_type))
                source_check = (
                    "MLO SSID association is verified"
                    if client_type == "WLAN"
                    else "Wired LAN client IP address is available"
                )
                print("EXPECTED RESULT %d: %s; interface-bound ping receives 3/3 replies with 0%% loss, and temporary route is removed" % (step, source_check))
                ping_passed, ping_details = runRoutedPing(
                    client_type,
                    interface,
                    recovered.get("LanGateway", baseline.get("LanGateway", "")),
                    PING_TARGET_IPV4,
                    tdkbE2EUtility.wlan_interface,
                    tdkbE2EUtility.ssid_name,
                    tdkbE2EUtility.ssid_pwd,
                    tdkbE2EUtility.lan_interface,
                )
                if ping_passed:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s" % (step, ping_details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Post-restart ping/cleanup failed: %s" % (step, ping_details))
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
            sysobj.setLoadModuleStatus("FAILURE")
            print("Required configured WLAN/LAN interface or MLO SSID values are missing")
            print("[TEST CASE RESULT] : FAILURE")
    else:
        obj.setLoadModuleStatus("FAILURE")
        sysobj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")
else:
    obj.setLoadModuleStatus("FAILURE")
    sysobj.setLoadModuleStatus("FAILURE")
    print("Failed to load required test module(s)")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
if "SUCCESS" in loadmodulestatus1.upper():
    sysobj.unloadModule("sysutil")
