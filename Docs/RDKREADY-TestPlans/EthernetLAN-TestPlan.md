# Ethernet LAN Test Plan (RDKREADY Format)

## Test Bed Configuration Requirements

- Client devices: 1 Ubuntu LAN client (wired Ethernet NIC), connected to any one LAN port of the DUT.
- Additional components: `iperf3` on the client and on the DUT (ETHLAN-010 to ETHLAN-024).
- Other dependencies: `nmcli` (NetworkManager) on the client with sudo rights.

**Client-connected port:** the client can be on any LAN port. `{i}` in this plan is `LAN_INTERFACE_NUMBER`, the `Device.Ethernet.Interface.` index of the port the client is connected to. Use it in every `Device.Ethernet.Interface.{i}` command.

### New Test Bed Configuration Variables

| Variable name | Description / purpose | Value or source |
|---|---|---|
| `ETHERNET_INTERFACE` | Ethernet NIC of the LAN client. All client pings and checks are bound to it with `-I $ETHERNET_INTERFACE`, because the client may have other connections. | Populated by user (for example `enx5ce931bd191b`) |
| `LAN_PORT_NAME` | Kernel name of the DUT LAN port the client is connected to. Used for the speed and duplex checks in `/sys/class/net/$LAN_PORT_NAME/`. | Populated by user (for example `lan1`) |
| `LAN_INTERFACE_NUMBER` | `Device.Ethernet.Interface.` index of the port the client is connected to. This is the `{i}` used in the plan. | Populated by user (for example `2`) |

## Test Case Count Summary

| Test subsection | Count |
|---|---:|
| Automatable tests | 24 |
| Advanced/Manual intervention tests | 8 |

## Test Subsections

### Automatable tests

---


# Test Case ID: ETHLAN-001
# Test Case Name: Ethernet Interface Enable Parameter Validation with Gateway Ping

# Objective

Verify that `Device.Ethernet.Interface.{i}.Enable` is readable and writable, the set value is reflected in the get, and the LAN client reaches the gateway only while `Enable` is `true`.

# Preconditions

1. DUT is running an RDK-B image and is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`) and has an IP from the DUT.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Get and store the initial value of `Device.Ethernet.Interface.{i}.Enable`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 6

Client: Ping the gateway on the Ethernet interface. Result should be 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 7

DUT: Set `Enable` to `false`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
```

## Step 8

DUT: Get `Enable` and confirm the set is reflected.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 9

Client: Ping the gateway. Result should be 100% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 10

DUT: Set `Enable` back to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 11

DUT: Get `Enable` and confirm the set is reflected.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 12

Client: Ping the gateway. Result should be 0% packet loss (retry after about 10 s if needed).

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

# Expected Results

1. `Enable` is `true` initially.
2. Gateway ping succeeds with 0% packet loss while `Enable` is `true`.
3. Set to `false` is reflected in the get (`false`).
4. Gateway ping fails with 100% packet loss while `Enable` is `false`.
5. Set to `true` is reflected in the get (`true`).
6. Gateway ping succeeds again with 0% packet loss.

# Post Condition

1. `Device.Ethernet.Interface.{i}.Enable` is restored to its initial value (`true`).
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-002
# Test Case Name: Internet Connectivity with Ethernet Interface Enable Toggle

# Objective

Verify that the DUT has internet access, and the LAN client has internet access only while `Device.Ethernet.Interface.{i}.Enable` is `true`.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. Record the initial value of `Device.Ethernet.Interface.{i}.Enable` for the final revert.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Check and store the initial value of `Enable`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 6

DUT: Set `Enable` to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 7

DUT: Check the internet ping from the DUT. It should succeed.

```
ping -c 3 google.com
```

## Step 8

Client: Check the internet ping from the client. It should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com | grep "0% packet loss"
```

## Step 9

DUT: Set `Enable` to `false` and confirm the set is reflected in the get.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 10

Client: Check the internet ping from the client. It should fail with 100% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com | grep "100% packet loss"
```

## Step 11

DUT: Check that the internet ping from the DUT still works.

```
ping -c 3 8.8.8.8
```

## Step 12

DUT: Revert `Enable` to the initial value stored in Step 5.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

# Expected Results

1. DUT internet ping succeeds in every state.
2. Client internet ping succeeds with 0% packet loss while `Enable` is `true`.
3. Client internet ping fails with 100% packet loss while `Enable` is `false`.
4. `Enable` is restored to its initial value.

# Post Condition

1. `Device.Ethernet.Interface.{i}.Enable` is restored to its initial value.
2. The client has internet connectivity.

---

# Test Case ID: ETHLAN-003
# Test Case Name: Ethernet Interface Status Validation with Enable Toggle

# Objective

