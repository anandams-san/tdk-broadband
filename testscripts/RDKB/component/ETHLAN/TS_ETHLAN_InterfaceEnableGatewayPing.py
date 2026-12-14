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

# use tdklib library, which provides a wrapper for tdk testcase script
import tdklib
from time import sleep
import tdkbE2EUtility
from tdkbE2EUtility import *
from tdkutility import *

# Test components to be used
obj_e2e = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")

# IP and Port of box, No need to change,
# This will be replaced with corresponding DUT IP and port while executing script
ip = <ipaddress>
port = <port>
obj_e2e.configureTestCase(ip,port,'TS_ETHLAN_InterfaceEnableGatewayPing')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_InterfaceEnableGatewayPing')

# Get the result of connection with test component and DUT
loadmodulestatus = obj_e2e.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s" %loadmodulestatus)
print("[LIB LOAD STATUS]  :  %s" %loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj_e2e.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"

    # Parse the device configuration file to populate client/config variables (lan_interface, lan_port_number, etc.)
    configstatus = parseDeviceConfig(obj_e2e)

    if expectedresult in configstatus:
        print("Parsed the device configuration file successfully")

        paramName_enable = "Device.Ethernet.Interface.%s.Enable" %tdkbE2EUtility.lan_port_number

        # TEST STEP 1 : Get the LAN gateway IP 
        param_lanip = "Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress"
        step = 1
        print("\nTEST STEP %d : Get the LAN gateway IP using %s" %(step, param_lanip))
        print("EXPECTED RESULT %d : Should successfully get the LAN gateway IP" %step)
        tdkTestObj, status, curIPAddress = getParameterValue(obj_e2e, param_lanip)

        if expectedresult in status and curIPAddress:
            tdkTestObj.setResultStatus("SUCCESS")
            print("ACTUAL RESULT %d : LAN gateway IP is : %s" %(step, curIPAddress))
            print("[TEST EXECUTION RESULT] : SUCCESS")

            LAN_GATEWAY_IP = curIPAddress

            # TEST STEP 3 : Fetch the LAN client IP
            step = step + 1
            print("\nTEST STEP %d : Get the IP address of the LAN client on %s" %(step, tdkbE2EUtility.lan_interface))
            print("EXPECTED RESULT %d : Should successfully get the LAN client IP address" %step)
            CLIENT_IP = getLanIPAddress(tdkbE2EUtility.lan_interface)

            if CLIENT_IP:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d : LAN client IP is : %s" %(step, CLIENT_IP))
                print("[TEST EXECUTION RESULT] : SUCCESS")

                # TEST STEP 4 : Check CLIENT_IP and LAN_GATEWAY_IP are in the same DHCP range, stop the test if not
                step = step + 1
                print("\nTEST STEP %d : Check whether CLIENT_IP and LAN_GATEWAY_IP are in the same DHCP range" %step)
                print("EXPECTED RESULT %d : CLIENT_IP and LAN_GATEWAY_IP should share the same DHCP range" %step)
                rangestatus = checkIpRange(LAN_GATEWAY_IP, CLIENT_IP)

                if expectedresult in rangestatus:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d : CLIENT_IP %s is in the same DHCP range as LAN_GATEWAY_IP %s" %(step, CLIENT_IP, LAN_GATEWAY_IP))
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    # TEST STEP 5 : Get and store the initial value of Enable
                    step = step + 1
                    print("\nTEST STEP %d : Get and store the initial value of %s" %(step, paramName_enable))
                    print("EXPECTED RESULT %d : Should successfully get the initial value of %s" %(step, paramName_enable))
                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                    actualresult, initial_enable = getTR181Value(tdkTestObj, paramName_enable)

                    if expectedresult in actualresult and initial_enable != "":
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d : Initial Enable value is : %s" %(step, initial_enable))
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        proceed_flag = 0
                        revert_flag = 0

                        # Enable is already true; no Set action needed
                        if initial_enable == "true":
                            print("\n%s is already true, no SET operation required, proceeding directly" %paramName_enable)
                            proceed_flag = 1
                        else:
                            print("\n%s is false, set it to true" %paramName_enable)
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                            actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "true", "boolean")

                            if expectedresult in actualresult and details != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("Set operation success. Details : %s" %details)
                                # Settle time before Enable is relied upon by the next step
                                sleep(5)
                                proceed_flag = 1
                                revert_flag = 1
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("Set operation failed. Details : %s" %details)

                        if proceed_flag == 1:
                            # TEST STEP 7 : Ping the gateway 
                            # Route add/del is handled inside ping_to_network(); ping runs from the LAN client.
                            step = step + 1
                            print("\nTEST STEP %d : Ping the LAN gateway %s from the LAN client while Enable is true" %(step, LAN_GATEWAY_IP))
                            print("EXPECTED RESULT %d : Gateway ping should succeed" %step)
                            pingstatus = verifyNetworkConnectivity(LAN_GATEWAY_IP, "PING", CLIENT_IP, LAN_GATEWAY_IP, "LAN")

                            if expectedresult in pingstatus:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d : Gateway ping succeeded : %s" %(step, pingstatus))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # TEST STEP 8 : Set Enable to false and confirm the set is reflected
                                step = step + 1
                                print("\nTEST STEP %d : Set %s to false" %(step, paramName_enable))
                                print("EXPECTED RESULT %d : Should successfully set %s to false" %(step, paramName_enable))
                                tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                revert_flag = 1
                                actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "false", "boolean")

                                if expectedresult in actualresult and details != "":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d : Set operation success. Details : %s" %(step, details))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                    sleep(5)

                                    # TEST STEP 10 : Ping the gateway, expect it to fail 
                                    step = step + 1
                                    print("\nTEST STEP %d : Ping the LAN gateway %s from the LAN client while Enable is false" %(step, LAN_GATEWAY_IP))
                                    print("EXPECTED RESULT %d : Gateway ping should fail" %step)
                                    pingstatus = verifyNetworkConnectivity(LAN_GATEWAY_IP, "PING", CLIENT_IP, LAN_GATEWAY_IP, "LAN")

                                    if expectedresult not in pingstatus:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d : Gateway ping failed as expected : %s" %(step, pingstatus))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        # TEST STEP 11 : Set Enable back to true and confirm the set is reflected
                                        step = step + 1
                                        print("\nTEST STEP %d : Set %s back to true" %(step, paramName_enable))
                                        print("EXPECTED RESULT %d : Should successfully set %s to true" %(step, paramName_enable))
                                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                        actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "true", "boolean")

                                        if expectedresult in actualresult and details != "":
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d : Set operation success. Details : %s" %(step, details))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                            # Settle time before the LAN client is checked post re-enable
                                            sleep(10)
                                            # TEST STEP 13 : After re-enabling the interface, verify the connected
                                            # LAN client still obtains an IP address (DHCP still works post re-enable)
                                            step = step + 1
                                            print("\nTEST STEP %d : Verify the LAN client still gets an IP address on %s after re-enabling %s" %(step, tdkbE2EUtility.lan_interface, paramName_enable))
                                            print("EXPECTED RESULT %d : LAN client should successfully obtain an IP address" %step)
                                            clientIpAfterEnable = getLanIPAddress(tdkbE2EUtility.lan_interface)

                                            if clientIpAfterEnable:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d : LAN client IP after re-enable is : %s" %(step, clientIpAfterEnable))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                # TEST STEP 14 : Ping the gateway 
                                                step = step + 1
                                                print("\nTEST STEP %d : Ping the LAN gateway %s from the LAN client while Enable is true" %(step, LAN_GATEWAY_IP))
                                                print("EXPECTED RESULT %d : Gateway ping should succeed" %step)
                                                pingstatus = verifyNetworkConnectivity(LAN_GATEWAY_IP, "PING", clientIpAfterEnable, LAN_GATEWAY_IP, "LAN")

                                                if expectedresult in pingstatus:
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d : Gateway ping succeeded : %s" %(step, pingstatus))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d : Gateway ping did not succeed : %s" %(step, pingstatus))
                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d : LAN client did not get an IP address after re-enable" %step)
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d : Set operation failed. Details : %s" %(step, details))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d : Gateway ping unexpectedly succeeded : %s" %(step, pingstatus))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d : Set operation failed. Details : %s" %(step, details))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d : Gateway ping did not succeed : %s" %(step, pingstatus))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            print("\nEnable normalization failed, cannot proceed with further steps")

                        # CLEANUP : Restore Enable to the originally captured initial value on every exit path
                        if revert_flag == 1:
                            print("\nCLEANUP : Restore %s to the originally captured value %s" %(paramName_enable, initial_enable))
                            print("EXPECTED CLEANUP RESULT : Should successfully restore %s to %s" %(paramName_enable, initial_enable))
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                            actualresult, details = setTR181Value(tdkTestObj, paramName_enable, initial_enable, "boolean")

                            if expectedresult in actualresult and details != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL CLEANUP RESULT : Restore operation success. Details : %s" %details)
                                print("[CLEANUP EXECUTION RESULT] : SUCCESS")
                                sleep(5)
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL CLEANUP RESULT : Restore operation failed. Details : %s" %details)
                                print("[CLEANUP EXECUTION RESULT] : FAILURE")
                        else:
                            print("\nNo revert required, %s is already at its originally captured value" %paramName_enable)
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d : Initial Enable value is : %s" %(step, initial_enable))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d : CLIENT_IP %s is NOT in the same DHCP range as LAN_GATEWAY_IP %s" %(step, CLIENT_IP, LAN_GATEWAY_IP))
                    print("[TEST EXECUTION RESULT] : FAILURE")
                    print("Stopping the test as CLIENT_IP and LAN_GATEWAY_IP are not in the same DHCP range")
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d : LAN client IP is : %s" %(step, CLIENT_IP))
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d : LAN gateway IP is : %s" %(step, curIPAddress))
            print("[TEST EXECUTION RESULT] : FAILURE")
    else:
        obj_e2e.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")

    # Unload all loaded modules
    obj_e2e.unloadModule("tdkb_e2e")
    tr181obj.unloadModule("tdkbtr181")
else:
    print("Failed to load module(s)")
    obj_e2e.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
