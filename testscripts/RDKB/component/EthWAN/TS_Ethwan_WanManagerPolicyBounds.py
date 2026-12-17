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
##########################################################################
import tdklib
from tdkutility import *
from tdkbVariables import *

obj = tdklib.TDKScriptingLibrary("tdkb_e2e", "1")
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
ip = <ipaddress>
port = <port>
obj.configureTestCase(ip,port,"TS_Ethwan_WanManagerPolicyBounds")
tr181obj.configureTestCase(ip,port,"TS_Ethwan_WanManagerPolicyBounds")
loadmodulestatus = obj.getLoadModuleResult()
loadmodulestatus1 = tr181obj.getLoadModuleResult()
print("[LIB LOAD STATUS] : %s" % loadmodulestatus)
print("[LIB LOAD STATUS] : %s" % loadmodulestatus1)

if "SUCCESS" in loadmodulestatus.upper() and "SUCCESS" in loadmodulestatus1.upper():
    obj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    expectedresult = "SUCCESS"
    finalStatus = "SUCCESS"
    step = 1
    TIMEOUT_PARAM = "Device.X_RDK_WanManager.Interface.1.Selection.Timeout"
    GROUP_PARAM = "Device.X_RDK_WanManager.Interface.1.Selection.Group"
    PRIORITY_PARAM = "Device.X_RDK_WanManager.Interface.1.Selection.Priority"
    POLICY_INVALID_TIMEOUT_LOW = "0"
    POLICY_INVALID_TIMEOUT_HIGH = "4294967295"
    POLICY_INVALID_GROUP = "999"
    POLICY_INVALID_PRIORITY = "INVALID"
    print("\nTEST STEP %d: Define the WAN policy parameter paths and invalid test inputs" % step)
    print("EXPECTED RESULT %d: Exact Interface.1 Selection paths and required POLICY_INVALID_* inputs are available" % step)
    if all([POLICY_INVALID_TIMEOUT_LOW, POLICY_INVALID_TIMEOUT_HIGH, POLICY_INVALID_GROUP, POLICY_INVALID_PRIORITY]):
        print("ACTUAL RESULT %d: Paths and configured invalid inputs are available" % step)
        print("[TEST EXECUTION RESULT] : SUCCESS")
    else:
        finalStatus = "FAILURE"
        print("ACTUAL RESULT %d: One or more POLICY_INVALID_* inputs are missing" % step)
        print("[TEST EXECUTION RESULT] : FAILURE")

    if finalStatus == "SUCCESS":
        baseline = {}
        baseline_types = {}
        # Map type codes to type names
        type_map = {
            "0": "string",
            "1": "int",
            "2": "uint",
            "3": "boolean",
            "4": "unsignedint"
        }
        
        for label, param in [("Timeout", TIMEOUT_PARAM), ("Group", GROUP_PARAM), ("Priority", PRIORITY_PARAM)]:
            if finalStatus != "SUCCESS":
                break
            step += 1
            print("\nTEST STEP %d: GET baseline %s value" % (step, label))
            print("EXPECTED RESULT %d: GET succeeds and returns a non-empty value" % step)
            tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
            tdkTestObj.addParameter("paramName", param)
            tdkTestObj.executeTestCase(expectedresult)
            actualresult = tdkTestObj.getResult()
            details = tdkTestObj.getResultDetails()
            if actualresult == expectedresult and " VALUE:" in details:
                value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                if value:
                    baseline[label] = value
                    if " TYPE:" in details:
                        type_code = details.split(" TYPE:", 1)[1].strip().lower()
                        baseline_types[label] = type_map.get(type_code, type_code)
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: %s=%s" % (step, label, value))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Empty value: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                finalStatus = "FAILURE"
                tdkTestObj.setResultStatus("FAILURE")
                print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                print("[TEST EXECUTION RESULT] : FAILURE")

        if finalStatus == "SUCCESS" and len(baseline) == 3:
            invalid_cases = [("Timeout lower boundary", TIMEOUT_PARAM, POLICY_INVALID_TIMEOUT_LOW, "9007", "Timeout"),
                             ("Timeout upper boundary", TIMEOUT_PARAM, POLICY_INVALID_TIMEOUT_HIGH, "9007", "Timeout"),
                             ("Group boundary", GROUP_PARAM, POLICY_INVALID_GROUP, "9007", "Group"),
                             ("Priority invalid type", PRIORITY_PARAM, POLICY_INVALID_PRIORITY, "9006", "Priority")]
            for label, param, invalid_value, error_code, baseline_key in invalid_cases:
                if finalStatus != "SUCCESS":
                    break
                api_type = "string" if baseline_key == "Priority" else "unsignedint"
                step += 1
                print("\nTEST STEP %d: Attempt %s value %s" % (step, label, invalid_value))
                print("EXPECTED RESULT %d: SET is rejected with CCSP error %s" % (step, error_code))
                tdkTestObj = tr181obj.createTestStep("TDKB_TR181Stub_SetOnly")
                tdkTestObj.addParameter("ParamName", param)
                tdkTestObj.addParameter("ParamValue", invalid_value)
                tdkTestObj.addParameter("Type", api_type)
                tdkTestObj.executeTestCase("FAILURE")
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == "FAILURE" and error_code in details:
                    tdkTestObj.setResultStatus("SUCCESS")
                    print("ACTUAL RESULT %d: Rejected with error %s: %s" % (step, error_code, details))
                    print("[TEST EXECUTION RESULT] : SUCCESS")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: Expected rejection/error %s; result=%s details=%s" % (step, error_code, actualresult, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")
                    if actualresult == "SUCCESS":
                        baseline_type = baseline_types.get(
                            baseline_key,
                            "unsignedint" if baseline_key in ("Timeout", "Group") else "int",
                        )
                        restore_type = "unsignedint" if baseline_type in ("uint", "unsignedint") else baseline_type
                        if baseline_key == "Priority" and baseline_type == "int":
                            restore_type = "int"
                        tdkTestObj = obj.createTestStep("tdkb_e2e_Set")
                        tdkTestObj.addParameter("paramName", param)
                        tdkTestObj.addParameter("paramValue", baseline[baseline_key])
                        tdkTestObj.addParameter("paramType", restore_type)
                        tdkTestObj.executeTestCase(expectedresult)
                        restore_result = tdkTestObj.getResult()
                        restore_details = tdkTestObj.getResultDetails()
                        if restore_result == expectedresult:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT: Unexpected write reverted to captured baseline")
                        else:
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT: Baseline restore failed: %s" % restore_details)
                step += 1
                print("\nTEST STEP %d: Verify %s retained its baseline value" % (step, baseline_key))
                print("EXPECTED RESULT %d: GET succeeds and %s retains baseline value %s" % (step, baseline_key, baseline[baseline_key]))
                tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                tdkTestObj.addParameter("paramName", param)
                tdkTestObj.executeTestCase(expectedresult)
                actualresult = tdkTestObj.getResult()
                details = tdkTestObj.getResultDetails()
                if actualresult == expectedresult and " VALUE:" in details:
                    value_after = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                    if value_after == baseline[baseline_key]:
                        tdkTestObj.setResultStatus("SUCCESS")
                        print("ACTUAL RESULT %d: Baseline retained: %s" % (step, value_after))
                        print("[TEST EXECUTION RESULT] : SUCCESS")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: Value changed to %s" % (step, value_after))
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    finalStatus = "FAILURE"
                    tdkTestObj.setResultStatus("FAILURE")
                    print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                    print("[TEST EXECUTION RESULT] : FAILURE")

            if finalStatus == "SUCCESS":
                for leaf, expected_value in [("Selection.Status", "Selected")]:
                    param = "Device.X_RDK_WanManager.Interface.1." + leaf
                    step += 1
                    print("\nTEST STEP %d: Verify interface policy consistency: %s" % (step, param))
                    print("EXPECTED RESULT %d: Value=%s" % (step, expected_value))
                    tdkTestObj = obj.createTestStep("tdkb_e2e_Get")
                    tdkTestObj.addParameter("paramName", param)
                    tdkTestObj.executeTestCase(expectedresult)
                    actualresult = tdkTestObj.getResult()
                    details = tdkTestObj.getResultDetails()
                    if actualresult == expectedresult and " VALUE:" in details:
                        value = details.split(" VALUE:", 1)[1].split(" TYPE:", 1)[0].strip()
                        if value == expected_value:
                            tdkTestObj.setResultStatus("SUCCESS")
                            print("ACTUAL RESULT %d: %s" % (step, value))
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                        else:
                            finalStatus = "FAILURE"
                            tdkTestObj.setResultStatus("FAILURE")
                            print("ACTUAL RESULT %d: Unexpected value: %s" % (step, details))
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        finalStatus = "FAILURE"
                        tdkTestObj.setResultStatus("FAILURE")
                        print("ACTUAL RESULT %d: GET failed: %s" % (step, details))
                        print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            finalStatus = "FAILURE"
            print("Baseline GETs incomplete; invalid SETs were not run")
    print("\n[TEST CASE RESULT] : %s" % finalStatus)
else:
    print("Required test module load failed")
    if "SUCCESS" in loadmodulestatus.upper():
        obj.setLoadModuleStatus("SUCCESS")
    else:
        obj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" in loadmodulestatus1.upper():
        tr181obj.setLoadModuleStatus("SUCCESS")
    else:
        tr181obj.setLoadModuleStatus("FAILURE")

if "SUCCESS" in loadmodulestatus.upper():
    obj.unloadModule("tdkb_e2e")
if "SUCCESS" in loadmodulestatus1.upper():
    tr181obj.unloadModule("tdkbtr181")
