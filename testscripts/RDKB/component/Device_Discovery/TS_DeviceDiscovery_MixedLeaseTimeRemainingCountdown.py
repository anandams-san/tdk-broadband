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
import tdklib
import time
import tdkbE2EUtility
from tdkbE2EUtility import parseDeviceConfig, getLanMACAddress, getLanIPAddress, getWlanMACAddress, getWlanIPAddress, wlanConnectWifiSsid, wlanDisconnectWifiSsid
from tdkutility import getTR181Value
from DeviceDiscoveryUtility import isValidIPv4, getHostInstanceByMac, getHostFieldValue

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_MixedLeaseTimeRemainingCountdown")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_MixedLeaseTimeRemainingCountdown")

OBSERVE_SEC = 60
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    wifi_revert = 0

    #Parse the device configuration file
    if parseDeviceConfig(e2eobj) == "SUCCESS":
        print("Parsed the device configuration file successfully")
        lan_interface = tdkbE2EUtility.lan_interface
        wlan_interface = tdkbE2EUtility.wlan_interface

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
                    print("ACTUAL RESULT %d: Ethernet MAC address=%s" % (step, eth_mac))
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    step = step + 1
                    print("\nTEST STEP %d: Get the IPv4 address of the Ethernet client interface %s" % (step, lan_interface))
                    print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved for the Ethernet client" % step)
                    eth_ip = getLanIPAddress(lan_interface)
                    if isValidIPv4(eth_ip):
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: Ethernet IP address=%s" % (step, eth_ip))
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        step = step + 1
                        print("\nTEST STEP %d: Connect the Wi-Fi client to the DUT SSID" % step)
                        print("EXPECTED RESULT %d: The Wi-Fi client should connect to the DUT SSID" % step)
                        wifi_revert = 1
                        connect_status = wlanConnectWifiSsid(tdkbE2EUtility.ssid_name, tdkbE2EUtility.ssid_pwd, wlan_interface)
                        if connect_status == "SUCCESS":
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Wi-Fi client connected to the DUT SSID" % step)
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            step = step + 1
                            print("\nTEST STEP %d: Get the MAC address of the Wi-Fi client interface %s" % (step, wlan_interface))
                            print("EXPECTED RESULT %d: The MAC address of the Wi-Fi client should be retrieved" % step)
                            wifi_mac = getWlanMACAddress(wlan_interface)
                            if wifi_mac not in ("", "FAILURE"):
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: Wi-Fi MAC address=%s" % (step, wifi_mac))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                step = step + 1
                                print("\nTEST STEP %d: Get the IPv4 address of the Wi-Fi client interface %s" % (step, wlan_interface))
                                print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved for the Wi-Fi client" % step)
                                wifi_ip = getWlanIPAddress(wlan_interface)
                                if isValidIPv4(wifi_ip):
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Wi-Fi IP address=%s" % (step, wifi_ip))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    step = step + 1
                                    print("\nTEST STEP %d: Locate the Device.Hosts.Host row whose PhysAddress matches the Ethernet client MAC address" % step)
                                    print("EXPECTED RESULT %d: Exactly one Host row should match the MAC address" % step)
                                    eth_index, eth_matches = getHostInstanceByMac(tr181obj, eth_mac)
                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                    actualresult, eth_host_mac = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % eth_index)
                                    if eth_matches == 1 and expectedresult in actualresult and eth_host_mac.strip().upper() == eth_mac.upper():
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Device.Hosts.Host.%s.PhysAddress=%s" % (step, eth_index, eth_host_mac.strip()))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        step = step + 1
                                        print("\nTEST STEP %d: Locate the Device.Hosts.Host row whose PhysAddress matches the Wi-Fi client MAC address" % step)
                                        print("EXPECTED RESULT %d: Exactly one Host row should match the MAC address" % step)
                                        time.sleep(30)
                                        wifi_index, wifi_matches = getHostInstanceByMac(tr181obj, wifi_mac)
                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        actualresult, wifi_host_mac = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % wifi_index)
                                        if wifi_matches == 1 and expectedresult in actualresult and wifi_host_mac.strip().upper() == wifi_mac.upper():
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: Device.Hosts.Host.%s.PhysAddress=%s" % (step, wifi_index, wifi_host_mac.strip()))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                            step = step + 1
                                            print("\nTEST STEP %d: Check that the Ethernet and Wi-Fi clients are listed in different Host rows" % step)
                                            print("EXPECTED RESULT %d: The two Host rows should be different" % step)
                                            if eth_index != wifi_index:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: Ethernet row=%s Wi-Fi row=%s" % (step, eth_index, wifi_index))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                step = step + 1
                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Ethernet client" % (step, eth_index))
                                                print("EXPECTED RESULT %d: IPAddress should equal the Ethernet client IP address" % step)
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                actualresult, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                                if expectedresult in actualresult and eth_host_ip.strip() == eth_ip:
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip.strip()))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                    step = step + 1
                                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Wi-Fi client" % (step, wifi_index))
                                                    print("EXPECTED RESULT %d: IPAddress should equal the Wi-Fi client IP address" % step)
                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                    actualresult, wifi_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % wifi_index)
                                                    if expectedresult in actualresult and wifi_host_ip.strip() == wifi_ip:
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip.strip()))
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                        step = step + 1
                                                        print("\nTEST STEP %d: Get Device.Hosts.Host.%s.LeaseTimeRemaining of the Ethernet client" % (step, eth_index))
                                                        print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative integer" % step)
                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                        actualresult, eth_lease_1 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % eth_index)
                                                        eth_lease_1 = eth_lease_1.strip()
                                                        if expectedresult in actualresult and eth_lease_1.isdigit():
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, eth_lease_1))
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                            step = step + 1
                                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.LeaseTimeRemaining of the Wi-Fi client" % (step, wifi_index))
                                                            print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative integer" % step)
                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                            actualresult, wifi_lease_1 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % wifi_index)
                                                            wifi_lease_1 = wifi_lease_1.strip()
                                                            if expectedresult in actualresult and wifi_lease_1.isdigit():
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, wifi_lease_1))
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                step = step + 1
                                                                print("\nTEST STEP %d: Wait %d seconds before reading the lease times again" % (step, OBSERVE_SEC))
                                                                print("EXPECTED RESULT %d: The wait should complete" % step)
                                                                time.sleep(OBSERVE_SEC)
                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                actualresult, wait_count = getTR181Value(tdkTestObj, "Device.Hosts.HostNumberOfEntries")
                                                                if expectedresult in actualresult and wait_count.strip().isdigit():
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: Waited %d seconds; HostNumberOfEntries=%s" % (step, OBSERVE_SEC, wait_count.strip()))
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                    step = step + 1
                                                                    print("\nTEST STEP %d: Get the second LeaseTimeRemaining value for Ethernet client" % step)
                                                                    print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative integer" % step)
                                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                    actualresult, eth_lease_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % eth_index)
                                                                    eth_lease_2 = eth_lease_2.strip()
                                                                    if expectedresult in actualresult and eth_lease_2.isdigit():
                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, eth_lease_2))
                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                        step = step + 1
                                                                        print("\nTEST STEP %d: Get the second LeaseTimeRemaining value for Wi-Fi client" % step)
                                                                        print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative integer" % step)
                                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                        actualresult, wifi_lease_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % wifi_index)
                                                                        wifi_lease_2 = wifi_lease_2.strip()
                                                                        if expectedresult in actualresult and wifi_lease_2.isdigit():
                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                            print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, wifi_lease_2))
                                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                            step = step + 1
                                                                            print("\nTEST STEP %d: Verify LeaseTimeRemaining values are non-negative and decreasing for both clients" % step)
                                                                            print("EXPECTED RESULT %d: Both values should be non-negative and second should be less than first for each client" % step)
                                                                            eth_lease_1_int = int(eth_lease_1)
                                                                            eth_lease_2_int = int(eth_lease_2)
                                                                            wifi_lease_1_int = int(wifi_lease_1)
                                                                            wifi_lease_2_int = int(wifi_lease_2)
                                                                            eth_decreasing = eth_lease_1_int >= 0 and eth_lease_2_int >= 0 and eth_lease_2_int < eth_lease_1_int
                                                                            wifi_decreasing = wifi_lease_1_int >= 0 and wifi_lease_2_int >= 0 and wifi_lease_2_int < wifi_lease_1_int
                                                                            if eth_decreasing and wifi_decreasing:
                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                print("ACTUAL RESULT %d: Ethernet=%s->%s, WiFi=%s->%s, Both Decreasing=True" % (step, eth_lease_1, eth_lease_2, wifi_lease_1, wifi_lease_2))
                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                            else:
                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                print("ACTUAL RESULT %d: Ethernet=%s->%s(D=%s), WiFi=%s->%s(D=%s)" % (step, eth_lease_1, eth_lease_2, eth_decreasing, wifi_lease_1, wifi_lease_2, wifi_decreasing))
                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                        else:
                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                            print("ACTUAL RESULT %d: WiFi LeaseTimeRemaining=%s" % (step, wifi_lease_2))
                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                    else:
                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                        print("ACTUAL RESULT %d: Ethernet LeaseTimeRemaining=%s" % (step, eth_lease_2))
                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: Wait failed" % step)
                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, wifi_lease_1))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                        else:
                                                            tdkTestObj.setResultStatus("FAILURE")
                                                            print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, eth_lease_1))
                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip))
                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip))
                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d: Both clients map to row %s" % (step, eth_index))
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d: Matching Host rows=%d, PhysAddress=%s" % (step, wifi_matches, wifi_host_mac.strip()))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: Matching Host rows=%d, PhysAddress=%s" % (step, eth_matches, eth_host_mac.strip()))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Wi-Fi IP address=%s" % (step, wifi_ip))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Wi-Fi MAC address=%s" % (step, wifi_mac))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Wi-Fi connection status=%s" % (step, connect_status))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Ethernet IP address=%s" % (step, eth_ip))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Ethernet MAC address=%s" % (step, eth_mac))
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Connection status=%s" % (step, connect_status))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: HostNumberOfEntries=%s" % (step, host_count))
            print("[TEST EXECUTION RESULT] : FAILURE")

        if wifi_revert == 1:
            step = step + 1
            print("\nTEST STEP %d: Disconnect the Wi-Fi client from the DUT SSID" % step)
            print("EXPECTED RESULT %d: The Wi-Fi client should disconnect from the SSID" % step)
            wifi_disc_status = wlanDisconnectWifiSsid(wlan_interface)
            if wifi_disc_status == "SUCCESS":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Wi-Fi client disconnected" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Disconnect status=%s" % (step, wifi_disc_status))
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