Verify that `Device.Ethernet.Interface.{i}.Status` is `Up` when `Enable` is `true` and `Down` when `Enable` is `false`, and that the gateway ping from the client matches the status.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. Record the initial value of `Device.Ethernet.Interface.{i}.Enable` for the final revert.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Get and store the initial value of `Enable`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 6

DUT: Set `Enable` to `true` and confirm the set is reflected in the get.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 7

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 8

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 9

DUT: Toggle `Enable` to `false` and confirm the set is reflected in the get.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 10

DUT: Check `Status`. It should be `Down`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 11

Client: Gateway ping should fail with 100% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 12

DUT: Revert `Enable` to the initial value.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

# Expected Results

1. `Status` is `Up` when `Enable` is `true`.
2. Gateway ping succeeds with 0% packet loss while `Status` is `Up`.
3. `Status` is `Down` when `Enable` is `false`.
4. Gateway ping fails with 100% packet loss while `Status` is `Down`.
5. `Enable` is restored to its initial value.

# Post Condition

1. `Device.Ethernet.Interface.{i}.Enable` is `true` and `Status` is `Up`.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-004
# Test Case Name: LastChange Behaviour in Steady State and After Enable Toggle

# Objective

Verify that `Device.Ethernet.Interface.{i}.LastChange` counts up in steady state and resets after an admin change of `Enable`.

# Preconditions

1. DUT is fully booted and `Device.Ethernet.Interface.{i}.Status` is `Up`.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Get the initial value of `LastChange` and note it as A.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.LastChange
```

## Step 6

DUT: Wait 60 seconds.

```
sleep 60
```

## Step 7

DUT: Get `LastChange` again and confirm the value B is greater than A.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.LastChange
```

## Step 8

DUT: Check `Enable`. If it is `true`, continue with Step 9. If it is `false`, set it to `true` first.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 9

DUT: Toggle `Enable` to `false` and then to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 10

DUT: Get `LastChange`. It should be a small value, less than B.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.LastChange
```

## Step 11

DUT: Wait 60 seconds.

```
sleep 60
```

## Step 12

DUT: Get `LastChange` and confirm it is greater than the small value from Step 10.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.LastChange
```

## Step 13

Client: Gateway ping should succeed after the `LastChange` reset.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

# Expected Results

1. `LastChange` increases while the interface state is stable (B > A).
2. `LastChange` resets to a small value after the `Enable` toggle.
3. `LastChange` increases again after the reset.
4. Gateway ping succeeds with 0% packet loss.

# Post Condition

1. `Device.Ethernet.Interface.{i}.Enable` is `true` and `Status` is `Up`.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-005
# Test Case Name: CcspEthAgent Restart Recovery

# Objective

Verify that after restarting `CcspEthAgent`, the TR-181 Ethernet interface data and link reporting recover and stay accurate.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. `Device.Ethernet.Interface.{i}.Enable` is `true`.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Check `Enable`. If it is not `true`, set it to `true`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 6

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 7

DUT: Check `CurrentBitRate`. It should be non-zero. Note the value.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 8

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 9

DUT: Restart the Ethernet agent and confirm there is no error.

```
systemctl restart CcspEthAgent.service
```

## Step 10

DUT: Wait 5 seconds.

```
sleep 5
```

## Step 11

DUT: Check `Status`. It should still be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 12

DUT: Check `CurrentBitRate`. It should be non-zero and the same as in Step 7.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 13

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

# Expected Results

1. The agent restarts without error.
2. `Status` is `Up` before and after the restart.
3. `CurrentBitRate` is non-zero and unchanged after the restart.
4. Gateway ping succeeds with 0% packet loss before and after the restart.

# Post Condition

1. `CcspEthAgent` is running.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-006
# Test Case Name: Associated Device Listed on the Connected Port

# Objective

Verify that the connected client MAC is reported as an associated device on its port (`Interface.{i}`).

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 6

Client: Fetch the MAC address of the client Ethernet interface using the already defined function `get_lan_mac` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_MAC`.

```
get_lan_mac
```

## Step 7

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 8

DUT: Get the first associated device MAC of Ethernet interface {i}.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.X_RDKCENTRAL-COM_AssociatedDevice.1.MACAddress
```

## Step 9

Compare the MAC from Step 8 with the client MAC from Step 6. If they are the same, the test passes.

# Expected Results

1. `Status` is `Up`.
2. Gateway ping succeeds with 0% packet loss.
3. The first associated device MAC on `Interface.{i}` equals the client MAC (case-insensitive).

# Post Condition

1. No configuration change was made. Nothing to restore.

---

# Test Case ID: ETHLAN-007
# Test Case Name: CurrentBitRate Validation with Enable Toggle and Ping

# Objective

