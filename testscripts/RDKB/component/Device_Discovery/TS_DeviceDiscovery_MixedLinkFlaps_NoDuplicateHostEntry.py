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
from tdkbE2EUtility import parseDeviceConfig, getLanMACAddress, getLanIPAddress, getWlanMACAddress, getWlanIPAddress, wlanConnectWifiSsid, wlanDisconnectWifiSsid, bringdownInterface, bringupInterface
from tdkutility import getTR181Value
from DeviceDiscoveryUtility import isValidIPv4, getHostInstanceByMac, waitForHostActive

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_MixedLinkFlaps_NoDuplicateHostEntry")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_MixedLinkFlaps_NoDuplicateHostEntry")

ACTIVE_TIMEOUT_SEC = 300
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    link_down = 0
    wlan_link_down = 0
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
                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.Active of the Ethernet client" % (step, eth_index))
                                            print("EXPECTED RESULT %d: Active should be true" % step)
                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                            waitForHostActive(tr181obj, eth_index, "true", ACTIVE_TIMEOUT_SEC)
                                            actualresult, eth_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index)
                                            if expectedresult in actualresult and eth_active.strip().lower() == "true":
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: Active=%s" % (step, eth_active.strip()))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                step = step + 1
                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.Active of the Wi-Fi client" % (step, wifi_index))
                                                print("EXPECTED RESULT %d: Active should be true" % step)
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                waitForHostActive(tr181obj, wifi_index, "true", ACTIVE_TIMEOUT_SEC)
                                                actualresult, wifi_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index)
                                                if expectedresult in actualresult and wifi_active.strip().lower() == "true":
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active.strip()))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                    step = step + 1
                                                    print("\nTEST STEP %d: Bring down the Ethernet client interface %s" % (step, lan_interface))
                                                    print("EXPECTED RESULT %d: The Ethernet interface should go down" % step)
                                                    link_down = 1
                                                    down_status = bringdownInterface(lan_interface, "LAN")
                                                    if "FAILURE" not in down_status:
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: Interface is down" % step)
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                        step = step + 1
                                                        print("\nTEST STEP %d: Wait for the Ethernet client Host row to become inactive" % step)
                                                        print("EXPECTED RESULT %d: Device.Hosts.Host.%s.Active should become false" % (step, eth_index))
                                                        if waitForHostActive(tr181obj, eth_index, "false", ACTIVE_TIMEOUT_SEC):
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: Active=false" % step)
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                            step = step + 1
                                                            print("\nTEST STEP %d: Bring up the Ethernet client interface %s" % (step, lan_interface))
                                                            print("EXPECTED RESULT %d: The Ethernet interface should come up" % step)
                                                            up_status = bringupInterface(lan_interface, "LAN")
                                                            if "FAILURE" not in up_status:
                                                                link_down = 0
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: Interface is up" % step)
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                step = step + 1
                                                                print("\nTEST STEP %d: Wait for the Ethernet client Host row to become Active" % step)
                                                                print("EXPECTED RESULT %d: Device.Hosts.Host.%s.Active should become true" % (step, eth_index))
                                                                if waitForHostActive(tr181obj, eth_index, "true", ACTIVE_TIMEOUT_SEC):
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: Active=true" % step)
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                    step = step + 1
                                                                    print("\nTEST STEP %d: Bring down the Wi-Fi client interface %s" % (step, wlan_interface))
                                                                    print("EXPECTED RESULT %d: The Wi-Fi interface should go down" % step)
                                                                    wlan_link_down = 1
                                                                    wdown_status = bringdownInterface(wlan_interface, "WLAN")
                                                                    if "FAILURE" not in wdown_status:
                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                        print("ACTUAL RESULT %d: Interface is down" % step)
                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                        step = step + 1
                                                                        print("\nTEST STEP %d: Wait for the Wi-Fi client Host row to become inactive" % step)
                                                                        print("EXPECTED RESULT %d: Device.Hosts.Host.%s.Active should become false" % (step, wifi_index))
                                                                        if waitForHostActive(tr181obj, wifi_index, "false", ACTIVE_TIMEOUT_SEC):
                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                            print("ACTUAL RESULT %d: Active=false" % step)
                                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                            step = step + 1
                                                                            print("\nTEST STEP %d: Bring up the Wi-Fi client interface %s" % (step, wlan_interface))
                                                                            print("EXPECTED RESULT %d: The Wi-Fi interface should come up" % step)
                                                                            wup_status = bringupInterface(wlan_interface, "WLAN")
                                                                            if "FAILURE" not in wup_status:
                                                                                wlan_link_down = 0
                                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                                print("ACTUAL RESULT %d: Interface is up" % step)
                                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                step = step + 1
                                                                                print("\nTEST STEP %d: Reconnect the Wi-Fi client to the DUT SSID" % step)
                                                                                print("EXPECTED RESULT %d: The Wi-Fi client should reconnect to the DUT SSID" % step)
                                                                                connect_status = wlanConnectWifiSsid(tdkbE2EUtility.ssid_name, tdkbE2EUtility.ssid_pwd, wlan_interface)
                                                                                if connect_status == "SUCCESS":
                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                    print("ACTUAL RESULT %d: Wi-Fi client reconnected" % step)
                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                    step = step + 1
                                                                                    print("\nTEST STEP %d: Wait for the Wi-Fi client Host row to become Active" % step)
                                                                                    print("EXPECTED RESULT %d: Device.Hosts.Host.%s.Active should become true" % (step, wifi_index))
                                                                                    if waitForHostActive(tr181obj, wifi_index, "true", ACTIVE_TIMEOUT_SEC):
                                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                                        print("ACTUAL RESULT %d: Active=true" % step)
                                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                        step = step + 1
                                                                                        print("\nTEST STEP %d: Get the IPv4 address of the Ethernet client after the link flap" % step)
                                                                                        print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved" % step)
                                                                                        eth_ip = getLanIPAddress(lan_interface)
                                                                                        if isValidIPv4(eth_ip):
                                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                                            print("ACTUAL RESULT %d: Ethernet IP address=%s" % (step, eth_ip))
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
                                                                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Ethernet client" % (step, eth_index))
                                                                                                print("EXPECTED RESULT %d: IPAddress should equal the Ethernet client IP address" % step)
                                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                actualresult, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                                                                                if expectedresult in actualresult and eth_host_ip.strip() == eth_ip:
                                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip.strip()))
                                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                    step = step + 1
                                                                                                    print("\nTEST STEP %d: Connect to the Wi-Fi client machine" % step)
                                                                                                    print("EXPECTED RESULT %d: The connection to the Wi-Fi client should succeed" % step)
                                                                                                    connect_status = tdkbE2EUtility.clientConnect("WLAN")
                                                                                                    if connect_status == "SUCCESS":
                                                                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                                                                        print("ACTUAL RESULT %d: Connected to the Wi-Fi client" % step)
                                                                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                                                        step = step + 1
                                                                                                        print("\nTEST STEP %d: Get the IPv4 address of the Wi-Fi client after the link flap" % step)
                                                                                                        print("EXPECTED RESULT %d: A valid IPv4 address should be retrieved" % step)
                                                                                                        wifi_ip = getWlanIPAddress(wlan_interface)
                                                                                                        if isValidIPv4(wifi_ip):
                                                                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                                                                            print("ACTUAL RESULT %d: Wi-Fi IP address=%s" % (step, wifi_ip))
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
                                                                                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Wi-Fi client" % (step, wifi_index))
                                                                                                                print("EXPECTED RESULT %d: IPAddress should equal the Wi-Fi client IP address" % step)
                                                                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                                                                actualresult, wifi_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % wifi_index)
                                                                                                                if expectedresult in actualresult and wifi_host_ip.strip() == wifi_ip:
                                                                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip.strip()))
                                                                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                                                                else:
                                                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip))
                                                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                            else:
                                                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                                                print("ACTUAL RESULT %d: Matching Host rows=%d, PhysAddress=%s" % (step, wifi_matches, wifi_host_mac.strip()))
                                                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                        else:
                                                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                                                            print("ACTUAL RESULT %d: Wi-Fi IP address=%s" % (step, wifi_ip))
                                                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                    else:
                                                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                                                        print("ACTUAL RESULT %d: Connection status=%s" % (step, connect_status))
                                                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                                else:
                                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip))
                                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                            else:
                                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                                print("ACTUAL RESULT %d: Matching Host rows=%d, PhysAddress=%s" % (step, eth_matches, eth_host_mac.strip()))
                                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                        else:
                                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                                            print("ACTUAL RESULT %d: Ethernet IP address=%s" % (step, eth_ip))
                                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                    else:
                                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                                        print("ACTUAL RESULT %d: Active did not become true" % step)
                                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                                else:
                                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                                    print("ACTUAL RESULT %d: Wi-Fi connection status=%s" % (step, connect_status))
                                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                                            else:
                                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                                print("ACTUAL RESULT %d: Interface status=%s" % (step, wup_status))
                                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                                        else:
                                                                            tdkTestObj.setResultStatus("FAILURE")
                                                                            print("ACTUAL RESULT %d: Active did not become false" % step)
                                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                                    else:
                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                        print("ACTUAL RESULT %d: Interface status=%s" % (step, wdown_status))
                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: Active did not become true" % step)
                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: Interface status=%s" % (step, up_status))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                        else:
                                                            tdkTestObj.setResultStatus("FAILURE")
                                                            print("ACTUAL RESULT %d: Active did not become false" % step)
                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: Interface status=%s" % (step, down_status))
                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active))
                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d: Active=%s" % (step, eth_active))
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

        if link_down == 1:
            step = step + 1
            print("\nTEST STEP %d: Bring the Ethernet client interface back up" % step)
            print("EXPECTED RESULT %d: The interface should be brought up" % step)
            up_status = bringupInterface(lan_interface, "LAN")
            if "FAILURE" not in up_status:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Interface is up" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Interface status=%s" % (step, up_status))
                print("[TEST EXECUTION RESULT] : FAILURE")

        if wlan_link_down == 1:
            step = step + 1
            print("\nTEST STEP %d: Bring the Wi-Fi client interface back up" % step)
            print("EXPECTED RESULT %d: The interface should be brought up" % step)
            wup_status = bringupInterface(wlan_interface, "WLAN")
            if "FAILURE" not in wup_status:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Interface is up" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Interface status=%s" % (step, wup_status))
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