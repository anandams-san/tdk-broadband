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
# Test Case ID: TC_ETHWAN_28
# Title: Optional WAN DHCPv4 lease renew behavior
import time
import re
import tdklib
import tdkbE2EUtility
from tdkbE2EUtility import parseDeviceConfig
from ethwan_test_utils import (
    extractGetValue,
    isUsableIPv4Gateway,
    isValidLease,
    parseIPv4List,
    runClientCommand,
    runRoutedPing,
)

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_ValidateDHCPv4ClientLeaseRenew")
tr181obj.configureTestCase(ip,port,"TS_Ethwan_ValidateDHCPv4ClientLeaseRenew")
loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)
print("[LIB LOAD STATUS] : %s" % loadmodulestatus1)

if (
    "SUCCESS" in loadmodulestatus.upper()
    and "SUCCESS" in loadmodulestatus1.upper()
):
    obj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 0
    PING_TARGET_IPV4 = "8.8.8.8"
    RENEW_STABILIZATION_INTERVAL_SEC = 60
    DNS_TEST_NAME = "www.example.org"
    config_status = parseDeviceConfig(obj)

    if "SUCCESS" in str(config_status).upper():
        required_config = [
            tdkbE2EUtility.lan_interface,
            tdkbE2EUtility.wlan_interface,
            tdkbE2EUtility.ssid_name,
            tdkbE2EUtility.ssid_pwd,
        ]
        if all(required_config):
            baseline_paths = [
                ("Enable", "Device.DHCPv4.Client.1.Enable"),
                ("Status", "Device.DHCPv4.Client.1.Status"),
                ("DHCPStatus", "Device.DHCPv4.Client.1.DHCPStatus"),
                ("Interface", "Device.DHCPv4.Client.1.Interface"),
                ("X_RDK_LinuxInterface", "Device.DHCPv4.Client.1.X_RDK_LinuxInterface"),
                ("CurrentActiveInterface", "Device.X_RDK_WanManager.CurrentActiveInterface"),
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
            baseline = {}

            for key, parameter in baseline_paths:
                if finalStatus != "SUCCESS":
                    break
                step += 1
                print("\nTEST STEP %d: Get baseline %s" % (step, parameter))
                print("EXPECTED RESULT %d: GET succeeds and returns a value" % step)
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", parameter)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                value = extractGetValue(details)
                if actualresult == expectedresult and value:
                    baseline[key] = value
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s=%s" % (step, key, value))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Baseline GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            baseline_valid = False
            if finalStatus == "SUCCESS":
                step += 1
                print("\nTEST STEP %d: Validate pre-renew DHCP lease and WAN association" % step)
                print("EXPECTED RESULT %d: Enable=true, Status=Enabled, DHCPStatus=Bound; lease is valid, interfaces agree, and LAN gateway is a usable unicast IPv4 address" % step)
                baseline_valid = len(baseline) == len(baseline_paths)
                if baseline_valid:
                    baseline_valid = (
                        baseline["Enable"].lower() == "true"
                        and baseline["Status"] == "Enabled"
                        and baseline["DHCPStatus"] == "Bound"
                        and baseline["Interface"] == baseline["X_RDK_LinuxInterface"]
                        and baseline["Interface"] == baseline["CurrentActiveInterface"]
                        and isValidLease(baseline)
                        and isUsableIPv4Gateway(baseline["LanGateway"])
                    )
                if baseline_valid:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Pre-renew lease and active WAN identity verified" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Baseline lease validation failed" % step)
                    print("[TEST EXECUTION RESULT] : FAILURE")

            renewal_requested = False
            if baseline_valid:
                step += 1
                print("\nTEST STEP %d: Request one-shot DHCPv4 lease renewal" % step)
                print("EXPECTED RESULT %d: Renew=true SET succeeds without read-back" % step)
                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
                tdkTestObj.addParameter("ParamName", "Device.DHCPv4.Client.1.Renew")
                tdkTestObj.addParameter("ParamValue", "true")
                tdkTestObj.addParameter("Type", "boolean")
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                renewal_requested = actualresult == expectedresult and bool(details)
                if renewal_requested:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Renewal requested: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Renewal SET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if renewal_requested:
                step += 1
                print("\nTEST STEP %d: Poll DHCPStatus for Bound state" % step)
                print("EXPECTED RESULT %d: DHCPStatus returns to Bound within %d seconds" % (step, RENEW_STABILIZATION_INTERVAL_SEC))
                renew_deadline = time.time() + RENEW_STABILIZATION_INTERVAL_SEC
                renew_status = ""
                renew_bound = False
                while time.time() < renew_deadline:
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", "Device.DHCPv4.Client.1.DHCPStatus")
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    renew_status = extractGetValue(details)
                    if actualresult == expectedresult and renew_status == "Bound":
                        renew_bound = True
                        break
                    time.sleep(5)
                if renew_bound:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Final DHCPStatus=%s" % (step, renew_status))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: DHCPStatus did not return to Bound: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

                post_paths = [
                    ("IPAddress", "Device.DHCPv4.Client.1.IPAddress"),
                    ("SubnetMask", "Device.DHCPv4.Client.1.SubnetMask"),
                    ("IPRouters", "Device.DHCPv4.Client.1.IPRouters"),
                    ("DNSServers", "Device.DHCPv4.Client.1.DNSServers"),
                    ("LeaseTimeRemaining", "Device.DHCPv4.Client.1.LeaseTimeRemaining"),
                    ("DHCPServer", "Device.DHCPv4.Client.1.DHCPServer"),
                ]
                renewed = {"DHCPStatus": renew_status}
                renewed_expectations = {
                    "IPAddress": "a valid lease IPv4 address",
                    "SubnetMask": "a contiguous IPv4 subnet mask",
                    "IPRouters": "valid IPv4 routers, with at least one in the lease subnet",
                    "DNSServers": "valid IPv4 DNS server addresses",
                    "LeaseTimeRemaining": "a positive remaining lease time",
                    "DHCPServer": "a valid DHCP server IPv4 address",
                }
                for key, parameter in post_paths:
                    if finalStatus != "SUCCESS":
                        break
                    step += 1
                    print("\nTEST STEP %d: Get renewed %s" % (step, parameter))
                    print(
                        "EXPECTED RESULT %d: GET succeeds and returns %s for %s; checked in the following lease validation"
                        % (step, renewed_expectations[key], key)
                    )
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", parameter)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    value = extractGetValue(details)
                    if actualresult == expectedresult and value:
                        renewed[key] = value
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s=%s" % (step, key, value))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Renewed GET failed: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    print("\nTEST STEP %d: Validate renewed lease values" % step)
                    print("EXPECTED RESULT %d: Post-renew lease is valid and remains coherent" % step)
                    if len(renewed) == len(post_paths) + 1 and isValidLease(renewed):
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: Renewed address=%s; baseline address=%s" % (step, renewed["IPAddress"], baseline["IPAddress"]))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Renewed lease did not pass validity/subnet checks" % step)
                        print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    print("\nTEST STEP %d: Verify routed LAN ping after renewal" % step)
                    print("EXPECTED RESULT %d: Interface-bound ping reports 3/3 replies and 0%% loss; route is removed" % step)
                    ping_passed, ping_details = runRoutedPing(
                        "LAN",
                        tdkbE2EUtility.lan_interface,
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
                        print("ACTUAL RESULT %d: Routed ping or route cleanup failed: %s" % (step, ping_details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    dns_param = "Device.DHCPv4.Client.1.DNSServers"
                    print("\nTEST STEP %d: Read the DNS servers configured for LAN clients" % step)
                    print("EXPECTED RESULT %d: GET returns valid IPv4 DNS servers from the DUT's LAN DHCP pool" % step)
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", dns_param)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    dns_servers = []
                    if actualresult == expectedresult:
                        dns_servers = parseIPv4List(extractGetValue(details))
                    if dns_servers and all(isUsableIPv4Gateway(server) for server in dns_servers):
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: DUT LAN DHCP DNS servers=%s" % (step, ", ".join(dns_servers)))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: DUT LAN DHCP DNS server GET failed or returned invalid addresses: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")

                if finalStatus == "SUCCESS":
                    step += 1
                    dns_server_ip = dns_servers[0]
                    print("\nTEST STEP %d: Resolve DNS name using the DUT-configured LAN DNS server" % step)
                    print("EXPECTED RESULT %d: Query %s directly and receive a valid A or AAAA answer for %s" % (step, dns_server_ip, DNS_TEST_NAME))
                    dns_command = "nslookup %s %s" % (DNS_TEST_NAME, dns_server_ip)
                    print("DNS query command: %s" % dns_command)
                    dns_command_passed, dns_output = runClientCommand(
                        "LAN", dns_command
                    )
                    dns_answer_section = (
                        dns_output.split("Name:", 1)[1]
                        if "Name:" in dns_output
                        else ""
                    )
                    dns_valid = (
                        dns_command_passed
                        and "can't find" not in dns_output.lower()
                        and "servfail" not in dns_output.lower()
                        and bool(
                            re.search(
                                r"Address:\s*\d{1,3}(?:\.\d{1,3}){3}|Address \d+:\s*[0-9A-Fa-f:]+",
                                dns_answer_section,
                                re.IGNORECASE,
                            )
                        )
                    )
                    if dns_valid:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: %s" % (step, dns_output))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: DNS answer not validated: %s" % (step, dns_output))
                        print("[TEST EXECUTION RESULT] : FAILURE")

            print("\n[TEST CASE RESULT] : %s" % finalStatus)
        else:
            obj.setLoadModuleStatus("FAILURE")
            tr181obj.setLoadModuleStatus("FAILURE")
            print("Required configured LAN/WLAN interface or SSID values are missing")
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