Verify that `CurrentBitRate` is non-zero while the link is up and `0` when the interface is down, that it returns to a non-zero value after the interface is enabled again, and that gateway and internet pings match each state.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. Record the initial value of `Device.Ethernet.Interface.{i}.Enable` for the final revert.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Check that `Enable` is `true`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 6

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 7

DUT: Check `CurrentBitRate`. It should be non-zero. Note the value.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 8

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 9

Client: Internet ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com
```

## Step 10

DUT: Set `Enable` to `false` and confirm the set is reflected in the get.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 11

DUT: Check `Status`. It should be `Down`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 12

DUT: Check `CurrentBitRate`. It should be `0`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 13

Client: Gateway ping should fail with 100% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 14

Client: Internet ping should fail with 100% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com
```

## Step 15

DUT: Revert `Enable` to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 16

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 17

DUT: Check `CurrentBitRate`. It should be non-zero and equal to the value in Step 7.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 18

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 19

Client: Internet ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com
```

# Expected Results

1. `CurrentBitRate` is non-zero while `Status` is `Up`.
2. `CurrentBitRate` is `0` while `Status` is `Down`.
3. `CurrentBitRate` returns to the initial non-zero value after `Enable` is set to `true`.
4. Gateway and internet pings succeed when the rate is non-zero and fail when the rate is `0`.

# Post Condition

1. `Device.Ethernet.Interface.{i}.Enable` is `true`.
2. The client has gateway and internet connectivity.

---

# Test Case ID: ETHLAN-008
# Test Case Name: Ethernet Connectivity After Factory Reset

# Objective

Verify that after a factory reset, the Ethernet interface comes `Up` and the LAN client reaches the gateway and the internet.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. SSH access to the DUT is available after Factory Reset.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Perform a factory reset. The DUT reboots by itself. Wait until it is fully up.

```
dmcli eRT setv Device.X_CISCO_COM_DeviceControl.FactoryReset string "Router,Wifi,VoIP,Dect,MoCA"
```

## Step 6

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 7

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP | grep "0% packet loss"
```

## Step 8

Client: Internet ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com | grep "0% packet loss"
```

# Expected Results

1. Factory reset completes and the DUT boots up.
2. `Status` is `Up` after the factory reset.
3. Gateway and internet pings succeed with 0% packet loss after the factory reset.

# Post Condition

1. DUT is running with default configuration.
2. The client has gateway and internet connectivity.

---

# Test Case ID: ETHLAN-009
# Test Case Name: Ethernet Connectivity After Reboot

# Objective

Verify that after a reboot, the Ethernet interface comes `Up` and the LAN client reaches the gateway and the internet.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. SSH access to the DUT is available after reboot.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Reboot the device. Wait until it is fully up.

```
reboot
```

## Step 6

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 7

Client: Gateway ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP | grep "0% packet loss"
```

## Step 8

