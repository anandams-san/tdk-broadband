# RDK-B Device Discovery Feature Test Plan

## Test Bed Configuration Requirements

- DUT: RDK-B gateway/router with LM-Lite Device.Hosts implementation enabled.
- One Ethernet LAN client with a known MAC address and DHCP connectivity.
- One Wi-Fi LAN client with a known MAC address and DHCP connectivity.
- Optional: IPv6-enabled LAN, packet analyzer, and WebPA/RBUS notification receiver.
- Optional: access to DHCP reservation configuration for static/reserved-IP tests.

## New Test Bed Configuration Variables

| Variable name | Description / purpose | Value or source |
|---|---|---|
| `DUT_LAN_IP` | DUT LAN gateway address | Read from Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress |
| `ETH_IF` | Ethernet client interface | Read `LAN_INTERFACE` from device configuration file |
| `ETH_MAC` | Ethernet client MAC address | Read MAC address from the Ethernet client |
| `ETH_IP` | Ethernet client IPv4 address | Read IP address from the Ethernet client |
| `WIFI_IF` | Wi-Fi client interface | Read `WLAN_INTERFACE` from device configuration file  |
| `WIFI_MAC` | Wi-Fi client MAC address | Read MAC address from the Wi-Fi client |
| `WIFI_IP` | Wi-Fi client IPv4 address | Read IP address from the Wi-Fi client |
| `OBSERVE_SEC` | Fixed observation interval | 30–60 seconds |
| `ACTIVE_TIMEOUT_SEC` | Maximum wait for host state update | 120 seconds |
| `HOST_INSTANCE` | DUT Host row instance matching a client MAC | Derived from `Device.Hosts.Host.*.PhysAddress` |
| `ORIGINAL_LEASE_TIME` | Original DUT DHCP lease time | Read before modifying the lease configuration |
| `ORIGINAL_PRESENCE_ENABLE` | Initial Presence Detect RFC state | Read before modifying the presence configuration |
| `ORIGINAL_WEBPA_NOTIFY_ENABLE` | Initial WebPA presence notification state | Read before modifying notification configuration |

## Test Case Count Summary

| Test subsection | Count |
|---|---:|
| Basic/automatable tests | 21 |
| Advanced/manual and conditional tests | 13 |

## Automatable Tests

# Test Case ID: DD-BASIC-001
# Test Case: Wired LAN client minimum required fields are available

# Objective
Verify that a wired DHCP client is represented by a valid Device.Hosts row with coherent required fields.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access through SSH or console is available.
3. DUT should have an Ethernet LAN client.

# Test Steps

## Step 1
Perform a factory reset using `dmcli eRT setv Device.X_CISCO_COM_DeviceControl.FactoryReset string "Router,Wifi,VoIP,Dect,MoCA"`, then wait for the DUT to reboot.

## Step 2
Verify Ethernet client connectivity and obtain `ETH_MAC` and `ETH_IP` from the client. Verify the client can reach `DUT_LAN_IP` and that an IPv4 DHCP lease is active.

## Step 3
Run `dmcli eRT getv Device.Hosts.HostNumberOfEntries`, then locate the Host instance whose `PhysAddress` matches `ETH_MAC`.

## Step 4
Read `PhysAddress`, `IPAddress`, `HostName`, `AddressSource`, `LeaseTimeRemaining`, `Active` and `LeaseTimeRemaining` via Device.Hosts.Host.{i}.PhysAddress, Device.Hosts.Host.{i}.IPAddress, Device.Hosts.Host.{i}.HostName, Device.Hosts.Host.{i}.AddressSource, Device.Hosts.Host.{i}.LeaseTimeRemaining and Device.Hosts.Host.{i}.Active respectively for the matching Host instance.

## Step 5
Wait `OBSERVE_SEC` seconds, and read the same fields again.

# Expected Results
1. Exactly one Host row matches `ETH_MAC` and are same.
2. `IPAddress` equals `ETH_IP` and are same.
3. `HostName` is non-empty valid string and are same.
4. `AddressSource` equals `DHCP` and are same.
5. Both lease values are non-negative; leaseTimeRemaining decreases.
6. `Active` is `true` and are same.

# Post Condition
Nil.

---

# Test Case ID: DD-BASIC-002
# Test Case: Wireless LAN client minimum required fields are available

# Objective
Verify that a Wi-Fi DHCP client is represented by a valid Device.Hosts row.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access through SSH or console is available.
3. DUT should have a Wi-Fi LAN client.
4. Get the SSID and password as MLO_SSID and MLO_PASSWORD from configuration file

# Test Steps

## Step 1
Perform a factory reset using `Device.X_CISCO_COM_DeviceControl.FactoryReset` and wait for the DUT to reboot.

## Step 2
Connect the Wi-Fi client to the DUT SSID and verify it obtains DHCP connectivity.

## Step 3
On the Wi-Fi client, record `WIFI_MAC` and `WIFI_IP`. Verify the client can reach `DUT_LAN_IP` and the Internet if required.

