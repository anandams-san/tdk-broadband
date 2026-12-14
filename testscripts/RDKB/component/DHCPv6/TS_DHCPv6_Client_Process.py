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

import os
import re
import shlex
from functools import partial

import tdklib
import tdkbE2EUtility
import dhcpv6_support
from tdkutility import doSysutilExecuteCommand
from dhcpv6_support import (
    read_tr181_parameter as read_parameter,
    configured_path,
)


test_name = "TS_DHCPv6_Client_Process"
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
if tr181_module_loaded and sys_module_loaded:
    tr181obj.setLoadModuleStatus("SUCCESS")
    sysobj.setLoadModuleStatus("SUCCESS")
    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        print(f'[CONFIG LOAD STATUS] {parse_status!s}')

        if "SUCCESS" in str(parse_status).upper():
            print("Parsed the device configuration file successfully")
            client_instance = int(tdkbE2EUtility.dhcpv6_client_instance)
            print(f'\nTEST STEP {step:d}: Confirm the firmware-selected WAN DHCPv6 client instance')
            print(f'EXPECTED RESULT {step:d}: A positive client instance is configured and the active WAN interface is readable')
            tdk_test_obj, instance_get_status, active_interface = read_tr181_parameter(
                "Device.X_RDK_WanManager.CurrentActiveInterface"
            )
            active_interface_value = active_interface
            if (
                client_instance > 0
                and "SUCCESS" in str(instance_get_status).upper()
                and active_interface_value
            ):
                tdk_test_obj.setResultStatus("SUCCESS")
                print(
                    f'ACTUAL RESULT {step:d}: Using configured client instance '
                    f'{client_instance:d}; active WAN={active_interface_value!s}'
                )
                print("[TEST EXECUTION RESULT] : SUCCESS")

                step += 1
                print(f'\nTEST STEP {step:d}: Read the current WAN event interface')
                print(f'EXPECTED RESULT {step:d}: sysevent returns the active WAN interface name')
                sys_test_obj = sysobj.createTestStep("ExecuteCmd")
                command_status, current_wan = doSysutilExecuteCommand(
                    sys_test_obj, "sysevent get current_wan_ifname"
                )
                current_wan = str(current_wan).strip()
                if "SUCCESS" in command_status.upper() and current_wan:
                    sys_test_obj.setResultStatus("SUCCESS")
                    print(f'ACTUAL RESULT {step:d}: current_wan_ifname={current_wan!s}')
                    print("[TEST EXECUTION RESULT] : SUCCESS")

                    step += 1
                    parameters = [
                        "Device.X_RDK_WanManager.CurrentActiveInterface",
                        "Device.DHCPv6.Client.%d.X_RDK_LinuxInterface" % client_instance,
                        "Device.DHCPv6.Client.%d.Enable" % client_instance,
                        "Device.DHCPv6.Client.%d.Status" % client_instance,
                    ]
                    print(f'\nTEST STEP {step:d}: Read active WanManager and selected DHCPv6 client state')
                    print(f'EXPECTED RESULT {step:d}: WAN interfaces agree; selected DHCPv6 client is enabled and Enabled')
                    parameter_reads = [
                        read_tr181_parameter(parameter) for parameter in parameters
                    ]
                    tdk_test_obj = parameter_reads[-1][0]
                    get_status = (
                        "SUCCESS"
                        if all(result == "SUCCESS" for _, result, _ in parameter_reads)
                        else "FAILURE"
                    )
                    values_normalized = [
                        value for _, _, value in parameter_reads
                    ]
                    if (
                        "SUCCESS" in str(get_status).upper()
                        and len(values_normalized) == 4
                        and values_normalized[0] == current_wan
                        and values_normalized[1] == current_wan
                        and values_normalized[2].lower() == "true"
                        and values_normalized[3].lower() == "enabled"
                    ):
                        tdk_test_obj.setResultStatus("SUCCESS")
                        print(f'ACTUAL RESULT {step:d}: WanManager/client values are {values_normalized!s}')
                        print("[TEST EXECUTION RESULT] : SUCCESS")

                        step += 1
                        process_command = "ps w | grep '[d]ibbler-client'"
                        print(f'\nTEST STEP {step:d}: Read active dibbler-client process arguments')
                        print(f'EXPECTED RESULT {step:d}: One active client process identifies its PID, interface, and working directory')
                        sys_test_obj = sysobj.createTestStep("ExecuteCmd")
                        command_status, process_details = doSysutilExecuteCommand(
                            sys_test_obj, process_command
                        )
                        process_matches = re.findall(
                            r"(?m)^\s*(\d+)\s+([^\r\n]*\bdibbler-client\b[^\r\n]*)",
                            str(process_details),
                        )
                        if "SUCCESS" in command_status.upper() and len(process_matches) == 1:
                            client_pid, process_arguments = process_matches[0]
                            workdir_match = re.search(
                                r"(?:^|\s)-w(?:\s+|=)(\S+)", process_arguments
                            )
                            if workdir_match:
                                active_workdir = os.path.normpath(workdir_match.group(1))
                                configured_workdir = configured_path(
                                    "DHCP_CLIENT_DIR", required=False,
                                )
                                workdir_confirmed = (
                                    not configured_workdir
                                    or configured_workdir == active_workdir
                                )
                                interface_argument_match = re.search(
                                    r"(?<!\S)"
                                    + re.escape(values_normalized[1])
                                    + r"(?!\S)",
                                    process_arguments,
                                )
                                workdir_components = active_workdir.replace(
                                    "\\", "/"
                                ).split("/")
                                interface_workdir_match = (
                                    values_normalized[1] in workdir_components
                                )
                                interface_match = (
                                    interface_argument_match
                                    or interface_workdir_match
                                )
                            else:
                                active_workdir = ""
                                workdir_confirmed = False
                                interface_argument_match = None
                                interface_workdir_match = False
                                interface_match = None

                            if (
                                active_workdir
                                and workdir_confirmed
                                and interface_match
                            ):
                                sys_test_obj.setResultStatus("SUCCESS")
                                interface_mapping = (
                                    "process argument"
                                    if interface_argument_match
                                    else "working-directory component"
                                )
                                print(
                                    f'ACTUAL RESULT {step:d}: PID={client_pid!s}, '
                                    f'selected interface={values_normalized[1]!s}, '
                                    f'workdir={active_workdir!s}, '
                                    f'interface mapping={interface_mapping!s}'
                                )
                                print("[TEST EXECUTION RESULT] : SUCCESS")

                                step += 1
                                status_command = (
                                    "cd -- " + shlex.quote(active_workdir)
                                    + " && status=$(dibbler-client status -w "
                                    + shlex.quote(active_workdir)
                                    + " 2>&1); line=$(printf '%s\\n' \"$status\" | "
                                    "grep 'Dibbler client:' | tail -1); "
                                    "if [ -n \"$line\" ]; then printf '%s\\n' \"$line\"; "
                                    "else echo CLIENT_STATUS_UNAVAILABLE; fi"
                                )
                                print(f'\nTEST STEP {step:d}: Read client-specific Dibbler status in the active working directory')
                                print(f'EXPECTED RESULT {step:d}: Client status reports RUNNING with the active process PID')
                                sys_test_obj = sysobj.createTestStep("ExecuteCmd")
                                command_status, status_details = doSysutilExecuteCommand(
                                    sys_test_obj, status_command
                                )
                                status_match = re.search(
                                    r"Dibbler client:\s*RUNNING,\s*pid=(\d+)",
                                    str(status_details),
                                    re.IGNORECASE,
                                )
                                if (
                                    "SUCCESS" in command_status.upper()
                                    and status_match
                                    and status_match.group(1) == client_pid
                                ):
                                    sys_test_obj.setResultStatus("SUCCESS")
                                    print(f'ACTUAL RESULT {step:d}: {status_details!s}')
                                    print("[TEST EXECUTION RESULT] : SUCCESS")

                                    step += 1
                                    process_check_command = (
                                        "ps w | grep '[d]ibbler-client'"
                                    )
                                    print(f'\nTEST STEP {step:d}: Correlate client status PID and process identity')
                                    print(f'EXPECTED RESULT {step:d}: The same PID is dibbler-client; client-role status is used, not server-role status')
                                    sys_test_obj = sysobj.createTestStep("ExecuteCmd")
                                    command_status, check_details = doSysutilExecuteCommand(
                                        sys_test_obj, process_check_command
                                    )
                                    check_match = re.search(
                                        r"(?m)^\s*" + re.escape(client_pid)
                                        + r"\s+[^\r\n]*\bdibbler-client\b",
                                        str(check_details),
                                    )
                                    if (
                                        "SUCCESS" in command_status.upper()
                                        and check_match
                                    ):
                                        sys_test_obj.setResultStatus("SUCCESS")
                                        print(
                                            f'ACTUAL RESULT {step:d}: PID={client_pid!s} '
                                            f'belongs to dibbler-client ({check_details!s})'
                                        )
                                        print("[TEST EXECUTION RESULT] : SUCCESS")
                                        final_status = "SUCCESS"
                                    else:
                                        sys_test_obj.setResultStatus("FAILURE")
                                        print(f'ACTUAL RESULT {step:d}: Client PID/process mismatch: {check_details!s}')
                                        print("[TEST EXECUTION RESULT] : FAILURE")
                                else:
                                    sys_test_obj.setResultStatus("FAILURE")
                                    print(f'ACTUAL RESULT {step:d}: Client-role status did not match PID {client_pid!s}: {status_details!s}')
                                    print("[TEST EXECUTION RESULT] : FAILURE")
                            else:
                                sys_test_obj.setResultStatus("FAILURE")
                                if not active_workdir:
                                    gap_detail = "active process arguments do not expose a -w working directory"
                                elif not workdir_confirmed:
                                    gap_detail = "configured DHCP_CLIENT_DIR does not match the active process"
                                else:
                                    gap_detail = "active process arguments and working directory do not identify the selected WAN interface"
                                print(f'ACTUAL RESULT {step:d}: {gap_detail!s}; working directory={active_workdir!s}')
                                print("[TEST EXECUTION RESULT] : FAILURE")
                        else:
                            sys_test_obj.setResultStatus("FAILURE")
                            print(f'ACTUAL RESULT {step:d}: No unique active dibbler-client process was found')
                            print("[TEST EXECUTION RESULT] : FAILURE")
                    else:
                        if tdk_test_obj is not None:
                            tdk_test_obj.setResultStatus("FAILURE")
                        print(f'ACTUAL RESULT {step:d}: WAN/client interface or administrative state mismatch: {values_normalized!s}')
                        print("[TEST EXECUTION RESULT] : FAILURE")
                else:
                    sys_test_obj.setResultStatus("FAILURE")
                    print(f'ACTUAL RESULT {step:d}: current_wan_ifname was unavailable: {current_wan!s}')
                    print("[TEST EXECUTION RESULT] : FAILURE")
            else:
                if tdk_test_obj is not None:
                    tdk_test_obj.setResultStatus("FAILURE")
                final_status = "FAILURE"
                print(
                    f'ACTUAL RESULT {step:d}: Configure DHCPV6_CLIENT_INSTANCE '
                    f'only after confirming the firmware-specific client instance; '
                    f'configured value={client_instance!s}, '
                    f'active interface GET={active_interface!s}, '
                    f'GET status={instance_get_status!s}'
                )
                print("[TEST EXECUTION RESULT] : FAILURE")
        else:
            print("Configuration parsing failed; no DHCPv6 client process steps were run")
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