Client: Internet ping should succeed with 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 google.com | grep "0% packet loss"
```

# Expected Results

1. The DUT reboots and boots up.
2. `Status` is `Up` after the reboot.
3. Gateway and internet pings succeed with 0% packet loss after the reboot.

# Post Condition

1. DUT is running with its configuration unchanged.
2. The client has gateway and internet connectivity.

---

# Common setup for ETHLAN-010 to ETHLAN-024 (link speed and duplex with iperf3)

**How to read the result:** use only the lines ending in `receiver` at the bottom of the iperf3 output. Ignore the `sender` lines. In `--bidir` there are two receiver lines (TX-C and RX-C). Add the two values to get the sum.

**Limits (20% tolerance, receiver values in Mbit/s):**

| Mode | Client to DUT | DUT to client | `--bidir` sum of receivers |
|------|---------------|---------------|----------------------------|
| 10 Half | 8 to 10 | 8 to 10 | 8 to 10 |
| 10 Full | 8 to 10 | 8 to 10 | 16 to 20 |
| 100 Half | 80 to 100 | 80 to 100 | 80 to 100 |
| 100 Full | 80 to 100 | 80 to 100 | 160 to 200 |
| 1000 Full | 800 to 1000 | 800 to 1000 | 1600 to 2000 |

Half duplex shares one wire, so the `--bidir` sum is 80% to 100% of the link speed. Full duplex has a wire per direction, so the sum is 80% to 100% of twice the link speed. In `--bidir`, each direction must also be above 0. Use `-O 2`, MTU 1500, and no other traffic on the link. Repeat up to 3 times and use the best result.

---

# Test Case ID: ETHLAN-010
# Test Case Name: Ethernet Link 10 Mbps Half Throughput - Client to DUT

# Objective

Verify that with the client limited to 10 Mbps Half, the DUT follows (`CurrentBitRate` 10, kernel `10/half`) and traffic from the client to the DUT reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 10 Mbps Half. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 10 802-3-ethernet.duplex half
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `10` and `half` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `10` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `10` and `half`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 8 to 10 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `10/half` and the DUT `CurrentBitRate` is `10`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `10/half`.
3. The receiver value is 8 to 10 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-011
# Test Case Name: Ethernet Link 10 Mbps Half Throughput - DUT to Client

# Objective

Verify that with the client limited to 10 Mbps Half, the DUT follows (`CurrentBitRate` 10, kernel `10/half`) and traffic from the DUT to the client (reverse mode) reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 10 Mbps Half. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 10 802-3-ethernet.duplex half
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `10` and `half` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `10` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `10` and `half`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 8 to 10 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 -R
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `10/half` and the DUT `CurrentBitRate` is `10`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `10/half`.
3. The receiver value is 8 to 10 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-012
# Test Case Name: Ethernet Link 10 Mbps Half Throughput - Bidirectional

# Objective

Verify that with the client limited to 10 Mbps Half, the DUT follows (`CurrentBitRate` 10, kernel `10/half`) and traffic in both directions at once reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 10 Mbps Half. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 10 802-3-ethernet.duplex half
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `10` and `half` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `10` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `10` and `half`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Add the two receiver values (TX-C and RX-C). The sum should be 8 to 10 Mbit/s and each direction above 0.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 --bidir
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `10/half` and the DUT `CurrentBitRate` is `10`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `10/half`.
3. The `--bidir` receiver sum is 8 to 10 Mbit/s with each direction above 0.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-013
# Test Case Name: Ethernet Link 10 Mbps Full Throughput - Client to DUT

# Objective

Verify that with the client limited to 10 Mbps Full, the DUT follows (`CurrentBitRate` 10, kernel `10/full`) and traffic from the client to the DUT reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 10 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 10 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `10` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `10` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `10` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 8 to 10 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `10/full` and the DUT `CurrentBitRate` is `10`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `10/full`.
3. The receiver value is 8 to 10 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-014
# Test Case Name: Ethernet Link 10 Mbps Full Throughput - DUT to Client

# Objective

Verify that with the client limited to 10 Mbps Full, the DUT follows (`CurrentBitRate` 10, kernel `10/full`) and traffic from the DUT to the client (reverse mode) reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 10 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 10 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `10` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `10` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `10` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 8 to 10 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 -R
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `10/full` and the DUT `CurrentBitRate` is `10`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `10/full`.
3. The receiver value is 8 to 10 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-015
# Test Case Name: Ethernet Link 10 Mbps Full Throughput - Bidirectional

# Objective

Verify that with the client limited to 10 Mbps Full, the DUT follows (`CurrentBitRate` 10, kernel `10/full`) and traffic in both directions at once reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 10 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 10 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `10` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `10` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `10` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Add the two receiver values (TX-C and RX-C). The sum should be 16 to 20 Mbit/s and each direction above 0.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 --bidir
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `10/full` and the DUT `CurrentBitRate` is `10`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `10/full`.
3. The `--bidir` receiver sum is 16 to 20 Mbit/s with each direction above 0.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-016
# Test Case Name: Ethernet Link 100 Mbps Half Throughput - Client to DUT

# Objective

Verify that with the client limited to 100 Mbps Half, the DUT follows (`CurrentBitRate` 100, kernel `100/half`) and traffic from the client to the DUT reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 100 Mbps Half. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 100 802-3-ethernet.duplex half
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `100` and `half` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `100` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `100` and `half`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 80 to 100 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `100/half` and the DUT `CurrentBitRate` is `100`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `100/half`.
3. The receiver value is 80 to 100 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-017
# Test Case Name: Ethernet Link 100 Mbps Half Throughput - DUT to Client

# Objective

Verify that with the client limited to 100 Mbps Half, the DUT follows (`CurrentBitRate` 100, kernel `100/half`) and traffic from the DUT to the client (reverse mode) reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 100 Mbps Half. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 100 802-3-ethernet.duplex half
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `100` and `half` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `100` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `100` and `half`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 80 to 100 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 -R
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `100/half` and the DUT `CurrentBitRate` is `100`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `100/half`.
3. The receiver value is 80 to 100 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-018
# Test Case Name: Ethernet Link 100 Mbps Half Throughput - Bidirectional

# Objective

Verify that with the client limited to 100 Mbps Half, the DUT follows (`CurrentBitRate` 100, kernel `100/half`) and traffic in both directions at once reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 100 Mbps Half. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 100 802-3-ethernet.duplex half
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `100` and `half` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `100` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `100` and `half`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Add the two receiver values (TX-C and RX-C). The sum should be 80 to 100 Mbit/s and each direction above 0.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 --bidir
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `100/half` and the DUT `CurrentBitRate` is `100`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `100/half`.
3. The `--bidir` receiver sum is 80 to 100 Mbit/s with each direction above 0.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-019
# Test Case Name: Ethernet Link 100 Mbps Full Throughput - Client to DUT

# Objective

Verify that with the client limited to 100 Mbps Full, the DUT follows (`CurrentBitRate` 100, kernel `100/full`) and traffic from the client to the DUT reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 100 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 100 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `100` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `100` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `100` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 80 to 100 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `100/full` and the DUT `CurrentBitRate` is `100`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `100/full`.
3. The receiver value is 80 to 100 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-020
# Test Case Name: Ethernet Link 100 Mbps Full Throughput - DUT to Client

# Objective

Verify that with the client limited to 100 Mbps Full, the DUT follows (`CurrentBitRate` 100, kernel `100/full`) and traffic from the DUT to the client (reverse mode) reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 100 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 100 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `100` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `100` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `100` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 80 to 100 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 -R
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `100/full` and the DUT `CurrentBitRate` is `100`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `100/full`.
3. The receiver value is 80 to 100 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-021
# Test Case Name: Ethernet Link 100 Mbps Full Throughput - Bidirectional

# Objective

Verify that with the client limited to 100 Mbps Full, the DUT follows (`CurrentBitRate` 100, kernel `100/full`) and traffic in both directions at once reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 100 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 100 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `100` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `100` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `100` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Add the two receiver values (TX-C and RX-C). The sum should be 160 to 200 Mbit/s and each direction above 0.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 --bidir
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `100/full` and the DUT `CurrentBitRate` is `100`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `100/full`.
3. The `--bidir` receiver sum is 160 to 200 Mbit/s with each direction above 0.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-022
# Test Case Name: Ethernet Link 1000 Mbps Full Throughput - Client to DUT

# Objective

Verify that with the client limited to 1000 Mbps Full, the DUT follows (`CurrentBitRate` 1000, kernel `1000/full`) and traffic from the client to the DUT reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 1000 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 1000 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `1000` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `1000` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `1000` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 800 to 1000 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `1000/full` and the DUT `CurrentBitRate` is `1000`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `1000/full`.
3. The receiver value is 800 to 1000 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-023
# Test Case Name: Ethernet Link 1000 Mbps Full Throughput - DUT to Client

# Objective

Verify that with the client limited to 1000 Mbps Full, the DUT follows (`CurrentBitRate` 1000, kernel `1000/full`) and traffic from the DUT to the client (reverse mode) reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 1000 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 1000 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `1000` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `1000` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `1000` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Receiver line should be 800 to 1000 Mbit/s.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 -R
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `1000/full` and the DUT `CurrentBitRate` is `1000`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `1000/full`.
3. The receiver value is 800 to 1000 Mbit/s.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

# Test Case ID: ETHLAN-024
# Test Case Name: Ethernet Link 1000 Mbps Full Throughput - Bidirectional

# Objective

Verify that with the client limited to 1000 Mbps Full, the DUT follows (`CurrentBitRate` 1000, kernel `1000/full`) and traffic in both directions at once reaches 80% to 100% of the expected rate. Then the link returns to the baseline speed S1.

# Preconditions

1. DUT is fully booted and the client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
2. The iperf3 server is running on the DUT by default.
3. The test bed variables `ETHERNET_INTERFACE`, `LAN_PORT_NAME` and `LAN_INTERFACE_NUMBER` are set, and `LAN_GATEWAY_IP`, `CLIENT_IP` and `CONNECTION_NAME` are fetched in the test steps.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

Client: Get the NetworkManager connection name of the Ethernet interface and store it as `CONNECTION_NAME`.

```
CONNECTION_NAME=$(nmcli -t -f NAME,DEVICE connection show --active | grep ":$ETHERNET_INTERFACE$" | cut -d: -f1)
echo "$CONNECTION_NAME"
```

## Step 6

DUT: Get and note the baseline speed (S1).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 7

Client: Limit the link to 1000 Mbps Full. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 1000 802-3-ethernet.duplex full
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 8

Client: Check the link. It should show `1000` and `full` (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed; cat /sys/class/net/$ETHERNET_INTERFACE/duplex
```

