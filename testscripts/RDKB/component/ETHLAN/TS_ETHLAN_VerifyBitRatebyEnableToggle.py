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
obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyBitRatebyEnableToggle')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_VerifyBitRatebyEnableToggle')

loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()

print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus)
print("[LIB LOAD STATUS]  :  %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    revertEnable = False
    initialEnable = "true"

    # Parse the device configuration file
    status = parseDeviceConfig(obj)
    if expectedresult in status:
        print("Parsed the device configuration file successfully")
        ifParam = "Device.Ethernet.Interface.%s" % tdkbE2EUtility.lan_port_number

        step = 1
        # Record the initial Enable value for the final revert
        print("\nTEST STEP %d: Get the initial Device.Ethernet.Interface.{i}.Enable value" % step)
        print("EXPECTED RESULT %d: Initial Enable value should be retrieved" % step)
        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
        actualresult, initialEnable = getTR181Value(tdkTestObj, "%s.Enable" % ifParam)

        if expectedresult in actualresult and initialEnable:
            tdkTestObj.setResultStatus("SUCCESS")
            print("ACTUAL RESULT %d: Initial Enable value is %s" % (step, initialEnable))
            print("[TEST EXECUTION RESULT] : SUCCESS")

            # Get the LAN gateway IP from the DUT
            step = step + 1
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

                        # Check Enable is true and Status is Up
                        step = step + 1
                        print("\nTEST STEP %d: Check Enable is true and Status is Up" % step)
                        print("EXPECTED RESULT %d: Enable should be true and Status should be Up" % step)
                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                        enableResult, currentEnable = getTR181Value(tdkTestObj, "%s.Enable" % ifParam)
                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                        statusResult, ifStatus = getTR181Value(tdkTestObj, "%s.Status" % ifParam)

                        if expectedresult in enableResult and currentEnable == "true" and expectedresult in statusResult and ifStatus == "Up":
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: Enable is %s, Status is %s" % (step, currentEnable, ifStatus))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            # Note the baseline CurrentBitRate
                            step = step + 1
                            print("\nTEST STEP %d: Get Device.Ethernet.Interface.{i}.CurrentBitRate" % step)
                            print("EXPECTED RESULT %d: CurrentBitRate should be non-zero" % step)
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                            rateResult, baselineRate = getTR181Value(tdkTestObj, "%s.CurrentBitRate" % ifParam)

                            if expectedresult in rateResult and baselineRate != "0" and baselineRate != "":
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: Baseline CurrentBitRate is %s" % (step, baselineRate))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # Gateway ping should succeed
                                step = step + 1
                                print("\nTEST STEP %d: Ping the LAN gateway %s from the LAN client" % (step, lanGatewayIp))
                                print("EXPECTED RESULT %d: Gateway ping should succeed" % step)
                                status = verifyNetworkConnectivity(lanGatewayIp, "PING", clientIp, lanGatewayIp, "LAN")

                                if expectedresult in status:
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Gateway ping succeeded" % step)
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    # Set Enable to false and read back
                                    step = step + 1
                                    print("\nTEST STEP %d: Set Device.Ethernet.Interface.{i}.Enable to false" % step)
                                    print("EXPECTED RESULT %d: Enable should be set and read back as false" % step)
                                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                    setResult, setDetails = setTR181Value(tdkTestObj, "%s.Enable" % ifParam, "false", "boolean")
                                    revertEnable = True

                                    if expectedresult in setResult:
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: Enable set to false : %s" % (step, setDetails))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        # Check Status is Down and CurrentBitRate is 0
                                        step = step + 1
                                        print("\nTEST STEP %d: Check Status is Down and CurrentBitRate is 0" % step)
                                        print("EXPECTED RESULT %d: Status should be Down and CurrentBitRate should be 0" % step)
                                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                        statusResult, ifStatus = getTR181Value(tdkTestObj, "%s.Status" % ifParam)
                                        tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                        rateResult, downRate = getTR181Value(tdkTestObj, "%s.CurrentBitRate" % ifParam)

                                        if expectedresult in statusResult and ifStatus == "Down" and expectedresult in rateResult and downRate == "0":
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: Status is %s, CurrentBitRate is %s" % (step, ifStatus, downRate))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                            # Gateway ping should fail (binary ping_to_network result only; no packet-loss percentage is parsed/verified here)
                                            step = step + 1
                                            print("\nTEST STEP %d: Ping the LAN gateway %s from the LAN client" % (step, lanGatewayIp))
                                            print("EXPECTED RESULT %d: Gateway ping should fail" % step)
                                            status = verifyNetworkConnectivity(lanGatewayIp, "PING", clientIp, lanGatewayIp, "LAN")

                                            if expectedresult not in status:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: Gateway ping failed as expected : %s" % (step, status))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d: Gateway ping unexpectedly succeeded while Enable is false" % step)
                                                print("[TEST EXECUTION RESULT] : FAILURE")

                                            # Revert Enable to true
                                            step = step + 1
                                            print("\nTEST STEP %d: Revert Device.Ethernet.Interface.{i}.Enable to true" % step)
                                            print("EXPECTED RESULT %d: Enable should be set back to true" % step)
                                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
                                            revertResult, revertDetails = setTR181Value(tdkTestObj, "%s.Enable" % ifParam, "true", "boolean")

                                            if expectedresult in revertResult:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                revertEnable = False
                                                print("ACTUAL RESULT %d: Enable reverted to true : %s" % (step, revertDetails))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                                # Allow the interface time to come back Up before re-checking
                                                time.sleep(10)

                                                # Check Status is Up and CurrentBitRate equals S1
                                                step = step + 1
                                                print("\nTEST STEP %d: Check Status is Up and CurrentBitRate equals S1 (%s)" % (step, baselineRate))
                                                print("EXPECTED RESULT %d: Status should be Up and CurrentBitRate should equal %s" % (step, baselineRate))
                                                tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                                statusResult, ifStatus = getTR181Value(tdkTestObj, "%s.Status" % ifParam)
                                                tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                                                rateResult, revertedRate = getTR181Value(tdkTestObj, "%s.CurrentBitRate" % ifParam)

                                                if expectedresult in statusResult and ifStatus == "Up" and expectedresult in rateResult and revertedRate == baselineRate:
                                                    tdkTestObj.setResultStatus("SUCCESS")
                                                    print("ACTUAL RESULT %d: Status is %s, CurrentBitRate is %s" % (step, ifStatus, revertedRate))
                                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                                    # Gateway ping should succeed again
                                                    step = step + 1
                                                    print("\nTEST STEP %d: Ping the LAN gateway %s from the LAN client" % (step, lanGatewayIp))
                                                    print("EXPECTED RESULT %d: Gateway ping should succeed" % step)
                                                    status = verifyNetworkConnectivity(lanGatewayIp, "PING", clientIp, lanGatewayIp, "LAN")

                                                    if expectedresult in status:
                                                        tdkTestObj.setResultStatus("SUCCESS")
                                                        print("ACTUAL RESULT %d: Gateway ping succeeded" % step)
                                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                                    else:
                                                        tdkTestObj.setResultStatus("FAILURE")
                                                        print("ACTUAL RESULT %d: Gateway ping failed : %s" % (step, status))
                                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                                else:
                                                    tdkTestObj.setResultStatus("FAILURE")
                                                    print("ACTUAL RESULT %d: Status is %s, CurrentBitRate is %s" % (step, ifStatus, revertedRate))
                                                    print("[TEST EXECUTION RESULT] : FAILURE")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d: Failed to revert Enable to true : %s" % (step, revertDetails))
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d: Status is %s, CurrentBitRate is %s" % (step, ifStatus, downRate))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: Failed to set Enable to false : %s" % (step, setDetails))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Gateway ping failed : %s" % (step, status))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: CurrentBitRate is %s" % (step, baselineRate))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Enable is %s, Status is %s" % (step, currentEnable, ifStatus))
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
        else:
            tdkTestObj.setResultStatus("FAILURE")
            print("ACTUAL RESULT %d: Failed to retrieve initial Enable value : %s" % (step, initialEnable))
            print("[TEST EXECUTION RESULT] : FAILURE")

        # Cleanup: ensure Enable is restored to true even if an assertion aborted the script early
        if revertEnable:
            print("\nCleanup: Reverting Device.Ethernet.Interface.{i}.Enable to true after an early failure")
            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Set')
            cleanupResult, cleanupDetails = setTR181Value(tdkTestObj, "%s.Enable" % ifParam, "true", "boolean")
            if expectedresult in cleanupResult:
                tdkTestObj.setResultStatus("SUCCESS")
                print("Cleanup Enable revert succeeded : %s" % cleanupDetails)
            else:
                tdkTestObj.setResultStatus("FAILURE")
                print("Cleanup Enable revert failed : %s" % cleanupDetails)
        clientDisconnect()
    else:
        obj.setLoadModuleStatus("FAILURE")
        print("Failed to parse the device configuration file")

    obj.unloadModule("tdkb_e2e")
    tr181obj.unloadModule("tdkbtr181")
else:
    print("Failed to load module(s)")
    obj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")