## Step 4
Read `Device.Hosts.HostNumberOfEntries` and locate the row whose `PhysAddress` matches `WIFI_MAC`.

## Step 5
Read `PhysAddress`, `IPAddress`, `HostName`, `AddressSource`, `LeaseTimeRemaining`, `Active` and `LeaseTimeRemaining` via Device.Hosts.Host.{i}.PhysAddress, Device.Hosts.Host.{i}.IPAddress, Device.Hosts.Host.{i}.HostName, Device.Hosts.Host.{i}.AddressSource, Device.Hosts.Host.{i}.LeaseTimeRemaining and Device.Hosts.Host.{i}.Active respectively for the matching Host instance.

## Step 6
Wait `OBSERVE_SEC` seconds, and read the same fields again.

## Step 7
Disconnect the wifi client and do cleanup.

# Expected Results
1. Exactly one Host row matches `ETH_MAC` and are same.
2. `IPAddress` equals `ETH_IP` and are same.
3. `HostName` is non-empty valid string and are same.
4. `AddressSource` equals `DHCP` and are same.
5. Both lease values are non-negative; leaseTimeRemaining decreases.
6. `Active` is `true` and are same.

# Post Condition
Nil

---

# Test Case ID: DD-BASIC-003
# Test Case: Wired and wireless clients coexist with valid host fields

# Objective
Verify that wired and Wi-Fi DHCP clients are represented consistently at the same time.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access is available.
3. DUT should have one Ethernet LAN client and one Wi-Fi LAN client.
4. Get the SSID and password as MLO_SSID and MLO_PASSWORD from configuration file.

# Test Steps

## Step 1
Perform a factory reset using `Device.X_CISCO_COM_DeviceControl.FactoryReset` and wait for the DUT to reboot.

## Step 2
Verify Ethernet client connectivity and record `ETH_MAC` and `ETH_IP`.

## Step 3
Connect the Wi-Fi client to the DUT SSID and record `WIFI_MAC` and `WIFI_IP`.

## Step 4
Verify both clients have distinct IPv4 addresses and gateway reachability.

## Step 5
Read `Device.Hosts.HostNumberOfEntries`, verify at least two Host entries are present and locate the rows whose `PhysAddress` matches `WIFI_MAC` and `ETH_MAC`

## Step 6
Read `PhysAddress`, `IPAddress`, `HostName`, `AddressSource`, `LeaseTimeRemaining`, `Active` and `LeaseTimeRemaining` via Device.Hosts.Host.{i}.PhysAddress, Device.Hosts.Host.{i}.IPAddress, Device.Hosts.Host.{i}.HostName, Device.Hosts.Host.{i}.AddressSource, Device.Hosts.Host.{i}.LeaseTimeRemaining and Device.Hosts.Host.{i}.Active respectively for the matching Host instance.

## Step 7
Wait `OBSERVE_SEC` seconds, and read the same fields again.

## Step 8
Disconnect the wifi client and do cleanup.

# Post Condition
Nil

---

# Test Case ID: DD-BASIC-004
# Test Case: Wired client link flap does not duplicate its Host row

# Objective
Verify Ethernet link recovery updates state without duplicating the MAC row.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access is available.
3. Ethernet client is active and its Host row is known.

# Test Steps

## Step 1
Record `ETH_MAC`, `ETH_IP` from ethernet lan client.

## Step 2
Locate the row Host instance whose physical address matches ETH_MAC, and initial `Active=true` state.

## Step 2
Bring the Ethernet client interface down using  `sudo ip link set dev <ETH_IF> down`

## Step 3
Poll `Active` until it becomes `false` or `ACTIVE_TIMEOUT_SEC` expires.

## Step 4
Bring the Ethernet link up and verify DHCP/connectivity state.

## Step 5
Poll `Active` until it becomes `true`.

## Step 6
Iterate Host rows and only one row matches for `ETH_MAC`.

# Expected Results
1. `Active` transitions from true to false and back to true.
2. Exactly one Host row represents `ETH_MAC`.
3. No duplicate or stale IP row is introduced.

# Post Condition
Nil

---

# Test Case ID: DD-BASIC-005
# Test Case: Wi-Fi interface down/up does not duplicate its Host row

# Objective
Verify Wi-Fi interface down/up and reconnection do not duplicate the Host row.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access through SSH or console is available.
3. DUT should have a Wi-Fi LAN client.
4. Get the SSID and password as MLO_SSID and MLO_PASSWORD from configuration file

# Test Steps

## Step 1
Connect the Wi-Fi client to the DUT SSID and record `WIFI_MAC` and `WIFI_IP`.

## Step 2
Record `WIFI_MAC`, `WIFI_IP`, Host instance, and initial `Active=true` state.

## Step 3
Bring `WIFI_IF` down using `nmcli radio wifi off` or `ip link set dev WIFI_IF down`.

## Step 4
Poll `Active` until it becomes `false` or `ACTIVE_TIMEOUT_SEC` expires.