## Step 9

DUT: Check `CurrentBitRate`. It should be `1000` (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 10

DUT: Check the kernel link. It should show `1000` and `full`.

```
cat /sys/class/net/$LAN_PORT_NAME/speed; cat /sys/class/net/$LAN_PORT_NAME/duplex
```

## Step 11

Client: Run the iperf3 test. Add the two receiver values (TX-C and RX-C). The sum should be 1600 to 2000 Mbit/s and each direction above 0.

```
iperf3 -c $LAN_GATEWAY_IP -B $CLIENT_IP -t 10 -O 2 --bidir
```

## Step 12

Client: Restore auto-negotiation. It should print `Connection successfully activated`.

```
sudo nmcli connection modify "$CONNECTION_NAME" 802-3-ethernet.auto-negotiate yes 802-3-ethernet.speed 0 802-3-ethernet.duplex ""
sudo nmcli connection up "$CONNECTION_NAME"
```

## Step 13

Client: Check the speed. It should be the same as S1 (repeat for up to 15 seconds).

```
cat /sys/class/net/$ETHERNET_INTERFACE/speed
```

## Step 14

DUT: Check `CurrentBitRate`. It should be the same as S1 (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. The client shows `1000/full` and the DUT `CurrentBitRate` is `1000`.
2. The DUT kernel link `$LAN_PORT_NAME` shows `1000/full`.
3. The `--bidir` receiver sum is 1600 to 2000 Mbit/s with each direction above 0.
4. After the restore, the client speed and the DUT `CurrentBitRate` return to S1.

# Post Condition

1. The client link is back in auto-negotiation at the baseline speed S1.
2. The client has gateway connectivity.

---

### Advanced/Manual intervention tests

# Test Case ID: ETHLAN-025
# Test Case Name: Status with Cable Removed and Replugged

# Objective

Verify that `Status` never shows Up while no cable is connected, and shows Up after the cable is reconnected.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. Physical access to the client cable at the DUT LAN port `LAN_PORT_NAME` is available.

# Test Steps

## Step 1

Physical: Unplug the cable at the DUT LAN port `LAN_PORT_NAME` and wait 3 seconds.

## Step 2

DUT: Check `Status`. It should not be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 3

DUT: Check `Status` about 5 times over 10 seconds. It should never be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 4

Physical: Plug the cable back and wait up to 15 seconds.

## Step 5

DUT: Check `Status` (repeat for up to 15 seconds). It should be `Up` at least once.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

# Expected Results

1. `Status` is not `Up` while the cable is absent.
2. `Status` is `Up` after the cable is reconnected.

# Post Condition

1. The cable is connected.

---

# Test Case ID: ETHLAN-026
# Test Case Name: RBUS Event for Status Change on Cable Unplug and Replug (Optional)

# Objective

Check whether the DUT publishes an RBUS event when the LAN port `Status` changes on cable unplug and replug.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. Physical access to the client cable at the DUT LAN port `LAN_PORT_NAME` is available.
4. `EventSubscriber` is available on the DUT.

# Test Steps

## Step 1

DUT (terminal 1): Subscribe to the `Status` event. It should print `Subscribing to ...` with no error. Leave it running.

```
EventSubscriber TestClient Device.Ethernet.Interface.{i}.Status
```

## Step 2

DUT (terminal 2): Set `Enable` to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 3

DUT (terminal 2): Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 4

Physical: Unplug the cable and wait 15 seconds. Terminal 1 should print an event with `new_value='Down'`.

## Step 5

Physical: Plug the cable back and wait 15 seconds. Terminal 1 should print an event with `new_value='Up'`.

## Step 6

DUT (terminal 1): Stop the subscriber with Ctrl+C.

# Expected Results

1. `Status` is `Up` before the unplug.
2. One event is printed on unplug (`Down`) and one on replug (`Up`).
3. Note: this is RBUS value-change detection. RBUS re-reads the property and publishes when it changes. It is not an event pushed by the agent.

# Post Condition

1. The subscriber is stopped and the cable is connected.

---

# Test Case ID: ETHLAN-027
# Test Case Name: CurrentBitRate with Cable Unplug and Replug

# Objective

Verify that `CurrentBitRate` is 0 when the link is down and returns to the correct value S1 after the cable is reconnected, with no stale rate.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. Physical access to the client cable at the DUT LAN port `LAN_PORT_NAME` is available.

# Test Steps

## Step 1

DUT: Check `Status` (repeat for up to 30 seconds). It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 2

DUT: Get and note the baseline speed (S1) (repeat for up to 30 seconds).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 3

Physical: Unplug the client cable from the DUT LAN port `LAN_PORT_NAME`.

## Step 4

DUT: Check `CurrentBitRate` (repeat for up to 30 seconds). It should be `0`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

## Step 5

Physical: Plug the cable back.

## Step 6

DUT: Check `CurrentBitRate` (repeat for up to 30 seconds). It should be S1.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.CurrentBitRate
```

# Expected Results

1. `CurrentBitRate` is `0` while the link is down.
2. `CurrentBitRate` returns to S1 after the link returns.

# Post Condition

1. The cable is connected and the link is at the baseline speed S1.

---

# Test Case ID: ETHLAN-028
# Test Case Name: Ethernet Interface Stats Readable in Idle State

# Objective

Verify that all `Stats` parameters are readable, numeric, non-negative and never decrease while idle.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).

# Test Steps

## Step 1

DUT: List the `Stats` parameters. It should list 15 parameters (BytesSent/Received, PacketsSent/Received, ErrorsSent/Received, Unicast/Multicast/Broadcast packets, Discard packets and UnknownProtoPacketsReceived).

```
dmcli eRT getnames Device.Ethernet.Interface.{i}.Stats.
```

## Step 2

DUT: Get all `Stats` values. It should print `Execution succeed.` and every value should be a non-negative number (`Bytes*` is a string of digits).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.
```

## Step 3

DUT: Repeat Step 2 five times, 2 seconds apart. Values should be equal or increasing, never decreasing.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.
```

# Expected Results

1. All 15 `Stats` parameters are listed.
2. Every value is a non-negative number.
3. Values never decrease across the five reads.

# Post Condition

1. No configuration change was made. Nothing to restore.

---

# Test Case ID: ETHLAN-029
# Test Case Name: Ethernet Interface Stats Increase with Directed Traffic

# Objective

Verify that the `Stats` counters increase when traffic passes through the port.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. The iperf3 server is running on the DUT by default.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Get and save the baseline `Stats`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.
```

## Step 6

Client: Run iperf3 from the client to the DUT. Throughput should be above 0 Mbps.

```
iperf3 -c $LAN_GATEWAY_IP -t 30
```

## Step 7

Client: Run iperf3 from the DUT to the client (`-R`). Throughput should be above 0 Mbps.

```
iperf3 -c $LAN_GATEWAY_IP -t 30 -R
```

## Step 8

DUT: Get the `Stats` again. `BytesReceived`, `BytesSent`, `PacketsReceived` and `PacketsSent` should have increased, and the errors should be unchanged (at most +100).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.
```

## Step 9

Client and DUT: Repeat Steps 6 to 8 once more. The counters should increase again by a similar pattern.

# Expected Results

1. Throughput is above 0 Mbps in both directions.
2. The sent and received bytes and packets increase after each traffic round.
3. Errors stay unchanged (at most +100).

# Post Condition

1. No configuration change was made. Nothing to restore.

---

# Test Case ID: ETHLAN-030
# Test Case Name: Ethernet Interface Stats Across Link Down and Up

# Objective

Verify that `Stats` remain readable while the link is down and count traffic again after the link is restored.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. The iperf3 server is running on the DUT by default.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Get and save the baseline values (before).

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.BytesReceived
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.BytesSent
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.PacketsReceived
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.PacketsSent
```

## Step 6

DUT: Set `Enable` to `false`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
```

## Step 7

DUT: Check `Status` (repeat for up to 30 seconds). It should not be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 8

Client: Run iperf3 for 5 seconds. It should fail (cannot connect) or show 0 throughput.

```
iperf3 -c $LAN_GATEWAY_IP -t 5
```

## Step 9

DUT: Check `BytesReceived` and `BytesSent`. They should be readable numeric values.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.BytesReceived
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.BytesSent
```

## Step 10

DUT: Set `Enable` to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 11

DUT: Check `Status` (repeat for up to 60 seconds). It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 12

Client: Run iperf3 in both directions. Throughput should be above 0 Mbps in both.

```
iperf3 -c $LAN_GATEWAY_IP -t 20
iperf3 -c $LAN_GATEWAY_IP -t 20 -R
```

## Step 13

DUT: Get the four `Stats` values from Step 5 again. They should differ from the "before" values (increased), with no unexplained decrease.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.BytesReceived
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.BytesSent
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.PacketsReceived
dmcli eRT getv Device.Ethernet.Interface.{i}.Stats.PacketsSent
```

## Step 14

DUT: Revert `Enable` to the initial value.

# Expected Results

1. `Stats` are readable while the link is down.
2. iperf3 fails while the link is down and works in both directions after it is restored.
3. The counters increase after the traffic.

# Post Condition

1. `Enable` is restored to its initial value.

---

# Test Case ID: ETHLAN-031
# Test Case Name: Ethernet Link Flap via Enable with IP Reacquire

# Objective

Verify that after an admin link flap (`Enable` false then true) the client regains carrier, DHCP/IP and connectivity.

# Preconditions

1. DUT is fully booted.
2. One Ethernet client is connected to the client-connected port (`Device.Ethernet.Interface.{i}`).
3. `tcpdump` is available on the client with sudo rights, and a second client terminal can be used.
4. Record the initial value of `Device.Ethernet.Interface.{i}.Enable` for the final revert.

# Test Steps

## Step 1

DUT: Get the LAN gateway IP. The IP is shown on the `value:` field.

```
dmcli eRT getv Device.X_CISCO_COM_DeviceControl.LanManagementEntry.1.LanIPAddress
```

## Step 2

Client: Store the value from Step 1 (for example `10.0.0.1`).

```
LAN_GATEWAY_IP=<value from Step 1>
```

## Step 3

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (interface `$ETHERNET_INTERFACE`). Store the value after `OUTPUT:` as `CLIENT_IP`.

```
get_lan_ip_address
```

## Step 4

Client: Check that `CLIENT_IP` is retrieved and is in the same DHCP range as `LAN_GATEWAY_IP` (the first three octets are the same, for example `10.0.0.x`). If not, stop the test.

```
echo "$CLIENT_IP $LAN_GATEWAY_IP"
```

## Step 5

DUT: Check `Enable`. It should be `true`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 6

DUT: Check `Status`. It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 7

Client: Check the gateway ping. It should have 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 8

Client (second terminal): Start the DHCP capture and leave it running. No DHCP lines should appear yet.

```
sudo tcpdump -i $ETHERNET_INTERFACE -n -l -vvv 'udp and (port 67 or port 68)' 2>&1 | tee /tmp/dhcp_eth_flap.log | grep -E "DHCP-Message \(53\)|Your-IP|Requested-IP|Server-ID"
```

## Step 9

DUT: Set `Enable` to `false`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool false
```

## Step 10

DUT: Check `Status` (repeat for up to 10 seconds). It should not be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 11

Client: Check the carrier. It should be `0`.

```
cat /sys/class/net/$ETHERNET_INTERFACE/carrier
```

## Step 12

Wait 10 seconds.

```
sleep 10
```

## Step 13

DUT: Check `Enable`. It should be `false`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Enable
```

## Step 14

DUT: Set `Enable` to `true`.

```
dmcli eRT setv Device.Ethernet.Interface.{i}.Enable bool true
```

## Step 15

DUT: Check `Status` (repeat for up to 30 seconds). It should be `Up`.

```
dmcli eRT getv Device.Ethernet.Interface.{i}.Status
```

## Step 16

Client: Check the carrier. It should be `1`.

```
cat /sys/class/net/$ETHERNET_INTERFACE/carrier
```

## Step 17

Client: Fetch the client IP using the already defined function `get_lan_ip_address` (repeat for up to 60 seconds). The IP should be present again and in the same range as `LAN_GATEWAY_IP`.

```
get_lan_ip_address
```

## Step 18

Client: Check the capture terminal from Step 8 and stop it with Ctrl+C. After the link came back it should show, in this order: Request with Requested-IP `CLIENT_IP` (lease renew attempt), Discover with Requested-IP `CLIENT_IP`, Offer with Your-IP `CLIENT_IP` and Server-ID `LAN_GATEWAY_IP`, Request with Requested-IP `CLIENT_IP` and Server-ID `LAN_GATEWAY_IP`, ACK with Your-IP `CLIENT_IP` and Server-ID `LAN_GATEWAY_IP`.

## Step 19

Client: Check the gateway ping. It should have 0% packet loss.

```
ping -I $ETHERNET_INTERFACE -c 3 $LAN_GATEWAY_IP
```

## Step 20

Client: Check the internet ping. At least 2 of 3 replies are expected (1.1.1.1 is the Cloudflare public DNS server and nearly always answers ping).

```
ping -I $ETHERNET_INTERFACE -c 3 1.1.1.1
```

# Expected Results

1. `Status` goes Up, Down, Up and the client carrier goes 1, 0, 1.
2. The capture shows the DHCP exchange after the link returns.
3. The client IP is present again, in the same range as `LAN_GATEWAY_IP`.
4. Gateway ping has 0% packet loss and at least 2 of 3 internet pings succeed.

# Post Condition

1. `Enable` is `true` and the capture is stopped.

---

# Test Case ID: ETHLAN-032
# Test Case Name: Unused Port (No Cable) Values

# Objective

Verify that a LAN port with no cable reports `Status` Down, zero speed and no associated devices.

# Preconditions

1. DUT is fully booted.
2. Choose a LAN port with no cable connected, `Device.Ethernet.Interface.{n}` (for example `4`). It must not be the client-connected port `{i}`.

# Test Steps

## Step 1

DUT: Check `Status`. It should be `Down`.

```
dmcli eRT getv Device.Ethernet.Interface.{n}.Status
```

## Step 2

DUT: Check `CurrentBitRate`. It should be `0`.

```
dmcli eRT getv Device.Ethernet.Interface.{n}.CurrentBitRate
```

## Step 3

DUT: List the associated devices. There should be no instance.

```
dmcli eRT getnames Device.Ethernet.Interface.{n}.X_RDKCENTRAL-COM_AssociatedDevice.
```

# Expected Results

1. `Status` is `Down`.
2. `CurrentBitRate` is `0`.
3. No associated device is listed.

# Post Condition

1. No configuration change was made. Nothing to restore.
