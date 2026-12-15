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
# Test Case ID: TC_ETHWAN_27
# Title: Optional WAN DHCPv4 acquisition and lease validation
import tdklib
import tdkbE2EUtility
from tdkbE2EUtility import parseDeviceConfig
from ethwan_test_utils import (
    extractGetValue,
    isUsableIPv4Gateway,
    isValidLease,
    runRoutedPing,
)

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_ValidateDHCPv4ClientLease")
loadmodulestatus = obj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)

if "SUCCESS" in loadmodulestatus.upper():
    obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 0
    PING_TARGET_IPV4 = "8.8.8.8"
    config_status = parseDeviceConfig(obj)

    if "SUCCESS" in str(config_status).upper():
        required_config = [
            tdkbE2EUtility.lan_interface,
            tdkbE2EUtility.wlan_interface,
            tdkbE2EUtility.ssid_name,
            tdkbE2EUtility.ssid_pwd,
        ]
        if all(required_config):
            parameter_paths = [
                ("Enable", "Device.DHCPv4.Client.1.Enable"),
                ("Alias", "Device.DHCPv4.Client.1.Alias"),
                ("Status", "Device.DHCPv4.Client.1.Status"),
                ("X_RDK_LinuxInterface", "Device.DHCPv4.Client.1.X_RDK_LinuxInterface"),
                ("Interface", "Device.DHCPv4.Client.1.Interface"),
                ("CurrentActiveInterface", "Device.X_RDK_WanManager.CurrentActiveInterface"),
                ("DHCPStatus", "Device.DHCPv4.Client.1.DHCPStatus"),
                ("IPAddress", "Device.DHCPv4.Client.1.IPAddress"),
                ("SubnetMask", "Device.DHCPv4.Client.1.SubnetMask"),
                ("IPRouters", "Device.DHCPv4.Client.1.IPRouters"),
                ("DNSServers", "Device.DHCPv4.Client.1.DNSServers"),
                ("LeaseTimeRemaining", "Device.DHCPv4.Client.1.LeaseTimeRemaining"),
                ("DHCPServer", "Device.DHCPv4.Client.1.DHCPServer"),
                (
                    "LanGateway",
                    "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress",
                ),
            ]
            values = {}

            for key, parameter in parameter_paths:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Get %s" % (step, parameter))
                print("EXPECTED RESULT %d: GET succeeds and returns a value" % step)
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", parameter)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                value = extractGetValue(details)
                if actualresult == expectedresult and value:
                    values[key] = value
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s=%s" % (step, key, value))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: GET failed or value empty: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Validate DHCPv4 state and lease coherence" % step)
                print(
                    "DESCRIPTION %d: Validate Enable, Alias, Status, and DHCPStatus; confirm the DHCP interface matches both the Linux and active WAN interfaces; check that the lease IP, subnet mask, router, DNS servers, DHCP server, and remaining lease time are valid and subnet-consistent; validate the LAN gateway as a usable unicast IPv4 address."
                    % step
                )
                print(
                    "EXPECTED RESULT %d: Enable=true, Alias=WANOE, Status=Enabled, DHCPStatus=Bound; interface references match; lease IPv4 values are valid and coherent with a positive remaining lease; LAN gateway is a usable unicast IPv4 address."
                    % step
                )
                validation = len(values) == len(parameter_paths)
                if validation:
                    validation = (
                        values["Enable"].lower() == "true"
                        and values["Alias"] == "WANOE"
                        and values["Status"] == "Enabled"
                        and values["DHCPStatus"] == "Bound"
                        and values["Interface"] == values["X_RDK_LinuxInterface"]
                        and values["Interface"] == values["CurrentActiveInterface"]
                        and isValidLease(values)
                        and isUsableIPv4Gateway(values["LanGateway"])
                    )
                if validation:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: DHCP client is Bound with a valid coherent lease" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: DHCP values failed state/lease validation" % step)
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Ensure the DHCPv4 client is enabled" % step)
                print("EXPECTED RESULT %d: Idempotent Enable=true SET succeeds" % step)
                tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                tdkTestObj.addParameter("paramName", "Device.DHCPv4.Client.1.Enable")
                tdkTestObj.addParameter("paramValue", "true")
                tdkTestObj.addParameter("paramType", "boolean")
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Enable=true SET succeeded: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Enable SET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Verify DHCP address remains available" % step)
                print(
                    "EXPECTED RESULT %d: GET succeeds and DHCP IPAddress equals captured lease address %s"
                    % (step, values.get("IPAddress", "<unavailable>"))
                )
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", "Device.DHCPv4.Client.1.IPAddress")
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                current_address = extractGetValue(details)
                if actualresult == expectedresult and current_address == values.get("IPAddress"):
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: DHCP address remains %s" % (step, current_address))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Address GET or comparison failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Verify routed IPv4 ping from refreshed wired LAN" % step)
                print("EXPECTED RESULT %d: Interface-bound ping reports 3 transmitted, 3 received, and 0%% loss; route is removed" % step)
                ping_passed, ping_details = runRoutedPing(
                    "LAN",
                    tdkbE2EUtility.lan_interface,
                    values.get("LanGateway", ""),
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
                    print("ACTUAL RESULT %d: Routed LAN ping or cleanup failed: %s" % (step, ping_details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            print("\n[TEST CASE RESULT] : %s" % finalStatus)
        else:
            obj.setLoadModuleStatus("FAILURE")
            print("Required configured LAN/WLAN interface or MLO SSID values are missing")
    else:
        obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")
else:
    obj.setLoadModuleStatus("FAILURE")
    print("Failed to load the tdkb_e2e module")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