## Step 5
Bring Wi-Fi radio/interface up and reconnect to the DUT SSID.

## Step 6
Renew DHCP if required and poll `Active` until it becomes `true`.

## Step 7
Iterate Host rows and only one row matches for  `WIFI_MAC`.

## Step 8
Disconnect the WiFi client

# Expected Results
1. `Active` transitions false and then true.
2. Exactly one row matches `WIFI_MAC`.
3. Client IP reporting remains coherent after reconnect.

# Post Condition
Nil

---

# Test Case ID: DD-BASIC-006
# Test Case: Mixed wired/Wi-Fi link flaps do not create duplicate rows

# Objective
Verify wired and Wi-Fi reconnect cycles maintain Host identity stability.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access through SSH or console is available.
3. DUT should have a Wi-Fi LAN client and one EThernet client.
4. Get the SSID and password as MLO_SSID and MLO_PASSWORD from configuration file

# Test Steps

## Step 1
Connect the Wi-Fi client to the DUT SSID and record `WIFI_MAC` and `WIFI_IP`.

## Step 2
Record `ETH_MAC`, `WIFI_MAC`, Host instances, IP addresses, and initial fields.

## Step 3
Bring the Ethernet interface down, poll for `Active=false`, restore it, and verify `Active=true`.

## Step 4
Bring the Wi-Fi interface down or disconnect the Wi-Fi client, poll for `Active=false`, restore it, and verify `Active=true`.

## Step 7
Iterate Host rows and only one row matches for  `WIFI_MAC` and `ETH_MAC`.

## Step 8
Disconnect the WiFi client

# Expected Results
1. Both MAC addresses appear exactly once.
2. Link recovery updates state without duplicate Host rows.
3. IP-to-MAC mappings remain stable.

# Post Condition
Nil

---

# Test Case ID: DD-BASIC-007
# Test Case: Static/reserved IPv4 wired host is discovered correctly

# Objective
Verify a wired reserved/static IPv4 host is not misclassified as DHCP.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access through SSH or console is available.
3. DHCP reservation/static configuration is supported.
4. DUT have an ethernet lan client.

# Test Steps

## Step 1
Record `ETH_MAC`, current `ETH_IP`, and the current DHCP pool/reservation configuration.

## Step 2
Configure a reservation or static IPv4 assignment for `ETH_MAC` via `nmcli -t -f DEVICE,CONNECTION dev status | grep "^${ETH_IF}:"`

## Step 3
Renew the Ethernet client lease or disconnect/reconnect the client via 
sudo nmcli connection modify "$ETH_CONN" ipv4.method manual
sudo nmcli connection modify "$ETH_CONN" ipv4.addresses "10.0.0.50/24"
sudo nmcli connection modify "$ETH_CONN" ipv4.gateway "10.0.0.1"
sudo nmcli connection down "$ETH_CONN"
sudo nmcli connection up "$ETH_CONN"

## Step 4
Verify the assigned address on the Ethernet client using `ifconfig <ETH_IF>`
ip -4 -o addr show dev "$ETH_IF"
ip route show dev "$ETH_IF"
ping -c 3 10.0.0.1

## Step 5
Locate the Host row for `ETH_MAC` and read `IPAddress` and `AddressSource`.

## Step 6
Wait `OBSERVE_SEC` seconds and repeat the address and classification reads.

# Expected Results
1. `IPAddress` equals the reserved/static IPv4 address.
2. `AddressSource` is `Static` or `ReservedIP` when platform policy requires it, and is not incorrectly reported as `DHCP`.

# Post Condition
Remove the reservation and restore the original Ethernet DHCP state.
sudo nmcli connection modify "$ETH_CONN" ipv4.method auto
sudo nmcli connection modify "$ETH_CONN" ipv4.addresses ""
sudo nmcli connection modify "$ETH_CONN" ipv4.gateway ""
sudo nmcli connection modify "$ETH_CONN" ipv4.dns ""
sudo nmcli connection down "$ETH_CONN"
sudo nmcli connection up "$ETH_CONN"
Verify:
ip -4 -o addr show dev "$ETH_IF"
ping -c 3 10.0.0.1
---

# Test Case ID: DD-BASIC-008
# Test Case: Static/reserved IPv4 Wi-Fi host is discovered correctly

# Objective
Verify a Wi-Fi reserved/static IPv4 host is not misclassified as DHCP.

# Preconditions
1. DUT is running an RDK-B image and is fully booted.
2. DUT management access through SSH or console is available.
3. DUT should have a Wi-Fi LAN client.
4. Get the SSID and password as MLO_SSID and MLO_PASSWORD from configuration file


# Test Steps

## Step 1
Connect the Wi-Fi client to the DUT SSID .

## Step 2
Record `WIFI_MAC`, current `WIFI_IP`, and the original reservation state.

