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
from tdkbE2EUtility import parseDeviceConfig, getLanMACAddress, getLanIPAddress
from tdkutility import getTR181Value
from DeviceDiscoveryUtility import getClientInterfaceIPv4, isValidIPv4, pingFromClient, getPrefixLength, getHostInstanceByMac, getDhcpScope, selectClientAddress, getLanConnectionProfileDetails, modifyLanConnectionIPv4, activateLanConnection, restoreLanConnectionDhcp, getLanConnectionSettings, getLanConnectionProfile, getLanDhcpOptions, waitForHostActive

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_WiredStaticClientHostEntry")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_WiredStaticClientHostEntry")

ACTIVE_TIMEOUT_SEC = 300
tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    static_revert = 0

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
                            print("\nTEST STEP %d: Get the active NetworkManager connection profile of the Ethernet client interface %s and save its initial ipv4.never-default setting" % (step, lan_interface))
                            print("EXPECTED RESULT %d: The connection profile name and initial ipv4.never-default setting should be retrieved" % step)
                            profile_output = getLanConnectionProfileDetails(
                                lan_interface, "ipv4.never-default")
                            profile_status, separator, profile_details = profile_output.partition("\n")
                            eth_conn, settings_separator, initial_never_default = profile_details.partition("\n")
                            eth_conn = eth_conn.strip()
                            initial_never_default = initial_never_default.strip()
                            if (profile_status.strip() == "0" and separator and settings_separator
                                    and eth_conn not in ("", "--") and initial_never_default in ("yes", "no")):
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: Connection profile=%s, initial ipv4.never-default=%s" % (step, eth_conn, initial_never_default))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                step = step + 1
                                print("\nTEST STEP %d: Read Device.Hosts.Host IP addresses and select a different static IPv4 address inside the DHCP pool" % step)
                                print("EXPECTED RESULT %d: The selected address should be inside the DHCP pool and differ from the current client IP and every Device.Hosts.Host IPAddress" % step)
                                excluded_ips = [eth_ip]
                                static_ip = ""
                                selection_details = ""
                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                actualresult, host_count = getTR181Value(tdkTestObj, "Device.Hosts.HostNumberOfEntries")
                                host_addresses_ok = expectedresult in actualresult and host_count.strip().isdigit()
                                if host_addresses_ok:
                                    for host_index in range(1, int(host_count) + 1):
                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        actualresult, host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%d.IPAddress" % host_index)
                                        if expectedresult not in actualresult:
                                            host_addresses_ok = False
                                            selection_details = "Unable to retrieve IPAddress for Host row %d: %s" % (host_index, host_ip)
                                            break
                                        if host_ip.strip():
                                            excluded_ips.append(host_ip.strip())
                                else:
                                    selection_details = "Unable to retrieve HostNumberOfEntries: %s" % host_count
                                if host_addresses_ok:
                                    static_ip = selectClientAddress(gateway, mask, pool_min, pool_max, "inside_pool", excluded_ips)
                                    if not static_ip:
                                        selection_details = "No different usable address inside the DHCP pool is available after excluding the current client IP and Host-table addresses; the script will not change the pool or reuse an excluded address"
                                if static_ip != "":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Selected IP address=%s, previous client IP address=%s; excluded addresses=%s" % (step, static_ip, eth_ip, excluded_ips))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    step = step + 1
                                    print("\nTEST STEP %d: Assign IP address %s to the Ethernet client interface through its connection profile" % (step, static_ip))
                                    print("EXPECTED RESULT %d: The Ethernet client should use the assigned IP address without installing a default route through the DUT and reach the DUT from the static IP" % step)
                                    static_revert = 1
                                    apply_output = modifyLanConnectionIPv4(
                                        lan_interface, static_ip, getPrefixLength(mask), gateway, "yes")
                                    apply_status = apply_output.partition("\n")[0].strip()
                                    activation_output = "NOT RUN"
                                    activation_status = ""
                                    if apply_status == "0":
                                        activation_output = activateLanConnection(
                                            lan_interface)
                                        activation_status = activation_output.partition("\n")[0].strip()
                                    time.sleep(60)
                                    assigned_ip = getClientInterfaceIPv4(lan_interface)
                                    static_ping_status = "NOT RUN"
                                    if apply_status == "0" and activation_status == "0" and assigned_ip == static_ip:
                                        static_ping_status = pingFromClient(gateway, static_ip)
                                    if apply_status == "0" and activation_status == "0" and assigned_ip == static_ip and static_ping_status == "SUCCESS":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Ethernet client interface address=%s; DUT reachable from the static IP" % (step, assigned_ip))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        step = step + 1
                                        print("\nTEST STEP %d:  Locate the row whose PhysAddress matches the Ethernet client MAC address" % step)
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
                                            print("EXPECTED RESULT %d: IPAddress should equal the static IP address" % step)
                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                            actualresult, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                            if expectedresult in actualresult and eth_host_ip.strip() == static_ip:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip.strip()))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                step = step + 1
                                                print("\nTEST STEP %d: Get Device.Hosts.Host.%s.AddressSource of the Ethernet client" % (step, eth_index))
                                                print("EXPECTED RESULT %d: AddressSource should be Static or ReservedIP" % step)
                                                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                                actualresult, eth_source = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.AddressSource" % eth_index)
                                                if expectedresult in actualresult and eth_source.strip() in ("Static", "ReservedIP"):
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: AddressSource=%s" % (step, eth_source.strip()))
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
                                                print("ACTUAL RESULT %d: Host IPAddress=%s, expected static client IP=%s; the DUT has not reported the configured static address" % (step, eth_host_ip, static_ip))
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d: Matching Host rows=%d, PhysAddress=%s" % (step, eth_matches, eth_host_mac.strip()))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: Apply output=%s; activation output=%s; interface address=%s; DUT ping from static IP=%s" % (step, apply_output, activation_output, assigned_ip, static_ping_status))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: No address could be selected. Details: %s" % (step, selection_details))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Unable to retrieve an active NetworkManager connection profile and its initial ipv4.never-default setting. Command output: %s" % (step, profile_output))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: LAN gateway IP address=%s subnet mask=%s DHCP pool=%s-%s" % (step, gateway, mask, pool_min, pool_max))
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

        if static_revert == 1:
            step = step + 1
            print("\nTEST STEP %d: Restore the Ethernet client connection profile to DHCP" % step)
            print("EXPECTED RESULT %d: The Ethernet client should resume DHCP addressing, the test address/gateway should be removed and ipv4.never-default should return to %s" % (step, initial_never_default))
            restore_output = restoreLanConnectionDhcp(
                lan_interface, initial_never_default)
            restore_status = restore_output.partition("\n")[0].strip()
            if restore_status == "0":
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: DHCP restoration commands completed; verifying the profile and active DHCP lease next" % step)
                print("[TEST EXECUTION RESULT] : SUCCESS")

                step = step + 1
                print("\nTEST STEP %d: Verify restored DHCP settings, the active Ethernet profile, DHCP lease and DUT connectivity" % step)
                print("EXPECTED RESULT %d: IPv4 method should be auto, manual address/gateway empty, ipv4.never-default=%s, the expected profile active, and a DHCP-assigned IPv4 address should reach the DUT" % (step, initial_never_default))
                settings_output = getLanConnectionSettings(
                    lan_interface, "ipv4.method,ipv4.addresses,ipv4.gateway,ipv4.never-default")
                settings_status, settings_separator, settings_details = settings_output.partition("\n")
                settings_ok = (settings_status.strip() == "0" and settings_separator
                               and [line.strip() for line in settings_details.splitlines()]
                               == ["auto", "", "", initial_never_default])
                active_output = getLanConnectionProfile(lan_interface)
                active_status, active_separator, active_profile = active_output.partition("\n")
                active_ok = active_status.strip() == "0" and active_separator and active_profile.strip() == eth_conn
                restored_ip = ""
                dhcp_output = ""
                lease_ok = False
                ping_status = "NOT RUN"
                if settings_ok and active_ok:
                    for attempt in range(7):
                        restored_ip = getClientInterfaceIPv4(lan_interface)
                        dhcp_output = getLanDhcpOptions(lan_interface)
                        dhcp_status, dhcp_separator, dhcp_details = dhcp_output.partition("\n")
                        lease_ok = (dhcp_status.strip() == "0" and dhcp_separator and isValidIPv4(restored_ip)
                                    and any(option.partition("=")[0].strip() == "ip_address"
                                            and option.partition("=")[2].strip() == restored_ip
                                            for option in dhcp_details.replace("|", "\n").splitlines()))
                        if lease_ok:
                            ping_status = pingFromClient(gateway, lan_interface)
                            break
                        if attempt < 6:
                            time.sleep(10)
                if settings_ok and active_ok and lease_ok and ping_status == "SUCCESS":
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: DHCP verified: profile=%s, IP address=%s, method=auto, manual address/gateway empty, ipv4.never-default=%s; DUT reachable" % (step, eth_conn, restored_ip, initial_never_default))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: DHCP verification failed. Profile settings=%s; active profile=%s; interface IP address=%s; DHCP details=%s; DUT ping=%s" % (step, settings_output, active_output, restored_ip, dhcp_output, ping_status))
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Restore command output=%s" % (step, restore_output))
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