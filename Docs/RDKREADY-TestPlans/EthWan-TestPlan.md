---
title: RDKREADY Test Plan - WAN Manager (Automatable + Manual)
user: 64983408-8011-7013-fc29-df10e6165acb
date: 2026-12-02
---

---
user: 64983408-8011-7013-fc29-df10e6165acb
module: WAN Manager
includes:
 - Automatable: WAN policy persistence across reboot
 - Automatable: Factory reset clears non-default WAN policy customization
 - Automatable: WAN Manager process restart recovery
 - Automatable: Interface.Reset triggers reconvergence without DM corruption
 - Automatable: VirtualInterface.Reset triggers reconvergence without DM corruption
 - Automatable: Ethernet Agent (WAN) process restart recovery
 - Automatable: Negative validation for WAN policy boundary values
 - Automatable: Optional DHCPv4 client: acquisition and TR-181 eventing on lease obtain (only if claimed)
 - Automatable: Optional DHCPv4 client: renew behavior is observable and correct (only if claimed)
 - Advanced/Manual: Optional AutoWAN TR-181 subtree presence and basic control semantics (only if claimed)
 - Advanced/Manual: Optional DHCPv4 client: Release behavior is observable and correct (only if claimed)
 - Advanced/Manual: Verify WAN Manager is aligned to the configured Ethernet WAN BaseInterface path
 - Advanced/Manual: Validate RBUS event emission for Ethernet WAN link status publication
 - Advanced/Manual: Validate Ethernet WAN link loss, recovery, and repeated link-flap handling
 - Advanced/Manual: WAN policy disable prevents WAN activation and is reversible
 - Advanced/Manual: Primary WAN selection follows priority ordering when multiple WAN candidates are enabled (no failover requirement)
 - Advanced/Manual: Optional failover: primary WAN down triggers backup selection and restores connectivity (only if claimed)
 - Advanced/Manual: Optional restore/failback: primary WAN return triggers stable failback after restoration delay (only if claimed)
 - Advanced/Manual: Optional DHCPv6 and Prefix Delegation: PD acquisition drives LAN IPv6 reachability (only if claimed)
 - Advanced/Manual: Optional DHCPv6/PD robustness across WAN down/up: no stale prefix remains active (only if claimed)
 - Advanced/Manual: Optional DHCP client instance mapping follows active WAN during failover (only if claimed)
 - Manual: Boot-time primary WAN selection from factory default policy
---

# RDKREADY Test Plan - WAN Manager

## Test Bed Configuration Requirements

Document the test bed needed to execute the plan:

**Device Under Test (DUT):** RDK-B gateway (Filogic-GW) running an RDK-B image, fully booted.

**WAN uplink:** Ethernet WAN connected to an upstream network with IPv4 internet access.

**LAN clients (required):**

 - **Wi-Fi LAN client:** 1 client associated to DUT SSID (e.g., `wificlient1`).

 - **Ethernet LAN client:** 1 client connected to DUT LAN port (e.g., `ethclient1`).

**Access method:** SSH/console access to DUT shell with ability to run `dmcli` commands.

**Additional components:** None.

**Dependencies:**

 - `dmcli` available on DUT.

 - CCSP components running (e.g., CR component `eRT.com.cisco.spvtg.ccsp.CR`).

 - LAN clients have `ping` and `nslookup` (or `dig`) installed.

### New Test Bed Configuration Variables

List any test-specific variables that must be introduced in the test bed configuration.

| Variable name | Description / purpose | Value or source |
| `PING_TARGET_IPV4` | Public IPv4 target for connectivity validation | e.g., `8.8.8.8` |
| `DNS_TEST_NAME` | FQDN used for DNS resolution validation | e.g., `www.example.com` |
| `DNS_SERVER_IPV4` | DNS server used for explicit resolver test | e.g., `8.8.8.8` (or system resolver) |
| `POLICY_TEST_PRIORITY` | Distinct priority value used to validate persistence/customization | e.g., `222` |
| `POLICY_TEST_TIMEOUT` | Distinct timeout value used to validate persistence/customization | e.g., `30` |
| `POLICY_INVALID_TIMEOUT_LOW` | Timeout below the supported minimum | `0` |
| `POLICY_INVALID_TIMEOUT_HIGH` | Timeout above the supported maximum | `4294967295` |
| `POLICY_INVALID_GROUP` | Unsupported WAN selection group | `999` |
| `POLICY_INVALID_PRIORITY` | Invalid priority type/value | `string INVALID` |

## Test Case Count Summary

| Test subsection | Count |
| Automatable tests | 10 |
| Advanced/Manual intervention tests | 12 |

## Test Subsections

### Automatable tests

Boot-time primary WAN selection from factory default policy

WAN policy persistence across reboot

Factory reset clears non-default WAN policy customization

WAN Manager process restart recovery

Interface.Reset triggers reconvergence without DM corruption

VirtualInterface.Reset triggers reconvergence without DM corruption

Ethernet Agent (WAN) process restart recovery

Negative validation for WAN policy boundary values

Optional DHCPv4 client: acquisition and TR-181 eventing on lease obtain (only if claimed)

Optional DHCPv4 client: renew behavior is observable and correct (only if claimed)

### Advanced/Manual intervention tests

Verify WAN Manager is aligned to the configured Ethernet WAN BaseInterface path

Validate RBUS event emission for Ethernet WAN link status publication

Validate Ethernet WAN link loss, recovery, and repeated link-flap handling

WAN policy disable prevents WAN activation and is reversible

Primary WAN selection follows priority ordering when multiple WAN candidates are enabled (no failover requirement)

Optional failover: primary WAN down triggers backup selection and restores connectivity (only if claimed)

Optional restore/failback: primary WAN return triggers stable failback after restoration delay (only if claimed)

Optional DHCPv6 and Prefix Delegation: PD acquisition drives LAN IPv6 reachability (only if claimed)

Optional DHCPv6/PD robustness across WAN down/up: no stale prefix remains active (only if claimed)

Optional DHCP client instance mapping follows active WAN during failover (only if claimed)

Optional AutoWAN TR-181 subtree presence and basic control semantics (only if claimed)

Optional DHCPv4 client: Release behavior is observable and correct (only if claimed)

**Reason for advanced  classification:** Involves WAN link Up/Down operations, ipv6 validations, RBUS ebents validation, Failover scenarios which require two interfaces. Detailed manual validation has not been performed.



---

# Test Case ID: TC-WAN-POLICY-PERSIST-REBOOT

# Test Case : WAN policy persistence across reboot

# Objective

Verify that WAN policy changes (enable/priority/timeout) applied to the primary WAN interface persist across reboot, and that WAN Manager deterministically restores WAN operation and routed IPv4 connectivity + DNS resolution after boot.

# Preconditions

DUT is running an RDK-B image and is fully booted.

Ethernet WAN uplink is connected to an upstream network providing IPv4 internet.

At least one LAN client is connected (Wi-Fi or Ethernet) for post-reboot connectivity validation.

SSH/console access to DUT is available to run `dmcli`.

Record baseline values before modification:

 - `Device.X_RDK_WanManager.Interface.1.Selection.Enable`
 - `Device.X_RDK_WanManager.Interface.1.Selection.Priority`
 - `Device.X_RDK_WanManager.Interface.1.Selection.Timeout`
 - `Device.X_RDK_WanManager.Interface.1.Selection.Status`

