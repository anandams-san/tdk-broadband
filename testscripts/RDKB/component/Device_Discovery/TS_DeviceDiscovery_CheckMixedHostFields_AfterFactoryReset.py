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
from tdkutility import getTR181Value, setTR181Value
from DeviceDiscoveryUtility import getClientHostName, pingFromClient, isValidIPv4, getHostInstanceByMac


tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port,"TS_DeviceDiscovery_CheckMixedHostFields_AfterFactoryReset")
e2eobj.configureTestCase(ip,port,"TS_DeviceDiscovery_CheckMixedHostFields_AfterFactoryReset")

OBSERVE_SEC = 60
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    wifi_revert = 0

    if parseDeviceConfig(e2eobj) == "SUCCESS":
        print("Parsed the device configuration file successfully")
        lan_interface = tdkbE2EUtility.lan_interface
        wlan_interface = tdkbE2EUtility.wlan_interface

        step = 1
        print("\nTEST STEP %d: Perform a factory reset of the DUT and wait for it to resume connectivity" % step)
        print("EXPECTED RESULT %d: Factory reset should be triggered successfully" % step)
        tr181obj.saveCurrentState()
        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
        actualresult, reset_details = setTR181Value(
            tdkTestObj,
            "Device.X_CISCO_COM_DeviceControl.FactoryReset",
            "Router,Wifi,VoIP,Dect,MoCA",
            "string")
        if expectedresult in actualresult:
            tdkTestObj.setResultStatus("SUCCESS")
            print("ACTUAL RESULT %d: Factory reset triggered successfully. Details: %s" % (step, reset_details))
            print("[TEST EXECUTION RESULT] : SUCCESS")

            time.sleep(300)
            tr181obj.restorePreviousStateAfterReboot()
            print("Device is UP after Factory Reset...")

            step += 1
            print("\nTEST STEP %d: Get the LAN gateway IP address" % step)
            print("EXPECTED RESULT %d: The LAN gateway IP address should be retrieved" % step)
            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            actualresult, dut_lan_ip = getTR181Value(
                tdkTestObj,
                "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress")
            scope_gateway = dut_lan_ip.strip()
            gateway_valid = expectedresult in actualresult and isValidIPv4(scope_gateway)
            if gateway_valid:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: LAN gateway IP address=%s" % (step, scope_gateway))
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: LAN gateway IP address=%s" % (step, scope_gateway))
                print("[TEST EXECUTION RESULT] : FAILURE")

            gateway = scope_gateway
            eth_index = None

            step += 1
            print("\nTEST STEP %d: Connect to the Ethernet client machine" % step)
            print("EXPECTED RESULT %d: The connection to the Ethernet client should succeed" % step)
            eth_connect_status = tdkbE2EUtility.clientConnect("LAN")
            eth_connected = eth_connect_status == "SUCCESS"

            if eth_connected:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Connection status=%s" % (step, eth_connect_status))
                print("[TEST EXECUTION RESULT] : SUCCESS")
                step += 1
                print("\nTEST STEP %d: Get the MAC address of the Ethernet client interface %s" % (step, lan_interface))
                print("EXPECTED RESULT %d: The MAC address of the Ethernet client should be retrieved" % step)
                eth_mac = getLanMACAddress(lan_interface)
                eth_mac_valid = eth_mac not in ("", "FAILURE")

                if eth_mac_valid:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Ethernet MAC address=%s" % (step, eth_mac))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                    step += 1
                    print("\nTEST STEP %d: Get the IPv4 address of the Ethernet client interface %s" % (step, lan_interface))
                    print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved for the Ethernet client" % step)
                    eth_ip = getLanIPAddress(lan_interface)
                    eth_ip_valid = isValidIPv4(eth_ip)

                    if eth_ip_valid:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: Ethernet IP address=%s" % (step, eth_ip))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                        step += 1
                        print("\nTEST STEP %d: Get the host name of the Ethernet client" % step)
                        print("EXPECTED RESULT %d: The host name of the Ethernet client should be retrieved" % step)
                        eth_hostname = getClientHostName()
                        eth_hostname_valid = eth_hostname != ""

                        if eth_hostname_valid:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Ethernet host name=%s" % (step, eth_hostname))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                            step += 1
                            print("\nTEST STEP %d: Ping the LAN gateway IP address from the Ethernet client" % step)
                            print("EXPECTED RESULT %d: The LAN gateway IP address should be reachable" % step)
                            eth_ping_status = pingFromClient(gateway, lan_interface) if gateway_valid else "NOT RUN: gateway unavailable"
                            eth_ping_valid = eth_ping_status == "SUCCESS"

                            if eth_ping_valid:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: LAN gateway IP address=%s, ping status=%s" % (step, gateway, eth_ping_status))
                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                step += 1
                                print("\nTEST STEP %d: Locate the Host row matching the Ethernet client MAC address" % step)
                                print("EXPECTED RESULT %d: Exactly one Host row should match MAC address %s" % (step, eth_mac))
                                eth_index, eth_matches = getHostInstanceByMac(tr181obj, eth_mac)
                                eth_row_found = eth_matches == 1
                                if not eth_row_found:
                                    eth_index = None

                                if eth_row_found:
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Matching Host rows=%d, Host row=%s" % (step, eth_matches, eth_index))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                    step += 1
                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.PhysAddress of the Ethernet client" % (step, eth_index))
                                    print("EXPECTED RESULT %d: PhysAddress should match the Ethernet client MAC address" % step)
                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                    actualresult, eth_host_mac = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % eth_index)
                                    eth_host_mac = eth_host_mac.strip()
                                    eth_host_mac_valid = expectedresult in actualresult and eth_host_mac.upper() == eth_mac.upper()

                                    if eth_host_mac_valid:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: PhysAddress=%s" % (step, eth_host_mac))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        step += 1
                                        print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Ethernet client" % (step, eth_index))
                                        print("EXPECTED RESULT %d: IPAddress should equal the Ethernet client IP address" % step)
                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        actualresult, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                        eth_host_ip = eth_host_ip.strip()
                                        eth_host_ip_valid = expectedresult in actualresult and eth_host_ip == eth_ip

                                        if eth_host_ip_valid:
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                            step += 1
                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.HostName of the Ethernet client" % (step, eth_index))
                                            print("EXPECTED RESULT %d: HostName should equal the Ethernet client host name" % step)
                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                            actualresult, eth_host_name = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.HostName" % eth_index)
                                            eth_host_name = eth_host_name.strip()
                                            eth_host_name_valid = expectedresult in actualresult and eth_host_name == eth_hostname

                                            if eth_host_name_valid:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: HostName=%s" % (step, eth_host_name))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                step += 1
                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.AddressSource of the Ethernet client" % (step, eth_index))
                                                print("EXPECTED RESULT %d: AddressSource should be DHCP" % step)
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                actualresult, eth_source = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % eth_index)
                                                eth_source = eth_source.strip()
                                                eth_source_valid = expectedresult in actualresult and eth_source == "DHCP"

                                                if eth_source_valid:
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, eth_source))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                    step += 1
                                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.LeaseTimeRemaining of the Ethernet client" % (step, eth_index))
                                                    print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative number" % step)
                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                    actualresult, eth_lease_1 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % eth_index)
                                                    eth_lease_1 = eth_lease_1.strip()
                                                    eth_lease_valid = expectedresult in actualresult and eth_lease_1.isdigit()

                                                    if eth_lease_valid:
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, eth_lease_1))
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                                        step += 1
                                                        print("\nTEST STEP %d: Get Device.Hosts.Host.%s.Active of the Ethernet client" % (step, eth_index))
                                                        print("EXPECTED RESULT %d: Active should be true" % step)
                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                        actualresult, eth_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index)
                                                        eth_active = eth_active.strip()
                                                        eth_active_valid = expectedresult in actualresult and eth_active.lower() == "true"

                                                        if eth_active_valid:
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: Active=%s" % (step, eth_active))
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                                            step += 1
                                                            print("\nTEST STEP %d: Wait %d seconds and recheck the Ethernet Host row fields" % (step, OBSERVE_SEC))
                                                            print("EXPECTED RESULT %d: Host fields should be unchanged and LeaseTimeRemaining should decrease" % step)
                                                            time.sleep(OBSERVE_SEC)
                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                            actualresult, eth_host_mac_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % eth_index)
                                                            eth_mac_unchanged = expectedresult in actualresult and eth_host_mac_2.strip().upper() == eth_host_mac.upper()

                                                            if eth_mac_unchanged:
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: PhysAddress=%s" % (step, eth_host_mac_2.strip()))
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                step += 1
                                                                print("\nTEST STEP %d: Recheck the Ethernet Host IPAddress" % step)
                                                                print("EXPECTED RESULT %d: IPAddress should be unchanged" % step)
                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                actualresult, eth_host_ip_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                                                eth_ip_unchanged = expectedresult in actualresult and eth_host_ip_2.strip() == eth_host_ip

                                                                if eth_ip_unchanged:
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip_2.strip()))
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                    step += 1
                                                                    print("\nTEST STEP %d: Recheck the Ethernet Host HostName" % step)
                                                                    print("EXPECTED RESULT %d: HostName should be unchanged" % step)
                                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                    actualresult, eth_host_name_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.HostName" % eth_index)
                                                                    eth_name_unchanged = expectedresult in actualresult and eth_host_name_2.strip() == eth_host_name

                                                                    if eth_name_unchanged:
                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                        print("ACTUAL RESULT %d: HostName=%s" % (step, eth_host_name_2.strip()))
                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                        step += 1
                                                                        print("\nTEST STEP %d: Recheck the Ethernet Host AddressSource" % step)
                                                                        print("EXPECTED RESULT %d: AddressSource should be unchanged" % step)
                                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                        actualresult, eth_source_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % eth_index)
                                                                        eth_source_unchanged = expectedresult in actualresult and eth_source_2.strip() == eth_source

                                                                        if eth_source_unchanged:
                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                            print("ACTUAL RESULT %d: AddressSource=%s" % (step, eth_source_2.strip()))
                                                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                            step += 1
                                                                            print("\nTEST STEP %d: Recheck the Ethernet Host Active state" % step)
                                                                            print("EXPECTED RESULT %d: Active should be unchanged" % step)
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            actualresult, eth_active_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index)
                                                                            eth_active_unchanged = expectedresult in actualresult and eth_active_2.strip().lower() == eth_active.lower()

                                                                            if eth_active_unchanged:
                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                print("ACTUAL RESULT %d: Active=%s" % (step, eth_active_2.strip()))
                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                                step += 1
                                                                                print("\nTEST STEP %d: Recheck the Ethernet Host LeaseTimeRemaining" % step)
                                                                                print("EXPECTED RESULT %d: LeaseTimeRemaining should be lower than the first reading" % step)
                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                actualresult, eth_lease_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % eth_index)
                                                                                eth_lease_decreased = (
                                                                                    expectedresult in actualresult
                                                                                    and eth_lease_2.strip().isdigit()
                                                                                    and int(eth_lease_2.strip()) < int(eth_lease_1))
                                                                                if eth_lease_decreased:
                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                    print("ACTUAL RESULT %d: LeaseTimeRemaining=%s -> %s" % (step, eth_lease_1, eth_lease_2.strip()))
                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                                else:
                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                    print("ACTUAL RESULT %d: LeaseTimeRemaining=%s -> %s" % (step, eth_lease_1, eth_lease_2.strip()))
                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                            else:
                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                print("ACTUAL RESULT %d: Active=%s" % (step, eth_active_2.strip()))
                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                        else:
                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                            print("ACTUAL RESULT %d: AddressSource=%s" % (step, eth_source_2.strip()))
                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                    else:
                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                        print("ACTUAL RESULT %d: HostName=%s" % (step, eth_host_name_2.strip()))
                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip_2.strip()))
                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: PhysAddress=%s" % (step, eth_host_mac_2.strip()))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                        else:
                                                            tdkTestObj.setResultStatus("FAILURE")
                                                            print("ACTUAL RESULT %d: Active=%s" % (step, eth_active))
                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, eth_lease_1))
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
                                        print("ACTUAL RESULT %d: PhysAddress=%s" % (step, eth_host_mac))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Matching Host rows=%d, Host row=%s" % (step, eth_matches, eth_index))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: LAN gateway IP address=%s, ping status=%s" % (step, gateway, eth_ping_status))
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
                print("ACTUAL RESULT %d: Connection status=%s" % (step, eth_connect_status))
                print("[TEST EXECUTION RESULT] : FAILURE")

            wifi_revert = 1
            wifi_index = None

            step += 1
            print("\nTEST STEP %d: Connect the Wi-Fi client to the DUT SSID" % step)
            print("EXPECTED RESULT %d: The Wi-Fi client should connect to the DUT SSID" % step)
            wifi_connect_status = wlanConnectWifiSsid(
                tdkbE2EUtility.ssid_name,
                tdkbE2EUtility.ssid_pwd,
                wlan_interface)
            wifi_connected = wifi_connect_status == "SUCCESS"

            if wifi_connected:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Wi-Fi connection status=%s" % (step, wifi_connect_status))
                print("[TEST EXECUTION RESULT] : SUCCESS")
                step += 1
                print("\nTEST STEP %d: Get the MAC address of the Wi-Fi client interface %s" % (step, wlan_interface))
                print("EXPECTED RESULT %d: The MAC address of the Wi-Fi client should be retrieved" % step)
                wifi_mac = getWlanMACAddress(wlan_interface)
                wifi_mac_valid = wifi_mac not in ("", "FAILURE")

                if wifi_mac_valid:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Wi-Fi MAC address=%s" % (step, wifi_mac))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                    step += 1
                    print("\nTEST STEP %d: Get the IPv4 address of the Wi-Fi client interface %s" % (step, wlan_interface))
                    print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved for the Wi-Fi client" % step)
                    wifi_ip = getWlanIPAddress(wlan_interface)
                    wifi_ip_valid = isValidIPv4(wifi_ip)

                    if wifi_ip_valid:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: Wi-Fi IP address=%s" % (step, wifi_ip))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                        step += 1
                        print("\nTEST STEP %d: Get the host name of the Wi-Fi client" % step)
                        print("EXPECTED RESULT %d: The host name of the Wi-Fi client should be retrieved" % step)
                        wifi_hostname = getClientHostName()
                        wifi_hostname_valid = wifi_hostname != ""

                        if wifi_hostname_valid:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Wi-Fi host name=%s" % (step, wifi_hostname))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                            step += 1
                            print("\nTEST STEP %d: Ping the LAN gateway IP address from the Wi-Fi client" % step)
                            print("EXPECTED RESULT %d: The LAN gateway IP address should be reachable" % step)
                            wifi_ping_status = pingFromClient(gateway, wlan_interface) if gateway_valid else "NOT RUN: gateway unavailable"
                            wifi_ping_valid = wifi_ping_status == "SUCCESS"

                            if wifi_ping_valid:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: LAN gateway IP address=%s, ping status=%s" % (step, gateway, wifi_ping_status))
                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                step += 1
                                print("\nTEST STEP %d: Locate the Host row matching the Wi-Fi client MAC address" % step)
                                print("EXPECTED RESULT %d: Exactly one Host row should match MAC address %s" % (step, wifi_mac))
                                wifi_index, wifi_matches = getHostInstanceByMac(tr181obj, wifi_mac)
                                wifi_row_found = wifi_matches == 1
                                if not wifi_row_found:
                                    wifi_index = None

                                if wifi_row_found:
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Matching Host rows=%d, Host row=%s" % (step, wifi_matches, wifi_index))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                    step += 1
                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.PhysAddress of the Wi-Fi client" % (step, wifi_index))
                                    print("EXPECTED RESULT %d: PhysAddress should match the Wi-Fi client MAC address" % step)
                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                    actualresult, wifi_host_mac = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % wifi_index)
                                    wifi_host_mac = wifi_host_mac.strip()
                                    wifi_host_mac_valid = expectedresult in actualresult and wifi_host_mac.upper() == wifi_mac.upper()

                                    if wifi_host_mac_valid:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: PhysAddress=%s" % (step, wifi_host_mac))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        step += 1
                                        print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Wi-Fi client" % (step, wifi_index))
                                        print("EXPECTED RESULT %d: IPAddress should equal the Wi-Fi client IP address" % step)
                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        actualresult, wifi_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % wifi_index)
                                        wifi_host_ip = wifi_host_ip.strip()
                                        wifi_host_ip_valid = expectedresult in actualresult and wifi_host_ip == wifi_ip

                                        if wifi_host_ip_valid:
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                            step += 1
                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.HostName of the Wi-Fi client" % (step, wifi_index))
                                            print("EXPECTED RESULT %d: HostName should equal the Wi-Fi client host name" % step)
                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                            actualresult, wifi_host_name = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.HostName" % wifi_index)
                                            wifi_host_name = wifi_host_name.strip()
                                            wifi_host_name_valid = expectedresult in actualresult and wifi_host_name == wifi_hostname

                                            if wifi_host_name_valid:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: HostName=%s" % (step, wifi_host_name))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                step += 1
                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.AddressSource of the Wi-Fi client" % (step, wifi_index))
                                                print("EXPECTED RESULT %d: AddressSource should be DHCP" % step)
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                actualresult, wifi_source = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % wifi_index)
                                                wifi_source = wifi_source.strip()
                                                wifi_source_valid = expectedresult in actualresult and wifi_source == "DHCP"

                                                if wifi_source_valid:
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, wifi_source))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                    step += 1
                                                    print("\nTEST STEP %d: Get Device.Hosts.Host.%s.LeaseTimeRemaining of the Wi-Fi client" % (step, wifi_index))
                                                    print("EXPECTED RESULT %d: LeaseTimeRemaining should be a non-negative number" % step)
                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                    actualresult, wifi_lease_1 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % wifi_index)
                                                    wifi_lease_1 = wifi_lease_1.strip()
                                                    wifi_lease_valid = expectedresult in actualresult and wifi_lease_1.isdigit()

                                                    if wifi_lease_valid:
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, wifi_lease_1))
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                                        step += 1
                                                        print("\nTEST STEP %d: Get Device.Hosts.Host.%s.Active of the Wi-Fi client" % (step, wifi_index))
                                                        print("EXPECTED RESULT %d: Active should be true" % step)
                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                        actualresult, wifi_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index)
                                                        wifi_active = wifi_active.strip()
                                                        wifi_active_valid = expectedresult in actualresult and wifi_active.lower() == "true"

                                                        if wifi_active_valid:
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active))
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                                            step += 1
                                                            print("\nTEST STEP %d: Wait %d seconds and recheck the Wi-Fi Host row fields" % (step, OBSERVE_SEC))
                                                            print("EXPECTED RESULT %d: Host fields should be unchanged and LeaseTimeRemaining should decrease" % step)
                                                            time.sleep(OBSERVE_SEC)
                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                            actualresult, wifi_host_mac_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % wifi_index)
                                                            wifi_mac_unchanged = expectedresult in actualresult and wifi_host_mac_2.strip().upper() == wifi_host_mac.upper()

                                                            if wifi_mac_unchanged:
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: PhysAddress=%s" % (step, wifi_host_mac_2.strip()))
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                step += 1
                                                                print("\nTEST STEP %d: Recheck the Wi-Fi Host IPAddress" % step)
                                                                print("EXPECTED RESULT %d: IPAddress should be unchanged" % step)
                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                actualresult, wifi_host_ip_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % wifi_index)
                                                                wifi_ip_unchanged = expectedresult in actualresult and wifi_host_ip_2.strip() == wifi_host_ip

                                                                if wifi_ip_unchanged:
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip_2.strip()))
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                    step += 1
                                                                    print("\nTEST STEP %d: Recheck the Wi-Fi Host HostName" % step)
                                                                    print("EXPECTED RESULT %d: HostName should be unchanged" % step)
                                                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                    actualresult, wifi_host_name_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.HostName" % wifi_index)
                                                                    wifi_name_unchanged = expectedresult in actualresult and wifi_host_name_2.strip() == wifi_host_name

                                                                    if wifi_name_unchanged:
                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                        print("ACTUAL RESULT %d: HostName=%s" % (step, wifi_host_name_2.strip()))
                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                        step += 1
                                                                        print("\nTEST STEP %d: Recheck the Wi-Fi Host AddressSource" % step)
                                                                        print("EXPECTED RESULT %d: AddressSource should be unchanged" % step)
                                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                        actualresult, wifi_source_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % wifi_index)
                                                                        wifi_source_unchanged = expectedresult in actualresult and wifi_source_2.strip() == wifi_source

                                                                        if wifi_source_unchanged:
                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                            print("ACTUAL RESULT %d: AddressSource=%s" % (step, wifi_source_2.strip()))
                                                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                            step += 1
                                                                            print("\nTEST STEP %d: Recheck the Wi-Fi Host Active state" % step)
                                                                            print("EXPECTED RESULT %d: Active should be unchanged" % step)
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            actualresult, wifi_active_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index)
                                                                            wifi_active_unchanged = expectedresult in actualresult and wifi_active_2.strip().lower() == wifi_active.lower()

                                                                            if wifi_active_unchanged:
                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active_2.strip()))
                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                                step += 1
                                                                                print("\nTEST STEP %d: Recheck the Wi-Fi Host LeaseTimeRemaining" % step)
                                                                                print("EXPECTED RESULT %d: LeaseTimeRemaining should be lower than the first reading" % step)
                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                actualresult, wifi_lease_2 = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.LeaseTimeRemaining" % wifi_index)
                                                                                wifi_lease_decreased = (
                                                                                    expectedresult in actualresult
                                                                                    and wifi_lease_2.strip().isdigit()
                                                                                    and int(wifi_lease_2.strip()) < int(wifi_lease_1))
                                                                                if wifi_lease_decreased:
                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                    print("ACTUAL RESULT %d: LeaseTimeRemaining=%s -> %s" % (step, wifi_lease_1, wifi_lease_2.strip()))
                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                                else:
                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                    print("ACTUAL RESULT %d: LeaseTimeRemaining=%s -> %s" % (step, wifi_lease_1, wifi_lease_2.strip()))
                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                            else:
                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active_2.strip()))
                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                        else:
                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                            print("ACTUAL RESULT %d: AddressSource=%s" % (step, wifi_source_2.strip()))
                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                    else:
                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                        print("ACTUAL RESULT %d: HostName=%s" % (step, wifi_host_name_2.strip()))
                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip_2.strip()))
                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: PhysAddress=%s" % (step, wifi_host_mac_2.strip()))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                        else:
                                                            tdkTestObj.setResultStatus("FAILURE")
                                                            print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active))
                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: LeaseTimeRemaining=%s" % (step, wifi_lease_1))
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
                                        print("ACTUAL RESULT %d: PhysAddress=%s" % (step, wifi_host_mac))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Matching Host rows=%d, Host row=%s" % (step, wifi_matches, wifi_index))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: LAN gateway IP address=%s, ping status=%s" % (step, gateway, wifi_ping_status))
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
                print("ACTUAL RESULT %d: Wi-Fi connection status=%s" % (step, wifi_connect_status))
                print("[TEST EXECUTION RESULT] : FAILURE")

            step += 1
            print("\nTEST STEP %d: Get the number of entries in the Device.Hosts.Host table" % step)
            print("EXPECTED RESULT %d: The Host table should contain at least 2 entries for Ethernet and Wi-Fi clients" % step)
            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            actualresult, host_count = getTR181Value(tdkTestObj, "Device.Hosts.HostNumberOfEntries")
            host_count_valid = (
                expectedresult in actualresult
                and host_count.strip().isdigit()
                and int(host_count.strip()) >= 2)
            if host_count_valid:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: HostNumberOfEntries=%s" % (step, host_count.strip()))
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: HostNumberOfEntries=%s" % (step, host_count.strip()))
                print("[TEST EXECUTION RESULT] : FAILURE")

            step += 1
            print("\nTEST STEP %d: Check that the Ethernet and Wi-Fi clients are listed in different Host rows" % step)
            print("EXPECTED RESULT %d: The Ethernet and Wi-Fi clients should have different Host rows" % step)
            rows_differ = eth_index is not None and wifi_index is not None and eth_index != wifi_index
            if rows_differ:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Ethernet Host row=%s, Wi-Fi Host row=%s" % (step, eth_index, wifi_index))
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Ethernet Host row=%s, Wi-Fi Host row=%s" % (step, eth_index, wifi_index))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: Factory reset failed. Details: %s" % (step, reset_details))
            print("[TEST EXECUTION RESULT] : FAILURE")

        if wifi_revert:
            step += 1
            print("\nTEST STEP %d: Disconnect the Wi-Fi client from the DUT SSID" % step)
            print("EXPECTED RESULT %d: The Wi-Fi client should disconnect from the SSID" % step)
            wifi_disc_status = wlanDisconnectWifiSsid(wlan_interface)
            if wifi_disc_status == "SUCCESS":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Disconnect status=%s" % (step, wifi_disc_status))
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
