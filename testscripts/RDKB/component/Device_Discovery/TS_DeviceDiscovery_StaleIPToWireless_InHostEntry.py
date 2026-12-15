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
from tdkbE2EUtility import parseDeviceConfig, getLanMACAddress, getLanIPAddress, getWlanMACAddress, getWlanIPAddress, wlanConnectWifiSsid, wlanDisconnectWifiSsid, bringdownInterface, bringupInterface
from tdkutility import getTR181Value
from DeviceDiscoveryUtility import getClientInterfaceIPv4, isValidIPv4, getPrefixLength, getHostInstanceByMac, waitForHostActive, getDhcpScope, getWlanConnectionProfile, modifyWlanConnectionIPv4, activateWlanConnection, pingWlanFromClientAddress, restoreWlanConnectionDhcp

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_StaleIPToWireless_InHostEntry")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_StaleIPToWireless_InHostEntry")

ACTIVE_TIMEOUT_SEC = 300
HOST_UPDATE_TIMEOUT_SEC = 300
HOST_POLL_INTERVAL_SEC = 10
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    src_down = 0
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
                                    print("\nTEST STEP %d: Get the DUT LAN IP address, subnet mask and DHCP pool range" % step)
                                    print("EXPECTED RESULT %d: The DUT LAN IP address, subnet mask and DHCP pool range should be retrieved" % step)
                                    gateway, mask, pool_min, pool_max = getDhcpScope(tr181obj)
                                    tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                    actualresult, dut_lan_ip = getTR181Value(tdkTestObj, "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress")
                                    if expectedresult in actualresult and gateway != "" and mask != "" and pool_min != "" and pool_max != "":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: DUT LAN IP address=%s subnet mask=%s DHCP pool=%s-%s" % (step, gateway, mask, pool_min, pool_max))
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
                                                print("\nTEST STEP %d: Verify the Ethernet source Host IP and Active state before deactivating it" % step)
                                                print("EXPECTED RESULT %d: The Ethernet Host should have IPAddress=%s and Active=true before stale-IP reuse" % (step, eth_ip))
                                                source_ip_step = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                waitForHostActive(tr181obj, eth_index, "true", ACTIVE_TIMEOUT_SEC)
                                                source_ip_result, source_host_ip = getTR181Value(source_ip_step, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                                source_ip_ok = expectedresult in source_ip_result and source_host_ip.strip() == eth_ip
                                                source_ip_step.setResultStatus("SUCCESS" if source_ip_ok else "FAILURE")
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                source_active_result, source_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index)
                                                source_baseline_ok = source_ip_ok and expectedresult in source_active_result and source_active.strip().lower() == "true"
                                                tdkTestObj.setResultStatus("SUCCESS" if source_baseline_ok else "FAILURE")
                                                print("ACTUAL RESULT %d: Ethernet Host IPAddress=%s, IP read status=%s, Active=%s, Active read status=%s; baseline valid=%s" % (step, source_host_ip, source_ip_result, source_active, source_active_result, source_baseline_ok))
                                                print("[TEST EXECUTION RESULT] : %s" % ("SUCCESS" if source_baseline_ok else "FAILURE"))

                                                step = step + 1
                                                print("\nTEST STEP %d: Bring down the Ethernet client interface %s" % (step, lan_interface))
                                                print("EXPECTED RESULT %d: The Ethernet interface should go down" % step)
                                                down_status = "NOT RUN: Ethernet source baseline verification failed"
                                                if source_baseline_ok:
                                                    src_down = 1
                                                    down_status = bringdownInterface(lan_interface, "LAN")
                                                if source_baseline_ok and "FAILURE" not in down_status:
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
                                                        print("\nTEST STEP %d: Connect to the Wi-Fi client machine" % step)
                                                        print("EXPECTED RESULT %d: The connection to the Wi-Fi client should succeed" % step)
                                                        connect_status = tdkbE2EUtility.clientConnect("WLAN")
                                                        if connect_status == "SUCCESS":
                                                            tdkTestObj.setResultStatus("SUCCESS")
                                                            print("ACTUAL RESULT %d: Connected to the Wi-Fi client" % step)
                                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                                            step = step + 1
                                                            print("\nTEST STEP %d: Get the active NetworkManager connection profile of the Wi-Fi client interface %s" % (step, wlan_interface))
                                                            print("EXPECTED RESULT %d: The connection profile name should be retrieved" % step)
                                                            profile_output = getWlanConnectionProfile(
                                                                wlan_interface)
                                                            profile_status, separator, wifi_conn = profile_output.partition("\n")
                                                            wifi_conn = wifi_conn.strip()
                                                            if profile_status.strip() == "0" and separator and wifi_conn not in ("", "--") and "\n" not in wifi_conn:
                                                                tdkTestObj.setResultStatus("SUCCESS")
                                                                print("ACTUAL RESULT %d: Connection profile=%s" % (step, wifi_conn))
                                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                step = step + 1
                                                                print("\nTEST STEP %d: Assign IP address %s to the Wi-Fi client interface through its connection profile" % (step, eth_ip))
                                                                print("EXPECTED RESULT %d: The profile should activate and the Wi-Fi interface IPv4 address should equal %s before Host-table validation" % (step, eth_ip))
                                                                apply_output = modifyWlanConnectionIPv4(
                                                                    wlan_interface, eth_ip, getPrefixLength(mask), gateway)
                                                                apply_status = apply_output.partition("\n")[0].strip()
                                                                activation_output = "NOT RUN"
                                                                activation_status = ""
                                                                assigned_ip = ""
                                                                if apply_status == "0":
                                                                    reuse_revert = 1
                                                                    activation_output = activateWlanConnection(
                                                                        wlan_interface)
                                                                    activation_status = activation_output.partition("\n")[0].strip()
                                                                    if activation_status == "0":
                                                                        assigned_ip = getClientInterfaceIPv4(wlan_interface)
                                                                if apply_status == "0" and activation_status == "0" and assigned_ip == eth_ip:
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: Verified Wi-Fi interface IP address=%s matches requested stale IP=%s; DHCP cleanup is required" % (step, assigned_ip, eth_ip))
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                    step = step + 1
                                                                    print("\nTEST STEP %d: Retry source-bound connectivity and poll the Wi-Fi Host mapping while confirming the Ethernet source remains inactive" % step)
                                                                    print("EXPECTED RESULT %d: Within one %d-second window, a ping from %s to %s should succeed in the same observation as a unique Wi-Fi Host with primary IPAddress=%s and Active=true, and a unique Ethernet source Host with Active=false; no-reply ping attempts may retry" % (step, HOST_UPDATE_TIMEOUT_SEC, assigned_ip, gateway, eth_ip))
                                                                    host_deadline = time.monotonic() + HOST_UPDATE_TIMEOUT_SEC
                                                                    mapping_ready = False
                                                                    reuse_ready = False
                                                                    ping_status = "NOT RUN"
                                                                    while time.monotonic() < host_deadline:
                                                                        ping_output = pingWlanFromClientAddress(
                                                                            assigned_ip, gateway)
                                                                        ping_status = ping_output.partition("\n")[0].strip()
                                                                        print("ACTUAL RESULT %d: Source-bound ping exit status=%s, output=%s" % (step, ping_status, ping_output))
                                                                        wifi_index2, wifi_matches2 = getHostInstanceByMac(tr181obj, wifi_mac)
                                                                        eth_index2, eth_matches2 = getHostInstanceByMac(tr181obj, eth_mac)
                                                                        wifi_host_ip = ""
                                                                        wifi_active = ""
                                                                        source_active = ""
                                                                        wifi_ip_result = "NOT RUN: Wi-Fi Host was not uniquely identified"
                                                                        wifi_active_result = wifi_ip_result
                                                                        source_active_result = "NOT RUN: Ethernet Host was not uniquely identified"
                                                                        destination_reads_ok = False
                                                                        if wifi_matches2 == 1:
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            wifi_ip_result, wifi_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % wifi_index2)
                                                                            wifi_ip_read_ok = expectedresult in wifi_ip_result and isValidIPv4(wifi_host_ip.strip())
                                                                            tdkTestObj.setResultStatus("SUCCESS" if wifi_ip_read_ok else "FAILURE")
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            wifi_active_result, wifi_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index2)
                                                                            wifi_active_read_ok = expectedresult in wifi_active_result and wifi_active.strip().lower() in ("true", "false")
                                                                            tdkTestObj.setResultStatus("SUCCESS" if wifi_active_read_ok else "FAILURE")
                                                                            destination_reads_ok = wifi_ip_read_ok and wifi_active_read_ok
                                                                        if eth_matches2 == 1:
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            source_active_result, source_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index2)
                                                                            source_active_read_ok = expectedresult in source_active_result and source_active.strip().lower() in ("true", "false")
                                                                            tdkTestObj.setResultStatus("SUCCESS" if source_active_read_ok else "FAILURE")
                                                                        source_inactive = eth_matches2 == 1 and expectedresult in source_active_result and source_active.strip().lower() == "false"
                                                                        mapping_ready = (wifi_matches2 == 1 and destination_reads_ok
                                                                                         and wifi_host_ip.strip() == eth_ip and wifi_active.strip().lower() == "true"
                                                                                         and source_inactive)
                                                                        reuse_ready = mapping_ready and ping_status == "0" and time.monotonic() <= host_deadline
                                                                        print("ACTUAL RESULT %d: Wi-Fi matching rows=%d, Host row=%s, primary IPAddress=%s (read=%s), Active=%s (read=%s); Ethernet matching rows=%d, Host row=%s, Active=%s (read=%s)" % (step, wifi_matches2, wifi_index2, wifi_host_ip, wifi_ip_result, wifi_active, wifi_active_result, eth_matches2, eth_index2, source_active, source_active_result))
                                                                        if reuse_ready or ping_status not in ("0", "1") or not source_inactive or wifi_matches2 > 1 or (wifi_matches2 == 1 and not destination_reads_ok):
                                                                            break
                                                                        remaining = host_deadline - time.monotonic()
                                                                        if remaining <= 0:
                                                                            break
                                                                        time.sleep(min(HOST_POLL_INTERVAL_SEC, remaining))
                                                                    tdkTestObj.setResultStatus("SUCCESS" if reuse_ready else "FAILURE")
                                                                    print("ACTUAL RESULT %d: Stale-IP reuse verified=%s; Host mapping valid=%s, latest source-bound ping exit status=%s. Both connectivity and the expected primary IP=%s/Active states must be confirmed together before the deadline. No DHCP lease-expiry wait or IPv4-subtable fallback is used" % (step, reuse_ready, mapping_ready, ping_status, eth_ip))
                                                                    print("[TEST EXECUTION RESULT] : %s" % ("SUCCESS" if reuse_ready else "FAILURE"))
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: Could not establish the stale-IP test configuration. Expected interface IP=%s; actual interface IP=%s; modify output=%s; activation output=%s; DHCP restore required=%s" % (step, eth_ip, assigned_ip, apply_output, activation_output, bool(reuse_revert)))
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
                                                        print("ACTUAL RESULT %d: Active did not become false" % step)
                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d: Interface status=%s" % (step, down_status))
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
                                        print("ACTUAL RESULT %d: DUT LAN IP address=%s subnet mask=%s DHCP pool=%s-%s" % (step, gateway, mask, pool_min, pool_max))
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
            print("\nTEST STEP %d: Restore the Wi-Fi client connection profile to DHCP" % step)
            print("EXPECTED RESULT %d: The Wi-Fi client should resume DHCP addressing" % step)
            restore_output = restoreWlanConnectionDhcp(wlan_interface)
            restore_status = restore_output.partition("\n")[0].strip()
            if restore_status == "0":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Connection profile restored to DHCP" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Restore command output=%s" % (step, restore_output))
                print("[TEST EXECUTION RESULT] : FAILURE")

        if src_down == 1:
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
