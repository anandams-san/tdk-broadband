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
from time import sleep
from tdkutility import *
import tdkbE2EUtility
from tdkbE2EUtility import *

# Test components to be used
obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")

# IP and Port of the device - This will be replaced with corresponding DUT IP and Port while executing script
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyConnectionAfterFactoryReset')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyConnectionAfterFactoryReset')
sysobj.configureTestCase(ip,port,'TS_ETHLAN_VerifyConnectionAfterFactoryReset')

loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()
loadmodulestatus2 = sysobj.getLoadModuleResult()

print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus)
print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus1)
print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus2)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper() and "SUCCESS" in loadmodulestatus2.upper():
    obj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    sysobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"

    # Parse the device configuration file
    status = parseDeviceConfig(obj)
    if expectedresult in status:
        print("Parsed the device configuration file successfully")
        ifParam = "Device.Ethernet.Interface.%s" % tdkbE2EUtility.lan_port_number

        step = 1
        # Get the LAN gateway IP from the DUT
        print("\nTEST STEP %d: Get the LAN gateway IP from the DUT" % step)
        print("EXPECTED RESULT %d: LAN gateway IP should be retrieved" % step)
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

                # Validate the LAN client IP is in the same DHCP range as the gateway
                step = step + 1
                print("\nTEST STEP %d: Check whether the LAN client IP is in the same DHCP range as the gateway" % step)
                print("EXPECTED RESULT %d: LAN client IP should be in the same DHCP range as %s" % (step, lanGatewayIp))
                status = checkIpRange(lanGatewayIp, clientIp)

                if expectedresult in status:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: LAN client IP is in the same DHCP range" % step)
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    # Factory Reset the device
                    step = step + 1
                    print("\nTEST STEP %d: Initiate Factory Reset on the DUT" % step)
                    print("EXPECTED RESULT %d: Factory Reset should be triggered successfully" % step)
                    sysobj.saveCurrentState()
                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_SetOnly')
                    actualresult, details = setTR181Value(tdkTestObj, "Device.X_CISCO_COM_DeviceControl.FactoryReset", "Router,Wifi,VoIP,Dect,MoCA", "string")

                    if expectedresult in actualresult:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: Factory Reset triggered successfully. Details : %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        # Restore the device state saved before Factory Reset and wait for the DUT to come back up
                        sysobj.restorePreviousStateAfterReboot()
                        sleep(300)

                        # Re-read the LAN gateway IP after Factory Reset in case the DUT came back up
                        # on a different LAN subnet than before the reset
                        step = step + 1
                        print("\nTEST STEP %d: Re-read the LAN gateway IP after Factory Reset" % step)
                        print("EXPECTED RESULT %d: LAN gateway IP should be retrieved" % step)
                        tdkTestObj, gwResult, lanGatewayIp = getParameterValue(obj, param)

                        if expectedresult in gwResult and lanGatewayIp:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: LAN gateway IP after Factory Reset is %s" % (step, lanGatewayIp))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            # Renew/retrieve the LAN client IP in the (possibly new) subnet
                            step = step + 1
                            print("\nTEST STEP %d: Renew the LAN client IP address after Factory Reset" % step)
                            print("EXPECTED RESULT %d: LAN client IP address should be retrieved" % step)
                            clientIp = getLanIPAddress(tdkbE2EUtility.lan_interface)

                            if clientIp and "Failed" not in clientIp:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: LAN client IP after Factory Reset is %s" % (step, clientIp))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # Check the Ethernet interface Status is Up after Factory Reset
                                step = step + 1
                                print("\nTEST STEP %d: Check Device.Ethernet.Interface.{i}.Status after Factory Reset" % step)
                                print("EXPECTED RESULT %d: Status should be Up" % step)
                                tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                statusResult, ifStatus = getTR181Value(tdkTestObj, "%s.Status" % ifParam)

                                if expectedresult in statusResult and ifStatus == "Up":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Status is %s" % (step, ifStatus))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    # Gateway ping should succeed (binary ping_to_network result only; no packet-loss percentage is parsed/verified here)
                                    step = step + 1
                                    print("\nTEST STEP %d: Ping the LAN gateway %s from the LAN client" % (step, lanGatewayIp))
                                    print("EXPECTED RESULT %d: Gateway ping should succeed" % step)
                                    status = verifyNetworkConnectivity(lanGatewayIp, "PING", clientIp, lanGatewayIp, "LAN")

                                    if expectedresult in status:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Gateway ping succeeded" % step)
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        # Internet ping should succeed (binary ping_to_network result only; no packet-loss percentage is parsed/verified here)
                                        step = step + 1
                                        print("\nTEST STEP %d: Ping an internet host from the LAN client" % step)
                                        print("EXPECTED RESULT %d: Internet ping should succeed" % step)
                                        status = verifyNetworkConnectivity(tdkbE2EUtility.network_ip, "PING", clientIp, lanGatewayIp, "LAN")

                                        if expectedresult in status:
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: Internet ping succeeded" % step)
                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d: Internet ping failed : %s" % (step, status))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: Gateway ping failed : %s" % (step, status))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Status is %s" % (step, ifStatus))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Failed to renew LAN client IP after Factory Reset : %s" % (step, clientIp))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Failed to re-read LAN gateway IP after Factory Reset : %s" % (step, lanGatewayIp))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Factory Reset failed to trigger. Details : %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: LAN client IP is not in the same DHCP range" % step)
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: Failed to connect to LAN client or get its IP : %s / %s" % (step, status, clientIp))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: Failed to retrieve LAN gateway IP : %s" % (step, lanGatewayIp))
            print("[TEST EXECUTION RESULT] : FAILURE")

        # Cleanup: none - the DUT is expected to remain at factory defaults per Post Condition
        clientDisconnect()
    else:
        obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")

    obj.unloadModule("tdkb_e2e")
    tr181obj.unloadModule("tdkbtr181")
    sysobj.unloadModule("sysutil")
else:
    print("Failed to load module(s)")
    obj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    sysobj.setLoadModuleStatus("FAILURE")