## Step 3
Configure a reservation or static IPv4 assignment for `WIFI_MAC`.
nmcli -t -f DEVICE,STATE,CONNECTION dev status | grep "^${WIFI_IF}:"
sudo nmcli connection modify "$WIFI_CONN" ipv4.method manual
sudo nmcli connection modify "$WIFI_CONN" ipv4.addresses "10.0.0.51/24"
sudo nmcli connection modify "$WIFI_CONN" ipv4.gateway "10.0.0.1"
sudo nmcli connection down "$WIFI_CONN"
sudo nmcli connection up "$WIFI_CONN"

ip -4 -o addr show dev "$WIFI_IF"
ip route show dev "$WIFI_IF"
ping -c 3 10.0.0.1

## Step 
Renew or reconnect the Wi-Fi client and verify its assigned address.

## Step 4
Locate the Host row for `WIFI_MAC` and read `IPAddress` and `AddressSource`.

## Step 5
Wait `OBSERVE_SEC` seconds and repeat the reads.

# Expected Results
1. `IPAddress` equals the reserved/static address.
2. `AddressSource` is `Static` or `ReservedIP` according to platform policy, not unintended `DHCP`.

# Post Condition
Remove the reservation and restore the original Wi-Fi DHCP state.
sudo nmcli connection modify "$WIFI_CONN" ipv4.method auto
sudo nmcli connection modify "$WIFI_CONN" ipv4.addresses ""
sudo nmcli connection modify "$WIFI_CONN" ipv4.gateway ""
sudo nmcli connection modify "$WIFI_CONN" ipv4.dns ""
sudo nmcli connection down "$WIFI_CONN"
sudo nmcli connection up "$WIFI_CONN"

ip -4 -o addr show dev "$WIFI_IF"
ping -c 3 10.0.0.1
---

# Test Case ID: DD-BASIC-009
# Test Case: Stale wired IP is reassigned to an active Wi-Fi client

# Objective
Verify stale wired IP reassignment does not corrupt MAC/IP association.

# Preconditions
1. An Ethernet client and a Wi-Fi client are available.

# Test Steps

## Step 1
Record `ETH_MAC`, `ETH_IP`, `WIFI_MAC`, and `WIFI_IP`.

## Step 2
Disconnect or deactivate the Ethernet client and wait until its Host row becomes stale/inactive.

## Step 3
Release or reserve `ETH_IP` for `WIFI_MAC` using the supported DUT interface.

## Step 4
Renew/reconnect the Wi-Fi client and verify it receives `ETH_IP`.

## Step 5
Locate both Host rows and verify their MAC/IP mappings and uniqueness.

# Expected Results
1. Wi-Fi row is associated with `WIFI_MAC` and `ETH_IP`.
2. Ethernet stale data is not incorrectly associated with `WIFI_MAC`.
3. No duplicate IP or MAC row is present.

# Post Condition
Restore original reservations and client IP assignments.

---

# Test Case ID: DD-BASIC-010
# Test Case: Stale Wi-Fi IP is reassigned to an active Ethernet client

# Objective
Verify stale Wi-Fi IP reassignment does not corrupt MAC/IP association.

# Preconditions
1. An Ethernet client and a Wi-Fi client are available.

# Test Steps

## Step 1
Record `WIFI_MAC`, `WIFI_IP`, `ETH_MAC`, and `ETH_IP`.

## Step 2
Disconnect/deactivate the Wi-Fi client and wait until its Host row becomes stale/inactive.

## Step 3
Release or reserve `WIFI_IP` for `ETH_MAC` using the supported DUT interface.

## Step 4
Renew/reconnect the Ethernet client and verify it receives `WIFI_IP`.

## Step 5
Locate both Host rows and verify MAC/IP mappings and uniqueness.

# Expected Results
1. Ethernet row is associated with `ETH_MAC` and `WIFI_IP`.
2. Wi-Fi stale data is not incorrectly associated with `ETH_MAC`.
3. No duplicate IP or MAC row is present.

# Post Condition
Restore original reservations and client IP assignments.

---

# Test Case ID: DD-BASIC-011
# Test Case: Active wired IP is not reassigned to an active Wi-Fi client

# Objective
Verify an active Ethernet IP is not reassigned to another active client.

# Preconditions
1. Ethernet and Wi-Fi clients are active with distinct addresses.

# Test Steps

## Step 1
Record the active Ethernet IP and MAC and the active Wi-Fi MAC.

## Step 2
Attempt to reserve the active Ethernet IP for `WIFI_MAC`.

## Step 3
Renew or reconnect the Wi-Fi client.

## Step 4
Read Host and DHCP lease mappings for both MAC addresses.

# Expected Results
1. No active Host uses the Ethernet IP for both MAC addresses.
2. Host MAC/IP associations remain coherent.

# Post Condition
Remove the test reservation and restore original lease values.

---

# Test Case ID: DD-BASIC-012
# Test Case: Active Wi-Fi IP is not reassigned to an active Ethernet client

# Objective
Verify an active Wi-Fi IP is not reassigned to another active client.

# Preconditions
1. Ethernet and Wi-Fi clients are active with distinct addresses.

# Test Steps

