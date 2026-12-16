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
obj_e2e.configureTestCase(ip,port,'TS_ETHLAN_LastChangeEnableToggle')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_LastChangeEnableToggle')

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
        paramName_status = "Device.Ethernet.Interface.%s.Status" %tdkbE2EUtility.lan_port_number
        paramName_lastchange = "Device.Ethernet.Interface.%s.LastChange" %tdkbE2EUtility.lan_port_number

        # Get the LAN gateway IP and store the value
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

            # Fetch the LAN client IP
            step = step + 1
            print("\nTEST STEP %d : Get the IP address of the LAN client on %s" %(step, tdkbE2EUtility.lan_interface))
            print("EXPECTED RESULT %d : Should successfully get the LAN client IP address" %step)
            CLIENT_IP = getLanIPAddress(tdkbE2EUtility.lan_interface)
            if CLIENT_IP:
                tdkTestObj.setResultStatus("SUCCESS")
                print("ACTUAL RESULT %d : LAN client IP is : %s" %(step, CLIENT_IP))
                print("[TEST EXECUTION RESULT] : SUCCESS")

                # Check CLIENT_IP and LAN_GATEWAY_IP are in the same DHCP range, stop the test if not
                step = step + 1
                print("\nTEST STEP %d : Check whether CLIENT_IP and LAN_GATEWAY_IP are in the same DHCP range" %step)
                print("EXPECTED RESULT %d : CLIENT_IP and LAN_GATEWAY_IP should share the same DHCP range" %step)
                rangestatus = checkIpRange(LAN_GATEWAY_IP, CLIENT_IP)
                if expectedresult in rangestatus:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d : CLIENT_IP %s is in the same DHCP range as LAN_GATEWAY_IP %s" %(step, CLIENT_IP, LAN_GATEWAY_IP))
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    # Get the initial value of LastChange and note it as A
                    step = step + 1
                    print("\nTEST STEP %d : Get the initial value of %s and note it as A" %(step, paramName_lastchange))
                    print("EXPECTED RESULT %d : Should successfully get the initial value of %s" %(step, paramName_lastchange))
                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                    actualresult, lastchange_a = getTR181Value(tdkTestObj, paramName_lastchange)
                    if expectedresult in actualresult and lastchange_a != "":
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d : LastChange value A is : %s" %(step, lastchange_a))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                        # Wait before re-reading LastChange to allow a distinguishable delta
                        print("\nWaiting for 60s")
                        sleep(60)

                        # Get LastChange again and confirm the value B is greater than A
                        step = step + 1
                        print("\nTEST STEP %d : Get %s again and confirm the value B is greater than A" %(step, paramName_lastchange))
                        print("EXPECTED RESULT %d : LastChange value B should be greater than A (%s)" %(step, lastchange_a))
                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                        actualresult, lastchange_b = getTR181Value(tdkTestObj, paramName_lastchange)
                        if expectedresult in actualresult and lastchange_b != "" and int(lastchange_b) > int(lastchange_a):
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d : LastChange value B is : %s" %(step, lastchange_b))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            # Check Enable; if true continue, if false set it to true first
                            step = step + 1
                            print("\nTEST STEP %d : Check %s" %(step, paramName_enable))
                            print("EXPECTED RESULT %d : If false, %s should be set to true" %(step, paramName_enable))
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                            actualresult, initial_enable = getTR181Value(tdkTestObj, paramName_enable)
                            proceed_flag = 0
                            if expectedresult in actualresult and initial_enable != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d : Current Enable value is : %s" %(step, initial_enable))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                if initial_enable == "true":
                                    print("%s is already true, no SET operation required" %paramName_enable)
                                    proceed_flag = 1
                                else:
                                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                    actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "true", "boolean")

                                    if expectedresult in actualresult and details != "":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("Set operation success. Details : %s" %details)
                                        # Settle time before Enable/LastChange state is read back
                                        sleep(5)
                                        proceed_flag = 1
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("Set operation failed. Details : %s" %details)
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d : Current Enable value is : %s" %(step, initial_enable))
                                print("[TEST EXECUTION RESULT] : FAILURE")

                            if proceed_flag == 1:
                                # Toggle Enable to false and then to true
                                step = step + 1
                                print("\nTEST STEP %d : Toggle %s to false and then to true" %(step, paramName_enable))
                                print("EXPECTED RESULT %d : Both set operations should succeed" %step)
                                tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "false", "boolean")

                                if expectedresult in actualresult and details != "":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("Set to false success. Details : %s" %details)
                                    sleep(5)

                                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                    actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "true", "boolean")

                                    if expectedresult in actualresult and details != "":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d : Set back to true success. Details : %s" %(step, details))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        sleep(5)

                                        # Get LastChange, confirm it is a smaller numeric value than B
                                        step = step + 1
                                        print("\nTEST STEP %d : Get %s and confirm it is less than B (%s)" %(step, paramName_lastchange, lastchange_b))
                                        print("EXPECTED RESULT %d : LastChange should be a numeric value less than B, no fixed threshold" %step)
                                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                        actualresult, lastchange_c = getTR181Value(tdkTestObj, paramName_lastchange)

                                        if expectedresult in actualresult and lastchange_c != "" and int(lastchange_c) < int(lastchange_b):
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d : LastChange value is : %s" %(step, lastchange_c))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")
                                            print("\nWaiting for 60s")
                                            sleep(60)

                                            # Get LastChange, confirm greater than Previous step's value
                                            step = step + 1
                                            print("\nTEST STEP %d : Get %s and confirm it is greater than Step 8 value (%s)" %(step, paramName_lastchange, lastchange_c))
                                            print("EXPECTED RESULT %d : LastChange should be a numeric value greater than the Previous step" %step)
                                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                            actualresult, lastchange_d = getTR181Value(tdkTestObj, paramName_lastchange)

                                            if expectedresult in actualresult and lastchange_d != "" and int(lastchange_d) > int(lastchange_c):
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d : LastChange value is : %s" %(step, lastchange_d))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                # Gateway ping should succeed after the LastChange reset
                                                step = step + 1
                                                print("\nTEST STEP %d : Ping the LAN gateway %s from the LAN client" %(step, LAN_GATEWAY_IP))
                                                print("EXPECTED RESULT %d : Gateway ping should succeed" %step)
                                                pingstatus = verifyNetworkConnectivity(LAN_GATEWAY_IP,"PING",CLIENT_IP,LAN_GATEWAY_IP,"LAN")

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
                                                print("ACTUAL RESULT %d : LastChange value is : %s" %(step, lastchange_d))
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d : LastChange value is : %s" %(step, lastchange_c))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d : Set back to true failed. Details : %s" %(step, details))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d : Set to false failed. Details : %s" %(step, details))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                print("\nEnable precondition could not be established, cannot proceed with further steps")

                            # CLEANUP : Post Condition requires Enable=true and Status=Up on every exit path
                            print("\nCLEANUP : Ensure %s is true" %paramName_enable)
                            print("EXPECTED CLEANUP RESULT : %s should be true" %paramName_enable)
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                            actualresult, final_enable = getTR181Value(tdkTestObj, paramName_enable)

                            if expectedresult in actualresult and final_enable == "true":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL CLEANUP RESULT : Current Enable value is : %s" %final_enable)
                                print("[CLEANUP EXECUTION RESULT] : SUCCESS")
                            else:
                                print("ACTUAL CLEANUP RESULT : Current Enable value is : %s, restoring to true" %final_enable)
                                tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "true", "boolean")

                                if expectedresult in actualresult and details != "":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("Restore operation success. Details : %s" %details)
                                    print("[CLEANUP EXECUTION RESULT] : SUCCESS")
                                    sleep(5)
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("Restore operation failed. Details : %s" %details)
                                    print("[CLEANUP EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d : LastChange value B is : %s" %(step, lastchange_b))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d : LastChange value A is : %s" %(step, lastchange_a))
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