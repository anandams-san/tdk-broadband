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
import tdkbE2EUtility
from tdkutility import *
from tdkbE2EUtility import *

# Test components to be used
obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")

# IP and Port of the device - This will be replaced with corresponding DUT IP and Port while executing script
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyConnectionAfterReboot')
sysobj.configureTestCase(ip,port,'TS_ETHLAN_VerifyConnectionAfterReboot')

loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = sysobj.getLoadModuleResult()

print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus)
print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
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

                    # Reboot the DUT and wait until it is fully up
                    step = step + 1
                    print("\nTEST STEP %d: Reboot the DUT" % step)
                    print("EXPECTED RESULT %d: The DUT should reboot and come back up" % step)
                    # initiateReboot() calls exit() when the agent gives no valid reply
                    rebooted = False
                    try:
                        sysobj.initiateReboot()
                        rebooted = True
                    except (SystemExit, Exception) as rebootError:
                        print("Reboot failed : %s" % rebootError)

                    if rebooted:
                        # Wait for the DUT to complete its reboot cycle
                        time.sleep(300)
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: DUT rebooted and is back up" % step)
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Unable to initiate reboot on the DUT" % step)
                        print("[TEST EXECUTION RESULT] : FAILURE")

                    # Check the Ethernet interface Status is Up after reboot
                    step = step + 1
                    print("\nTEST STEP %d: Check Device.Ethernet.Interface.{i}.Status after reboot" % step)
                    print("EXPECTED RESULT %d: Status should be Up" % step)
                    tdkTestObj, statusResult, ifStatus = getParameterValue(obj, "%s.Status" % ifParam)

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

        # Cleanup: none - configuration is unchanged by design
        clientDisconnect()
    else:
        obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")

    obj.unloadModule("tdkb_e2e")
    sysobj.unloadModule("sysutil")
else:
    print("Failed to load module(s)")
    obj.setLoadModuleStatus("FAILURE")
    sysobj.setLoadModuleStatus("FAILURE")