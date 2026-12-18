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
from DeviceDiscoveryUtility import getClientInterfaceIPv4, isValidIPv4, getPrefixLength, getHostInstanceByMac, getDhcpScope, getLanConnectionProfile, modifyLanConnectionIPv4, activateLanConnection, restoreLanConnectionDhcp, waitForHostActive, isValidMACAddress, pingFromClient

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_DuplicateActiveIP_WiFiToEthernet_HostTableValidation")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_DuplicateActiveIP_WiFiToEthernet_HostTableValidation")


ACTIVE_TIMEOUT_SEC = 300
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    reuse_revert = 0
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
                if isValidMACAddress(eth_mac):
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
                            if isValidMACAddress(wifi_mac):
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
                                    print("\nTEST STEP %d: Get the LAN gateway IP address, subnet mask and DHCP pool range" % step)
                                    print("EXPECTED RESULT %d: The LAN gateway IP address, subnet mask and DHCP pool range should be retrieved" % step)
                                    gateway, mask, pool_min, pool_max = getDhcpScope(tr181obj)
                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                    actualresult, dut_lan_ip = getTR181Value(tdkTestObj, "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress")
                                    if expectedresult in actualresult and gateway != "" and mask != "" and pool_min != "" and pool_max != "":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: LAN gateway IP address=%s subnet mask=%s DHCP pool=%s-%s" % (step, gateway, mask, pool_min, pool_max))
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
                                                print("\nTEST STEP %d: Connect to the Ethernet client machine" % step)
                                                print("EXPECTED RESULT %d: The connection to the Ethernet client should succeed" % step)
                                                connect_status = tdkbE2EUtility.clientConnect("LAN")
                                                if connect_status == "SUCCESS":
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: Connected to the Ethernet client" % step)
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                    step = step + 1
                                                    print("\nTEST STEP %d: Get the active NetworkManager connection profile of the Ethernet client interface %s" % (step, lan_interface))
                                                    print("EXPECTED RESULT %d: The connection profile name should be retrieved" % step)
                                                    profile_output = getLanConnectionProfile(lan_interface)
                                                    profile_status, separator, eth_conn = profile_output.partition("\n")
                                                    eth_conn = eth_conn.strip()
                                                    if profile_status.strip() == "0" and separator and eth_conn not in ("", "--") and "\n" not in eth_conn:
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: Connection profile=%s" % (step, eth_conn))
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                                        step = step + 1
                                                        print("\nTEST STEP %d: Verify the Wi-Fi Host is active before assigning its IP to the Ethernet client" % step)
                                                        print("EXPECTED RESULT %d: Device.Hosts.Host.%s.Active should be true before duplicate-IP assignment" % (step, wifi_index))
                                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                        waitForHostActive(tr181obj, wifi_index, "true", ACTIVE_TIMEOUT_SEC)
                                                        initial_result, initial_wifi_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index)
                                                        source_active = expectedresult in initial_result and initial_wifi_active.strip().lower() == "true"
                                                        if source_active:
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: Initial Wi-Fi Active=%s" % (step, initial_wifi_active.strip()))
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                                        else:
                                                            tdkTestObj.setResultStatus("FAILURE")
                                                            print("ACTUAL RESULT %d: Initial Wi-Fi Active=%s, read status=%s; duplicate-IP assignment will be skipped" % (step, initial_wifi_active, initial_result))
                                                            print("[TEST EXECUTION RESULT] : FAILURE")

                                                        step = step + 1
                                                        print("\nTEST STEP %d: Attempt to assign duplicate IP address %s to the Ethernet client interface through its connection profile" % (step, wifi_ip))
                                                        print("EXPECTED RESULT %d: The Ethernet interface should retain duplicate Wi-Fi IP address %s" % (step, wifi_ip))
                                                        apply_output = "NOT RUN: Wi-Fi Host was not confirmed active"
                                                        if source_active:
                                                            apply_output = modifyLanConnectionIPv4(
                                                                lan_interface, wifi_ip, getPrefixLength(mask), gateway)
                                                        apply_status = apply_output.partition("\n")[0].strip()
                                                        activation_output = "NOT RUN"
                                                        activation_status = ""
                                                        assigned_ip = ""
                                                        if apply_status == "0":
                                                            reuse_revert = 1
                                                            activation_output = activateLanConnection(
                                                                lan_interface)
                                                            activation_status = activation_output.partition("\n")[0].strip()
                                                            time.sleep(60)
                                                            if activation_status == "0":
                                                                assigned_ip = getClientInterfaceIPv4(lan_interface)
                                                        if apply_status == "0" and activation_status == "0" and assigned_ip == wifi_ip:
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: Ethernet interface IP address=%s matches Wi-Fi IP address=%s" % (step, assigned_ip, wifi_ip))
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                            step = step + 1
                                                            print("\nTEST STEP %d: Ping the LAN gateway from the Ethernet interface with duplicate IP address %s" % (step, assigned_ip))
                                                            print("EXPECTED RESULT %d: Ping to LAN gateway %s should fail from the Ethernet interface" % (step, gateway))
                                                            ping_status = pingFromClient(gateway, lan_interface)
                                                            if ping_status == "FAILURE":
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: Ping to LAN gateway %s failed from the Ethernet interface" % (step, gateway))
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: Ping to LAN gateway succeed from the Ethernet interface; ping status=%s" % (step, ping_status))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")

                                                            step = step + 1
                                                            print("\nTEST STEP %d: Locate the Device.Hosts.Host row of the Wi-Fi client again" % step)
                                                            print("EXPECTED RESULT %d: Exactly one Host row should still match the Wi-Fi client MAC address" % step)
                                                            wifi_index2, wifi_matches2 = getHostInstanceByMac(tr181obj, wifi_mac)
                                                            if wifi_matches2 == 1 and wifi_index2 == wifi_index:
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: Host row=%s" % (step, wifi_index2))
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                step = step + 1
                                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Wi-Fi client" % (step, wifi_index))
                                                                print("EXPECTED RESULT %d: The active IP address should remain assigned to the Wi-Fi client" % step)
                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                actualresult, wifi_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % wifi_index)
                                                                if expectedresult in actualresult and wifi_host_ip.strip() == wifi_ip:
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip.strip()))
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
                                                                    else:
                                                                        tdkTestObj.setResultStatus("FAILURE")
                                                                        print("ACTUAL RESULT %d: Active=%s" % (step, wifi_active))
                                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: IPAddress=%s" % (step, wifi_host_ip))
                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: Matching rows=%d, Host row=%s" % (step, wifi_matches2, wifi_index2))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")

                                                            step = step + 1
                                                            print("\nTEST STEP %d: Locate the destination Ethernet Host row and verify exclusion of the active Wi-Fi IP address" % step)
                                                            print("EXPECTED RESULT %d: Exactly one Host row should match the Ethernet MAC and its valid IPAddress should differ from %s" % (step, wifi_ip))
                                                            eth_index2, eth_matches2 = getHostInstanceByMac(tr181obj, eth_mac)
                                                            if eth_matches2 == 1:
                                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                actualresult, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index2)
                                                                if expectedresult in actualresult and isValidIPv4(eth_host_ip.strip()) and eth_host_ip.strip() != wifi_ip:
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: Destination Ethernet Host row=%s, IPAddress=%s; active Wi-Fi IP=%s is excluded" % (step, eth_index2, eth_host_ip.strip(), wifi_ip))
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: Destination Ethernet Host row=%s, read status=%s, IPAddress=%s; expected a valid IP different from %s" % (step, eth_index2, actualresult, eth_host_ip, wifi_ip))
                                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                                            else:
                                                                tdkTestObj.setResultStatus("FAILURE")
                                                                print("ACTUAL RESULT %d: Destination Ethernet matching Host rows=%d, Host row=%s; expected exactly one row" % (step, eth_matches2, eth_index2))
                                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                                        else:
                                                            tdkTestObj.setResultStatus("FAILURE")
                                                            print("ACTUAL RESULT %d: Could not establish the active-IP test configuration. Expected interface IP=%s; actual interface IP=%s; modify output=%s; activation output=%s; DHCP restore required=%s" % (step, wifi_ip, assigned_ip, apply_output, activation_output, bool(reuse_revert)))
                                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: Unable to retrieve a valid connection profile. Command output=%s" % (step, profile_output))
                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d: Connection status=%s" % (step, connect_status))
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
                                        print("ACTUAL RESULT %d: LAN gateway IP address=%s subnet mask=%s DHCP pool=%s-%s" % (step, gateway, mask, pool_min, pool_max))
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

        if reuse_revert == 1:
            step = step + 1
            print("\nTEST STEP %d: Restore the Ethernet client connection profile to DHCP" % step)
            print("EXPECTED RESULT %d: The Ethernet client should resume DHCP addressing" % step)
            restore_output = restoreLanConnectionDhcp(lan_interface)
            restore_status = restore_output.partition("\n")[0].strip()
            if restore_status == "0":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Connection profile restored to DHCP" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")

                step = step + 1
                print("\nTEST STEP %d: Verify Ethernet client connectivity after restoring DHCP" % step)
                print("EXPECTED RESULT %d: Ping from Ethernet client should succeed" % step)
                ping_status = pingFromClient(gateway, lan_interface)
                if ping_status == "SUCCESS":
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Ethernet client can reach gateway" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Ethernet client cannot reach gateway" % step)
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Restore command output=%s" % (step, restore_output))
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