# Test Steps

## Step 1 — Capture baseline policy values

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Status
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Enable
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Priority
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Timeout
```

## Step 2 — Apply distinct WAN policy configuration

```sh
# Set distinct values
dmcli eRT setv Device.X_RDK_WanManager.Interface.1.Selection.Priority int 222
dmcli eRT setv Device.X_RDK_WanManager.Interface.1.Selection.Timeout uint 30
# Verify applied
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Priority
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Timeout
```

## Step 3 — Reboot the DUT using supported platform method

```sh
dmcli eRT setv Device.X_CISCO_COM_DeviceControl.RebootDevice string "Device"
```

Wait for reboot completion and allow stabilization interval (`STABILIZATION_INTERVAL_SEC`).

## Step 4 — Read back WAN policy configuration after reboot

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Status
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Enable
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Priority
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Timeout
```

## Step 5 — Verify WAN Manager restores Up/Active WAN state

At minimum verify selection status remains `Selected`.

Optional operational checks (if available in your build):

```sh
dmcli eRT getv Device.X_RDK_WanManager.CPEInterface.1.Wan.Status
dmcli eRT getv Device.X_RDK_WanManager.CPEInterface.1.Phy.Status
```

## Step 6 — Verify routed IPv4 connectivity and DNS resolution from a LAN client after reboot

```sh
ping -4 -I wlan0 -c 3 8.8.8.8
nslookup www.example.com 8.8.8.8
```

## Step 7 — Cleanup / restore

Restore baseline values captured in Step 1 if required by your test environment policy.

# Expected Results

WAN policy changes persist across reboot.

Post-boot policy values match the configured values (example: `Priority=222`, `Timeout=30`).

WAN Manager re-establishes an up/active WAN state without manual intervention.

A LAN client has working routed IPv4 connectivity after reboot (0% ping loss to `PING_TARGET_IPV4`).

A LAN client can resolve DNS for `DNS_TEST_NAME` after reboot (valid A/AAAA records returned).

# Post Condition

DUT remains operational with WAN selected and stable.

If cleanup was performed, WAN policy values are restored to baseline; otherwise, the DUT retains the configured policy values.

---

# Test Case ID: TC-WAN-POLICY-FACTORYRESET-CLEARS-CUSTOM

# Test Case : Factory reset clears non-default WAN policy customization

# Objective

Verify that a factory reset removes customized (non-default) WAN policy state and restores platform default/baseline WAN policy values, while still bringing up Ethernet WAN connectivity.

# Preconditions

DUT is running an RDK-B image and is fully booted.

Ethernet WAN uplink is connected to an upstream network providing IPv4 internet.

At least one LAN client is connected (Wi-Fi or Ethernet) for post-reset connectivity validation.

SSH/console access to DUT is available to run `dmcli`.

Record baseline/default values before customization:

 - `Device.X_RDK_WanManager.Interface.1.Selection.Priority`
 - `Device.X_RDK_WanManager.Interface.1.Selection.Timeout`
 - `Device.X_RDK_WanManager.Interface.1.Selection.Enable`
 - `Device.X_RDK_WanManager.Interface.1.Selection.Status`

# Test Steps

## Step 1 — Read baseline WAN policy values

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Status
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Enable
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Priority
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Timeout
```

## Step 2 — Apply a non-default WAN policy configuration change

```sh
# Apply distinct values
dmcli eRT setv Device.X_RDK_WanManager.Interface.1.Selection.Priority int 222
dmcli eRT setv Device.X_RDK_WanManager.Interface.1.Selection.Timeout uint 30
# Verify applied
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Priority
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Timeout
```

## Step 3 — Perform a factory reset of the DUT

```sh
dmcli eRT setv Device.X_CISCO_COM_DeviceControl.FactoryReset string "Router,Wifi"
```

Wait for reboot completion and allow stabilization interval (`STABILIZATION_INTERVAL_SEC`).

## Step 4 — Read back WAN policy values after factory reset

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Status
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Enable
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Priority
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Timeout
```

## Step 5 — Verify WAN connectivity using default EthWAN policy

```sh
ping -4 -I wlan0 -c 3 8.8.8.8
nslookup www.example.com 8.8.8.8
```

## Step 6 — Cleanup / restore

No cleanup required; factory reset is the restoration action.

# Expected Results

Customized WAN policy values are cleared by factory reset.

Post-reset WAN policy values return to platform defaults/documented baseline (example from logs: `Priority=1`, `Timeout=20`, `Enable=true`, `Status=Selected`).

DUT still establishes WAN connectivity using default EthWAN policy.

A LAN client has working routed IPv4 connectivity after factory reset (0% ping loss to `PING_TARGET_IPV4`).

A LAN client can resolve DNS for `DNS_TEST_NAME` after factory reset (valid A/AAAA records returned).

# Post Condition

DUT remains operational with default WAN policy state.

WAN is selected and connectivity is stable.

---

# Test Case ID: TC-BOOT-WAN-DEFAULT

# Test Case : Boot-time primary WAN selection from factory default policy

# Objective

Verify that from factory defaults the DUT deterministically selects and brings up an Ethernet WAN (EthWAN) and provides stable routed IPv4 connectivity and DNS resolution for LAN clients (Wi-Fi and Ethernet).

# Preconditions

DUT is running an RDK-B image and is fully booted.

Ethernet WAN uplink is connected to an upstream network providing IPv4 internet.

At least one Wi-Fi LAN client is connected to the DUT SSID.

At least one Ethernet LAN client is connected to a DUT LAN port.

SSH/console access to DUT is available to run `dmcli`.

# Test Steps

## Step 1 — Perform factory reset

```sh
dmcli eRT setv Device.X_CISCO_COM_DeviceControl.FactoryReset string "Router,Wifi,Firewall"
```

Wait for reboot completion and allow stabilization interval (`STABILIZATION_INTERVAL_SEC`).

## Step 2 — Verify default WAN Manager policy/objects exist for EthWAN

```sh
dmcli eRT getnames Device.X_RDK_WanManager.CPEInterface. true
dmcli eRT getv Device.X_RDK_WanManager.CPEInterface.
```

## Step 3 — Verify WAN operational status is active/up

```sh
dmcli eRT getv Device.X_RDK_WanManager.CPEInterface.1.Wan.Status
dmcli eRT getv Device.X_RDK_WanManager.CPEInterface.1.Phy.Status
```

## Step 4 — Verify IPv4 internet connectivity from a Wi-Fi LAN client (NAT)

```sh
ping -4 -I wlan0 -c 3 8.8.8.8
```

## Step 5 — Verify DNS resolution from a Wi-Fi LAN client

```sh
nslookup www.example.com 8.8.8.8
```

## Step 6 — Verify IPv4 internet connectivity from an Ethernet LAN client (NAT)

```sh
ip -4 addr show dev eth0
ping -4 -I eth0 -c 3 8.8.8.8
```

## Step 7 — Verify DNS resolution from an Ethernet LAN client

```sh
nslookup www.example.com 8.8.8.8
```

## Step 8 — Cleanup / restore

No cleanup required beyond ensuring the DUT remains in a stable post-factory-default state.

# Expected Results

