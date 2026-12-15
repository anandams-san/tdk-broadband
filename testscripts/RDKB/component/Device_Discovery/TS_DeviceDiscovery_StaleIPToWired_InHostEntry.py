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
from DeviceDiscoveryUtility import getClientInterfaceIPv4, isValidIPv4, getPrefixLength, getHostInstanceByMac, waitForHostActive, getDhcpScope, getLanConnectionProfile, modifyLanConnectionIPv4, activateLanConnection, restoreLanConnectionDhcp, pingFromClientAddress

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_StaleIPToWired_InHostEntry")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_StaleIPToWired_InHostEntry")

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
    wlan_link_down = 0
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
                                                print("\nTEST STEP %d: Verify the Wi-Fi source Host IP and Active state before deactivating it" % step)
                                                print("EXPECTED RESULT %d: The Wi-Fi Host should have IPAddress=%s and Active=true before stale-IP reuse" % (step, wifi_ip))
                                                source_ip_step = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                waitForHostActive(tr181obj, wifi_index, "true", ACTIVE_TIMEOUT_SEC)
                                                source_ip_result, source_host_ip = getTR181Value(source_ip_step, "Device.Hosts.Host.%s.IPAddress" % wifi_index)
                                                source_ip_ok = expectedresult in source_ip_result and source_host_ip.strip() == wifi_ip
                                                source_ip_step.setResultStatus("SUCCESS" if source_ip_ok else "FAILURE")
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                source_active_result, source_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index)
                                                source_baseline_ok = source_ip_ok and expectedresult in source_active_result and source_active.strip().lower() == "true"
                                                tdkTestObj.setResultStatus("SUCCESS" if source_baseline_ok else "FAILURE")
                                                print("ACTUAL RESULT %d: Wi-Fi Host IPAddress=%s, IP read status=%s, Active=%s, Active read status=%s; baseline valid=%s" % (step, source_host_ip, source_ip_result, source_active, source_active_result, source_baseline_ok))
                                                print("[TEST EXECUTION RESULT] : %s" % ("SUCCESS" if source_baseline_ok else "FAILURE"))

                                                step = step + 1
                                                print("\nTEST STEP %d: Bring down the Wi-Fi client interface %s" % (step, wlan_interface))
                                                print("EXPECTED RESULT %d: The Wi-Fi interface should go down" % step)
                                                wdown_status = "NOT RUN: Wi-Fi source baseline verification failed"
                                                if source_baseline_ok:
                                                    wlan_link_down = 1
                                                    wdown_status = bringdownInterface(wlan_interface, "WLAN")
                                                if source_baseline_ok and "FAILURE" not in wdown_status:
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
                                                                print("\nTEST STEP %d: Assign IP address %s to the Ethernet client interface through its connection profile" % (step, wifi_ip))
                                                                print("EXPECTED RESULT %d: The profile should activate and the Ethernet interface IPv4 address should equal %s before Host-table validation" % (step, wifi_ip))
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
                                                                    if activation_status == "0":
                                                                        assigned_ip = getClientInterfaceIPv4(lan_interface)
                                                                if apply_status == "0" and activation_status == "0" and assigned_ip == wifi_ip:
                                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                                    print("ACTUAL RESULT %d: Verified Ethernet interface IP address=%s matches requested stale IP=%s; DHCP cleanup is required" % (step, assigned_ip, wifi_ip))
                                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                                    step = step + 1
                                                                    print("\nTEST STEP %d: Retry source-bound connectivity and poll the Ethernet Host mapping while confirming the Wi-Fi source remains inactive" % step)
                                                                    print("EXPECTED RESULT %d: Within one %d-second window, a ping from %s to %s should succeed in the same observation as a unique Ethernet Host with primary IPAddress=%s and Active=true, and a unique Wi-Fi source Host with Active=false; no-reply ping attempts may retry" % (step, HOST_UPDATE_TIMEOUT_SEC, assigned_ip, gateway, wifi_ip))
                                                                    host_deadline = time.monotonic() + HOST_UPDATE_TIMEOUT_SEC
                                                                    mapping_ready = False
                                                                    reuse_ready = False
                                                                    ping_status = "NOT RUN"
                                                                    while time.monotonic() < host_deadline:
                                                                        ping_output = pingFromClientAddress(
                                                                            assigned_ip, gateway)
                                                                        ping_status = ping_output.partition("\n")[0].strip()
                                                                        print("ACTUAL RESULT %d: Source-bound ping exit status=%s, output=%s" % (step, ping_status, ping_output))
                                                                        eth_index2, eth_matches2 = getHostInstanceByMac(tr181obj, eth_mac)
                                                                        wifi_index2, wifi_matches2 = getHostInstanceByMac(tr181obj, wifi_mac)
                                                                        eth_host_ip = ""
                                                                        eth_active = ""
                                                                        source_active = ""
                                                                        eth_ip_result = "NOT RUN: Ethernet Host was not uniquely identified"
                                                                        eth_active_result = eth_ip_result
                                                                        source_active_result = "NOT RUN: Wi-Fi Host was not uniquely identified"
                                                                        destination_reads_ok = False
                                                                        if eth_matches2 == 1:
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            eth_ip_result, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index2)
                                                                            eth_ip_read_ok = expectedresult in eth_ip_result and isValidIPv4(eth_host_ip.strip())
                                                                            tdkTestObj.setResultStatus("SUCCESS" if eth_ip_read_ok else "FAILURE")
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            eth_active_result, eth_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % eth_index2)
                                                                            eth_active_read_ok = expectedresult in eth_active_result and eth_active.strip().lower() in ("true", "false")
                                                                            tdkTestObj.setResultStatus("SUCCESS" if eth_active_read_ok else "FAILURE")
                                                                            destination_reads_ok = eth_ip_read_ok and eth_active_read_ok
                                                                        if wifi_matches2 == 1:
                                                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                                            source_active_result, source_active = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.Active" % wifi_index2)
                                                                            source_active_read_ok = expectedresult in source_active_result and source_active.strip().lower() in ("true", "false")
                                                                            tdkTestObj.setResultStatus("SUCCESS" if source_active_read_ok else "FAILURE")
                                                                        source_inactive = wifi_matches2 == 1 and expectedresult in source_active_result and source_active.strip().lower() == "false"
                                                                        mapping_ready = (eth_matches2 == 1 and destination_reads_ok
                                                                                         and eth_host_ip.strip() == wifi_ip and eth_active.strip().lower() == "true"
                                                                                         and source_inactive)
                                                                        reuse_ready = mapping_ready and ping_status == "0" and time.monotonic() <= host_deadline
                                                                        print("ACTUAL RESULT %d: Ethernet matching rows=%d, Host row=%s, primary IPAddress=%s (read=%s), Active=%s (read=%s); Wi-Fi matching rows=%d, Host row=%s, Active=%s (read=%s)" % (step, eth_matches2, eth_index2, eth_host_ip, eth_ip_result, eth_active, eth_active_result, wifi_matches2, wifi_index2, source_active, source_active_result))
                                                                        if reuse_ready or ping_status not in ("0", "1") or not source_inactive or eth_matches2 > 1 or (eth_matches2 == 1 and not destination_reads_ok):
                                                                            break
                                                                        remaining = host_deadline - time.monotonic()
                                                                        if remaining <= 0:
                                                                            break
                                                                        time.sleep(min(HOST_POLL_INTERVAL_SEC, remaining))
                                                                    tdkTestObj.setResultStatus("SUCCESS" if reuse_ready else "FAILURE")
                                                                    print("ACTUAL RESULT %d: Stale-IP reuse verified=%s; Host mapping valid=%s, latest source-bound ping exit status=%s. Both connectivity and the expected primary IP=%s/Active states must be confirmed together before the deadline. No DHCP lease-expiry wait or IPv4-subtable fallback is used" % (step, reuse_ready, mapping_ready, ping_status, wifi_ip))
                                                                    print("[TEST EXECUTION RESULT] : %s" % ("SUCCESS" if reuse_ready else "FAILURE"))
                                                                else:
                                                                    tdkTestObj.setResultStatus("FAILURE")
                                                                    print("ACTUAL RESULT %d: Could not establish the stale-IP test configuration. Expected interface IP=%s; actual interface IP=%s; modify output=%s; activation output=%s; DHCP restore required=%s" % (step, wifi_ip, assigned_ip, apply_output, activation_output, bool(reuse_revert)))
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
                                                    print("ACTUAL RESULT %d: Interface status=%s" % (step, wdown_status))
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
            print("\nTEST STEP %d: Restore the Ethernet client connection profile to DHCP" % step)
            print("EXPECTED RESULT %d: The Ethernet client should resume DHCP addressing" % step)
            restore_output = restoreLanConnectionDhcp(lan_interface)
            restore_status = restore_output.partition("\n")[0].strip()
            if restore_status == "0":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: Connection profile restored to DHCP" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Restore command output=%s" % (step, restore_output))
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
