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

import ipaddress
from functools import partial
import json
from time import sleep

import tdklib
import dhcpv6_support
import tdkbE2EUtility
from tdkbE2EUtility import (
    clientConnect as connect_client,
    clientDisconnect as disconnect_client,
)
from dhcpv6_support import (
    run_dut_command, get_tr181_value as getTR181Value,
    start_client_capture, stop_client_capture, cleanup_client_capture,
    analyze_capture, capture_paths, cleanup_analyzer_capture,
    dut_iana_address_command, evaluate_iana_report,
    client_global_addresses, client_default_route, client_router_solicit,
    client_wait_global_address, client_ping_loss, ping_loss_ok,
    fetch_to_analyzer, installed_iana_addresses,
    run_simulator_command, validate_slaac_state,
    in_network,
)


test_name = "TS_DHCPv6_WAN_Reboot_Recovery"
sysobj = tdklib.TDKScriptingLibrary("sysutil", "1")
run_dut = partial(run_dut_command, sysobj)
tr181obj = tdklib.TDKScriptingLibrary("tdkbtr181", "1")
ip = <ipaddress>
port = <port>
sysobj.configureTestCase(ip,port,test_name)
tr181obj.configureTestCase(ip,port,test_name)
sys_status = sysobj.getLoadModuleResult()
tr181_status = tr181obj.getLoadModuleResult()
print(f"[LIB LOAD STATUS] sysutil: {sys_status}")
print(f"[LIB LOAD STATUS] tdkbtr181: {tr181_status}")

