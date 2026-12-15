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
from EthlanUtility import *

# Test components to be used
obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")

# IP and Port of the device - This will be replaced with corresponding DUT IP and Port while executing script
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,'TS_ETHLAN_BidirectionalThroughput_10Mbps_HalfDuplex')
tr181obj.configureTestCase(ip,port,'TS_ETHLAN_BidirectionalThroughput_10Mbps_HalfDuplex')
sysobj.configureTestCase(ip,port,'TS_ETHLAN_BidirectionalThroughput_10Mbps_HalfDuplex')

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
    linkForced = False
    connectionName = ""

    # Parse the device configuration file
    status = parseDeviceConfig(obj)
    if expectedresult in status:
        print("Parsed the device configuration file successfully")
        ifParam = "Device.Ethernet.Interface.%s" % tdkbE2EUtility.lan_port_number

        # Read the throughput tolerance percentage parsed from the device config file by parseDeviceConfig()
        tolerancePercent = tdkbE2EUtility.throughput_tolerance_percent
        lowerBound, upperBound = computeThroughputRange(10, tolerancePercent, directions=1)
        print("Using throughput tolerance of %s%% (expected range %s to %s Mbit/s)" %
              (tolerancePercent, lowerBound, upperBound))

        try:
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

                        # Resolve the NetworkManager CONNECTION_NAME for the LAN interface
                        step = step + 1
                        print("\nTEST STEP %d: Resolve the NetworkManager connection name for %s" % (step, tdkbE2EUtility.lan_interface))
                        print("EXPECTED RESULT %d: CONNECTION_NAME should be resolved" % step)
                        connectionName = getLanConnectionName(tdkbE2EUtility.lan_interface)

                        if connectionName and "FAILURE" not in connectionName:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: CONNECTION_NAME is %s" % (step, connectionName))
                            print("[TEST EXECUTION RESULT] : SUCCESS")

                            # Note the baseline CurrentBitRate
                            step = step + 1
                            print("\nTEST STEP %d: Get Device.Ethernet.Interface.{i}.CurrentBitRate" % step)
                            print("EXPECTED RESULT %d: Baseline CurrentBitRate should be retrieved" % step)
                            tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                            rateResult, baselineRate = getTR181Value(tdkTestObj, "%s.CurrentBitRate" % ifParam)

                            if expectedresult in rateResult and baselineRate:
                                tdkTestObj.setResultStatus("SUCCESS")
                                print("ACTUAL RESULT %d: Baseline CurrentBitRate is %s" % (step, baselineRate))
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                # Force the link to 10 Mbps half
                                step = step + 1
                                print("\nTEST STEP %d: Force the link to 10 Mbps half" % step)
                                print("EXPECTED RESULT %d: Connection successfully activated" % step)
                                status = setLanLinkSpeedDuplex(connectionName, "10", "half")
                                linkForced = True

                                if expectedresult in status:
                                    tdkTestObj.setResultStatus("SUCCESS")
                                    print("ACTUAL RESULT %d: Link forced to 10/half successfully" % step)
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    step = step + 1
                                    print("\nTEST STEP %d: Start the DUT iperf3 server" % step)
                                    print("EXPECTED RESULT %d: iperf3 server should be started" % step)
                                    iperfResult, iperfDetails = startIperf3Server(sysobj)
                                    if expectedresult in iperfResult:
                                        print("ACTUAL RESULT %d: DUT iperf3 server started : %s" % (step, iperfDetails))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                    else:
                                        print("ACTUAL RESULT %d: Failed to start DUT iperf3 server : %s" % (step, iperfDetails))
                                        print("[TEST EXECUTION RESULT] : FAILURE")

                                    step = step + 1
                                    sleep(10)
                                    print("\nTEST STEP %d: Check the DUT kernel link speed on %s" % (step, tdkbE2EUtility.lan_port_name))
                                    print("EXPECTED RESULT %d: Kernel link speed should show 10" % step)
                                    speedCmd = "cat /sys/class/net/%s/speed" % tdkbE2EUtility.lan_port_name
                                    tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                                    speedResult, speedDetails = doSysutilExecuteCommand(tdkTestObj, speedCmd)

                                    if expectedresult in speedResult and speedDetails.strip() == "10":
                                        tdkTestObj.setResultStatus("SUCCESS")
                                        print("ACTUAL RESULT %d: DUT kernel link speed is %s" % (step, speedDetails))
                                        print("[TEST EXECUTION RESULT] : SUCCESS")

                                        # Check the DUT kernel link duplex
                                        step = step + 1
                                        print("\nTEST STEP %d: Check the DUT kernel link duplex on %s" % (step, tdkbE2EUtility.lan_port_name))
                                        print("EXPECTED RESULT %d: Kernel link duplex should show half" % step)
                                        duplexCmd = "cat /sys/class/net/%s/duplex" % tdkbE2EUtility.lan_port_name
                                        tdkTestObj = sysobj.createTestStep('ExecuteCmd')
                                        duplexResult, duplexDetails = doSysutilExecuteCommand(tdkTestObj, duplexCmd)

                                        if expectedresult in duplexResult and "half" in duplexDetails:
                                            tdkTestObj.setResultStatus("SUCCESS")
                                            print("ACTUAL RESULT %d: DUT kernel link duplex is %s" % (step, duplexDetails))
                                            print("[TEST EXECUTION RESULT] : SUCCESS")

                                            # Run the bidirectional iperf3 throughput test
                                            step = step + 1
                                            print("\nTEST STEP %d: Run iperf3 bidirectional throughput test" % step)
                                            print("EXPECTED RESULT %d: Sum of receiver values should be %s to %s Mbit/s, each direction above 0" % (step, lowerBound, upperBound))
                                            sumMbps, dir1Mbps, dir2Mbps = runIperf3LinkTestBidir(lanGatewayIp, clientIp)

                                            if sumMbps is not None and isReceiverValueInRange(sumMbps, lowerBound, upperBound) and dir1Mbps > 0 and dir2Mbps > 0:
                                                tdkTestObj.setResultStatus("SUCCESS")
                                                print("ACTUAL RESULT %d: Receiver sum is %s Mbit/s (TX-C %s, RX-C %s)" % (step, sumMbps, dir1Mbps, dir2Mbps))
                                                print("[TEST EXECUTION RESULT] : SUCCESS")
                                            else:
                                                tdkTestObj.setResultStatus("FAILURE")
                                                print("ACTUAL RESULT %d: Receiver sum is %s Mbit/s (TX-C %s, RX-C %s), outside expected range or a direction is not above 0" % (step, sumMbps, dir1Mbps, dir2Mbps))
                                                print("[TEST EXECUTION RESULT] : FAILURE")
                                        else:
                                            tdkTestObj.setResultStatus("FAILURE")
                                            print("ACTUAL RESULT %d: DUT kernel link duplex is %s" % (step, duplexDetails))
                                            print("[TEST EXECUTION RESULT] : FAILURE")
                                    else:
                                        tdkTestObj.setResultStatus("FAILURE")
                                        print("ACTUAL RESULT %d: DUT kernel link speed is %s" % (step, speedDetails))
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    tdkTestObj.setResultStatus("FAILURE")
                                    print("ACTUAL RESULT %d: Failed to force link to 10/half : %s" % (step, status))
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                tdkTestObj.setResultStatus("FAILURE")
                                print("ACTUAL RESULT %d: Failed to retrieve baseline CurrentBitRate : %s" % (step, baselineRate))
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Failed to resolve CONNECTION_NAME : %s" % (step, connectionName))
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
        finally:
            # Cleanup: restore auto-negotiation/baseline speed even on assertion failure
            if linkForced and connectionName:
                print("\nCleanup: Restoring auto-negotiation on %s" % connectionName)
                restoreStatus = setLanLinkSpeedDuplex(connectionName, "0", "")
                if expectedresult in restoreStatus:
                    print("Cleanup: Auto-negotiation restored successfully")

                    print("\nCleanup: Stopping the DUT iperf3 server")
                    stopResult, stopDetails = stopIperf3Server(sysobj)
                    if expectedresult in stopResult:
                        print("Cleanup: DUT iperf3 server stopped : %s" % stopDetails)
                    else:
                        print("Cleanup: Failed to stop DUT iperf3 server : %s" % stopDetails)
                    print("Cleanup: Stopping the LAN client iperf3 process")
                    clientStopResult = stopIperf3Client()
                    if expectedresult in clientStopResult:
                        print("Cleanup: LAN client iperf3 process stopped")
                    else:
                        print("Cleanup: Failed to stop LAN client iperf3 process")

                    sleep(10)
                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                    finalRateResult, finalRate = getTR181Value(tdkTestObj, "%s.CurrentBitRate" % ifParam)
                    if expectedresult in finalRateResult:
                        print("Cleanup: CurrentBitRate after restore is %s" % finalRate)
                    else:
                        tdkTestObj.setResultStatus("FAILURE")
                        print("Cleanup: Failed to re-check CurrentBitRate after restore : %s" % finalRate)
                else:
                    print("\nCleanup: Stopping the DUT iperf3 server")
                    stopResult, stopDetails = stopIperf3Server(sysobj)
                    if expectedresult in stopResult:
                        print("Cleanup: DUT iperf3 server stopped : %s" % stopDetails)
                    else:
                        print("Cleanup: Failed to stop DUT iperf3 server : %s" % stopDetails)
                    print("Cleanup: Stopping the LAN client iperf3 process")
                    clientStopResult = stopIperf3Client()
                    if expectedresult in clientStopResult:
                        print("Cleanup: LAN client iperf3 process stopped")
                    else:
                        print("Cleanup: Failed to stop LAN client iperf3 process")

                    tdkTestObj = tr181obj.createTestStep('TDKB_TR181Stub_Get')
                    tdkTestObj.setResultStatus("FAILURE")
                    print("Cleanup: Failed to restore auto-negotiation : %s" % restoreStatus)
            else:
                print("\nCleanup: Stopping the DUT iperf3 server")
                stopResult, stopDetails = stopIperf3Server(sysobj)
                if expectedresult in stopResult:
                    print("Cleanup: DUT iperf3 server stopped : %s" % stopDetails)
                else:
                    print("Cleanup: Failed to stop DUT iperf3 server : %s" % stopDetails)
                print("Cleanup: Stopping the LAN client iperf3 process")
                clientStopResult = stopIperf3Client()
                if expectedresult in clientStopResult:
                    print("Cleanup: LAN client iperf3 process stopped")
                else:
                    print("Cleanup: Failed to stop LAN client iperf3 process")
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