## Step 1
Record the active Wi-Fi IP and MAC and the active Ethernet MAC.

## Step 2
Attempt to reserve the active Wi-Fi IP for `ETH_MAC`.

## Step 3
Renew or reconnect the Ethernet client.

## Step 4
Read Host and DHCP lease mappings for both MAC addresses.

# Expected Results
1. No duplicate active IPv4 assignment exists.
2. Host MAC/IP mappings remain coherent.

# Post Condition
Remove the test reservation and restore baseline values.

---

# Test Case ID: DD-BASIC-013
# Test Case: Invalid IP reservation is rejected for Wi-Fi client

# Objective
Verify an invalid IP reservation is handled safely for a Wi-Fi client.

# Preconditions
1. Wi-Fi client is connected.
2. An invalid IPv4 test value outside or incompatible with the LAN subnet is available.

# Test Steps

## Step 1
Record the existing Wi-Fi Host fields.

## Step 2
Attempt to reserve the invalid IP for `WIFI_MAC`.

## Step 3
Read back the reservation and Wi-Fi Host row.

# Expected Results
1. The DUT rejects or does not apply the invalid reservation.
2. Existing Host fields remain stable.

# Post Condition
Remove the invalid reservation.

---

# Test Case ID: DD-BASIC-014
# Test Case: Invalid IP reservation is rejected for Ethernet client

# Objective
Verify an invalid IP reservation is handled safely for an Ethernet client.

# Preconditions
1. Ethernet client is connected.
2. An invalid IPv4 test value is available.

# Test Steps

## Step 1
Record the existing Ethernet Host fields.

## Step 2
Attempt to reserve the invalid IP for `ETH_MAC`.

## Step 3
Read back the reservation and Ethernet Host row.

# Expected Results
1. The DUT rejects or does not apply the invalid reservation.
2. Existing Host fields remain stable.

# Post Condition
Remove the invalid reservation.

---

# Test Case ID: DD-BASIC-015
# Test Case: Wired DHCP lease remaining decrements

# Objective
Verify the wired DHCP host lease countdown is valid and decreases over time.

# Preconditions
1. DUT is fully booted and the Ethernet Host is configured by DHCP.
2. `LeaseTimeRemaining` is implemented and accessible.

# Test Steps

## Step 1
Verify Ethernet client connectivity and locate the Ethernet Host row.

## Step 2
Read `LeaseTimeRemaining` and record it as `LTR_1`.

## Step 3
Wait `OBSERVE_SEC` seconds.

## Step 4
Read `LeaseTimeRemaining` and record it as `LTR_2`.

# Expected Results
1. Both values are non-negative.
2. `LTR_2` is less than `LTR_1` unless renewal or reset occurred during the observation window.

# Post Condition
Allow the Ethernet lease state to stabilize.

---

# Test Case ID: DD-BASIC-016
# Test Case: Wireless DHCP lease remaining decrements

# Objective
Verify the Wi-Fi DHCP host lease countdown is valid and decreases over time.

# Preconditions
1. DUT is fully booted and the Wi-Fi client is connected.
2. `LeaseTimeRemaining` is implemented and accessible.

# Test Steps

## Step 1
Verify Wi-Fi client connectivity and locate the Wi-Fi Host row.

## Step 2
Read `LeaseTimeRemaining` and record it as `LTR_1`.

## Step 3
Wait `OBSERVE_SEC` seconds.

## Step 4
Read `LeaseTimeRemaining` and record it as `LTR_2`.

# Expected Results
1. Both values are non-negative.
2. `LTR_2` is less than `LTR_1` unless lease renewal occurred.

# Post Condition
Restore the baseline Wi-Fi lease state.

---

# Test Case ID: DD-BASIC-017
# Test Case: Simultaneous wired and wireless lease timers decrement

# Objective
Verify lease countdown reporting remains valid for mixed DHCP clients.

# Preconditions
1. Ethernet and Wi-Fi clients are active and DHCP-configured.
2. `LeaseTimeRemaining` is implemented for both Host rows.

# Test Steps

## Step 1
Locate the Ethernet and Wi-Fi Host rows.

## Step 2
Record both `LeaseTimeRemaining` values as `ETH_LTR_1` and `WIFI_LTR_1`.

## Step 3
Wait `OBSERVE_SEC` seconds.

## Step 4
Read both values again as `ETH_LTR_2` and `WIFI_LTR_2`.

# Expected Results
1. All four values are non-negative.
2. `ETH_LTR_2 < ETH_LTR_1` unless Ethernet renewal occurred.
3. `WIFI_LTR_2 < WIFI_LTR_1` unless Wi-Fi renewal occurred.

# Post Condition
Restore the original topology and lease state.

---

# Test Case ID: DD-BASIC-018
# Test Case: IPv4Address subtable includes the wired client address

# Objective
Verify the wired Host IPv4Address subtable reports the Ethernet client IPv4 address.

# Preconditions
1. Ethernet Host row is identified and has a valid DHCP address.

# Test Steps