After factory reset and stabilization interval, WAN Manager exposes a usable default WAN configuration for Ethernet WAN (EthWAN) in the data model.

WAN Manager reports Ethernet WAN operational status as **Up** (and PHY status **Up**) for the selected primary WAN.

A Wi-Fi LAN client can reach the IPv4 internet through NAT (0% ping loss to `PING_TARGET_IPV4`).

A Wi-Fi LAN client can resolve DNS for `DNS_TEST_NAME` (valid A/AAAA records returned).

An Ethernet LAN client can reach the IPv4 internet through NAT (0% ping loss to `PING_TARGET_IPV4`).

An Ethernet LAN client can resolve DNS for `DNS_TEST_NAME` (valid A/AAAA records returned).

# Post Condition

DUT remains operational with Ethernet WAN selected and Up.

Both Wi-Fi and Ethernet LAN clients retain working IPv4 connectivity and DNS resolution.

---

# Test Case ID: TC-WANMGR-PROC-RESTART-RECOVERY

# Test Case : WAN Manager process restart recovery

# Objective

Verify that restarting the WAN Manager service does not corrupt the WAN Manager data model, that v2 parameters become accessible again within a bounded time, the interface inventory remains coherent, and routed connectivity is restored automatically.

# Preconditions

DUT is running an RDK-B image and is fully booted.

Ethernet WAN uplink is connected and operational.

At least one LAN client is connected for post-recovery connectivity validation.

SSH/console access to DUT is available.

`RdkWanManager.service` is available on the DUT.

# Test Steps

## Step 1 — Capture baseline WAN Manager accessibility and inventory

```sh
dmcli eRT getv Device.X_RDK_WanManager.Enable
dmcli eRT getv Device.X_RDK_WanManager.InterfaceNumberOfEntries
dmcli eRT getnames Device.X_RDK_WanManager.Interface. true
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterfaceNumberOfEntries
```

Record the interface count, interface instance identifiers, and virtual interface instance identifiers.

## Step 2 — Restart the WAN Manager service

```sh
systemctl restart RdkWanManager.service
```

## Step 3 — Verify WAN Manager v2 parameters become accessible

Poll within `STABILIZATION_INTERVAL_SEC`:

```sh
dmcli eRT getv Device.X_RDK_WanManager.Enable
dmcli eRT getv Device.X_RDK_WanManager.InterfaceNumberOfEntries
```

## Step 4 — Re-enumerate interface inventory

```sh
dmcli eRT getnames Device.X_RDK_WanManager.Interface. true
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterfaceNumberOfEntries
```

Verify the inventory matches the baseline.

## Step 5 — Verify interface operational recovery

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.OperationalStatus
```

Observe until an operational/up-equivalent state is reached or the timeout expires.

## Step 6 — Verify IPv4 recovery

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

Observe until the value reaches `Up` or an acquired/up-equivalent state.

## Step 7 — Verify routed connectivity from the LAN client

```sh
ping -c 3 -w 2 10.0.0.13
```

## Step 8 — Cleanup / restore

No cleanup required.

# Expected Results

WAN Manager v2 parameters become accessible within the bounded recovery time.

`InterfaceNumberOfEntries` and all interface and virtual interface instance identifiers match the baseline.

The active interface returns to an operational/up-equivalent state.

`IPv4Status` returns to `Up`.

The LAN client reaches the WAN-side target with 0% packet loss.

No WAN Manager data model corruption or instance loss is observed.

# Post Condition

`RdkWanManager.service` is running.

WAN Manager inventory remains coherent and routed connectivity is stable.

---

# Test Case ID: TC-WAN-INTERFACE-RESET-RECONVERGENCE

# Test Case : Interface.Reset triggers reconvergence without DM corruption

# Objective

Verify that writing the Reset parameter of the primary Ethernet WAN interface triggers reconvergence without changing the WAN Manager interface inventory or corrupting the data model, and that routed connectivity is restored.

# Preconditions

DUT is running an RDK-B image and is fully booted.

Primary Ethernet WAN interface `Device.X_RDK_WanManager.Interface.1` is selected.

At least one LAN client is connected.

SSH/console access to DUT is available.

# Test Steps

## Step 1 — Capture interface count and identifiers

```sh
dmcli eRT getv Device.X_RDK_WanManager.InterfaceNumberOfEntries
dmcli eRT getnames Device.X_RDK_WanManager.Interface. true
```

Record the count and interface instance identifiers.

## Step 2 — Capture active interface state

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Status
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.OperationalStatus
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

## Step 3 — Trigger interface reset

```sh
dmcli eRT setv Device.X_RDK_WanManager.Interface.1.Reset bool true
```

## Step 4 — Revalidate interface inventory

```sh
dmcli eRT getv Device.X_RDK_WanManager.InterfaceNumberOfEntries
dmcli eRT getnames Device.X_RDK_WanManager.Interface. true
```

Verify the count and identifiers match the baseline.

## Step 5 — Verify interface reconvergence

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.OperationalStatus
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.Selection.Status
```

Observe until the interface reaches an operational/up-equivalent state and remains `Selected`, or until timeout.

## Step 6 — Verify IPv4 recovery

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

Observe until `IPv4Status` reaches `Up`.

## Step 7 — Verify routed connectivity

```sh
ping -c 3 -w 2 10.0.0.13
```

## Step 8 — Cleanup / restore

No cleanup required.

# Expected Results

The interface reset request is accepted successfully.

`InterfaceNumberOfEntries` and interface identifiers remain unchanged.

The primary Ethernet WAN interface remains selected and reconverges within the configured timeout.

`IPv4Status` returns to `Up`.

The LAN client reaches the WAN-side target with 0% packet loss.

No data model object is lost, duplicated, or corrupted.

# Post Condition

The primary WAN interface is selected and stable.

WAN Manager inventory remains unchanged and routed connectivity is available.

---

# Test Case ID: TC-WAN-VIRTUALINTERFACE-RESET-RECONVERGENCE

# Test Case : VirtualInterface.Reset triggers reconvergence without DM corruption

# Objective

Verify that writing Reset for the active virtual WAN interface triggers reconvergence without changing the virtual interface inventory or corrupting the WAN Manager data model, and that routed connectivity is restored.

# Preconditions

DUT is running an RDK-B image and is fully booted.

Primary Ethernet WAN interface and `VirtualInterface.1` are active.

At least one LAN client is connected.

SSH/console access to DUT is available.

# Test Steps

## Step 1 — Capture virtual interface inventory

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterfaceNumberOfEntries
dmcli eRT getnames Device.X_RDK_WanManager.Interface.1.VirtualInterface. true
```

Record the count and virtual interface instance identifiers.

## Step 2 — Capture active virtual interface state

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.Status
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

## Step 3 — Trigger virtual interface reset

```sh
dmcli eRT setv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.Reset bool true
```

## Step 4 — Revalidate virtual interface inventory

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterfaceNumberOfEntries
dmcli eRT getnames Device.X_RDK_WanManager.Interface.1.VirtualInterface. true
```

Verify the count and identifiers match the baseline.

## Step 5 — Verify IPv4 reconvergence

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

Observe until `IPv4Status` reaches `Up` or until timeout.

## Step 6 — Verify routed connectivity

```sh
ping -c 3 -w 2 10.0.0.13
```

