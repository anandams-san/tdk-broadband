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
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")

# IP and Port of box, No need to change,
# This will be replaced with corresponding DUT IP and port while executing script
ip = <ipaddress>
port = <port>
obj_e2e.configureTestCase(ip,port,'TS_ETHLAN_InterfaceEnableInternetPing')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_InterfaceEnableInternetPing')
sysobj.configureTestCase(ip,port,'TS_ETHLAN_InterfaceEnableInternetPing')

# Get the result of connection with test component and DUT
loadmodulestatus = obj_e2e.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()
loadmodulestatus2 = sysobj.getLoadModuleResult()
print("[LIB LOAD STATUS]  :  %s" %loadmodulestatus)
print("[LIB LOAD STATUS]  :  %s" %loadmodulestatus1)
print("[LIB LOAD STATUS]  :  %s" %loadmodulestatus2)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper() and "SUCCESS" in loadmodulestatus2.upper():
    obj_e2e.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    sysobj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"

    # Parse the device configuration file to populate client/config variables (lan_interface, lan_port_number, network_ip, etc.)
    configstatus = parseDeviceConfig(obj_e2e)

    if expectedresult in configstatus:
        print("Parsed the device configuration file successfully")

        paramName_enable = "Device.Ethernet.Interface.%s.Enable" %tdkbE2EUtility.lan_port_number

        # Get the LAN gateway IP 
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

                    # Get and store the initial value of Enable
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
                            # DUT internet ping should succeed
                            cmd = "ping -c 3 " + tdkbE2EUtility.network_ip + " | grep \"packet loss\""
                            step = step + 1
                            print("\nTEST STEP %d : Check the internet ping from the DUT to %s" %(step, tdkbE2EUtility.network_ip))
                            print("EXPECTED RESULT %d : DUT internet ping should succeed with 0%% packet loss" %step)
                            print("Command : %s" %cmd)
                            tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                            actualresult, details = doSysutilExecuteCommand(tdkTestObj, cmd)

                            if expectedresult in actualresult and " 0% packet loss" in details:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d : DUT internet ping succeeded : %s" %(step, details))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # Client internet ping should succeed
                                step = step + 1
                                print("\nTEST STEP %d : Ping %s from the LAN client" %(step, tdkbE2EUtility.network_ip))
                                print("EXPECTED RESULT %d : Client internet ping should succeed" %step)
                                pingstatus = verifyNetworkConnectivity(tdkbE2EUtility.network_ip, "PING", CLIENT_IP, LAN_GATEWAY_IP, "LAN")

                                if expectedresult in pingstatus:
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d : Client internet ping succeeded : %s" %(step, pingstatus))
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    # Set Enable to false and confirm the set is reflected
                                    step = step + 1
                                    print("\nTEST STEP %d : Set %s to false and confirm the set is reflected" %(step, paramName_enable))
                                    print("EXPECTED RESULT %d : Should successfully set %s to false" %(step, paramName_enable))
                                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                    revert_flag = 1
                                    actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "false", "boolean")

                                    if expectedresult in actualresult and details != "":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d : Set operation success. Details : %s" %(step, details))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        sleep(5)
                                        revert_flag = 1

                                        # Client internet ping should fail
                                        step = step + 1
                                        print("\nTEST STEP %d : Ping %s from the LAN client" %(step, tdkbE2EUtility.network_ip))
                                        print("EXPECTED RESULT %d : Client internet ping should fail" %step)
                                        pingstatus = verifyNetworkConnectivity(tdkbE2EUtility.network_ip, "PING", CLIENT_IP, LAN_GATEWAY_IP, "LAN")

                                        if expectedresult not in pingstatus:
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d : Client internet ping failed as expected : %s" %(step, pingstatus))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                            # DUT internet ping should still work
                                            cmd = "ping -c 3 " + tdkbE2EUtility.network_ip + " | grep \"packet loss\""
                                            step = step + 1
                                            print("\nTEST STEP %d : Check that the internet ping from the DUT still works" %step)
                                            print("EXPECTED RESULT %d : DUT internet ping should still succeed with 0%% packet loss" %step)
                                            print("Command : %s" %cmd)
                                            tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                                            actualresult, details = doSysutilExecuteCommand(tdkTestObj, cmd)

                                            if expectedresult in actualresult and "0% packet loss" in details:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d : DUT internet ping succeeded : %s" %(step, details))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d : DUT internet ping did not succeed : %s" %(step, details))
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d : Client internet ping unexpectedly succeeded : %s" %(step, pingstatus))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d : Set operation failed. Details : %s" %(step, details))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d : Client internet ping did not succeed : %s" %(step, pingstatus))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d : DUT internet ping did not succeed : %s" %(step, details))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            print("\nEnable normalization failed, cannot proceed with further steps")

                        # TEST STEP 12 / CLEANUP : Revert Enable to the originally captured initial value, on every exit path
                        if revert_flag == 1:
                            step = step + 1
                            print("\nTEST STEP %d : Revert %s to the value captured in Step 5 (%s)" %(step, paramName_enable, initial_enable))
                            print("EXPECTED RESULT %d : Should successfully restore %s to %s" %(step, paramName_enable, initial_enable))
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                            actualresult, details = setTR181Value(tdkTestObj, paramName_enable, initial_enable, "boolean")

                            if expectedresult in actualresult and details != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d : Restore operation success. Details : %s" %(step, details))
                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                sleep(5)
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d : Restore operation failed. Details : %s" %(step, details))
                                print("[TEST EXECUTION RESULT] : FAILURE")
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
    sysobj.unloadModule("sysutil")
else:
    print("Failed to load module(s)")
    obj_e2e.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    sysobj.setLoadModuleStatus("FAILURE")