## Step 1
Read `ETH_IP` from the Ethernet client.

## Step 2
Read `Device.Hosts.Host.{i}.IPv4AddressNumberOfEntries`.

## Step 3
Enumerate all IPv4Address instances and read each `IPAddress` value.

## Step 4
Compare the collected values with `ETH_IP`.

# Expected Results
1. Subtable count matches enumeration.
2. At least one entry equals `ETH_IP`.
3. All entries are syntactically valid IPv4 addresses.

# Post Condition
Nil.

---

# Test Case ID: DD-BASIC-019
# Test Case: IPv4Address subtable includes the Wi-Fi client address

# Objective
Verify the Wi-Fi Host IPv4Address subtable reports the Wi-Fi client IPv4 address.

# Preconditions
1. Wi-Fi Host row is identified and has a valid DHCP address.

# Test Steps

## Step 1
Read `WIFI_IP` from the Wi-Fi client.

## Step 2
Read `Device.Hosts.Host.{i}.IPv4AddressNumberOfEntries`.

## Step 3
Enumerate all IPv4Address instances and read each `IPAddress` value.

## Step 4
Compare the collected values with `WIFI_IP`.

# Expected Results
1. Subtable count matches enumeration.
2. At least one entry equals `WIFI_IP`.
3. All entries are syntactically valid IPv4 addresses.

# Post Condition
Nil.

---

# Test Case ID: DD-BASIC-020
# Test Case: Invalid Host or IPv4Address instance is handled gracefully

# Objective
Verify out-of-range Host and subtable access does not corrupt or crash Device.Hosts.

# Preconditions
1. DUT management access is available.
2. Current Host count and a valid Host instance are known.

# Test Steps

## Step 1
Read `Device.Hosts.HostNumberOfEntries` and verify the value is parseable.

## Step 2
Attempt to read `HostNumberOfEntries + 10` as a Host instance.

## Step 3
For a valid Host, read `IPv4AddressNumberOfEntries` and enumerate valid instances.

## Step 4
Attempt to read an IPv4Address instance greater than the valid subtable count.

## Step 5
Re-read a valid Host and `HostNumberOfEntries`.

# Expected Results
1. Invalid queries return a clear not-found/non-existent response.
2. No crash or hang occurs.
3. Valid table reads remain unchanged and responsive.

# Post Condition
Nil.

---

# Test Case ID: DD-BASIC-021
# Test Case: ConnectedDeviceNumber matches active Host population

# Objective
Verify the connected-device count correlates with active Host rows.

# Preconditions
1. Ethernet and/or Wi-Fi clients are in known active or inactive states.

# Test Steps

## Step 1
Read `Device.Hosts.X_CISCO_COM_ConnectedDeviceNumber` and record `CONNECTED_COUNT`.

## Step 2
Enumerate Host rows and count entries with `Active=true`.

## Step 3
Compare `CONNECTED_COUNT` with the active Host count.

## Step 4
Change one client’s connection state, then repeat the count comparison.

# Expected Results
1. The connected-device count matches active Host population under the platform’s count definition.
2. The count remains coherent after the topology state change.

# Post Condition
Restore the original client connection state.

---

## Advanced/Manual Intervention Tests

# Test Case ID: DD-ADV-001
# Test Case: No duplicate wired or wireless Host rows under repeated discovery

# Objective
Verify physical separation and repeated discovery do not create duplicate PhysAddress rows.

# Preconditions
1. DUT management access is available.
2. Ethernet and Wi-Fi clients are available.

# Test Steps

## Step 1
Verify both clients are connected and record `ETH_MAC`, `WIFI_MAC`, Host instances, IP addresses, and initial Host rows.

## Step 2
Enumerate all Host instances and read `PhysAddress` for both clients.

## Step 3
Perform one Ethernet link-down/link-up cycle and one Wi-Fi disconnect/reconnect cycle.

## Step 4
Repeat Host enumeration and count matches for `ETH_MAC` and `WIFI_MAC`.

## Step 5
If duplicates are found, determine whether they correspond to a declared platform multi-interface representation.

# Expected Results
1. Each MAC appears exactly once unless a declared multi-interface representation requires otherwise.
2. Duplicate rows are not introduced during normal reconnect cycles.

# Post Condition
Restore both clients to active state.

---

# Test Case ID: DD-ADV-002
# Test Case: Ethernet global IPv6 SLAAC address appears in IPv6Address subtable

# Objective
Verify a LAN IPv6 SLAAC address is reported in the Ethernet Host subtable.

# Preconditions
1. IPv6/SLAAC is enabled on the DUT.
2. An Ethernet client is available and can obtain a global IPv6 address.

# Test Steps

## Step 1
Verify Ethernet client connectivity and record `ETH_MAC` and its global IPv6 address.

## Step 2
Locate the Host row by `ETH_MAC`.

## Step 3
Read `Device.Hosts.Host.{i}.IPv6AddressNumberOfEntries`.

## Step 4
Enumerate `IPv6Address` instances and read every `IPAddress` value.

