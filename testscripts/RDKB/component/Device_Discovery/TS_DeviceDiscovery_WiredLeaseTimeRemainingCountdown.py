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
import tdklib
import time
import tdkbE2EUtility
from tdkbE2EUtility import parseDeviceConfig, getLanMACAddress, getLanIPAddress
from tdkutility import getTR181Value
from DeviceDiscoveryUtility import getHostInstanceByMac, isValidIPv4, getHostFieldValue

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_WiredLeaseTimeRemainingCountdown")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_WiredLeaseTimeRemainingCountdown")

OBSERVE_SEC = 60
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"

    #Parse the device configuration file
    if parseDeviceConfig(e2eobj) == "SUCCESS":
        print("Parsed the device configuration file successfully")
        lan_interface = tdkbE2EUtility.lan_interface

        step = 1
        print("\nTEST STEP %d: Get the number of entries in the Device.Hosts.Host table" % step)
        print("EXPECTED RESULT %d: The Host table entry count should be retrieved as a number" % step)
        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
        actualresult, host_count = getTR181Value(tdkTestObj, "Device.Hosts.HostNumberOfEntries")
        if expectedresult in actualresult and host_count.strip().isdigit():
            tdkTestObj.setResultStatus("SUCCESS")
            print("ACTUAL RESULT %d: HostNumberOfEntries=%s" % (step, host_count.strip()))
            print("[TEST EXECUTION RESULT] : SUCCESS")

            step = step + 1
            print("\nTEST STEP %d: Connect to the Ethernet client machine" % step)
            print("EXPECTED RESULT %d: The connection to the Ethernet client should succeed" % step)
            connect_status = tdkbE2EUtility.clientConnect("LAN")
            if connect_status == "SUCCESS":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Connected to the Ethernet client" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")

                step = step + 1
                print("\nTEST STEP %d: Get the MAC address of the Ethernet client interface %s" % (step, lan_interface))
                print("EXPECTED RESULT %d: The MAC address of the Ethernet client should be retrieved" % step)
                eth_mac = getLanMACAddress(lan_interface)
                if eth_mac not in ("", "FAILURE"):
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: MAC address=%s" % (step, eth_mac))
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    step = step + 1
                    print("\nTEST STEP %d: Get the IPv4 address of the Ethernet client interface %s" % (step, lan_interface))
                    print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved for the Ethernet client" % step)
                    eth_ip = getLanIPAddress(lan_interface)
                    if isValidIPv4(eth_ip):
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: IP address=%s" % (step, eth_ip))
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        step = step + 1
                        print("\nTEST STEP %d: Locate the Device.Hosts.Host row whose PhysAddress matches the Ethernet client MAC address" % step)
                        print("EXPECTED RESULT %d: Exactly one Host row should match the MAC address" % step)
                        host_index, match_count = getHostInstanceByMac(tr181obj, eth_mac)
                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                        actualresult, host_mac = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % host_index)
                        if match_count == 1 and expectedresult in actualresult and host_mac.strip().upper() == eth_mac.strip().upper():
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Device.Hosts.Host.%s.PhysAddress=%s" % (step, host_index, host_mac.strip()))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            step = step + 1
                            print("\nTEST STEP %d: Get IP address of the Ethernet client" % step)
                            print("EXPECTED RESULT %d: The Host IPAddress should equal the IP address of the Ethernet client" % step)
                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                            actualresult, host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % host_index)
                            if expectedresult in actualresult and host_ip.strip() == eth_ip:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: IPAddress=%s" % (step, host_ip.strip()))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                step = step + 1
                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.LeaseTimeRemaining" % (step, host_index))
                                print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative integer" % step)
                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                actualresult, lease_first = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % host_index)
                                lease_first = lease_first.strip()
                                if expectedresult in actualresult and lease_first.isdigit():
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, lease_first))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    step = step + 1
                                    print("\nTEST STEP %d: Get the second LeaseTimeRemaining value after waiting 60 seconds" % step)
                                    print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative integer" % step)
                                    time.sleep(60)
                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                    actualresult, lease_second = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % host_index)
                                    lease_second = lease_second.strip()
                                    if expectedresult in actualresult and lease_second.isdigit():
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, lease_second))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        step = step + 1
                                        print("\nTEST STEP %d: Verify LeaseTimeRemaining values are non-negative and decreasing" % step)
                                        print("EXPECTED RESULT %d: Both values should be non-negative integers and second value should be less than first" % step)
                                        lease_first_int = int(lease_first)
                                        lease_second_int = int(lease_second)
                                        if lease_first_int >= 0 and lease_second_int >= 0 and lease_second_int < lease_first_int:
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: First=%s, Second=%s, Decreasing=True" % (step, lease_first, lease_second))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d: First=%s, Second=%s, Decreasing=%s" % (step, lease_first, lease_second, lease_second_int < lease_first_int))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, lease_second))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, lease_first))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: IPAddress=%s, Ethernet client IP address=%s" % (step, host_ip.strip(), eth_ip))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Matching Host rows=%d, PhysAddress=%s" % (step, match_count, host_mac.strip()))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: IP address=%s" % (step, eth_ip))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: MAC address=%s" % (step, eth_mac))
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Connection status=%s" % (step, connect_status))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: HostNumberOfEntries=%s" % (step, host_count))
            print("[TEST EXECUTION RESULT] : FAILURE")
        tdkbE2EUtility.clientDisconnect()
    else:
        tr181obj.setLoadModuleStatus("FAILURE")
        e2eobj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")

    tr181obj.unloadModule("tdkbtr181")
    e2eobj.unloadModule("tdkb_e2e")
else:
    tr181obj.setLoadModuleStatus("FAILURE")
    e2eobj.setLoadModuleStatus("FAILURE")
    print("Failed to load the required modules")