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
import tdklib
import time
import tdkbE2EUtility
from tdkbE2EUtility import parseDeviceConfig, getLanMACAddress, getLanIPAddress, getWlanMACAddress, getWlanIPAddress, wlanConnectWifiSsid, wlanDisconnectWifiSsid
from tdkutility import getTR181Value, setTR181Value
from DeviceDiscoveryUtility import getClientHostName, pingFromClient, isValidIPv4, getHostInstanceByMac, getHostFieldValue

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_CheckMixedHostFields_AfterFactoryReset")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_CheckMixedHostFields_AfterFactoryReset")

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
        print("\nTEST STEP %d: Perform a factory reset of the DUT and wait for it to resume connectivity with Test Manager" % step)
        print("EXPECTED RESULT %d: Factory reset should be triggered successfully" % step)
        tr181obj.saveCurrentState()
        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
        actualresult, reset_details = setTR181Value(tdkTestObj, "Device.X_CISCO_COM_DeviceControl.FactoryReset", "Router,Wifi,VoIP,Dect,MoCA", "string")
        if expectedresult in actualresult:
            tdkTestObj.setResultStatus("SUCCESS")
            print("ACTUAL RESULT %d: Factory reset triggered successfully. Details: %s" % (step, reset_details))
            print("[TEST EXECUTION RESULT] : SUCCESS")

            time.sleep(300)
            tr181obj.restorePreviousStateAfterReboot()
            print("Device is UP after Factory Reset...")

            step = step + 1
            print("\nTEST STEP %d: Get the DUT LAN IP address" % step)
            print("EXPECTED RESULT %d: The DUT LAN IP address should be retrieved" % step)
            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            actualresult, dut_lan_ip = getTR181Value(tdkTestObj, "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress")
            scope_gateway = dut_lan_ip.strip()
            if expectedresult in actualresult and isValidIPv4(scope_gateway):
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: DUT LAN IP address=%s" % (step, scope_gateway))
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
                            print("\nTEST STEP %d: Get the host name of the Ethernet client" % step)
                            print("EXPECTED RESULT %d: The host name of the Ethernet client should be retrieved" % step)
                            eth_hostname = getClientHostName()
                            if eth_hostname != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: Ethernet host name=%s" % (step, eth_hostname))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                step = step + 1
                                print("\nTEST STEP %d: Ping the DUT LAN IP address from the Ethernet client" % step)
                                print("EXPECTED RESULT %d: The DUT LAN IP address should be reachable" % step)
                                if pingFromClient(scope_gateway, lan_interface) == "SUCCESS":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: DUT LAN IP address %s is reachable" % (step, scope_gateway))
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
                                                print("\nTEST STEP %d: Get the host name of the Wi-Fi client" % step)
                                                print("EXPECTED RESULT %d: The host name of the Wi-Fi client should be retrieved" % step)
                                                wifi_hostname = getClientHostName()
                                                if wifi_hostname != "":
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: Wi-Fi host name=%s" % (step, wifi_hostname))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                    step = step + 1
                                                    print("\nTEST STEP %d: Ping the DUT LAN IP address from the Wi-Fi client" % step)
                                                    print("EXPECTED RESULT %d: The DUT LAN IP address should be reachable" % step)
                                                    if pingFromClient(scope_gateway, wlan_interface) == "SUCCESS":
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: DUT LAN IP address %s is reachable" % (step, scope_gateway))
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                        step = step + 1
                                                        print("\nTEST STEP %d: Get the number of entries in the Device.Hosts.Host table" % step)
                                                        print("EXPECTED RESULT %d: The Host table entry count should be at least 2 (for Ethernet and Wi-Fi clients)" % step)
                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                        actualresult, host_count = getTR181Value(tdkTestObj, "Device.Hosts.HostNumberOfEntries")
                                                        if expectedresult in actualresult and host_count.strip().isdigit() and int(host_count.strip()) >= 2:
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: HostNumberOfEntries=%s (expected at least 2)" % (step, host_count.strip()))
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
                                                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.HostName of the Ethernet client" % (step, eth_index))
                                                                            print("EXPECTED RESULT %d: HostName should equal the Ethernet client host name" % step)
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            actualresult, eth_host_name = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.HostName" % eth_index)
                                                                            if expectedresult in actualresult and eth_host_name.strip() == eth_hostname:
                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                print("ACTUAL RESULT %d: HostName=%s" % (step, eth_host_name.strip()))
                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                step = step + 1
                                                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.AddressSource of the Ethernet client" % (step, eth_index))
                                                                                print("EXPECTED RESULT %d: AddressSource should be DHCP" % step)
                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                actualresult, eth_source = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % eth_index)
                                                                                if expectedresult in actualresult and eth_source.strip() == "DHCP":
                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, eth_source.strip()))
                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                    step = step + 1
                                                                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.Active of the Ethernet client" % (step, eth_index))
                                                                                    print("EXPECTED RESULT %d: Active should be true" % step)
                                                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                    actualresult, eth_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index)
                                                                                    if expectedresult in actualresult and eth_active.strip().lower() == "true":
                                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                                        print("ACTUAL RESULT %d: Active=%s" % (step, eth_active.strip()))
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
                                                                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.HostName of the Wi-Fi client" % (step, wifi_index))
                                                                                            print("EXPECTED RESULT %d: HostName should equal the Wi-Fi client host name" % step)
                                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                            actualresult, wifi_host_name = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.HostName" % wifi_index)
                                                                                            if expectedresult in actualresult and wifi_host_name.strip() == wifi_hostname:
                                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                                print("ACTUAL RESULT %d: HostName=%s" % (step, wifi_host_name.strip()))
                                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                step = step + 1
                                                                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.AddressSource of the Wi-Fi client" % (step, wifi_index))
                                                                                                print("EXPECTED RESULT %d: AddressSource should be DHCP" % step)
                                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                actualresult, wifi_source = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % wifi_index)
                                                                                                if expectedresult in actualresult and wifi_source.strip() == "DHCP":
                                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, wifi_source.strip()))
                                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                    step = step + 1
                                                                                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.Active of the Wi-Fi client" % (step, wifi_index))
                                                                                                    print("EXPECTED RESULT %d: Active should be true" % step)
                                                                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                    actualresult, wifi_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index)
                                                                                                    if expectedresult in actualresult and wifi_active.strip().lower() == "true":
                                                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                                                        print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active.strip()))
                                                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                        step = step + 1
                                                                                                        print("\nTEST STEP %d: Get LeaseTimeRemaining of the Ethernet client row %s and the Wi-Fi client row %s" % (step, eth_index, wifi_index))
                                                                                                        print("EXPECTED RESULT %d: Both LeaseTimeRemaining values should be non-negative numbers" % step)
                                                                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                        eth_result, eth_lease_1 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % eth_index)
                                                                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                        wifi_result, wifi_lease_1 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % wifi_index)
                                                                                                        if expectedresult in eth_result and expectedresult in wifi_result and eth_lease_1.strip().isdigit() and wifi_lease_1.strip().isdigit():
                                                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                                                            print("ACTUAL RESULT %d: Ethernet LeaseTimeRemaining=%s, Wi-Fi LeaseTimeRemaining=%s" % (step, eth_lease_1.strip(), wifi_lease_1.strip()))
                                                                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                            step = step + 1
                                                                                                            print("\nTEST STEP %d: Wait %d seconds and get PhysAddress, IPAddress, HostName, AddressSource, Active and LeaseTimeRemaining of the Ethernet client row %s again" % (step, OBSERVE_SEC, eth_index))
                                                                                                            print("EXPECTED RESULT %d: All fields should be unchanged except LeaseTimeRemaining, which should be non-negative and lower than the first reading" % step)
                                                                                                            time.sleep(OBSERVE_SEC)
                                                                                                            eth_2 = [getHostFieldValue(tr181obj, eth_index, field) for field in ("PhysAddress", "IPAddress", "HostName", "AddressSource", "Active")]
                                                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                            actualresult, eth_lease_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % eth_index)
                                                                                                            eth_same = len(eth_2) == 5 and eth_2[0].upper() == eth_host_mac.strip().upper() and eth_2[1] == eth_host_ip.strip() and eth_2[2] == eth_host_name.strip() and eth_2[3] == eth_source.strip() and eth_2[4].lower() == eth_active.strip().lower()
                                                                                                            if expectedresult in actualresult and eth_same and eth_lease_2.strip().isdigit() and int(eth_lease_2) < int(eth_lease_1):
                                                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                                                print("ACTUAL RESULT %d: PhysAddress=%s, IPAddress=%s, HostName=%s, AddressSource=%s, Active=%s, LeaseTimeRemaining %s -> %s" % (step, eth_2[0], eth_2[1], eth_2[2], eth_2[3], eth_2[4], eth_lease_1.strip(), eth_lease_2.strip()))
                                                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                                step = step + 1
                                                                                                                print("\nTEST STEP %d: Get PhysAddress, IPAddress, HostName, AddressSource, Active and LeaseTimeRemaining of the Wi-Fi client row %s again" % (step, wifi_index))
                                                                                                                print("EXPECTED RESULT %d: All fields should be unchanged except LeaseTimeRemaining, which should be non-negative and lower than the first reading" % step)
                                                                                                                wifi_2 = [getHostFieldValue(tr181obj, wifi_index, field) for field in ("PhysAddress", "IPAddress", "HostName", "AddressSource", "Active")]
                                                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                                actualresult, wifi_lease_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % wifi_index)
                                                                                                                wifi_same = len(wifi_2) == 5 and wifi_2[0].upper() == wifi_host_mac.strip().upper() and wifi_2[1] == wifi_host_ip.strip() and wifi_2[2] == wifi_host_name.strip() and wifi_2[3] == wifi_source.strip() and wifi_2[4].lower() == wifi_active.strip().lower()
                                                                                                                if expectedresult in actualresult and wifi_same and wifi_lease_2.strip().isdigit() and int(wifi_lease_2) < int(wifi_lease_1):
                                                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                                                    print("ACTUAL RESULT %d: PhysAddress=%s, IPAddress=%s, HostName=%s, AddressSource=%s, Active=%s, LeaseTimeRemaining %s -> %s" % (step, wifi_2[0], wifi_2[1], wifi_2[2], wifi_2[3], wifi_2[4], wifi_lease_1.strip(), wifi_lease_2.strip()))
                                                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                                                                else:
                                                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                                                    if len(wifi_2) == 5:
                                                                                                                        print("ACTUAL RESULT %d: PhysAddress=%s, IPAddress=%s, HostName=%s, AddressSource=%s, Active=%s, LeaseTimeRemaining %s -> %s" % (step, wifi_2[0], wifi_2[1], wifi_2[2], wifi_2[3], wifi_2[4], wifi_lease_1.strip(), wifi_lease_2.strip()))
                                                                                                                    else:
                                                                                                                        print("ACTUAL RESULT %d: Failed to retrieve all fields from Wi-Fi Host row" % step)
                                                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                            else:
                                                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                                                if len(eth_2) == 5:
                                                                                                                    print("ACTUAL RESULT %d: PhysAddress=%s, IPAddress=%s, HostName=%s, AddressSource=%s, Active=%s, LeaseTimeRemaining %s -> %s" % (step, eth_2[0], eth_2[1], eth_2[2], eth_2[3], eth_2[4], eth_lease_1.strip(), eth_lease_2.strip()))
                                                                                                                else:
                                                                                                                    print("ACTUAL RESULT %d: Failed to retrieve all fields from Ethernet Host row" % step)
                                                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                        else:
                                                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                                                            print("ACTUAL RESULT %d: Ethernet LeaseTimeRemaining=%s, Wi-Fi LeaseTimeRemaining=%s" % (step, eth_lease_1, wifi_lease_1))
                                                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                    else:
                                                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                                                        print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active))
                                                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                else:
                                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, wifi_source))
                                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                            else:
                                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                                print("ACTUAL RESULT %d: HostName=%s" % (step, wifi_host_name))
                                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                        else:
                                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                                            print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip))
                                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                    else:
                                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                                        print("ACTUAL RESULT %d: Active=%s" % (step, eth_active))
                                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                else:
                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, eth_source))
                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                            else:
                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                print("ACTUAL RESULT %d: HostName=%s" % (step, eth_host_name))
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
                                                            print("ACTUAL RESULT %d: HostNumberOfEntries=%s" % (step, host_count))
                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: DUT LAN IP address %s is not reachable" % (step, scope_gateway))
                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d: Wi-Fi host name=%s" % (step, wifi_hostname))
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
                                    print("ACTUAL RESULT %d: DUT LAN IP address %s is not reachable" % (step, scope_gateway))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Ethernet host name=%s" % (step, eth_hostname))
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
                print("ACTUAL RESULT %d: DUT LAN IP address=%s" % (step, scope_gateway))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: Factory reset failed. Details: %s" % (step, reset_details))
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