## Step 5
Compare the subtable addresses with the Ethernet client global IPv6 address.

# Expected Results
1. IPv6Address subtable is readable.
2. At least one entry equals the Ethernet client global IPv6 address.

# Post Condition
Restore the Ethernet IPv6 network state.

---

# Test Case ID: DD-ADV-003
# Test Case: Wi-Fi global IPv6 SLAAC address appears in IPv6Address subtable

# Objective
Verify Wi-Fi SLAAC IPv6 reporting in the Host subtable.

# Preconditions
1. IPv6/SLAAC is enabled on the DUT.
2. A Wi-Fi client is available and can obtain a global IPv6 address.

# Test Steps

## Step 1
Connect the Wi-Fi client to the DUT SSID and record `WIFI_MAC` and its global IPv6 address`.

## Step 2
Locate the Host row by `WIFI_MAC`.

## Step 3
Read `Device.Hosts.Host.{i}.IPv6AddressNumberOfEntries`.

## Step 4
Enumerate IPv6Address instances and read every `IPAddress` value.

## Step 5
Compare the subtable addresses with the Wi-Fi client global IPv6 address.

# Expected Results
1. At least one IPv6Address entry equals the Wi-Fi client global IPv6 address.
2. No invalid steady-state placeholder entry is present.

# Post Condition
Restore Wi-Fi and IPv6 network state.

---

# Test Case ID: DD-ADV-004
# Test Case: Dual-stack host shows IPv4 and IPv6 without duplicating Host row

# Objective
Verify a dual-stack client is represented coherently in one Host row.

# Preconditions
1. The selected client has valid IPv4 and global IPv6 addresses.

# Test Steps

## Step 1
Record the client MAC and both IP addresses.

## Step 2
Locate the Host row by `PhysAddress`.

## Step 3
Verify IPv4 reporting through `IPAddress` or the IPv4Address subtable.

## Step 4
Verify IPv6 reporting through the IPv6Address subtable.

## Step 5
Enumerate all matching Host rows for the MAC.

# Expected Results
1. Exactly one Host row matches the client MAC.
2. IPv4 and IPv6 addresses are both represented coherently.

# Post Condition
Restore dual-stack client state.

---

# Test Case ID: DD-ADV-005
# Test Case: Wi-Fi disconnect causes Active to transition to false

# Objective
Measure Wi-Fi leave detection within the platform leave window.

# Preconditions
1. Wi-Fi Host is initially `Active=true`.
2. Presence detection and leave interval values are known, if implemented.

# Test Steps

## Step 1
Record `WIFI_MAC`, Host instance, and the disconnect timestamp.

## Step 2
Disconnect the Wi-Fi client from the DUT SSID.

## Step 3
Poll `Device.Hosts.Host.{i}.Active` once per second until it becomes `false` or `ACTIVE_TIMEOUT_SEC` expires.

## Step 4
Record the first false timestamp and calculate elapsed time.

# Expected Results
1. `Active` transitions to `false` within the platform-defined leave window or test timeout.

# Post Condition
Reconnect the Wi-Fi client and verify it becomes active again.

---

# Test Case ID: DD-ADV-006
# Test Case: Ethernet link down causes Active to transition to false

# Objective
Measure Ethernet leave detection after link loss.

# Preconditions
1. Ethernet Host is initially `Active=true`.

# Test Steps

## Step 1
Record `ETH_MAC`, Host instance, and link-down timestamp.

## Step 2
Bring the Ethernet interface down or disconnect the cable.

## Step 3
Poll `Device.Hosts.Host.{i}.Active` until `false` or `ACTIVE_TIMEOUT_SEC` expires.

## Step 4
Record elapsed time to the first false observation.

# Expected Results
1. `Active` becomes `false` within the platform leave window or test timeout.

# Post Condition
Restore the Ethernet link and verify rejoin behavior.

---

# Test Case ID: DD-ADV-007
# Test Case: Silent leave transitions Active to false

# Objective
Verify leave detection when a client leaves without DHCP release or graceful disconnect.

# Preconditions
1. Host is initially active and has a valid DHCP lease.

# Test Steps

## Step 1
Record Host instance, MAC, IP, and initial `Active=true` state.

## Step 2
Power off, suspend, or hard-stop the client network interface without DHCP release.

## Step 3
Record the silent-leave timestamp.

## Step 4
Poll `Active` until `false` or `ACTIVE_TIMEOUT_SEC` expires.

## Step 5
Verify whether the Host row remains present but inactive or is removed according to platform policy.

# Expected Results
1. `Active` becomes `false` within the platform window or test timeout.
2. Host lifecycle follows documented platform aging/removal behavior.

# Post Condition
Restore and reconnect the client.

---

# Test Case ID: DD-ADV-008
# Test Case: DHCP HostName updates after hostname and lease change

# Objective
Verify HostName reflects the current DHCP hostname and stale values are removed.

# Preconditions
1. Target Host has `AddressSource=DHCP`.
2. DHCP client permits hostname change and renewal.

# Test Steps

## Step 1
Record the existing `HostName` as `hostname_old`.

## Step 2
Change the DHCP client hostname to a known test value.

## Step 3
Trigger DHCP renew/reacquire.

## Step 4
Poll `HostName` every 5 seconds for up to 120 seconds.

## Step 5
Read `HostName` again after the update settles.

# Expected Results
1. HostName changes to the exact configured hostname.
2. The old hostname is not retained.

# Post Condition
Restore the original hostname and renew/reconnect the client if required.

---

# Test Case ID: DD-ADV-009
# Test Case: DHCP inactive host is aged or removed after lease expiry

# Objective
Verify DHCP lease-expiry aging/removal behavior for an inactive host.

# Preconditions
1. Short lease support is available, or the platform minimum accepted lease is known.
2. Original lease time is recorded.

# Test Steps

## Step 1
Record Host instance and initial `LeaseTimeRemaining`.

## Step 2
Set the supported short DHCP lease value and renew the client.

## Step 3
Make the client inactive and wait until `Active=false`.

## Step 4
Wait until lease expiry plus a 30-second grace period.

## Step 5
Enumerate Host rows and attempt to read the original Host row.

# Expected Results
1. Host is removed or becomes inaccessible according to platform policy.
2. Any stale data is inactive and lease-derived fields are no longer valid.

# Post Condition
Restore `ORIGINAL_LEASE_TIME` and reconnect the client.

---

# Test Case ID: DD-ADV-010
# Test Case: Static host is not removed by DHCP lease aging

# Objective
Verify DHCP lease expiry does not remove a static/non-DHCP Host entry.

# Preconditions
1. A Static or ReservedIP Host is present and active.

# Test Steps

## Step 1
Record Host instance and `AddressSource`.

## Step 2
Make the static client temporarily inactive.

## Step 3
Wait longer than a typical short DHCP lease interval.

## Step 4
Verify Host enumeration and read its MAC, IP, and AddressSource fields.

# Expected Results
1. Static Host remains present or follows documented non-DHCP aging policy.
2. It is not removed solely due to DHCP lease expiry.

# Post Condition
Restore static client connectivity and configuration.

---

# Test Case ID: DD-ADV-011
# Test Case: Host table remains coherent with mixed client scale

# Objective
Verify stable Host inventory under a representative mixed-client population.

# Preconditions
1. 16–32 wired and Wi-Fi clients are available.
2. All clients can obtain network connectivity.

# Test Steps

## Step 1
Connect all test clients and verify connectivity.

## Step 2
Read `HostNumberOfEntries` and enumerate all Host rows.

## Step 3
Verify MAC values are valid and unique unless multi-interface representation is declared.

## Step 4
Verify a sample of Host IPAddress and Active values.

## Step 5
Wait 60 seconds without topology changes and repeat enumeration.

# Expected Results
1. Host count is coherent with the active population.
2. No duplicate, phantom, or spurious Host rows appear.
3. Inventory remains stable over the observation interval.

# Post Condition
Disconnect test clients and restore baseline population.

---

# Test Case ID: DD-ADV-012
# Test Case: Presence detection enablement impacts presence state

# Objective
Verify Presence Detect RFC enablement controls presence state behavior.

# Preconditions
1. Presence Detect RFC and Host presence fields are accessible.

# Test Steps

## Step 1
Record `ORIGINAL_PRESENCE_ENABLE` and current presence fields.

## Step 2
Disable Presence Detect and read back the RFC and Host enable fields.

## Step 3
Perform a controlled leave/rejoin cycle.

## Step 4
Observe `RDK_PresenceActive` and `RDK_PresenceActiveLastChange`.

## Step 5
Enable Presence Detect and repeat the same cycle.

# Expected Results
1. RFC and LM-Lite enable fields synchronize.
2. Presence state behavior follows the platform configuration.

# Post Condition
Restore `ORIGINAL_PRESENCE_ENABLE`.

---

# Test Case ID: DD-ADV-013
# Test Case: WebPA notification and TR-181 subscriptions are gated consistently

# Objective
Verify notification controls and supported change indications.

# Preconditions
1. Presence Detect, WebPA, or RBUS notification interfaces are available as supported.

# Test Steps

## Step 1
Record original Presence Detect and WebPA notification states.

## Step 2
Disable Presence Detect and attempt to enable WebPA presence notifications.

## Step 3
Verify WebPA notification remains disabled or the write is rejected.

## Step 4
Enable Presence Detect and enable WebPA notifications.

## Step 5
Subscribe to HostNumberOfEntries and target presence fields if subscription support exists.

## Step 6
Join and leave a controlled client.

## Step 7
Compare notifications/events with final dmcli or RBUS state.

# Expected Results
1. WebPA notification is gated by Presence Detect enablement.
2. Supported subscriptions emit consistent state-change indications.
3. Unsupported notification capability is documented as a platform limitation.

# Post Condition
Restore original Presence Detect and WebPA notification states.

