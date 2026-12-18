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
from DeviceDiscoveryUtility import getClientInterfaceIPv4, isValidIPv4, getPrefixLength, getHostInstanceByMac, getDhcpScope, selectClientAddress, getLanConnectionProfile, modifyLanConnectionIPv4, activateLanConnection, restoreLanConnectionDhcp, pingFromClient

# Test component to be tested
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
e2eobj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")

ip = <ipaddress>
port = <port>
tr181obj.configureTestCase(ip,port, "TS_DeviceDiscovery_WiredOutOfSubnetIP_NotInHostEntry")
e2eobj.configureTestCase(ip,port, "TS_DeviceDiscovery_WiredOutOfSubnetIP_NotInHostEntry")


tr181_status = tr181obj.getLoadModuleResult()
e2e_status = e2eobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s %s" % (tr181_status, e2e_status))

if "SUCCESS" in tr181_status.upper() and "SUCCESS" in e2e_status.upper():
    tr181obj.setLoadModuleStatus("SUCCESS")
    e2eobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    invalid_revert = 0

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
                                print("\nTEST STEP %d: Select an IPv4 address outside the DUT subnet" % step)
                                print("EXPECTED RESULT %d: An address should be selected" % step)
                                invalid_ip = selectClientAddress(gateway, mask, pool_min, pool_max, "outside_subnet", [eth_ip])
                                if invalid_ip != "":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Selected IP address=%s" % (step, invalid_ip))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    step = step + 1
                                    print("\nTEST STEP %d: Attempt to assign IP address %s to the Ethernet client interface through its connection profile" % (step, invalid_ip))
                                    print("EXPECTED RESULT %d: The Ethernet interface should retain out-of-subnet IP address %s" % (step, invalid_ip))
                                    apply_output = modifyLanConnectionIPv4(
                                        lan_interface, invalid_ip, getPrefixLength(mask), gateway)
                                    apply_status = apply_output.partition("\n")[0].strip()
                                    activation_output = "NOT RUN"
                                    activation_status = ""
                                    assigned_ip = ""
                                    if apply_status == "0":
                                        invalid_revert = 1
                                        activation_output = activateLanConnection(
                                            lan_interface)
                                        activation_status = activation_output.partition("\n")[0].strip()
                                        time.sleep(60)
                                        if activation_status == "0":
                                            assigned_ip = getClientInterfaceIPv4(lan_interface)
                                    if apply_status == "0" and activation_status == "0" and assigned_ip == invalid_ip:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Ethernet interface retains out-of-subnet IP address=%s" % (step, assigned_ip))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        step = step + 1
                                        print("\nTEST STEP %d: Ping the LAN gateway from the Ethernet interface with out-of-subnet IP address %s" % (step, assigned_ip))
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
                                        print("\nTEST STEP %d: Locate the Device.Hosts.Host row whose PhysAddress matches the Ethernet client MAC address" % step)
                                        print("EXPECTED RESULT %d: Exactly one Host row should match the MAC address" % step)
                                        time.sleep(30)
                                        eth_index, eth_matches = getHostInstanceByMac(tr181obj, eth_mac)
                                        tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                        actualresult, eth_host_mac = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.PhysAddress" % eth_index)
                                        if eth_matches == 1 and expectedresult in actualresult and eth_host_mac.strip().upper() == eth_mac.upper():
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: Device.Hosts.Host.%s.PhysAddress=%s" % (step, eth_index, eth_host_mac.strip()))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                            step = step + 1
                                            print("\nTEST STEP %d: Get Device.Hosts.Host.%s.IPAddress of the Ethernet client" % (step, eth_index))
                                            print("EXPECTED RESULT %d: IPAddress should not be the out-of-subnet address" % step)
                                            tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
                                            actualresult, eth_host_ip = getTR181Value(tdkTestObj, "Device.Hosts.Host.%s.IPAddress" % eth_index)
                                            if expectedresult in actualresult and eth_host_ip.strip() != invalid_ip:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: IPAddress=%s" % (step, eth_host_ip.strip()))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")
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
                                        print("ACTUAL RESULT %d: Could not establish the out-of-subnet test configuration. Expected interface IP=%s; actual interface IP=%s; modify output=%s; activation output=%s; DHCP restore required=%s" % (step, invalid_ip, assigned_ip, apply_output, activation_output, bool(invalid_revert)))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: No address could be selected" % step)
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Unable to retrieve a valid connection profile. Command output=%s" % (step, profile_output))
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

        if invalid_revert == 1:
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