if "SUCCESS" in sys_status.upper() and "SUCCESS" in tr181_status.upper():
    sysobj.setLoadModuleStatus("SUCCESS")
    tr181obj.setLoadModuleStatus("SUCCESS")
    status_param = "Device.DHCPv6.Client.1.Status"
    enable_param = "Device.DHCPv6.Client.1.Enable"
    wan_capture_filter = "ip6 and (udp port 546 or udp port 547)"
    lan_capture_filter = "ip6 and icmp6"
    reboot_wait_sec = 300
    config_loaded = False
    sim = None
    lan = None
    sim_capture_started = False
    sim_capture_attempted = False
    lan_capture_started = False
    lan_capture_attempted = False
    client_connected = False
    ra_analysis = ""
    test_failed = False
    execution_complete = False
    step = 1
    interface_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")

    try:
        parse_status = tdkbE2EUtility.parseDeviceConfig(tr181obj)
        if parse_status != "SUCCESS":
            raise RuntimeError("Unable to parse the device configuration")
        dhcpv6_support.require_dhcpv6_testbed_enabled()
        print("Parsed the device configuration file successfully")
        config_loaded = True
        dib_conf = tdkbE2EUtility.simulator_dib_conf
        iana_pool = tdkbE2EUtility.simulator_ia_na_pool
        pd_pool = tdkbE2EUtility.simulator_pd_pool
        simulator_interface = tdkbE2EUtility.simulator_lan_interface
        lan_interface = tdkbE2EUtility.lan_interface
        dut_lan = tdkbE2EUtility.dut_lan_interface
        prefix_param = tdkbE2EUtility.dhcpv6_pd_prefix_param
        wan_target = tdkbE2EUtility.wan_ipv6_target
        lan_target = tdkbE2EUtility.lan_ipv6_target
        slaac_wait_sec = int(getattr(dhcpv6_support, "slaac_wait_sec", "30"))
        pool = ipaddress.IPv6Network(tdkbE2EUtility.simulator_ia_na_pool, strict=False)
        pd_network = ipaddress.IPv6Network(tdkbE2EUtility.simulator_pd_pool, strict=False)
        captures = capture_paths(test_name, "SIMULATOR", "LAN")
        sim = captures["SIMULATOR"]
        lan = captures["LAN"]

        # Step 1: resolve the WAN interface
        print(f"\nTEST STEP {step}: Resolve active WAN interface.")
        print(f"EXPECTED RESULT {step}: Active WAN interface is available at runtime.")
        interface_result, dut_interface = getTR181Value(
            interface_obj, "Device.X_RDK_WanManager.CurrentActiveInterface"
        )
        dut_interface = dut_interface.strip()
        interface_ok = interface_result == "SUCCESS" and bool(dut_interface)
        print(f"ACTUAL RESULT {step}: {interface_result} ({dut_interface})")
        print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if interface_ok else 'FAILURE'}\n")
        interface_obj.setResultStatus("SUCCESS" if interface_ok else "FAILURE")
        test_failed = not interface_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify DHCPv6 Client Enable before the reboot.")
            print(f"EXPECTED RESULT {step}: The client is enabled, as required by the precondition.")
            enable_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            get_result, enable_value = getTR181Value(enable_obj, enable_param)
            enable_ok = get_result == "SUCCESS" and enable_value.strip().lower() == "true"
            print(f"ACTUAL RESULT {step}: {get_result} ({enable_value})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if enable_ok else 'FAILURE'}\n")
            enable_obj.setResultStatus("SUCCESS" if enable_ok else "FAILURE")
            test_failed = not enable_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify Dibbler server and configured address pools.")
            print(f"EXPECTED RESULT {step}: Dibbler is active and both configured pools are present.")
            service_ok, service_details = run_simulator_command(
                "service_config", dib_conf, iana_pool, pd_pool
            )
            print(f"ACTUAL RESULT {step}: {'Server and pools verified' if service_ok else service_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if service_ok else 'FAILURE'}\n")
            test_failed = not service_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Record the delegated prefix before the reboot.")
            print(f"EXPECTED RESULT {step}: A delegated prefix within {pd_pool} is present.")
            prefix_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            prefix_result, pre_prefix = getTR181Value(prefix_obj, prefix_param)
            pre_prefix = pre_prefix.strip()
            prefix_ok = prefix_result == "SUCCESS" and in_network(pre_prefix, pd_network)
            print(f"ACTUAL RESULT {step}: {prefix_result} ({pre_prefix})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if prefix_ok else 'FAILURE'}\n")
            prefix_obj.setResultStatus("SUCCESS" if prefix_ok else "FAILURE")
            test_failed = not prefix_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Record the DUT WAN address and default route before the reboot.")
            print(f"EXPECTED RESULT {step}: An IA_NA address from {iana_pool} and a default route are present.")
            addr_obj, addr_result, addr_output = run_dut(dut_iana_address_command(dut_interface))
            route_obj, route_result, route_output = run_dut(f"ip -6 route show default dev {dut_interface}")
            pre_addresses = installed_iana_addresses(addr_output, pool)
            pre_state_ok = (
                addr_result == "SUCCESS" and route_result == "SUCCESS"
                and bool(pre_addresses) and "default" in route_output
            )
            print(f"ACTUAL RESULT {step}: addresses={pre_addresses}; route={route_output}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if pre_state_ok else 'FAILURE'}\n")
            addr_obj.setResultStatus("SUCCESS" if pre_state_ok else "FAILURE")
            route_obj.setResultStatus("SUCCESS" if pre_state_ok else "FAILURE")
            test_failed = not pre_state_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Connect the wired LAN client.")
            print(f"EXPECTED RESULT {step}: LAN client SSH session is active.")
            connect_result = connect_client("LAN")
            client_connected = connect_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {connect_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_connected else 'FAILURE'}\n")
            test_failed = not client_connected

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Record the LAN client SLAAC address and default route before the reboot.")
            print(f"EXPECTED RESULT {step}: The client holds a global SLAAC address and a default route.")
            addr_ok, addr_out, addr_rc = client_global_addresses(lan_interface, oneline=True)
            route_ok, route_out, route_rc = client_default_route(lan_interface)
            client_base_ok = addr_ok and route_ok and "inet6" in addr_out and "default" in route_out
            print(f"ACTUAL RESULT {step}: address={addr_out} (rc={addr_rc}); route={route_out} (rc={route_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_base_ok else 'FAILURE'}\n")
            test_failed = not client_base_ok

        if not test_failed:
            step += 1
            sim_capture_attempted = True
            print(f"\nTEST STEP {step}: Start the Simulator DHCPv6 capture.")
            print(f"EXPECTED RESULT {step}: tcpdump starts and saves its process ID.")
            capture_ok, capture_details = run_simulator_command(
                "capture_start", simulator_interface,
                sim["pcap"], sim["pid"], wan_capture_filter,
            )
            sim_capture_started = capture_ok
            print(f"ACTUAL RESULT {step}: {'Capture started' if capture_ok else capture_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if capture_ok else 'FAILURE'}\n")
            test_failed = not capture_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Reboot the DUT and wait {reboot_wait_sec} seconds for it to boot.")
            print(f"EXPECTED RESULT {step}: The reboot is initiated and the DUT boots fully.")
            disconnect_result = disconnect_client()
            client_connected = False
            print("\nRebooting the DUT")
            sysobj.initiateReboot()
            sleep(reboot_wait_sec)
            print(f"ACTUAL RESULT {step}: Reboot initiated; client disconnect={disconnect_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if disconnect_result == 'SUCCESS' else 'FAILURE'}\n")
            test_failed = disconnect_result != "SUCCESS"

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Reconnect the wired LAN client after the reboot.")
            print(f"EXPECTED RESULT {step}: LAN client SSH session is active.")
            connect_result = connect_client("LAN")
            client_connected = connect_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: {connect_result}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_connected else 'FAILURE'}\n")
            test_failed = not client_connected

        if not test_failed:
            step += 1
            lan_capture_attempted = True
            print(f"\nTEST STEP {step}: Start the post-reboot LAN client ICMPv6 capture.")
            print(f"EXPECTED RESULT {step}: Client tcpdump starts and saves its process ID.")
            lan_capture_started, start_output, start_rc = start_client_capture(
                lan_interface, lan, lan_capture_filter,
            )
            print(f"ACTUAL RESULT {step}: {start_output} (rc={start_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if lan_capture_started else 'FAILURE'}\n")
            test_failed = not lan_capture_started

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Send a Router Solicitation from the LAN client.")
            print(f"EXPECTED RESULT {step}: rdisc6 receives an RA from the DUT, with at most one timeout retry.")
            rs_ok, rs_output, rs_rc = client_router_solicit(lan_interface)
            print(f"ACTUAL RESULT {step}: {rs_output} (rc={rs_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if rs_ok else 'FAILURE'}\n")
            test_failed = not rs_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Wait for a global SLAAC address on the LAN client.")
            print(f"EXPECTED RESULT {step}: Address appears within {slaac_wait_sec} seconds.")
            wait_ok, wait_output, wait_rc = client_wait_global_address(lan_interface, slaac_wait_sec)
            print(f"ACTUAL RESULT {step}: {wait_output} (rc={wait_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if wait_ok else 'FAILURE'}\n")
            test_failed = not wait_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Read the LAN client address and default route after the reboot.")
            print(f"EXPECTED RESULT {step}: A global SLAAC address and a default route via the DUT are present.")
            client_addr_ok, client_addr, client_addr_rc = client_global_addresses(
                lan_interface, oneline=True
            )
            client_route_ok, client_route, client_route_rc = client_default_route(
                lan_interface
            )
            read_ok = client_addr_ok and client_route_ok and "default" in client_route
            print(f"ACTUAL RESULT {step}: address={client_addr} (rc={client_addr_rc}); route={client_route} (rc={client_route_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if read_ok else 'FAILURE'}\n")
            test_failed = not read_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Stop the Simulator capture.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_ok, stop_details = run_simulator_command("capture_stop", sim["pid"])
            sim_capture_started = not stop_ok
            print(f"ACTUAL RESULT {step}: {'Capture stopped' if stop_ok else stop_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = not stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Stop the LAN client capture.")
            print(f"EXPECTED RESULT {step}: tcpdump stops and closes the pcap.")
            stop_ok, stop_output, stop_rc = stop_client_capture(lan)
            lan_capture_started = not stop_ok
            print(f"ACTUAL RESULT {step}: {stop_output} (rc={stop_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if stop_ok else 'FAILURE'}\n")
            test_failed = not stop_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Fetch the Simulator and LAN client captures to the Packet Analyzer.")
            print(f"EXPECTED RESULT {step}: Both pcaps are copied directly to the analyzer.")
            sim_fetch_ok, sim_fetch_details = fetch_to_analyzer(
                "SIMULATOR", sim["pcap"], sim["analyzer"]
            )
            lan_fetch_ok, lan_fetch_details = fetch_to_analyzer(
                "LAN", lan["pcap"], lan["analyzer"]
            )
            fetch_ok = sim_fetch_ok and lan_fetch_ok
            print(
                f"ACTUAL RESULT {step}: Simulator="
                f"{'copied' if sim_fetch_ok else sim_fetch_details}; LAN client="
                f"{'copied' if lan_fetch_ok else lan_fetch_details}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if fetch_ok else 'FAILURE'}\n")
            test_failed = not fetch_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify the DHCPv6 client status after the reboot.")
            print(f"EXPECTED RESULT {step}: Client Status is Enabled.")
            status_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            status_result, client_status = getTR181Value(status_obj, status_param)
            status_ok = status_result == "SUCCESS" and client_status.strip().lower() == "enabled"
            print(f"ACTUAL RESULT {step}: {status_result} ({client_status})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if status_ok else 'FAILURE'}\n")
            status_obj.setResultStatus("SUCCESS" if status_ok else "FAILURE")
            test_failed = not status_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify the delegated prefix after the reboot.")
            print(f"EXPECTED RESULT {step}: A delegated prefix within {pd_pool} is restored.")
            prefix_obj = tr181obj.createTestStep("TDKB_TR181Stub_Get")
            prefix_result, delegated_prefix = getTR181Value(prefix_obj, prefix_param)
            delegated_prefix = delegated_prefix.strip()
            prefix_ok = prefix_result == "SUCCESS" and in_network(delegated_prefix, pd_network)
            print(f"ACTUAL RESULT {step}: {prefix_result} ({delegated_prefix})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if prefix_ok else 'FAILURE'}\n")
            prefix_obj.setResultStatus("SUCCESS" if prefix_ok else "FAILURE")
            test_failed = not prefix_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Validate the post-reboot IA_NA exchange and WAN address.")
            print(
                f"EXPECTED RESULT {step}: The capture contains an ordered Solicit/"
                "Advertise/Request/Reply exchange; IA_NA is requested; the Reply "
                f"assigns an address from {iana_pool} with positive lifetimes; and "
                "the address is installed on the DUT WAN interface as /128."
            )
            analyzer_ok, analyzer_report = analyze_capture(
                sim["analyzer"], "dhcp_iana", expected_pool=iana_pool
            )
            addr_obj, addr_result, addr_output = run_dut(dut_iana_address_command(dut_interface))
            installed_addresses = installed_iana_addresses(addr_output, pool)
            report_ok, report = evaluate_iana_report(analyzer_report, installed_addresses)
            iana_ok = analyzer_ok and report_ok and addr_result == "SUCCESS"
            print(f"ACTUAL RESULT {step}: Analyzer and installed-address checks:\n{report}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if iana_ok else 'FAILURE'}\n")
            addr_obj.setResultStatus("SUCCESS" if iana_ok else "FAILURE")
            test_failed = not iana_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Validate the post-reboot IA_PD exchange.")
            print(
                f"EXPECTED RESULT {step}: The ordered Solicit/Advertise/Request/Reply "
                f"exchange requests IA_PD and returns a delegated prefix within "
                f"{pd_pool}, with positive preferred and valid lifetimes."
            )
            pd_ok, pd_report = analyze_capture(
                sim["analyzer"], "dhcp_pd", expected_prefix=pd_pool
            )
            print(
                f"ACTUAL RESULT {step}: "
                f"{dhcpv6_support.summarize_capture_result(pd_report)}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if pd_ok else 'FAILURE'}\n")
            test_failed = not pd_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Analyze Router Advertisements received by the LAN client.")
            print(
                f"EXPECTED RESULT {step}: The DUT RA includes an autonomous, on-link "
                f"/64 PIO within {delegated_prefix}, positive ordered PIO lifetimes, "
                "and a positive router lifetime."
            )
            ra_ok, ra_analysis = analyze_capture(
                lan["analyzer"], "ra", expected_prefix=delegated_prefix
            )
            print(
                f"ACTUAL RESULT {step}: "
                f"{dhcpv6_support.summarize_capture_result(ra_analysis)}"
            )
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if ra_ok else 'FAILURE'}\n")
            test_failed = not ra_ok

        if not test_failed:
            step += 1
            try:
                ra_result = json.loads(ra_analysis)
            except ValueError:
                ra_result = {}
            slaac_ok, slaac_details = validate_slaac_state(
                client_addr, client_route, ra_result, delegated_prefix
            )
            print(f"\nTEST STEP {step}: Validate the LAN client SLAAC address and default route.")
            print(f"EXPECTED RESULT {step}: The client address is within the advertised /64 and its default route uses the RA source.")
            print(f"ACTUAL RESULT {step}: {slaac_details}")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if slaac_ok else 'FAILURE'}\n")
            test_failed = not slaac_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify the LAN prefix is configured on {dut_lan}.")
            print(f"EXPECTED RESULT {step}: An address from {delegated_prefix} is present on {dut_lan}.")
            lan_obj, lan_result, lan_output = run_dut(dut_iana_address_command(dut_lan))
            delegated_network = ipaddress.IPv6Network(delegated_prefix, strict=False)
            lan_addresses = []
            for token in lan_output.split():
                try:
                    candidate = ipaddress.IPv6Interface(token)
                except ValueError:
                    continue
                if candidate.ip in delegated_network:
                    lan_addresses.append(str(candidate))
            lan_prefix_ok = lan_result == "SUCCESS" and bool(lan_addresses)
            print(f"ACTUAL RESULT {step}: {lan_result} ({lan_output})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if lan_prefix_ok else 'FAILURE'}\n")
            lan_obj.setResultStatus("SUCCESS" if lan_prefix_ok else "FAILURE")
            test_failed = not lan_prefix_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Verify the DUT WAN default route after the reboot.")
            print(f"EXPECTED RESULT {step}: A default route via the upstream router is present on {dut_interface}.")
            route_obj, route_result, route_output = run_dut(f"ip -6 route show default dev {dut_interface}")
            route_ok = route_result == "SUCCESS" and "default via" in route_output
            print(f"ACTUAL RESULT {step}: {route_result} ({route_output})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if route_ok else 'FAILURE'}\n")
            route_obj.setResultStatus("SUCCESS" if route_ok else "FAILURE")
            test_failed = not route_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Ping {wan_target} from the DUT.")
            print(f"EXPECTED RESULT {step}: The target is reachable with 0% packet loss.")
            ping_obj, ping_result, ping_output = run_dut(
                f"ping6 -c 3 -W 5 {wan_target} 2>&1 | grep 'packet loss'"
            )
            ping_ok = ping_result == "SUCCESS" and ping_loss_ok(ping_output)
            print(f"ACTUAL RESULT {step}: {ping_result} ({ping_output})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if ping_ok else 'FAILURE'}\n")
            ping_obj.setResultStatus("SUCCESS" if ping_ok else "FAILURE")
            test_failed = not ping_ok

        if not test_failed:
            step += 1
            print(f"\nTEST STEP {step}: Ping {lan_target} from the LAN client.")
            print(f"EXPECTED RESULT {step}: The target is reachable with 0% packet loss.")
            client_ping_ok, client_ping, client_ping_rc = client_ping_loss(lan_target)
            client_ping_ok = client_ping_ok and ping_loss_ok(client_ping)
            print(f"ACTUAL RESULT {step}: {client_ping} (rc={client_ping_rc})")
            print(f"[TEST EXECUTION RESULT] : {'SUCCESS' if client_ping_ok else 'FAILURE'}\n")
            test_failed = not client_ping_ok
        execution_complete = True
    finally:
        test_failed = test_failed or not execution_complete
        if config_loaded:
            if sim_capture_started:
                print("Stopping the simulator packet capture.")
                cleanup_ok, cleanup_details =                 run_simulator_command("capture_stop", sim["pid"])
                test_failed = test_failed or not cleanup_ok
            if sim_capture_attempted:
                print("Cleaning up the packet capture files on the simulator.")
                for remote_path in (sim["pcap"], sim["pid"], sim["log"]):
                    cleanup_ok, cleanup_details = run_simulator_command(
                        "cleanup_file", remote_path
                    )
                    test_failed = test_failed or not cleanup_ok
            if lan_capture_attempted:
                if not client_connected:
                    print("Reconnecting the LAN client for cleanup.")
                    client_connected = connect_client("LAN") == "SUCCESS"
                    test_failed = test_failed or not client_connected
                if client_connected:
                    if lan_capture_started:
                        print("Stopping the LAN client packet capture.")
                        cleanup_ok, cleanup_details, _ = stop_client_capture(lan)
                        test_failed = test_failed or not cleanup_ok
                    print("Cleaning up the LAN client packet capture files.")
                    cleanup_ok, cleanup_details, _ = cleanup_client_capture(lan)
                    test_failed = test_failed or not cleanup_ok
            if client_connected:
                disconnect_result = disconnect_client()
                print(f"Disconnected the LAN client: {disconnect_result}")
                test_failed = test_failed or disconnect_result != "SUCCESS"
            for capture in (sim, lan):
                if capture is None:
                    continue
                print("Cleaning up the packet capture files on the analyzer.")
                cleanup_ok, cleanup_details = cleanup_analyzer_capture(capture["analyzer"])
                test_failed = test_failed or not cleanup_ok
        if test_failed:
            interface_obj.setResultStatus("FAILURE")
        sysobj.unloadModule("sysutil")
        tr181obj.unloadModule("tdkbtr181")
    print(f"TEST CASE EXECUTION STATUS : {'FAILURE' if test_failed else 'SUCCESS'}")
else:
    sysobj.setLoadModuleStatus("FAILURE")
    tr181obj.setLoadModuleStatus("FAILURE")
    if "SUCCESS" not in sys_status.upper():
        print("Failed to load sysutil module")
    if "SUCCESS" not in tr181_status.upper():
        print("Failed to load tdkbtr181 module")
    print("Module loading failed")
    print("TEST CASE EXECUTION STATUS : FAILURE")