## Step 7 — Cleanup / restore

No cleanup required.

# Expected Results

The virtual interface reset request is accepted successfully.

`VirtualInterfaceNumberOfEntries` and virtual interface identifiers remain unchanged.

`IPv4Status` returns to `Up` within the configured timeout.

The LAN client reaches the WAN-side target with 0% packet loss.

No virtual interface object is lost, duplicated, or corrupted.

# Post Condition

The active virtual WAN interface is operational.

WAN Manager virtual interface inventory remains unchanged and routed connectivity is stable.

---

# Test Case ID: TC-ETHAGENT-WAN-PROC-RESTART-RECOVERY

# Test Case : Ethernet Agent (WAN) process restart recovery

# Objective

Verify that restarting the Ethernet Agent used by the WAN interface does not corrupt WAN Manager state and that interface status, IPv4 service, and routed LAN-client connectivity recover automatically.

# Preconditions

DUT is running an RDK-B image and is fully booted.

Ethernet WAN link partner reports link up.

At least one LAN client is connected.

SSH/console access to DUT is available.

`CcspEthAgent.service` is installed and enabled.

# Test Steps

## Step 1 — Capture baseline WAN state

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.OperationalStatus
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.BaseInterfaceStatus
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

Record the baseline values while the physical link is up.

## Step 2 — Restart the Ethernet Agent service

```sh
systemctl restart CcspEthAgent.service
```

