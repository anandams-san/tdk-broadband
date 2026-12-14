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

import re
from functools import partial

import tdklib
import tdkbE2EUtility
import dhcpv6_support
from tdkutility import doSysutilExecuteCommand
from dhcpv6_support import (
    read_tr181_parameter as read_parameter,
)


test_name = "TS_DHCPv6_Server_Process"
ip = <ipaddress>
port = <port>
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
read_tr181_parameter = partial(read_parameter, tr181obj)
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
tr181obj.configureTestCase(ip,port,test_name)
sysobj.configureTestCase(ip,port,test_name)

tr181_load_status = tr181obj.getLoadModuleResult()
sys_load_status = sysobj.getLoadModuleResult()
print(f'[LIB LOAD STATUS] tdkbtr181: {tr181_load_status!s}')
print(f'[LIB LOAD STATUS] sysutil: {sys_load_status!s}')

step = 1
final_status = "FAILURE"
tr181_module_loaded = "SUCCESS" in tr181_load_status.upper()
sys_module_loaded = "SUCCESS" in sys_load_status.upper()
tdk_test_obj = None
if tr181_module_loaded and sys_module_loaded:
    tr181obj.setLoadModuleStatus("SUCCESS")
    sysobj.setLoadModuleStatus("SUCCESS")
    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        print(f'[CONFIG LOAD STATUS] {parse_status!s}')

        if "SUCCESS" in str(parse_status).upper():
            print("Parsed the device configuration file successfully")
            pool_instance = int(tdkbE2EUtility.dhcpv6_server_pool_instance)
            print(f'\nTEST STEP {step:d}: Read DHCPv6 server and selected pool state')
            print(f'EXPECTED RESULT {step:d}: Configured pool instance is valid; server and pool are enabled')
            if pool_instance > 0:
                parameter_names = [
                    "Device.DHCPv6.Server.Enable",
                    f"Device.DHCPv6.Server.Pool.{pool_instance}.Enable",
                    f"Device.DHCPv6.Server.Pool.{pool_instance}.Status",
                ]
                parameter_reads = [
                    read_tr181_parameter(parameter) for parameter in parameter_names
                ]
                tdk_test_obj = parameter_reads[-1][0]
                get_status = (
                    "SUCCESS"
                    if all(result == "SUCCESS" for _, result, _ in parameter_reads)
                    else "FAILURE"
                )
                values = [value for _, _, value in parameter_reads]
                normalized_values = [
                    str(value).strip().lower() for value in values
                ]
                if (
                    "SUCCESS" in str(get_status).upper()
                    and len(normalized_values) == 3
                    and normalized_values == ["true", "true", "enabled"]
                ):
                    tdk_test_obj.setResultStatus("SUCCESS")
                    print(
                        f'ACTUAL RESULT {step:d}: Pool instance {pool_instance!s}; '
                        f'server/pool values={values!s}'
                    )
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    step += 1
                    status_command = (
                        "status=$(dibbler-server status 2>&1); "
                        "line=$(printf '%s\\n' \"$status\" | "
                        "grep 'Dibbler server:' | tail -1); "
                        "if [ -n \"$line\" ]; then printf '%s\\n' \"$line\"; "
                        "else echo SERVER_STATUS_UNAVAILABLE; fi"
                    )
                    print(f'\nTEST STEP {step:d}: Read server-specific Dibbler status')
                    print(f'EXPECTED RESULT {step:d}: Dibbler server reports RUNNING with a PID')
                    sys_test_obj = sysobj.createTestStep("ExecuteCmd")
                    command_status, status_details = doSysutilExecuteCommand(
                        sys_test_obj, status_command
                    )
                    status_match = re.search(
                        r"Dibbler server:\s*RUNNING,\s*pid=(\d+)",
                        str(status_details),
                        re.IGNORECASE,
                    )
                    if "SUCCESS" in command_status.upper() and status_match:
                        server_pid = status_match.group(1)
                        sys_test_obj.setResultStatus("SUCCESS")
                        print(f'ACTUAL RESULT {step:d}: {status_details!s}')
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        step += 1
                        process_command = "ps w | grep '[d]ibbler-server'"
                        print(f'\nTEST STEP {step:d}: Correlate the status PID with dibbler-server')
                        print(f'EXPECTED RESULT {step:d}: ps reports PID {server_pid!s} as dibbler-server')
                        sys_test_obj = sysobj.createTestStep("ExecuteCmd")
                        command_status, process_details = doSysutilExecuteCommand(
                            sys_test_obj, process_command
                        )
                        process_match = re.search(
                            r"(?m)^\s*" + re.escape(server_pid)
                            + r"\s+[^\r\n]*\bdibbler-server\b",
                            str(process_details),
                        )
                        if (
                            "SUCCESS" in command_status.upper()
                            and process_match
                        ):
                            sys_test_obj.setResultStatus("SUCCESS")
                            print(
                                f'ACTUAL RESULT {step:d}: PID={server_pid!s} '
                                f'belongs to dibbler-server ({process_details!s})'
                            )
                            print("[TEST EXECUTION RESULT] : SUCCESS")
                            final_status = "SUCCESS"
                        else:
                            sys_test_obj.setResultStatus("FAILURE")
                            print(f'ACTUAL RESULT {step:d}: PID/process mismatch: {process_details!s}')
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        sys_test_obj.setResultStatus("FAILURE")
                        print(f'ACTUAL RESULT {step:d}: Server status did not include a RUNNING PID: {status_details!s}')
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    if tdk_test_obj is not None:
                        tdk_test_obj.setResultStatus("FAILURE")
                    print(
                        f'ACTUAL RESULT {step:d}: Server/pool values were unavailable or unexpected: '
                        f'{values!s}; GET status={get_status!s}'
                    )
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                final_status = "FAILURE"
                print(
                    f'ACTUAL RESULT {step:d}: DHCPV6_SERVER_POOL_INSTANCE must be a '
                    f'positive instance number; configured value={pool_instance!s}'
                )
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            print("Configuration parsing failed; no DHCPv6 server steps were run")
    except Exception as error:
        print(f'TEST EXECUTION ERROR: {error!s}')
        final_status = "FAILURE"
    finally:
        if tr181_module_loaded:
            tr181obj.unloadModule("tdkbtr181")
        if sys_module_loaded:
            sysobj.unloadModule("sysutil")
else:
    tr181obj.setLoadModuleStatus("SUCCESS" if tr181_module_loaded else "FAILURE")
    sysobj.setLoadModuleStatus("SUCCESS" if sys_module_loaded else "FAILURE")
    if tr181_module_loaded:
        tr181obj.unloadModule("tdkbtr181")
    if sys_module_loaded:
        sysobj.unloadModule("sysutil")
    print("Required DUT test module(s) failed to load")

print(f'[TEST EXECUTION RESULT] : {final_status!s}')
