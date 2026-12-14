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
# <test_case_id>: TC_ETHWAN_24
# Traceability ID: TC-BOOT-WAN-DEFAULT
# Title: Boot-time primary WAN selection from factory default policy
import os
import re
import time
import tdklib
import tdkbE2EUtility
from tdkbE2EUtility import *
from ethwan_test_utils import isUsableIPv4Gateway, runRoutedClientCommand, runRoutedPing

def _executeCommandWithOutput(command):
    wrapped_command = "output=$(%s 2>&1); printf 'OUTPUT:%%s\\n' \"$output\"" % command
    return executeCommand(wrapped_command)

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
rbusobj = tdklib.TDKScriptingLibrary("rbus", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_LANWiFiBoot")
rbusobj.configureTestCase(ip,port,"TS_Ethwan_LANWiFiBoot")
loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = rbusobj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)
print("[LIB LOAD STATUS] : %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
    rbusobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 0
    tdkTestObj = None
    PING_TARGET_IPV4 = "8.8.8.8"
    DNS_TEST_NAME = "www.google.com"
    DNS_SERVER_IPV4 = "8.8.8.8"
    RECOVERY_INITIAL_WAIT_SEC = 90
    RECOVERY_POLL_INTERVAL_SEC = 10
    RECOVERY_TIMEOUT_SEC = 600
    config_status = parseDeviceConfig(obj)
    if expectedresult in config_status:
        required_values = [PING_TARGET_IPV4, DNS_TEST_NAME, DNS_SERVER_IPV4,
                           tdkbE2EUtility.wlan_interface, tdkbE2EUtility.lan_interface,
                           tdkbE2EUtility.ssid_name, tdkbE2EUtility.ssid_pwd]
        step += 1
        print("\nTEST STEP %d: Validate client interfaces and network test inputs" % step)
        print("EXPECTED RESULT %d: Parsed WLAN/LAN interfaces and required test variables are present" % step)
        if all(required_values):
            print("ACTUAL RESULT %d: Configuration is available" % step)
            print("[TEST EXECUTION RESULT] : SUCCESS")
        else:
            finalStatus = "FAILURE"
            print("ACTUAL RESULT %d: Missing interface, MLO credential or network input" % step)
            print("[TEST EXECUTION RESULT] : FAILURE")

        if finalStatus == "SUCCESS":
            step += 1
            print("\nTEST STEP %d: Factory reset DUT with Router,Wifi,Firewall scope" % step)
            print("EXPECTED RESULT %d: FactoryReset SET succeeds" % step)
            tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
            tdkTestObj.addParameter("paramName", "Device.X_CISCO_COM_DeviceControl.FactoryReset")
            tdkTestObj.addParameter("paramValue", "Router,Wifi,Firewall")
            tdkTestObj.addParameter("paramType", "string")
            tdkTestObj.executeTestCase(expectedresult)
            actualresult = tdkTestObj.getResult()
            details = tdkTestObj.getResultDetails()
            if actualresult == expectedresult:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Reset requested: %s" % (step, details))
                print("[TEST EXECUTION RESULT] : SUCCESS")
                step += 1
                print("\nTEST STEP %d: Wait for DUT recovery and stabilization" % step)
                print("EXPECTED RESULT %d: DUT agent responds to GET within %d seconds after an initial %d second wait"
                      % (step, RECOVERY_TIMEOUT_SEC, RECOVERY_INITIAL_WAIT_SEC))
                time.sleep(RECOVERY_INITIAL_WAIT_SEC)
                recovery_deadline = time.time() + RECOVERY_TIMEOUT_SEC
                recovered = False
                while True:
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", "Device.X_RDK_WanManager.Interface.1.DisplayName")
                    tdkTestObj.executeTestCase(expectedresult)
                    details = tdkTestObj.getResultDetails()
                    if tdkTestObj.getResult() == expectedresult and " VALUE:" in str(details):
                        recovered = True
                        break
                    if time.time() >= recovery_deadline:
                        break
                    time.sleep(RECOVERY_POLL_INTERVAL_SEC)
                if recovered:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: DUT recovered: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: DUT did not recover within %d seconds: %s" % (step, RECOVERY_TIMEOUT_SEC, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                finalStatus = "FAILURE"
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: FactoryReset failed: %s" % (step, details))
                print("[TEST EXECUTION RESULT] : FAILURE")

        if finalStatus == "SUCCESS":
            step += 1
            print("\nTEST STEP %d: Verify WAN Manager Interface.1 parameter exists" % step)
            print("EXPECTED RESULT %d: Device.X_RDK_WanManager.Interface.1.DisplayName GET succeeds" % step)
            tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
            tdkTestObj.addParameter("paramName", "Device.X_RDK_WanManager.Interface.1.DisplayName")
            tdkTestObj.executeTestCase(expectedresult)
            actualresult = tdkTestObj.getResult()
            details = tdkTestObj.getResultDetails()
            if actualresult == expectedresult:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Interface.1 parameter exists: %s" % (step, details))
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                finalStatus = "FAILURE"
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Interface.1 parameter GET failed: %s" % (step, details))
                print("[TEST EXECUTION RESULT] : FAILURE")

        if finalStatus == "SUCCESS":
            for leaf, expected_value in [("DisplayName", "WanOE"),
                    ("BaseInterfaceStatus", "Up"),
                    ("VirtualInterface.1.Status", "Up"),
                    ("Selection.Enable", "true"),
                    ("Selection.Status", "Selected")]:
                param = "Device.X_RDK_WanManager.Interface.1." + leaf
                step += 1
                print("\nTEST STEP %d: GET and validate %s" % (step, param))
                print("EXPECTED RESULT %d: Value=%s" % (step, expected_value))
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", param)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult and " VALUE:" in details:
                    value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                    if value.lower() == expected_value.lower():
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s" % (step, value))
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

        if finalStatus == "SUCCESS":
            step += 1
            gateway_param = "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress"
            print("\nTEST STEP %d: Read DUT LAN gateway address" % step)
            print("EXPECTED RESULT %d: GET returns a usable unicast IPv4 gateway" % step)
            tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
            tdkTestObj.addParameter("paramName", gateway_param)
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
            lan_ip = getLanIPAddress(tdkbE2EUtility.lan_interface)
            step += 1
            print("\nTEST STEP %d: Refresh wired LAN and verify interface address/state" % step)
            print("EXPECTED RESULT %d: %s is operational with a valid IPv4 address" % (step, tdkbE2EUtility.lan_interface))
            lan_output = _executeCommandWithOutput("ip -4 addr show dev %s" % tdkbE2EUtility.lan_interface)
            lan_ready = bool(lan_ip and re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", lan_ip.strip())
                             and tdkbE2EUtility.lan_interface in str(lan_output)
                             and "inet " in str(lan_output) and "state UP" in str(lan_output))
            if lan_ready:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: %s has %s; %s" % (step, tdkbE2EUtility.lan_interface, lan_ip, lan_output))
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                finalStatus = "FAILURE"
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: LAN readiness failed: IP=%s output=%s" % (step, lan_ip, lan_output))
                print("[TEST EXECUTION RESULT] : FAILURE")
            clientDisconnect()

        if finalStatus == "SUCCESS":
            for source, interface in [("WLAN", tdkbE2EUtility.wlan_interface), ("LAN", tdkbE2EUtility.lan_interface)]:
                step += 1
                print("\nTEST STEP %d: Verify post-reset routed IPv4 connectivity from %s" % (step, source))
                print("EXPECTED RESULT %d: Configured MLO SSID association (for WLAN) is verified; interface-bound ping receives 3/3 replies with 0%% loss; temporary route is removed and SSH session closes" % step)
                ping_passed, ping_details = runRoutedPing(
                    source, interface, gateway_ip, PING_TARGET_IPV4,
                    tdkbE2EUtility.wlan_interface, tdkbE2EUtility.ssid_name,
                    tdkbE2EUtility.ssid_pwd, tdkbE2EUtility.lan_interface,
                )
                if ping_passed:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s" % (step, ping_details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: %s connectivity or cleanup failed: %s" % (step, source, ping_details))
                    print("[TEST EXECUTION RESULT] : FAILURE")
                    continue

                step += 1
                print("\nTEST STEP %d: Resolve DNS name from %s client" % (step, source))
                print("EXPECTED RESULT %d: %s has a valid A/AAAA answer from %s through the DUT gateway; temporary route is removed and SSH session closes" % (step, DNS_TEST_NAME, DNS_SERVER_IPV4))
                dns_passed, dns_output = runRoutedClientCommand(
                    source, interface, gateway_ip, DNS_SERVER_IPV4,
                    "nslookup %s %s" % (DNS_TEST_NAME, DNS_SERVER_IPV4),
                )
                answer_section = str(dns_output).split("Name:", 1)[1] if "Name:" in str(dns_output) else ""
                valid_dns = bool(dns_passed and answer_section and (re.search(r"Address:\s*\d{1,3}(?:\.\d{1,3}){3}", answer_section, re.IGNORECASE)
                                  or re.search(r"Address \d+:\s*[0-9A-Fa-f:]+", answer_section))
                                  and "can't find" not in str(dns_output).lower()
                                  and "servfail" not in str(dns_output).lower())
                if valid_dns:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s" % (step, dns_output))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: DNS answer not validated: %s" % (step, dns_output))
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
        rbusobj.setLoadModuleStatus("SUCCESS")
    else:
        rbusobj.setLoadModuleStatus("FAILURE")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
if "SUCCESS" in loadmodulestatus1.upper():
    rbusobj.unloadModule("rbus")