## Step 3 — Verify interface operational-state stabilization

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.OperationalStatus
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.BaseInterfaceStatus
```

Observe until values stabilize consistently with the actual link state or timeout expires.

## Step 4 — Verify IPv4 recovery

```sh
dmcli eRT getv Device.X_RDK_WanManager.Interface.1.VirtualInterface.1.IP.IPv4Status
```

Observe until the value reaches `Up` or an acquired/up-equivalent state.

## Step 5 — Verify WAN Manager inventory remains accessible

```sh
dmcli eRT getv Device.X_RDK_WanManager.InterfaceNumberOfEntries
dmcli eRT getnames Device.X_RDK_WanManager.Interface. true
```

## Step 6 — Verify routed connectivity

```sh
ping -c 3 -w 2 10.0.0.13
```

## Step 7 — Cleanup / restore

No cleanup required.

# Expected Results

`CcspEthAgent.service` restarts successfully.

WAN Manager interface objects remain accessible and coherent.

The Ethernet WAN status stabilizes consistently with the physical link-up state.

`IPv4Status` returns to `Up` within the configured timeout.

The LAN client reaches the WAN-side target with 0% packet loss.

No WAN Manager data model corruption is observed.

# Post Condition

Ethernet Agent and WAN Manager are operational.

Ethernet WAN and routed LAN-client connectivity remain stable.

# Test Case ID: TC-WAN-POLICY-BOUNDARY-NEGATIVE

# Test Case : Negative validation for WAN policy boundary values

## Objective

Verify that WAN Manager rejects unsupported boundary values and invalid data types for WAN selection timeout, group, and priority without corrupting the configuration, and that each parameter retains its previously valid value after a rejected write.

## Preconditions

DUT is running an RDK-B image and is fully booted.  
Primary WAN interface Device.X\_RDK\_WanManager.Interface.1 exists and is operational.  
SSH/console access to the DUT is available to run dmcli commands.  
WAN policy parameters are readable and currently contain valid values.  
The test automation captures the baseline values before issuing negative set requests.

## Test Steps

### Step 1 — Capture the valid baseline WAN policy values
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Timeout
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Group
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Priority  
Store the returned values for subsequent unchanged-value validation. Example observed values are Timeout=20 and Group=1.

### Step 2 — Attempt to set the selection timeout below the supported minimum
dmcli eRT setv Device.X\_RDK\_WanManager.Interface.1.Selection.Timeout uint 0  
Verify that the command returns CCSP\_ERR\_INVALID\_PARAMETER\_VALUE (9007), or that the DUT clamps the value only when such behavior is documented for the platform.

### Step 3 — Verify the timeout remains valid after the rejected low-boundary write
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Timeout  
Verify that the value matches the baseline captured in Step 1. Example observed value: 20.

### Step 4 — Attempt to set the selection timeout above the supported maximum
dmcli eRT setv Device.X\_RDK\_WanManager.Interface.1.Selection.Timeout uint 4294967295  
Verify that the command returns CCSP\_ERR\_INVALID\_PARAMETER\_VALUE (9007), or that the DUT clamps the value only when such behavior is documented for the platform.

### Step 5 — Verify the timeout remains valid after the rejected high-boundary write
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Timeout  
Verify that the value matches the baseline captured in Step 1. Example observed value: 20.

### Step 6 — Attempt to set an unsupported WAN selection group
dmcli eRT setv Device.X\_RDK\_WanManager.Interface.1.Selection.Group uint 999  
Verify that the command returns CCSP\_ERR\_INVALID\_PARAMETER\_VALUE (9007).

### Step 7 — Verify the WAN selection group remains unchanged
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Group  
Verify that the value matches the baseline captured in Step 1. Example observed value: 1.

### Step 8 — Attempt to set WAN priority using an invalid type and value
dmcli eRT setv Device.X\_RDK\_WanManager.Interface.1.Selection.Priority string INVALID  
Verify that the command returns CCSP\_ERR\_INVALID\_PARAMETER\_TYPE (9006).

### Step 9 — Verify WAN priority remains unchanged
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Priority  
Verify that the value matches the baseline captured in Step 1.

### Step 10 — Verify the policy remains internally consistent
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.Selection.Status
dmcli eRT getv Device.X\_RDK\_WanManager.Interface.1.OperationalStatus  
Verify that the interface remains selected/operational and that the rejected writes did not remove or corrupt the policy object.

### Step 11 — Cleanup / restore

No cleanup is normally required because all invalid writes must be rejected.  
If any platform clamps a value according to documented behavior, restore the baseline value captured in Step 1 and verify the restored value.

## Expected Results

Timeout value 0 is rejected with CCSP\_ERR\_INVALID\_PARAMETER\_VALUE (9007), or is clamped only to a documented valid minimum.  
Timeout value 4294967295 is rejected with CCSP\_ERR\_INVALID\_PARAMETER\_VALUE (9007), or is clamped only to a documented valid maximum.  
Unsupported Group value 999 is rejected with CCSP\_ERR\_INVALID\_PARAMETER\_VALUE (9007).  
Priority value supplied with type string is rejected with CCSP\_ERR\_INVALID\_PARAMETER\_TYPE (9006).  
Timeout, Group, and Priority retain their previously valid values after rejected writes.  
Out-of-range and invalid policy values do not corrupt the WAN Manager configuration, and the DUT maintains a consistent previously valid policy state.

## Post Condition

WAN policy parameters retain valid values.  
The primary WAN interface remains selected and operational.  
No WAN Manager configuration corruption is observed.

---

# Test Case ID: TC-WAN-BASEINTERFACE-ALIGNMENT

# Test Case : Verify WAN Manager is aligned to the configured Ethernet WAN BaseInterface path

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Involves WAN link Up/Down operations. Detailed manual validation has not been performed.

## Objective

Validate verify WAN Manager is aligned to the configured Ethernet WAN BaseInterface path.

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Read the WAN policy BaseInterface reference used for orchestration.

### Step 2 — Verify the referenced BaseInterface corresponds to an existing Ethernet interface instance in the exposed Ethernet Agent table.

### Step 3 — Subscribe to value-change events for the referenced base-interface operational-status parameter.

### Step 4 — Induce a link-state change on the physical WAN Ethernet connection using the controllable link partner.

### Step 5 — Verify a corresponding event is emitted for the subscribed base-interface status parameter.

## Expected Results

The configured BaseInterface points to a valid Ethernet interface object, and link-state changes generate observable status eventing on the subscribed parameter.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-RBUS-ETH-LINK-EVENT

# Test Case : Validate RBUS event emission for Ethernet WAN link status publication

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

RBUS events validations are not available now .

## Objective

Validate validate RBUS event emission for Ethernet WAN link status publication.

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Subscribe to value-change events for Ethernet interface operational-status parameters relevant to the WAN uplink.

### Step 2 — If the platform claims failover support, subscribe to value-change events for the EthernetWAN link-status parameter used by failover integration.

### Step 3 — Force the WAN Ethernet link down using the controllable link partner.

### Step 4 — Verify an RBUS value-change event is emitted for the link-down transition.

### Step 5 — Restore the WAN Ethernet link to the up state.

### Step 6 — Verify the Ethernet interface operational status changes to an up state and emits an RBUS event if supported by the build.

## Expected Results

Ethernet link transitions are reflected in TR-181 status updates and generate RBUS notifications for real state changes, without requiring polling-only observation.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-LINK-LOSS-RECOVERY-FLAP

# Test Case : Validate Ethernet WAN link loss, recovery, and repeated link-flap handling

### Category

Advanced/Manual intervention test.

### Reason for Advanced/Manual Classification

Involves WAN link Up/Down operations. Detailed manual validation has not been performed.

### Objective

Validate that WAN Manager correctly handles primary Ethernet WAN link loss, recovery, and repeated link flaps when the administratively enabled secondary WAN candidate is physically unavailable or unprovisioned. Verify that WAN Manager attempts candidate selection according to policy ordering, reports a clear Down or Not Ready state when no viable uplink exists, does not indicate false Internet connectivity, and successfully restores service when the primary WAN returns.

### Preconditions

DUT is fully booted and operating in a stable WAN Up/Active state.  
IPv4 connectivity and DNS resolution are working from a connected LAN client.  
Primary and secondary WAN policy instances are administratively enabled.  
The primary Ethernet WAN is physically connected and provisioned.  
The secondary WAN candidate is physically unavailable or unprovisioned.  
Primary WAN has a higher configured preference than the secondary WAN.  
The active WAN interface and current WAN Manager state have been recorded.  
The primary WAN link can be controlled through a physical or remotely managed link partner.  
WAN Manager, Ethernet Agent, routing, DNS, and LAN-client connectivity states can be monitored.

### Test Steps

#### Step 1 — Establish the baseline state

1. Verify that the primary Ethernet WAN interface reports an Up operational status.
2. Verify that WAN Manager reports the primary WAN as selected and in an Up/Active state.
3. Record the active WAN interface, WAN Manager operational status, default route, and DNS resolver configuration.
4. Verify successful IPv4 connectivity from a LAN client to an external IPv4 destination.
5. Verify successful DNS resolution from the LAN client.

#### Step 2 — Confirm that the secondary WAN is not viable

1. Verify that the secondary WAN candidate is administratively enabled in the WAN policy.
2. Verify that the secondary WAN is physically unavailable or unprovisioned.
3. Verify that the secondary WAN cannot currently provide valid routed Internet connectivity.
4. Record the secondary WAN interface operational status and provisioning state.

#### Step 3 — Force the primary Ethernet WAN link down

1. Force the primary WAN Ethernet link Down using the controllable link partner.
2. Verify that the primary Ethernet WAN interface operational status transitions to Down.
3. Verify that WAN Manager detects the primary WAN link-loss event.
4. Verify that the previously active primary WAN transitions to Down, Not Ready, or an equivalent non-operational state.

#### Step 4 — Validate candidate selection when no viable backup exists

1. Verify that WAN Manager evaluates or attempts to select the secondary WAN candidate according to the configured policy and priority ordering.
2. Verify that the unavailable or unprovisioned secondary WAN is not incorrectly reported as Active.
3. Verify that WAN Manager reports an overall Down, Not Ready, or equivalent non-operational status after determining that no viable uplink exists.
4. Verify that WAN Manager does not remain stuck in an initialization, selection, configuration, or misleading Active state beyond the expected selection timeout.
5. Verify that the DUT does not install or retain a default route that falsely indicates a usable Internet uplink.
6. Verify that the DUT does not retain stale DNS resolver configuration as an indication of active connectivity.
7. Verify that IPv4 connectivity from the LAN client fails during the WAN outage.
8. Verify that DNS resolution from the LAN client fails or is otherwise reported as unavailable during the outage.
9. Verify that the DUT does not advertise false-positive Internet connectivity to LAN clients.

#### Step 5 — Restore the primary WAN link

1. Restore the primary WAN Ethernet link to Up.
2. Verify that the primary Ethernet WAN interface operational status transitions to Up.
3. Verify that WAN Manager detects the restored primary WAN.
4. Verify that WAN Manager progresses through the applicable initialization, validation, and configuration states.
5. Verify that WAN Manager selects the primary WAN and returns to an Up/Active state.
6. Verify that the default route is restored through the primary WAN.
7. Verify that DNS resolver configuration is restored according to the primary WAN provisioning.
8. Verify that IPv4 connectivity from the LAN client is restored within the acceptable reconvergence time.
9. Verify that DNS resolution from the LAN client is restored within the acceptable reconvergence time.

#### Step 6 — Perform repeated primary WAN link-flap cycles

1. Keep the secondary WAN administratively enabled but physically unavailable or unprovisioned.
2. Perform multiple controlled primary WAN Ethernet link Down/Up cycles using a consistent interval.
3. For each primary WAN link-down cycle, verify that:
   - The primary Ethernet WAN interface transitions to Down.
   - WAN Manager detects the primary WAN link loss.
   - WAN Manager evaluates the secondary WAN according to policy ordering.
   - The secondary WAN is not incorrectly selected as Active.
   - WAN Manager transitions to Down, Not Ready, or an equivalent non-operational state.
   - The DUT does not provide false-positive routed Internet connectivity.
   - WAN Manager does not enter a stuck or misleading Active state.
4. For each primary WAN link-up cycle, verify that:
   - The primary Ethernet WAN interface transitions to Up.
   - WAN Manager detects primary WAN availability.
   - WAN Manager returns to an Up/Active state.
   - The default route and DNS resolver configuration are restored.
   - IPv4 connectivity and DNS resolution are restored from the LAN client.
5. Verify that no link-down or link-up event is missed during the flap sequence.
6. Verify that no inconsistent, duplicate, or stuck WAN state transition is observed.
7. Verify that every recovery completes within the acceptable reconvergence time.

#### Step 7 — Validate the final stable state

1. Leave the primary WAN Ethernet link in the Up state.
2. Verify that the primary Ethernet WAN interface remains Up.
3. Verify that WAN Manager remains in a stable Up/Active state on the primary WAN.
4. Verify that the secondary WAN remains administratively enabled but unavailable or unprovisioned.
5. Verify that the default route points to the primary WAN.
6. Verify stable IPv4 connectivity from the LAN client.
7. Verify stable DNS resolution from the LAN client.
8. Verify that no stale, inconsistent, or stuck WAN state remains after the repeated flap sequence.

### Expected Results

WAN Manager detects every primary Ethernet WAN link-down and link-up transition.  
When the primary WAN link goes Down, WAN Manager evaluates the secondary candidate according to the configured policy ordering.  
The unavailable or unprovisioned secondary WAN is not incorrectly reported as Active.  
When no viable WAN candidate exists, WAN Manager reports Down, Not Ready, or an equivalent non-operational state.  
The DUT does not report false-positive Internet connectivity or retain a misleading active WAN state during the outage.  
LAN-client IPv4 connectivity and DNS resolution are unavailable while no viable uplink exists.  
Restoring the primary WAN causes WAN Manager to return to a stable Up/Active state.  
The default route, DNS resolver configuration, IPv4 connectivity, and DNS resolution are restored within the acceptable reconvergence time.  
Repeated primary WAN link flaps do not result in missed events, inconsistent transitions, false Active states, or stuck WAN Manager states.  
After all flap cycles, the DUT returns to a stable primary WAN Up state without requiring manual recovery.

### Post Condition

The primary WAN Ethernet link is Up and operational.  
WAN Manager is in a stable Up/Active state using the primary WAN.  
The secondary WAN remains in its original administratively enabled but physically unavailable or unprovisioned state.  
IPv4 connectivity and DNS resolution are working from the LAN client.  
All temporary monitoring and event subscriptions are removed.

# Test Case ID: TC-WAN-POLICY-DISABLE-REVERSIBLE

# Test Case : WAN policy disable prevents WAN activation and is reversible

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Involves WAN link Up/Down operations. Detailed manual validation has not been performed.

## Objective

Validate wAN policy disable prevents WAN activation and is reversible.

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Disable the active WAN policy instance using TR-181 management.

### Step 2 — Verify WAN Manager transitions WAN operational status to a non-active state.

### Step 3 — Verify routed IPv4 connectivity from a LAN client is interrupted as expected.

### Step 4 — Re-enable the WAN policy instance using TR-181 management.

### Step 5 — Verify WAN Manager returns to an Up or Active state.

### Step 6 — Verify routed IPv4 connectivity and DNS resolution from a LAN client are restored.

## Expected Results

Disabling WAN policy predictably stops WAN service, and re-enabling it restores WAN operation and connectivity.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-PRIMARY-SELECTION-PRIORITY

# Test Case : Primary WAN selection follows priority ordering when multiple WAN candidates are enabled (no failover requirement)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Needs two wan interfaces. Detailed manual validation has not been performed.

## Objective

Validate primary WAN selection follows priority ordering when multiple WAN candidates are enabled (no failover requirement).

## Preconditions

Platform exposes at least two WAN-capable interface policy instances, and both uplinks can be presented as link-up.

## Test Steps

### Step 1 — Enable two WAN candidates and assign distinct priority values.

### Step 2 — Ensure both corresponding physical uplinks are simultaneously link-up and provisioned for connectivity.

### Step 3 — Trigger WAN Manager re-evaluation by rebooting the DUT or refreshing policy where supported.

### Step 4 — Verify WAN Manager selects the interface with higher preference according to priority ordering.

### Step 5 — Verify routed connectivity uses the selected primary interface as the uplink.

## Expected Results

When multiple candidates are enabled and available, WAN Manager deterministically selects the configured primary interface according to priority preference.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-OPTIONAL-FAILOVER

# Test Case : Optional failover: primary WAN down triggers backup selection and restores connectivity (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Needs two wan interfaces. Detailed manual validation has not been performed.

## Objective

Validate optional failover: primary WAN down triggers backup selection and restores connectivity (only if claimed).

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Verify primary and secondary WAN candidates are enabled with deterministic priority ordering.

### Step 2 — Establish stable connectivity on the primary WAN and record the active interface reported by WAN Manager.

### Step 3 — Force the primary WAN physical link down.

### Step 4 — Verify WAN Manager selects the backup WAN candidate as active within the expected selection window.

### Step 5 — Verify the DUT default route changes to the backup uplink.

### Step 6 — Verify DNS resolver configuration updates to align with backup-uplink provisioning.

### Step 7 — Verify a LAN client recovers Internet connectivity within the expected failover window.

## Expected Results

When failover is claimed, primary loss results in deterministic activation of the backup WAN, corresponding route and DNS switching, and restored client connectivity.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-OPTIONAL-FAILBACK

# Test Case : Optional restore/failback: primary WAN return triggers stable failback after restoration delay (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Needs two wan interfaces. Detailed manual validation has not been performed.

## Objective

Validate optional restore/failback: primary WAN return triggers stable failback after restoration delay (only if claimed).

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Restore the primary WAN physical link to the up state.

### Step 2 — Verify WAN Manager detects primary availability without immediate oscillation of the active interface.

### Step 3 — Verify failback occurs only after any configured restoration delay or stability criteria are satisfied.

### Step 4 — Verify the DUT default route and DNS resolver configuration return to primary-uplink provisioning after failback.

### Step 5 — Verify the DUT remains stable on the primary uplink for an extended observation interval.

## Expected Results

When failover is claimed, the DUT returns to primary WAN predictably, respects configured restoration-delay behavior, and remains stable after failback.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-OPTIONAL-DHCPV6-PD

# Test Case : Optional DHCPv6 and Prefix Delegation: PD acquisition drives LAN IPv6 reachability (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Need ipv6 suppport. Detailed manual validation has not been performed.

## Objective

Validate optional DHCPv6 and Prefix Delegation: PD acquisition drives LAN IPv6 reachability (only if claimed).

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Verify at least one DHCPv6 client instance is present in the TR-181 data model.

### Step 2 — Enable the DHCPv6 client for the active WAN interface and allow it to attempt prefix delegation.

### Step 3 — Subscribe to the DHCPv6 client Events parameter for the selected client instance.

### Step 4 — Verify the DHCPv6 client reports successful PD acquisition through Events and exposes delegated-prefix state in management-plane reporting.

### Step 5 — Verify the LAN receives a usable IPv6 prefix and the LAN client obtains a global IPv6 address.

### Step 6 — Verify the LAN client reaches an external IPv6 destination using the delegated-prefix path.

## Expected Results

When DHCPv6/PD is claimed, the DUT obtains prefix delegation, reports it through Events, and enables LAN IPv6 addressing and reachability.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-OPTIONAL-DHCPV6-PD-ROBUSTNESS

# Test Case : Optional DHCPv6/PD robustness across WAN down/up: no stale prefix remains active (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Need ipv6 suppport. Detailed manual validation has not been performed.

## Objective

Validate optional DHCPv6/PD robustness across WAN down/up: no stale prefix remains active (only if claimed).

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Force the WAN Ethernet link down.

### Step 2 — Verify the DHCPv6 client reports an event indicating lease loss or supported link-down handling.

### Step 3 — Verify the DUT withdraws or deprecates the previously delegated LAN IPv6 prefix within an acceptable interval.

### Step 4 — Restore the WAN Ethernet link to the up state.

### Step 5 — Verify the DHCPv6 client reacquires prefix delegation and reports new events.

### Step 6 — Verify the LAN client regains a usable global IPv6 address and IPv6 reachability after recovery.

## Expected Results

Prefix-delegation state is coherently updated across outages and does not leave stale or conflicting IPv6 prefix behavior on the LAN.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.


---

# Test Case ID: TC-WAN-OPTIONAL-DHCP-CLIENT-MAPPING

# Test Case : Optional DHCP client instance mapping follows active WAN during failover (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

Need ipv6 suppport. Detailed manual validation has not been performed.

## Objective

Validate optional DHCP client instance mapping follows active WAN during failover (only if claimed).

## Preconditions

DUT is fully booted with Ethernet WAN operational, required TR-181 objects exposed, a controllable WAN link partner available, and at least one LAN client connected.

## Test Steps

### Step 1 — Establish WAN connectivity on the primary uplink using DHCP provisioning.

### Step 2 — Record the DHCP client instance that is active and associated with the primary WAN interface.

### Step 3 — Force the primary WAN down to trigger failover.

### Step 4 — Verify DHCP client operation transitions to the backup WAN interface as reflected in client-interface association and Events.

### Step 5 — Restore the primary WAN to trigger failback if supported.

### Step 6 — Verify DHCP client operation returns to the primary WAN interface and the backup client state is stopped or released as appropriate.

## Expected Results

When failover is claimed, DHCP client instance association follows the active WAN during failover and failback, with inactive-client state stopped or released appropriately.

## Post Condition

Restore all WAN links and policies to their original valid configuration. Verify the DUT returns to a stable WAN Up/Active state and confirm applicable IPv4, DNS, and IPv6 connectivity.

# Test Case ID: TC-WAN-OPTIONAL-AUTOWAN-CONTROL

# Test Case : Optional AutoWAN TR-181 subtree presence and basic control semantics (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

The AutoWAN feature must be enabled for this test case to work. Detailed manual validation has not been performed.

## Objective

Verify that a platform claiming AutoWAN support exposes the EthernetWAN AutoWAN TR-181 subtree and provides consistent read/write control behavior with observable operational-mode reporting.

## Preconditions

Platform claims AutoWAN support.  
AutoWAN is enabled on the DUT.  
The EthernetWAN AutoWAN TR-181 subtree is exposed.  
SSH/console access is available to execute dmcli commands.  
Supported operational-mode values and the AutoWAN reconfiguration control parameter are known for the platform.

## Test Steps

### Step 1 — Verify AutoWAN subtree presence

Enumerate the platform-specific EthernetWAN AutoWAN TR-181 subtree and verify that the current mode, last-known mode, selected mode, and reconfiguration control parameters are present.

### Step 2 — Capture baseline operational-mode values

Read and record the current operational mode, last-known operational mode, selected operational mode, and AutoWAN control state.

### Step 3 — Configure a different supported selected mode

Set the selected operational mode to a supported value different from the baseline value. Verify that the write request succeeds or returns a clear platform-defined failure indication.

### Step 4 — Trigger AutoWAN reconfiguration

Trigger a WAN reconfiguration request through the platform-provided AutoWAN control parameter.

### Step 5 — Validate operational-mode reporting

Poll the current and last-known operational-mode parameters within the configured stabilization interval. Verify that the current operational mode becomes consistent with the selected mode, or that a clear failure indication is reported without leaving an inconsistent AutoWAN state.

### Step 6 — Restore the baseline mode

Restore the original selected operational mode, trigger reconfiguration if required, and verify that the reported operational state returns to the baseline configuration.

## Expected Results

When AutoWAN is claimed and enabled, the EthernetWAN AutoWAN TR-181 subtree is present.  
Current, last-known, and selected operational-mode values are readable.  
Supported selected-mode writes and reconfiguration requests provide consistent state transitions and operational-mode reporting.  
Unsupported or unsuccessful transitions return a clear failure indication without corrupting AutoWAN state.

## Post Condition

The original AutoWAN operational-mode configuration is restored and WAN connectivity is stable.

# Test Case ID: TC-WAN-OPTIONAL-DHCPV4-LEASE-ACQUISITION

# Test Case : Optional DHCPv4 client: acquisition and TR-181 eventing on lease obtain (only if claimed)

## Category

Automatable test.

## Objective

Verify that the active WAN DHCPv4 client is correctly associated with the active WAN interface, obtains an IPv4 lease, exposes the acquired addressing state through TR-181, reports lease acquisition through the Events parameter when supported, and provides routed IPv4 and DNS connectivity to LAN clients.

## Preconditions

The platform claims WAN DHCPv4 client support.  
A DHCPv4 server is reachable through the active WAN interface.  
At least one LAN client is connected to the DUT.  
SSH/console access is available to execute dmcli and Linux networking commands.  
The DHCPv4 client Events parameter is exposed if TR-181 eventing is supported by the build.

## Test Steps

### Step 1 — Verify DHCPv4 client presence

dmcli eRT getv Device.DHCPv4.ClientNumberOfEntries  
dmcli eRT getv Device.DHCPv4.Client.  
Verify that at least one DHCPv4 client instance is present.

### Step 2 — Verify association with the active WAN interface

dmcli eRT getv Device.DHCPv4.Client.1.Interface  
dmcli eRT getv Device.DHCPv4.Client.1.X_RDK_LinuxInterface  
dmcli eRT getv Device.X_RDK_WanManager.CurrentActiveInterface  
Verify that the DHCPv4 client interface matches the active WAN interface. Example observed value: erouter0.

### Step 3 — Subscribe to DHCPv4 client eventing when supported

Subscribe to value changes for Device.DHCPv4.Client.1.Events or the equivalent platform-supported DHCPv4 event parameter before initiating lease acquisition. Record whether event subscription is supported by the build.

### Step 4 — Enable the DHCPv4 client

dmcli eRT setv Device.DHCPv4.Client.1.Enable bool true  
Verify that the command succeeds.

### Step 5 — Verify lease acquisition and management-plane state

dmcli eRT getv Device.DHCPv4.Client.1.DHCPStatus  
dmcli eRT getv Device.DHCPv4.Client.1.IPAddress  
dmcli eRT getv Device.DHCPv4.Client.1.SubnetMask  
dmcli eRT getv Device.DHCPv4.Client.1.IPRouters  
dmcli eRT getv Device.DHCPv4.Client.1.DNSServers  
dmcli eRT getv Device.DHCPv4.Client.1.LeaseTimeRemaining  
Verify that DHCPStatus becomes Bound, the IP address and subnet mask are valid, at least one router and DNS server are reported, and the lease time is positive.

### Step 6 — Verify the acquired address on the Linux WAN interface

ip -4 addr show dev erouter0  
Verify that the IPv4 address assigned to erouter0 matches Device.DHCPv4.Client.1.IPAddress.

### Step 7 — Verify lease-acquisition eventing

Verify that the subscribed DHCPv4 Events parameter reports a successful lease-acquisition event. If the build does not expose DHCPv4 eventing, record the capability as unsupported rather than reporting a lease-acquisition failure.

### Step 8 — Verify LAN-client IPv4 connectivity and DNS resolution

ping -I enx1c61b451d7b2 -c 3 -W 1 1.1.1.1  
Verify that all three packets are received with 0% packet loss.  
Run the configured DNS-resolution command from the LAN client and verify that a valid response is returned.

## Expected Results

At least one DHCPv4 client instance is present and associated with the active WAN interface.  
The DHCPv4 client reaches Bound state and reports coherent IP address, subnet mask, router, DNS server, and lease-time values.  
The Linux WAN-interface address matches the DHCPv4 TR-181 address.  
When supported, lease acquisition generates an observable TR-181 event.  
The LAN client has functional routed IPv4 connectivity and DNS resolution using the acquired WAN lease.

## Post Condition

The DHCPv4 client remains enabled and Bound on the active WAN interface, and LAN-client connectivity remains stable.

# Test Case ID: TC-WAN-OPTIONAL-DHCPV4-RENEW

# Test Case : Optional DHCPv4 client: renew behavior is observable and correct (only if claimed)

## Category

Automatable test.

## Objective

Verify that a DHCPv4 renew request issued through TR-181 succeeds, produces observable lease-state information or eventing when supported, preserves coherent WAN addressing, and maintains or restores WAN connectivity without manual recovery.

## Preconditions

The platform claims WAN DHCPv4 client support.  
Device.DHCPv4.Client.1 is enabled, associated with the active WAN interface, and in Bound state.  
A valid IPv4 address, gateway, DNS server list, and positive lease time are present.  
The DHCPv4 client Events parameter is exposed if eventing is supported by the build.

## Test Steps

### Step 1 — Capture the baseline DHCPv4 lease state

dmcli eRT getv Device.DHCPv4.ClientNumberOfEntries  
dmcli eRT getv Device.DHCPv4.Client.1.Enable  
dmcli eRT getv Device.DHCPv4.Client.1.Interface  
dmcli eRT getv Device.DHCPv4.Client.1.X_RDK_LinuxInterface  
dmcli eRT getv Device.DHCPv4.Client.1.DHCPStatus  
dmcli eRT getv Device.DHCPv4.Client.1.IPAddress  
dmcli eRT getv Device.DHCPv4.Client.1.LeaseTimeRemaining  
Record the returned values.

### Step 2 — Subscribe to DHCPv4 eventing when supported

Subscribe to Device.DHCPv4.Client.1.Events or the equivalent platform-supported event parameter before triggering renewal.

### Step 3 — Trigger DHCPv4 renewal

dmcli eRT setv Device.DHCPv4.Client.1.Renew bool true  
Verify that the request succeeds.

### Step 4 — Verify renewed lease state

dmcli eRT getv Device.DHCPv4.Client.1.DHCPStatus  
dmcli eRT getv Device.DHCPv4.Client.1.LeaseTimeRemaining  
dmcli eRT getv Device.DHCPv4.Client.1.IPAddress  
Verify that the client returns to or remains in Bound state, LeaseTimeRemaining is positive, and the resulting IPv4 address is valid. The DHCP server may return the same address or a new valid address.

### Step 5 — Verify address consistency

ip -4 addr show dev erouter0  
Verify that the IPv4 address on erouter0 matches the address reported by Device.DHCPv4.Client.1.IPAddress.

### Step 6 — Verify observable renewal behavior

Verify that a renewal-related event or coherent lease-state update is observable through the supported management-plane parameters. If DHCPv4 eventing is not exposed by the build, record the eventing capability as unsupported and validate the state transition through DHCPStatus and LeaseTimeRemaining.

### Step 7 — Verify WAN connectivity after renewal

curl -4 --interface erouter0 -m 10 http://example.com/  
Verify that the request succeeds. Also verify routed IPv4 connectivity and DNS resolution from a LAN client.

## Expected Results

The DHCPv4 renew request succeeds.  
The client remains in or returns to Bound state with a valid IPv4 address and positive lease time.  
The TR-181 and Linux interface addressing states remain consistent.  
Renewal produces an observable event or coherent management-plane state update when supported.  
WAN and LAN-client connectivity remain functional or recover automatically without manual intervention.

## Post Condition

The DHCPv4 client is enabled and Bound, WAN addressing is valid, and routed IPv4 and DNS connectivity are operational.

# Test Case ID: TC-WAN-OPTIONAL-DHCPV4-RELEASE

# Test Case : Optional DHCPv4 client: Release behavior is observable and correct (only if claimed)

## Category

Advanced/Manual intervention test.

## Reason for Advanced/Manual Classification

A DHCPv4 release can make the WAN link unavailable and interrupt DUT connectivity. Detailed manual validation has not been performed.

## Objective

Verify that a DHCPv4 release request produces an observable and coherent transition to a non-bound WAN IPv4 state, and that restarting or re-enabling the DHCPv4 client restores the lease and connectivity without manual recovery.

## Preconditions

The platform claims WAN DHCPv4 release support through the management interface.  
The DHCPv4 client is enabled, associated with the active WAN interface, and in Bound state.  
A valid WAN IPv4 lease and LAN-client connectivity are present.  
Console or alternate management access is available because releasing the WAN lease can interrupt connectivity.

## Test Steps

### Step 1 — Capture the baseline lease and connectivity state

Read and record Device.DHCPv4.Client.1.DHCPStatus, IPAddress, SubnetMask, IPRouters, DNSServers, LeaseTimeRemaining, and the Linux WAN-interface address. Verify baseline routed IPv4 and DNS connectivity from a LAN client.

### Step 2 — Subscribe to DHCPv4 eventing when supported

Subscribe to Device.DHCPv4.Client.1.Events or the equivalent platform-supported DHCPv4 event parameter before triggering release.

### Step 3 — Trigger DHCPv4 release

Trigger the platform-supported DHCPv4 release operation through the management interface. Verify that the request is accepted.

### Step 4 — Verify non-bound addressing state

Verify that DHCPStatus transitions to a non-bound state and that WAN IPv4 addressing is cleared, invalidated, or otherwise reported as unavailable. Verify that stale routing or DNS state is not presented as functional connectivity.

### Step 5 — Verify release eventing

Verify that an observable release or lease-loss event is reported when supported by the build. If the event parameter is not exposed, record the capability as unsupported and validate the transition through DHCPStatus and addressing parameters.

### Step 6 — Re-enable or restart the DHCPv4 client

Re-enable the DHCPv4 client or invoke the supported DHCPv4 client restart operation to initiate lease reacquisition.

### Step 7 — Verify lease reacquisition

Verify that DHCPStatus returns to Bound and that a valid IP address, subnet mask, router, DNS server list, and positive lease time are reported. Verify that the Linux WAN-interface address matches TR-181 reporting.

### Step 8 — Verify connectivity recovery

Verify routed IPv4 connectivity and DNS resolution from a LAN client after lease reacquisition.

## Expected Results

The release operation produces an observable event or coherent management-plane transition to a non-bound state.  
WAN IPv4 addressing and related state are cleared or reported as unavailable without stale connectivity indications.  
Re-enabling or restarting the DHCPv4 client reacquires a valid lease.  
The DUT restores routed IPv4 and DNS connectivity without additional manual recovery.

## Post Condition

The DHCPv4 client is enabled and Bound with valid WAN addressing, and LAN-client IPv4 and DNS connectivity are restored.

