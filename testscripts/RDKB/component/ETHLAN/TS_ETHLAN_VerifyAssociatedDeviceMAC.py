##########################################################################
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
from tdkutility import *
import tdkbE2EUtility
from tdkbE2EUtility import *

# Test components to be used
obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")

# IP and Port of the device - This will be replaced with corresponding DUT IP and Port while executing script
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyAssociatedDeviceMAC')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyAssociatedDeviceMAC')

# Get the result of connection between test component and DUT
loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()

print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus)
print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"

    # Parse the device configuration file
    status = parseDeviceConfig(obj)
    if expectedresult in status:
        print("Parsed the device configuration file successfully")

        step = 1
        # Get the LAN gateway IP from the DUT
        print("\nTEST STEP %d: Get the LAN gateway IP from the DUT" % step)
        print("EXPECTED RESULT %d: Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress should be retrieved" % step)
        param = "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress"
        tdkTestObj, status, lanGatewayIp = getParameterValue(obj, param)

        if expectedresult in status and lanGatewayIp:
            tdkTestObj.setResultStatus("SUCCESS")
            print("ACTUAL RESULT %d: LAN gateway IP is %s" % (step, lanGatewayIp))
            print("[TEST EXECUTION RESULT] : SUCCESS")

            # Connect to the LAN client and fetch the client IP
            step = step + 1
            print("\nTEST STEP %d: Connect to the LAN client and get its IP address" % step)
            print("EXPECTED RESULT %d: LAN client IP address should be retrieved" % step)
            clientIp = getLanIPAddress(tdkbE2EUtility.lan_interface)

            if clientIp and "Failed" not in clientIp:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d: LAN client IP is %s" % (step, clientIp))
                print("[TEST EXECUTION RESULT] : SUCCESS")

                if True:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: LAN client IP is %s" % (step, clientIp))
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    # Validate the LAN client IP is in the same DHCP range as the gateway
                    step = step + 1
                    print("\nTEST STEP %d: Check whether the LAN client IP is in the same DHCP range as the gateway" % step)
                    print("EXPECTED RESULT %d: LAN client IP should be in the same DHCP range as %s" % (step, lanGatewayIp))
                    status = checkIpRange(lanGatewayIp, clientIp)

                    if expectedresult in status:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: LAN client IP is in the same DHCP range" % step)
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        # Check the Ethernet interface Status is Up
                        step = step + 1
                        print("\nTEST STEP %d: Check Device.Ethernet.Interface.{i}.Status" % step)
                        print("EXPECTED RESULT %d: Status should be Up" % step)
                        param = "Device.Ethernet.Interface.%s.Status" % tdkbE2EUtility.lan_port_number
                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                        actualresult, ifStatus = getTR181Value(tdkTestObj, param)

                        if expectedresult in actualresult and ifStatus == "Up":
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Status is %s" % (step, ifStatus))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            # Fetch the LAN client MAC address
                            step = step + 1
                            print("\nTEST STEP %d: Get the LAN client MAC address" % step)
                            print("EXPECTED RESULT %d: LAN client MAC address should be retrieved" % step)
                            clientMac = getLanMACAddress(tdkbE2EUtility.lan_interface)

                            if clientMac:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: LAN client MAC is %s" % (step, clientMac))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # Gateway ping from the LAN client
                                step = step + 1
                                print("\nTEST STEP %d: Ping the LAN gateway %s from the LAN client" % (step, lanGatewayIp))
                                print("EXPECTED RESULT %d: Gateway ping should succeed" % step)
                                status = verifyNetworkConnectivity(lanGatewayIp, "PING", clientIp, lanGatewayIp, "LAN")

                                if expectedresult in status:
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Gateway ping succeeded" % step)
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    # Get the number of entries in the AssociatedDevice table
                                    step = step + 1
                                    print("\nTEST STEP %d: Get Device.Ethernet.Interface.{i}.X_RDKCENTRAL-COM_AssociatedDeviceNumberOfEntries" % step)
                                    print("EXPECTED RESULT %d: Number of associated device entries should be retrieved" % step)
                                    numEntriesParam = "Device.Ethernet.Interface.%s.X_RDKCENTRAL-COM_AssociatedDeviceNumberOfEntries" % tdkbE2EUtility.lan_port_number
                                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                    numEntriesResult, numEntries = getTR181Value(tdkTestObj, numEntriesParam)

                                    if expectedresult in numEntriesResult and numEntries and int(numEntries) > 0:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Number of associated device entries is %s" % (step, numEntries))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        maxInstances = int(numEntries)
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: Failed to retrieve a valid associated device count : %s" % (step, numEntries))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                        maxInstances = 0

                                    # Loop through the AssociatedDevice table and look for a MAC match
                                    step = step + 1
                                    print("\nTEST STEP %d: Loop through Device.Ethernet.Interface.{i}.X_RDKCENTRAL-COM_AssociatedDevice. table instances" % step)
                                    print("EXPECTED RESULT %d: An associated device entry with MAC %s should be found" % (step, clientMac))
                                    macFound = False
                                    instance = 1
                                    while instance <= maxInstances:
                                        assocParam = "Device.Ethernet.Interface.%s.X_RDKCENTRAL-COM_AssociatedDevice.%d.MACAddress" % (tdkbE2EUtility.lan_port_number, instance)
                                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                        assocResult, assocMac = getTR181Value(tdkTestObj, assocParam)

                                        if expectedresult not in assocResult or not assocMac:
                                            break
                                        if assocMac.strip().lower() == clientMac.strip().lower():
                                            macFound = True
                                            break
                                        instance = instance + 1

                                    if macFound:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Associated device instance %d MAC %s matches the client MAC" % (step, instance, clientMac))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: No associated device entry matched the client MAC %s" % (step, clientMac))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Gateway ping failed : %s" % (step, status))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Failed to retrieve LAN client MAC address : %s" % (step, clientMac))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Status is %s" % (step, ifStatus))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: LAN client IP is not in the same DHCP range" % step)
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Failed to retrieve LAN client IP address : %s" % (step, clientIp))
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Failed to connect to LAN client : %s" % (step, status))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: Failed to retrieve LAN gateway IP : %s" % (step, lanGatewayIp))
            print("[TEST EXECUTION RESULT] : FAILURE")

        # Cleanup: disconnect the LAN client. No DUT state was changed.
        clientDisconnect()
    else:
        obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")

    # Unload all loaded modules
    obj.unloadModule("tdkb_e2e")
    tr181obj.unloadModule("tdkbtr181")
else:
    print("Failed to load module(s)")
    obj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")