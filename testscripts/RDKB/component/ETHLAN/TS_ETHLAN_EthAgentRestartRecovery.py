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
obj_e2e.configureTestCase(ip,port,'TS_ETHLAN_EthAgentRestartRecovery')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_EthAgentRestartRecovery')
sysobj.configureTestCase(ip,port,'TS_ETHLAN_EthAgentRestartRecovery')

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

    # Parse the device configuration file to populate client/config variables (lan_interface, lan_port_number, etc.)
    configstatus = parseDeviceConfig(obj_e2e)
    if expectedresult in configstatus:
        print("Parsed the device configuration file successfully")
        paramName_enable = "Device.Ethernet.Interface.%s.Enable" %tdkbE2EUtility.lan_port_number
        paramName_status = "Device.Ethernet.Interface.%s.Status" %tdkbE2EUtility.lan_port_number

        # Get the LAN gateway IP  and store the value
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

                    # Check Enable; if not true, set it to true. This already implements the
                    # Common Enable-normalization pattern, so no separate normalization step is added before it.
                    step = step + 1
                    print("\nTEST STEP %d : Check %s" %(step, paramName_enable))
                    print("EXPECTED RESULT %d : If not true, %s should be set to true" %(step, paramName_enable))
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
                            # Set Enable to true (this stub cross-checks with a read-back Get internally)
                            actualresult, details = setTR181Value(tdkTestObj, paramName_enable, "true", "boolean")
                            if expectedresult in actualresult and details != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("Set operation success. Details : %s" %details)
                                # Settle time before dependent state is read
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
                        # Check Status is Up
                        step = step + 1
                        print("\nTEST STEP %d : Check %s" %(step, paramName_status))
                        print("EXPECTED RESULT %d : %s should be Up" %(step, paramName_status))
                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                        actualresult, curr_status = getTR181Value(tdkTestObj, paramName_status)

                        if expectedresult in actualresult and curr_status == "Up":
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d : Current Status is : %s" %(step, curr_status))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            # Gateway ping should succeed
                            # Route add/del for the ping is handled inside ping_to_network(); ping runs from the LAN client.
                            step = step + 1
                            print("\nTEST STEP %d : Ping the LAN gateway %s from the LAN client" %(step, LAN_GATEWAY_IP))
                            print("EXPECTED RESULT %d : Gateway ping should succeed" %step)
                            pingstatus = verifyNetworkConnectivity(LAN_GATEWAY_IP, "PING", CLIENT_IP, LAN_GATEWAY_IP, "LAN")

                            if expectedresult in pingstatus:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d : Gateway ping succeeded : %s" %(step, pingstatus))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # Restart the Ethernet agent and confirm there is no error
                                cmd = "systemctl restart CcspEthAgent.service"
                                step = step + 1
                                print("\nTEST STEP %d : Restart the Ethernet agent and confirm there is no error" %step)
                                print("EXPECTED RESULT %d : CcspEthAgent should restart without error" %step)
                                print("Command : %s" %cmd)
                                tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                                actualresult, details = doSysutilExecuteCommand(tdkTestObj, cmd + " 2>&1; echo EXIT_STATUS:$?")

                                if expectedresult in actualresult and details.strip() == "EXIT_STATUS:0":
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("Restart command issued successfully. Details : %s" %details)
                                    # Confirmed addition : positively confirm the process actually came back up
                                    tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                                    actualresult, pid = checkProcessRestarted(tdkTestObj, "CcspEthAgent")
                                    if expectedresult in actualresult and pid != "":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d : CcspEthAgent restarted successfully, PID : %s" %(step, pid))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        print("\nWaiting for 5s")
                                        sleep(5)

                                        # Check Status is still Up
                                        step = step + 1
                                        print("\nTEST STEP %d : Check %s after the restart" %(step, paramName_status))
                                        print("EXPECTED RESULT %d : %s should still be Up" %(step, paramName_status))
                                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                        actualresult, curr_status = getTR181Value(tdkTestObj, paramName_status)
                                        if expectedresult in actualresult and curr_status == "Up":
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d : Current Status is : %s" %(step, curr_status))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                            # Gateway ping should succeed (binary ping_to_network result only; no packet-loss percentage is parsed/verified here) 
                                            step = step + 1
                                            print("\nTEST STEP %d : Ping the LAN gateway %s from the LAN client after the restart" %(step, LAN_GATEWAY_IP))
                                            print("EXPECTED RESULT %d : Gateway ping should succeed" %step)
                                            pingstatus = verifyNetworkConnectivity(LAN_GATEWAY_IP, "PING", CLIENT_IP, LAN_GATEWAY_IP, "LAN")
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
                                            print("ACTUAL RESULT %d : Current Status is : %s" %(step, curr_status))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d : CcspEthAgent did not restart successfully, PID : %s" %(step, pid))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d : Restart command failed. Details : %s" %(step, details))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d : Gateway ping did not succeed : %s" %(step, pingstatus))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d : Current Status is : %s" %(step, curr_status))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        print("\nEnable precondition could not be established, cannot proceed with further steps")

                    # Cleanup: recover the Ethernet agent if the restart left it inactive.
                    print("\nCLEANUP : Ensure CcspEthAgent is running")
                    tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                    cleanupCmd = ("systemctl is-active --quiet CcspEthAgent.service || "
                                  "systemctl start CcspEthAgent.service; "
                                  "systemctl is-active --quiet CcspEthAgent.service; echo EXIT_STATUS:$?")
                    cleanupResult, cleanupDetails = doSysutilExecuteCommand(tdkTestObj, cleanupCmd)
                    if expectedresult in cleanupResult and cleanupDetails.strip() == "EXIT_STATUS:0":
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("CLEANUP : CcspEthAgent is active")
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("CLEANUP : Failed to recover CcspEthAgent : %s" %cleanupDetails)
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