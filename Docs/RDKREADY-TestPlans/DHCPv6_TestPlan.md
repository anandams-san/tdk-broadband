# RDKREADY Test Plan: DHCPv6 Prefix Delegation and SLAAC

## Test Bed Configuration Requirements

![DHCPv6 test bed](IPv6Diagram.jpg)

The test bed is designed to validate IPv6 functionality on the DUT using an IPv6 Simulator connected to the WAN interface. The simulator, running on a Linux machine, obtains IPv6 connectivity from a mobile hotspot and provides DHCPv6-PD, SLAAC, and Router Advertisement services to the DUT. The DUT distributes IPv6 connectivity to Linux-based Ethernet and Wi-Fi clients as well as the Test Manager. Packet captures collected using tcpdump across the setup are analyzed through the Packet Analyzer Docker hosted on the TM machine. The Test Manager machine should be connected to DUT via ETHLAN port.


| Component | Count | Interface | Role |
|---|---:|---|---|
| DUT (RDK-B gateway) | 1 | `<dut_wan_interface>` (WAN), `<dut_lan_interface>` (ETHLAN) | DHCPv6 client (IA_NA, IA_PD) and LAN RA/SLAAC router |
| IPv6 Simulator (Linux, Docker) | 1 | `<simulator_wan_interface>` | Dibbler DHCPv6 server (IA_NA, IA_PD), `radvd`, WAN capture point, IPv6 ping target |
| Wired LAN Client (Linux, Docker) | 1 | `<lan_client_interface>` | SLAAC, DAD, RA and reachability checks |
| WiFi Client (Linux, Docker) | 1 | `<wifi_client_interface>` | SLAAC, DAD, RA and reachability checks |
| Test Manager machine (Linux) | 1 | IPv4 control network | Runs the Test Manager Docker and the Packet Analyzer Docker |

Captures are made with `tcpdump` on the host closest to the evidence: Simulator for DHCPv6/WAN traffic, DUT WAN only when DUT-side visibility is needed, client interface for RA, SLAAC, DAD and ICMPv6. Analysis runs on the Packet Analyzer; DUT pcaps are analysed on the DUT with `tcpdump` only.

### Tools and Dependencies

| Node | Required tools and dependencies |
|---|---|
| DUT | Built-in `tcpdump`, `dmcli`, `sysevent`, `ip`, `ps`, `dibbler-client`, `dibbler-server`; DHCPv6 client enabled (`Device.DHCPv6.Client.1`); IPv6 forwarding and WAN default route. |
| IPv6 Simulator | Docker container with host networking enabled and providing IPv6 to the DUT; Dibbler DHCPv6 server (IA_NA and IA_PD, editable `DIB_CONF`); `radvd`; `tcpdump`; SSH server; `sudo`; an IPv6 target answering ICMPv6 echo |
| Wired and WiFi Clients | Docker containers with `NET_ADMIN`/`NET_RAW`; `ip`, `sysctl`, `tcpdump`, `rdisc6` (ndisc6), `ping`, `dhclient`, `resolvectl`; WiFi client also `iw` and NetworkManager (`nmcli`); SSH server |
| Test Manager Docker | Test framework; SSH execute/transfer utility for the Simulator and clients; capture start/stop triggers on the correct host; pcap collection; result reporting |
| Packet Analyzer Docker | `tshark` and/or Scapy; Python 3; shared `PCAP_DIR` readable by the Test Manager |

Credentials (`PRIMARY_PSK`, SSH) are injected from secret storage and are not stored in the plan.

### Test Bed Configuration Variables

The variables listed here support the Automatable tests (TC-01–25); variables used only by the Advanced/Manual tests (TC-26–35) are defined within those tests.

| Variable name | Description / purpose | Value or source |
|---|---|---|
| `<simulator_wan_interface>` | Simulator interface facing the DUT WAN | Populated per test bed |
| `<dut_wan_interface>` | DUT WAN interface (confirm with `sysevent get current_wan_ifname` or `dmcli eRT getv Device.X_RDK_WanManager.CurrentActiveInterface`) | Populated per test bed |
| `<dut_lan_interface>` | DUT LAN bridge interface | Populated per test bed |
| `<lan_client_interface>` | Wired client interface | Populated per test bed |
| `<wifi_client_interface>` | WiFi client interface | Populated per test bed |
| `WAN_IPV6_TARGET` | WAN-side IPv6 address answering ICMPv6 echo (`<wan_ipv6_target>`) | Simulator address, populated by user |
| `SIMULATOR_SSH`, `LAN_CLIENT_SSH`, `WLAN_CLIENT_SSH` | SSH credentials (user@host and key/password) to reach the Simulator, LAN client and WLAN client | Populated by user; credentials injected from secret storage |
| `DIB_CONF` | Dibbler server configuration path on the Simulator | Populated by user |
| `DHCP_CLIENT_DIR` | Working directory for the active Dibbler DHCPv6 client on the DUT | Read from the client's process arguments; supplied firmware uses `/etc/dibbler/erouter0/` |
| `PRIMARY_SSID`, `PRIMARY_PSK` | DUT WiFi SSID and credential | Populated by user; PSK is a secret |
| `PCAP_DIR` | Shared pcap/results directory | Mounted in Test Manager and Packet Analyzer |
| `SLAAC_WAIT_SEC` | Client wait after RA/association before SLAAC checks | Default `30` |
| `T_RA_FIRST` | Maximum wait for the first RA where timed | Default `10` |
| `RENEW_WINDOW_WAIT_SEC` | Wait window for PD renewal checks | Default `300` |
| `PING_MAX_CONSEC_FAILS` | Tolerated consecutive ping failures during renewal | Default `3` |

For DUT prefix checks, each `dmcli` alternative below reads the WAN Manager virtual-interface prefix. Replace `<i>` and `<j>` with the instance numbers for the active WAN interface and its virtual interface; retain the `sysevent` command as an alternative. For WAN packet captures, populate `<dut_wan_interface>` using either `sysevent get current_wan_ifname` or `dmcli eRT getv Device.X_RDK_WanManager.CurrentActiveInterface`, then use that interface in place of the inline `sysevent` lookup.

**Note on reference test-bed values:** The addresses, prefixes and lifetimes written in the test steps and expected results (for example the delegated prefix `2601:9c0:d00:1170::/60`, lifetimes `86400`/`172800`, the `2001:db8:1111::/64` WAN pool and router lifetime `180`) are the values of the reference test bed, set up as described in [TDK-B IPv6 Simulator Setup](https://wiki.rdkcentral.com/pages/viewpage.action?pageId=502401407&spaceKey=TDK&title=TDK-B%2BIPv6%2BSimulator%2BSetup). For any other setup, substitute the values configured on the Simulator.

## Test Case Count Summary

| Test subsection | Count |
|---|---:|
| Automatable tests | 25 |
| Advanced/Manual intervention tests | 10 |

## Test Subsections

<details>
<summary><strong><span style="font-size: 1.25em;">Automatable tests (25)</span></strong></summary>

<details style="margin-left: 1.25em;">
<summary><strong><span style="font-size: 1.15em;">Set 1 - Standard Test Cases (TC-01–TC-15)</span></strong></summary>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-01: Baseline PD Acquisition on EthWAN with IA_PD</b></summary>


##### Test Case ID: DHCPV6-TC-01
##### Test Case : Baseline PD Acquisition on EthWAN with IA_PD

###### Objective

Validate that the DUT correctly requests and obtains IPv6 Prefix Delegation (IA_PD) from a DHCPv6 server on the WAN interface without requiring a reboot or manual service intervention. Verify the delegated prefix and lifetimes are correctly received and recorded.

###### Preconditions

1. DHCPv6-PD server configured on IPv6 Simulator to offer delegated prefix
2. DUT WAN interface (`<dut_wan_interface>`) is connected to Simulator via `<simulator_wan_interface>`
3. DHCPv6 prefix delegation support enabled on DUT
4. tcpdump available on DUT and Simulator
5. dmcli access available on DUT
6. Network connectivity from Simulator to DUT (SSH for file transfer if needed)

###### Test Steps

**Step 1: Start Packet Capture on Simulator**
- On **Simulator**:
```bash
sudo tcpdump -i <simulator_wan_interface> -s0 -w /tmp/tc01_wan_dhcpv6_icmp6.pcap '(udp port 546 or udp port 547) or icmp6' & echo $! > /tmp/tc01_wan_dhcpv6_icmp6.pid
```
- Expected output: tcpdump listening on `<simulator_wan_interface>`, process ID saved

**Step 2: Start Packet Capture on DUT WAN**
- On **DUT**:
```bash
tcpdump -i <dut_wan_interface> -s0 -w /tmp/tc01_dut_wan_dhcpv6_icmp6.pcap '(udp port 546 or udp port 547) or icmp6' & echo $! > /tmp/tc01_dut_wan_dhcpv6_icmp6.pid
```
- Expected output: tcpdump listening on `<dut_wan_interface>` (for example `erouter0`), process ID saved.

**Step 3: Enable DHCPv6 Prefix Delegation**
- On **DUT**:
```bash
dmcli eRT setv Device.DHCPv6.Client.1.RequestPrefixes bool true
```
- Expected output: `Execution succeed.`

**Step 4: Trigger DHCPv6 Renew/Solicit**
- On **DUT**:
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Renew bool true
```
- Expected output: `Execution succeed.`
- Wait 10-15 seconds for DHCPv6 exchange to complete

**Step 5: Stop Packet Capture on DUT**
- On **DUT**:
```bash
kill $(cat /tmp/tc01_dut_wan_dhcpv6_icmp6.pid)
```
- Expected output: "packets captured", "packets received by filter"

**Step 6: Stop Packet Capture on Simulator**
- On **Simulator**:
```bash
sudo kill $(cat /tmp/tc01_wan_dhcpv6_icmp6.pid)
```
- Expected output: Capture statistics (packets captured, received by filter)

**Step 7: Verify DHCPv6 Reply Contains IA_PD (Simulator)**
- On **Simulator**:
```bash
export PCAP=/tmp/tc01_wan_dhcpv6_icmp6.pcap
tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep 'dhcp6 reply' | grep -c 'IA_PD'
```
- Expected output: `1` (indicating at least one DHCPv6 Reply with IA_PD)

**Step 8: Verify DUT Requested IA_PD**
- On **Simulator**:
```bash
tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep -E 'dhcp6 (solicit|request|renew|rebind)' | grep -o 'IA_PD IAID:[0-9]*' | head -n 1
```
- Expected output: `IA_PD IAID:1` (or similar IAID value)

**Step 9: Extract Delegated Prefix and Lifetimes**
- On **Simulator**:
```bash
tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep 'dhcp6 reply' | grep -o 'IA_PD-prefix [0-9a-fA-F:]*/[0-9]* pltime:[0-9]* vltime:[0-9]*' | head -n 1
```
- Expected output: `IA_PD-prefix 2601:9c0:d00:1170::/60 pltime:86400 vltime:172800` (or similar)

**Step 10: Save Reference Prefix File**
- On **Simulator**:
```bash
tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep 'dhcp6 reply' | grep -o 'IA_PD-prefix [0-9a-fA-F:]*/[0-9]* pltime:[0-9]* vltime:[0-9]*' | head -n 1 | sed 's/IA_PD-prefix //; s/pltime://; s/vltime://' > /tmp/tc01_pd_ref.txt
cat /tmp/tc01_pd_ref.txt
```
- Expected output: `2601:9c0:d00:1170::/60 86400 172800` (prefix, preferred_lifetime, valid_lifetime)

**Step 11: Verify DHCPv6 Exchange on DUT**
- On **DUT**:
```bash
export PCAP=/tmp/tc01_dut_wan_dhcpv6_icmp6.pcap
tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep -o 'dhcp6 [a-z-]*'
```
- Expected output: 
  ```
  dhcp6 solicit
  dhcp6 advertise
  dhcp6 request
  dhcp6 reply
  ```

**Step 12: Packet Analysis and Verification**
**Validation Commands:**
```bash
# On DUT - Verify IPv6 PD configuration
dmcli eRT getv Device.DHCPv6.Client.1.IPv6Prefix
dmcli eRT getv Device.DHCPv6.Client.1.RequestPrefixes

# On DUT - Check received prefix on WAN
ip -6 addr show <dut_wan_interface>
ip -6 route show
```

**PCAP Analysis Points:**
- DHCPv6 Solicit (msgtype==1) sent from DUT with IA_PD option
- DHCPv6 Advertise (msgtype==2) received with available prefix
- DHCPv6 Request (msgtype==3) sent with selected IA_PD
- DHCPv6 Reply (msgtype==7) contains IA_PD with delegated prefix and lifetimes
- Prefix format: `<address>/<prefix_length>` (e.g., `2601:9c0:d00:1170::/60`)
- Lifetimes: preferred_lifetime and valid_lifetime both > 0


**Offline Packet Analysis Methods:**

**Option 1: Manual tshark Commands**
```bash
# Verify Reply contains IA_PD
tshark -r /tmp/tc01_wan_dhcpv6_icmp6.pcap -Y 'dhcpv6.msgtype==7 && dhcpv6.option.type==25' -c 1

# Verify DUT requested IA_PD (extract IAID)
tshark -r /tmp/tc01_wan_dhcpv6_icmp6.pcap -Y '(dhcpv6.msgtype==1 || dhcpv6.msgtype==3) && dhcpv6.option.type==25' -T fields -e dhcpv6.msgtype -e dhcpv6.ia_pd.iaid | head -n 1

# Extract delegated prefix and lifetimes
tshark -r /tmp/tc01_wan_dhcpv6_icmp6.pcap -Y 'dhcpv6.msgtype==7 && dhcpv6.option.type==26' -T fields -e dhcpv6.ia_prefix -e dhcpv6.ia_prefix.preflft -e dhcpv6.ia_prefix.validlft | head -n 1

# Display all DHCPv6 message types in sequence
tshark -r /tmp/tc01_wan_dhcpv6_icmp6.pcap -Y 'dhcpv6' -T fields -e frame.number -e frame.time -e dhcpv6.msgtype -e ipv6.src -e ipv6.dst
```


###### Expected Results

1. **DHCPv6 Reply Contains IA_PD:** Simulator captures show at least one DHCPv6 Reply (msgtype==7) with IA_PD option (option.type==25)
2. **DUT Requested IA_PD:** DUT sent Solicit or Request with IA_PD option containing valid IAID
3. **Delegated Prefix Valid:** Reply carries IA Prefix with positive preferred lifetime (pltime > 0) and valid lifetime (vltime > 0)
4. **Full DHCPv6 Exchange:** Packet sequence shows Solicit → Advertise → Request → Reply on both DUT and Simulator captures
5. **Reference Prefix Recorded:** File `/tmp/tc01_pd_ref.txt` contains prefix, preferred_lifetime, and valid_lifetime values

###### Post Condition

1. Packet captures are stopped on the DUT and the Simulator.
2. The reference file `/tmp/tc01_pd_ref.txt` is retained for the dependent test cases.
3. The DUT keeps the delegated prefix `2601:9c0:d00:1170::/60`.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-02: Prefix Persistence Across WAN Link Bounce</b></summary>


##### Test Case ID: DHCPV6-TC-02
##### Test Case : Prefix Persistence Across WAN Link Bounce

###### Objective

Validate that the DUT maintains the delegated IPv6 prefix without loss or change when the WAN link undergoes a brief down/up cycle (bounce), ensuring no DHCPv6 lease loss or prefix renewal.

###### Preconditions

1. DHCPV6-TC-01 (Baseline PD Acquisition) has been completed successfully
2. Reference prefix file exists: `/tmp/tc01_pd_ref.txt` from DHCPV6-TC-01
3. DUT has DHCPv6 client enabled and operational
4. dmcli access available on DUT
5. tcpdump available on DUT and Simulator
6. ip and sysevent tools available on DUT

###### Test Steps

**Step 1: Start Packet Capture on Simulator**
- On **Simulator**:
```bash
sudo tcpdump -i <simulator_wan_interface> -s0 -w /tmp/tc02_wan_dhcpv6_icmp6.pcap '(udp port 546 or udp port 547) or icmp6' & echo $! > /tmp/tc02_wan_dhcpv6_icmp6.pid
```

**Step 2: Start Packet Capture on DUT WAN**
- On **DUT**:
```bash
sysevent get current_wan_ifname
dmcli eRT getv Device.X_RDK_WanManager.CurrentActiveInterface
tcpdump -i $(sysevent get current_wan_ifname) -s0 -w /tmp/tc02_dut_wan_dhcpv6_icmp6.pcap '(udp port 546 or udp port 547) or icmp6' & echo $! > /tmp/tc02_dut_wan_dhcpv6_icmp6.pid
```
Use either interface lookup above to populate `<dut_wan_interface>`; the DMCLI value is the active interface name (for example, `erouter0`).

**Step 3: Record Current Delegated Prefix (Before Bounce)**
- On **DUT**:
```bash
for k in v6pref pref_pretm pref_vldtm; do echo "$k=$(sysevent get tr_$(sysevent get current_wan_ifname)_dhcpv6_client_$k)"; done | tee /tmp/tc02_prefix_before.txt
```
- Expected output: 
  ```
  v6pref=2601:9c0:d00:1170::/60
  pref_pretm=86400
  pref_vldtm=172800
  ```
- Equivalent TR-181 check (use for the same before/after comparison):
```bash
dmcli eRT getv Device.IP.Interface.1.IPv6Prefix.1.Prefix Device.IP.Interface.1.IPv6Prefix.1.X_CISCO_COM_PreferredLifetime Device.IP.Interface.1.IPv6Prefix.1.X_CISCO_COM_ValidLifetime
```
  Expected: `Prefix=2601:9c0:d00:1170::/60`, `PreferredLifetime=86400`, `ValidLifetime=172800`.

**Step 4: Trigger WAN Link Down**
- On **DUT**:
```bash
ip link set dev $(sysevent get current_wan_ifname) down
```
Note: `Device.Ethernet.Interface.<i>.Enable` is not a supported link-down mechanism on this platform; use `ip link`.

**Step 5: Wait and Bring Link Up**
- On **DUT**:
```bash
sleep 5; ip link set dev $(sysevent get current_wan_ifname) up
```

**Step 6: Wait for DHCPv6 to Stabilize**
- On **DUT**:
```bash
sleep 60
```

**Step 7: Record Delegated Prefix (After Bounce)**
- On **DUT**:
```bash
for k in v6pref pref_pretm pref_vldtm; do echo "$k=$(sysevent get tr_$(sysevent get current_wan_ifname)_dhcpv6_client_$k)"; done | tee /tmp/tc02_prefix_after.txt
```
- Expected output: Same as Step 3 (prefix unchanged)

**Step 8: Stop Simulator Capture**
- On **Simulator**:
```bash
sudo kill $(cat /tmp/tc02_wan_dhcpv6_icmp6.pid)
```

**Step 9: Stop DUT Capture**
- On **DUT**:
```bash
kill $(cat /tmp/tc02_dut_wan_dhcpv6_icmp6.pid)
```

**Step 10: Verify Prefix Consistency**
- On **DUT**:
```bash
diff /tmp/tc02_prefix_before.txt /tmp/tc02_prefix_after.txt && echo "PASS: Prefix unchanged" || echo "FAIL: Prefix changed"
```

**Step 11: Packet Analysis and Verification**
**Validation Commands:**
```bash
# On DUT - Compare before/after
diff /tmp/tc02_prefix_before.txt /tmp/tc02_prefix_after.txt

# If files differ, check what changed
cat /tmp/tc02_prefix_before.txt
cat /tmp/tc02_prefix_after.txt
```

**PCAP Analysis Points:**
- DHCPv6 message sequence after link up: Solicit → Advertise → Request → Reply
- No Release message between bounce and reacquisition
- Delegated prefix in Reply matches DHCPV6-TC-01 reference
- Positive lifetimes (pltime > 0, vltime > 0) maintained


**Offline Packet Analysis Methods:**

**Option 1: Manual tcpdump/tshark Commands**
```bash
# Verify DHCPv6 message sequence after bounce
export PCAP=/tmp/tc02_dut_wan_dhcpv6_icmp6.pcap
tcpdump -nn -tttt -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | sed -n 's/^\([0-9-]* [0-9:.]*\).*\(dhcp6 [a-z-]*\).*/\1 \2/p'
# Expected: dhcp6 solicit, dhcp6 advertise, dhcp6 request, dhcp6 reply

# Verify prefix matches DHCPV6-TC-01 reference
REF=$(awk '{print $1}' /tmp/tc01_pd_ref.txt)
NEW=$(tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep 'dhcp6 reply' | grep -o 'IA_PD-prefix [0-9a-fA-F:]*/[0-9]*' | tail -n 1 | awk '{print $2}')
[ "$REF" = "$NEW" ] && echo "PASS: Prefix consistent" || echo "FAIL: Prefix changed"

# Check for Release messages (should be 0)
tcpdump -nn -vv -r "$PCAP" 'udp port 546 or udp port 547' 2>/dev/null | grep -c 'dhcp6 release'
```


###### Expected Results

1. **Prefix Consistency:** Delegated prefix after bounce matches prefix before bounce (verified by diff output "PASS")
2. **Lifetimes Preserved:** pref_pretm and pref_vldtm remain positive and unchanged
3. **DHCPv6 Exchange on Bounce:** Packet capture shows Solicit → Advertise → Request → Reply after link up
4. **No Lease Loss:** No DHCPv6 Release message observed; prefix persists through bounce

###### Post Condition

1. Packet captures are stopped on the DUT and the Simulator.
2. The WAN link is up and the DUT holds the delegated prefix `2601:9c0:d00:1170::/60`.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-03: Wired LAN Client SLAAC Global Address and Default Route</b></summary>


##### Test Case ID: DHCPV6-TC-03
##### Test Case : Wired LAN Client SLAAC Global Address and Default Route

###### Objective

Validate that a wired LAN client can successfully generate a global IPv6 address via SLAAC based on the Router Advertisement from the DUT, and that the client's default route correctly points to the DUT's link-local address. The advertised prefix must be consistent with the WAN-delegated prefix from DHCPV6-TC-01.

###### Preconditions

1. DHCPV6-TC-01 (Baseline PD Acquisition) has been completed successfully
2. DHCPV6-TC-16 (LAN Router Advertisement After Wired Client Link-Up) has been completed successfully
3. Reference prefix file exists: `/tmp/tc01_pd_ref.txt` from DHCPV6-TC-01
4. DUT LAN interface (`<dut_lan_interface>`) is operational
5. Wired LAN client is connected to DUT LAN
6. LAN client interface has IPv6 enabled with accept_ra >= 1 and autoconf enabled
7. tcpdump or rdisc6 available on LAN client
8. Python 3 with ipaddress module available on analysis machine
9. SLAAC_WAIT_SEC timing parameter defined (default: 30 seconds)

###### Test Steps

**Step 1: Prepare LAN Client Interface**
- On **LAN Client**:
```bash
export LAN_IF=<lan_client_interface>
export SLAAC_WAIT_SEC=30
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.accept_ra=2
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.autoconf=1
```
- Expected: accept_ra=2, autoconf=1, disable_ipv6=0

**Step 2: Start DUT LAN RA Capture**
- On **DUT**:
```bash
tcpdump -i <dut_lan_interface> -U -s0 -w /tmp/tc03_dut_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc03_dut_lan_ra.pid
```

**Step 3: Start LAN Client RA Capture**
- On **LAN Client**:
```bash
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc03_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc03_lan_ra.pid
sleep 2
```

**Step 4: Trigger Router Solicitation**
- On **LAN Client**:
```bash
which rdisc6 || sudo apt-get install -y ndisc6
rdisc6 -1 <lan_client_interface>; echo "exit=$?"
```
- Expected output: Shows RA with Prefix, Autonomous address conf.=Yes, router lifetime > 0, exit=0

**Step 5: Wait for SLAAC Address Configuration**
- On **LAN Client**:
```bash
timeout $SLAAC_WAIT_SEC sh -c 'until ip -6 addr show dev '<lan_client_interface>' scope global | grep -q "inet6"; do sleep 1; done'; echo "exit=$?"
```
- Expected output: exit=0 (address configured within timeout)

**Step 6: Capture Client Global Addresses**
- On **LAN Client**:
```bash
ip -6 addr show dev <lan_client_interface> scope global > /tmp/tc03_ip6_addr.txt
cat /tmp/tc03_ip6_addr.txt
```
- Expected: At least one `inet6` line with dynamic/mngtmpaddr SLAAC flag

**Step 7: Capture Client Routes**
- On **LAN Client**:
```bash
ip -6 route show dev <lan_client_interface> > /tmp/tc03_ip6_route.txt
cat /tmp/tc03_ip6_route.txt
```
- Expected: Contains default route via link-local address

**Step 8: Stop Captures**
- On **LAN Client**:
```bash
sleep 5
sudo kill $(cat /tmp/tc03_lan_ra.pid)
```

- On **DUT**:
```bash
kill $(cat /tmp/tc03_dut_lan_ra.pid)
```

**Step 9: Packet Analysis and Verification**
**On Analysis Machine (after collecting pcap and state files):**

Extract RA source link-local address:
```bash
export PCAP=/tmp/tc03_lan_ra.pcap
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1 | awk '{print "RA_SRC=" $3}'
# Expected: RA_SRC=fe80::...
```

Extract advertised PIO prefix:
```bash
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -A1 'prefix info option' | grep -o '[0-9a-fA-F:]*/[0-9]*' | head -n 1
# Expected: 2601:9c0:d00:1170::/64 (or similar /64 within delegated /60)
```

Verify advertised prefix length is /64:
```bash
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep 'prefix info' | grep -o 'Flags.*auto' | head -n 1
# Expected: Flags [onlink, auto] (or similar)
```

Extract client global address (must be 2000::/3):
```bash
python3 -c 'import re,ipaddress; t=open("/tmp/tc03_ip6_addr.txt").read(); addrs=re.findall(r"inet6\s+([0-9a-f:]+)/\d+",t,re.I); gua=[a for a in addrs if ipaddress.IPv6Address(a) in ipaddress.IPv6Network("2000::/3")]; print("CLIENT_GUA=" + (gua[0] if gua else "NONE"))'
# Expected: CLIENT_GUA=2601:9c0:d00:1170:xxxx:xxxx:xxxx:xxxx
```

Verify default route gateway equals RA source:
```bash
python3 -c 'import re; ll=open("/tmp/tc03_ra_ll.txt").read().strip().lower(); r=open("/tmp/tc03_ip6_route.txt").read().lower(); m=re.search(r"^default via (\S+)",r,re.M); print("GW_MATCH=" + str((m.group(1)==ll) if m else False))'
# Expected: GW_MATCH=True
```

Verify client address is within advertised /64:
```bash
python3 -c 'import ipaddress; pfx=open("/tmp/tc03_ra_prefix.txt").read().split()[0]; net=ipaddress.IPv6Network(pfx+"/64", strict=False); addr=ipaddress.IPv6Address(open("/tmp/tc03_client_gua.txt").read().strip()); print("IN_PREFIX=" + str(addr in net))'
# Expected: IN_PREFIX=True
```

Verify advertised /64 is within delegated prefix from DHCPV6-TC-01:
```bash
python3 -c 'import ipaddress; pd=ipaddress.IPv6Network(open("/tmp/tc01_pd_ref.txt").read().split()[0], strict=False); pfx=open("/tmp/tc03_ra_prefix.txt").read().split()[0]; ra=ipaddress.IPv6Network(pfx+"/64", strict=False); print("PD_MATCH=" + str(ra.subnet_of(pd)))'
# Expected: PD_MATCH=True
```


**Offline Packet Analysis Methods:**

**Option 1: Manual tcpdump/tshark Commands**
```bash
export PCAP=/tmp/tc03_lan_ra.pcap

# Verify RAs on client link
tcpdump -nn -tttt -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null
# Expected: At least one RA from DUT link-local

# Extract RA source and prefix
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1 | awk '{print "RA_SRC=" $3}'
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep 'prefix info' | grep -o '[0-9a-fA-F:]*::/[0-9]*' | head -n 1

# Verify prefix flags (must include auto and onlink)
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -o 'Flags \[.*\]'
# Expected: Flags [onlink, auto]
```


###### Expected Results

1. **SLAAC Address Generated:** Client has at least one global-unicast address (2000::/3)
2. **Address Flags Correct:** Address marked as dynamic/mngtmpaddr (SLAAC-generated)
3. **Address Within Advertised Prefix:** Client address is within advertised /64
4. **Advertised Prefix Correct:** RA prefix is /64 within delegated /60
5. **Default Route Configured:** Client has default route via DUT link-local address
6. **Default Route Next-Hop Valid:** Next-hop matches RA source (DUT link-local)
7. **Prefix Delegation Consistency:** Advertised /64 is subnet of DHCPV6-TC-01 delegated prefix

###### Post Condition

1. Packet captures are stopped on the DUT and the LAN client.
2. The LAN client keeps its SLAAC address and default route.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-04: WiFi Client SLAAC Global Address and Default Route via rdisc6</b></summary>


##### Test Case ID: DHCPV6-TC-04
##### Test Case : WiFi Client SLAAC Global Address and Default Route via rdisc6

###### Objective

Validate that a WiFi client associated to the DUT private SSID can successfully generate a global IPv6 address via SLAAC based on the Router Advertisement from the DUT triggered by Router Solicitation (rdisc6), and that the client's default route correctly points to the DUT's link-local address. The advertised prefix must be consistent with the WAN-delegated prefix from DHCPV6-TC-01.

###### Preconditions

1. DHCPV6-TC-01 (Baseline PD Acquisition) has been completed successfully
2. Reference prefix file exists: `/tmp/tc01_pd_ref.txt` from DHCPV6-TC-01
3. DUT LAN interface (`<dut_lan_interface>`) is operational
4. DUT WiFi SSID is configured and broadcasting
5. WiFi client is already associated to DUT private SSID
6. WiFi client interface has IPv6 enabled with disable_ipv6=0
7. NetworkManager available on WiFi client with ipv6.method=auto
8. tcpdump available on both DUT and WiFi client
9. rdisc6 (ndisc6 package) available on WiFi client
10. Python 3 with ipaddress module available on analysis machine

###### Test Steps

**Step 1: Prepare WiFi Environment**
- On **WiFi Client**:
```bash
export WIFI_IF=<wifi_client_interface>
export SLAAC_WAIT_SEC=30

# Verify WiFi association
iw dev <wifi_client_interface> link | grep 'Connected to|SSID'
# Expected: Connected to <BSSID>, SSID = <DUT-SSID>

# Verify IPv6 is enabled
sysctl net.ipv6.conf.<wifi_client_interface>.disable_ipv6
# Expected: 0

# Verify network method is auto (SLAAC)
nmcli -g ipv6.method connection show "$PRIMARY_SSID"
# Expected: auto

# Ensure rdisc6 is available
which rdisc6 || sudo apt-get install -y ndisc6
```

**Step 2: Clean Up Previous Captures**
- On **WiFi Client**:
```bash
sudo rm -f /tmp/tc04_wifi_ra.pcap /tmp/tc04_wifi_ra.pid
```

**Step 3: Start DUT LAN Capture**
- On **DUT**:
```bash
tcpdump -i <dut_lan_interface> -U -s0 -w /tmp/tc04_dut_lan_ra.pcap 'icmp6 and (ip6[40] == 133 or ip6[40] == 134)' & echo $! > /tmp/tc04_dut_lan_ra.pid
```

**Step 4: Start WiFi Client RA Capture**
- On **WiFi Client**:
```bash
sudo tcpdump -i <wifi_client_interface> -U -s0 -w /tmp/tc04_wifi_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc04_wifi_ra.pid
sleep 2
```

**Step 5: Trigger Router Solicitation**
- On **WiFi Client**:
```bash
rdisc6 -1 <wifi_client_interface>; echo "exit=$?"
```
- Expected output: Shows RA with Prefix, Autonomous address conf.=Yes, router lifetime > 0, exit=0
- Note: If rdisc6 times out, WiFi multicast loss may have occurred; retry once

**Step 6: Wait for SLAAC Address Configuration**
- On **WiFi Client**:
```bash
timeout $SLAAC_WAIT_SEC sh -c 'until ip -6 addr show dev '<wifi_client_interface>' scope global | grep -q "inet6"; do sleep 1; done'; echo "exit=$?"
```
- Expected output: exit=0 (address configured within timeout)

**Step 7: Capture Client Global Addresses**
- On **WiFi Client**:
```bash
ip -6 addr show dev <wifi_client_interface> > /tmp/tc04_ip6_addr.txt
cat /tmp/tc04_ip6_addr.txt
```
- Expected: At least one `inet6` line with global-unicast address

**Step 8: Capture Client Routes**
- On **WiFi Client**:
```bash
ip -6 route show dev <wifi_client_interface> > /tmp/tc04_ip6_route.txt
cat /tmp/tc04_ip6_route.txt
```
- Expected: Contains default route via link-local address

**Step 9: Stop Captures**
- On **WiFi Client**:
```bash
sleep 5
sudo kill $(cat /tmp/tc04_wifi_ra.pid)
```

- On **DUT**:
```bash
kill $(cat /tmp/tc04_dut_lan_ra.pid)
```

**Step 10: Packet Analysis and Verification**
**On Analysis Machine (after collecting pcap and state files):**

Verify SLAAC-derived global-unicast address exists:
```bash
grep -Eq 'inet6 ([23][0-9a-fA-F:]+)/64 ' /tmp/tc04_ip6_addr.txt; echo "exit=$?"
# Expected: exit=0
```

Verify default route via link-local:
```bash
grep -Eq '^default via fe80:' /tmp/tc04_ip6_route.txt; echo "exit=$?"
# Expected: exit=0
```

Extract RA source link-local address:
```bash
export PCAP=/tmp/tc04_wifi_ra.pcap
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1 | awk '{print "RA_SRC=" $3}'
# Expected: RA_SRC=fe80::...
```

Extract advertised PIO prefix:
```bash
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep 'prefix info' | grep -o '[0-9a-fA-F:]*::/[0-9]*' | head -n 1
# Expected: 2601:9c0:d00:1170::/64 (or similar /64 within delegated /60)
```

Verify default route gateway equals RA source:
```bash
python3 -c 'import re; ll=open("/tmp/tc04_ra_lladdr.txt").read().strip().lower(); r=open("/tmp/tc04_ip6_route.txt").read().lower(); m=re.search(r"^default via (\S+)",r,re.M); print("GW_MATCH=" + str((m.group(1)==ll) if m else False))'
# Expected: GW_MATCH=True
```

Verify WiFi addresses within advertised /64:
```bash
python3 -c 'import ipaddress,re; pfx,plen=open("/tmp/tc04_pio.txt").read().split(); net=ipaddress.IPv6Network(pfx+"/"+plen, strict=False); addrs=re.findall(r"inet6\s+([0-9a-fA-F:]+)/",open("/tmp/tc04_ip6_addr.txt").read()); hit=[a for a in addrs if ipaddress.IPv6Address(a) in net and ipaddress.IPv6Address(a) in ipaddress.IPv6Network("2000::/3")]; print("ADDR_IN_PREFIX=" + str(bool(hit)))'
# Expected: ADDR_IN_PREFIX=True
```

Verify advertised /64 is within delegated prefix from DHCPV6-TC-01:
```bash
python3 -c 'import ipaddress; pd=ipaddress.IPv6Network(open("/tmp/tc01_pd_ref.txt").read().split()[0], strict=False); pfx=open("/tmp/tc04_pio.txt").read().split()[0]; ra=ipaddress.IPv6Network(pfx+"/64", strict=False); print("PD_MATCH=" + str(ra.subnet_of(pd)))'
# Expected: PD_MATCH=True
```


**Offline Packet Analysis Methods:**

**Option 1: Manual tcpdump/tshark Commands**
```bash
export PCAP=/tmp/tc04_wifi_ra.pcap

# Verify RAs on WiFi client
tcpdump -nn -tttt -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -E 'router advertisement|router lifetime|prefix info'
# Expected: At least one RA from DUT link-local

# Extract RA source and prefix
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1 | awk '{print "RA_SRC=" $3}'
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep 'prefix info' | grep -o '[0-9a-fA-F:]*::/[0-9]*' | head -n 1

# Verify prefix flags (must include auto and onlink)
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -o 'Flags \[.*\]'
# Expected: Flags [onlink, auto]
```


###### Expected Results

1. **WiFi Association Active:** WiFi client currently associated to DUT private SSID
2. **SLAAC Address Generated:** Client has at least one global-unicast address (2000::/3)
3. **Address Flags Correct:** Address marked with SLAAC flag (dynamic)
4. **Address Within Advertised Prefix:** Client address is within advertised /64
5. **Advertised Prefix Correct:** RA prefix is /64 within delegated /60
6. **Default Route Configured:** Client has default route via DUT link-local address
7. **Default Route Next-Hop Valid:** Next-hop matches RA source (DUT link-local)
8. **Prefix Delegation Consistency:** Advertised /64 is subnet of DHCPV6-TC-01 delegated prefix
9. **Router Solicitation Processed:** rdisc6 exit code 0

###### Post Condition

1. Packet captures are stopped on the DUT and the WiFi client.
2. The WiFi client stays associated with its SLAAC address and default route.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-05: DHCPv6 WAN Address Assignment (IA_NA)</b></summary>


##### Test Case ID: DHCPV6-TC-05
##### Test Case : DHCPv6 WAN Address Assignment (IA_NA)

###### Objective

Verify that the DUT obtains and installs a WAN IPv6 address using DHCPv6 IA_NA (Solicit, Advertise, Request, Reply) and that the DHCPv6 client reports `Enabled`.

###### Preconditions

1. DUT is running an RDK-B image and is fully booted; `Device.DHCPv6.Client.1` is enabled.
2. IPv6 Simulator runs the Dibbler DHCPv6 server (`dibbler-server` active) with IA_NA pool `2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60`; `sudo` access is available on the Simulator.
3. `tcpdump` is available on the Simulator and LAN client; `dmcli` is available on the DUT.
4. Simulator WAN interface is `<simulator_wan_interface>`.

###### Test Steps

**Step 1: Confirm DHCPv6 server and pools (Simulator)**
```bash
sudo systemctl is-active dibbler-server
sudo grep -nE 'iface|pool' /etc/dibbler/server.conf
```
- Expected: `active`; `pool 2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60` are listed.

**Step 2: Start WAN capture (Simulator)**
```bash
sudo tcpdump -U -ni "<simulator_wan_interface>" -s 0 -w wan-ipv6.pcap '(udp port 546 or udp port 547)' >wan-ipv6.pcap.log 2>&1 &
echo $! >wan-ipv6.pcap.pid
```

**Step 3: Restart the DHCPv6 client (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false
sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true
```
- Expected: `Execution succeed.` for both commands.

**Step 4: Check WAN address and client status (DUT)**
```bash
ip -6 addr show dev <dut_wan_interface>
dmcli eRT getv Device.DHCPv6.Client.1.Status
```
- Expected: a global `/128` address from `2001:db8:1111::/64` on `<dut_wan_interface>`; client status `Enabled`.

**Step 5: Stop capture (Simulator)**
```bash
CAPTURE_PID=$(cat wan-ipv6.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
```

**Step 6: Verify DHCPv6 exchange (Simulator)**
```bash
tcpdump -nn -vv -r wan-ipv6.pcap 'udp port 546 or udp port 547' | grep -iE 'solicit|advertise|request|reply'
tshark -r wan-ipv6.pcap -Y dhcpv6 -T fields -e dhcpv6.msgtype | sort | uniq -c
```
- Expected: msgtype 1 (Solicit), 2 (Advertise), 3 (Request) and 7 (Reply) are all present; the Reply carries an `IA_ADDR` from `2001:db8:1111::/64`.

###### Expected Results

1. Solicit, Advertise, Request and Reply are captured on the WAN link.
2. The Reply carries an IA_NA address from `2001:db8:1111::/64` with positive lifetimes.
3. The address is installed on `<dut_wan_interface>`.
4. `Device.DHCPv6.Client.1.Status` is `Enabled`.

###### Post Condition

1. The capture is stopped.
2. The DUT keeps its DHCPv6 WAN address and the client status is `Enabled`.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-06: DUT WAN Router Advertisement Processing</b></summary>


##### Test Case ID: DHCPV6-TC-06
##### Test Case : DUT WAN Router Advertisement Processing

###### Objective

Verify that the DUT processes the Simulator's WAN Router Advertisement (M/O flags, router lifetime, PIO autonomous flag) while obtaining its WAN address through DHCPv6, and installs the upstream router as its default route.

###### Preconditions

1. DUT is running an RDK-B image and is fully booted; `Device.DHCPv6.Client.1` is enabled.
2. IPv6 Simulator runs the Dibbler DHCPv6 server (`dibbler-server` active) with IA_NA pool `2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60`; `sudo` access is available on the Simulator.
3. `tcpdump` is available on the Simulator and LAN client; `dmcli` is available on the DUT.
4. Simulator runs `radvd` with a WAN RA profile: M=1, O=1, router lifetime 30 s, PIO `2001:db8:1111::/64` with A=0.

###### Test Steps

**Step 1: Confirm the RA profile (Simulator)**
```bash
sudo grep -nE 'interface|AdvSendAdvert|AdvManagedFlag|AdvOtherConfigFlag|AdvDefaultLifetime|prefix|AdvAutonomous' /etc/radvd.conf
sudo systemctl is-active radvd
```
- Expected: profile matches the preconditions; `active`.

**Step 2: Capture WAN RAs for 30 s (Simulator)**
```bash
sudo tcpdump -U -ni "<simulator_wan_interface>" -s 0 -w wan-ra.pcap 'ip6 and icmp6' >wan-ra.pcap.log 2>&1 &
echo $! >wan-ra.pcap.pid
sleep 30
CAPTURE_PID=$(cat wan-ra.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
```

**Step 3: Decode the RAs (Simulator)**
```bash
tcpdump -nn -vv -r wan-ra.pcap 'ip6 and icmp6'
tshark -r wan-ra.pcap -Y 'icmpv6.type == 134' -T fields \
  -E header=y -E separator=, -e frame.number -e ipv6.src \
  -e icmpv6.nd.ra.flag.m -e icmpv6.nd.ra.flag.o \
  -e icmpv6.nd.ra.router_lifetime -e icmpv6.opt.prefix \
  -e icmpv6.opt.prefix.length -e icmpv6.opt.prefix.flag.a \
  -e icmpv6.opt.prefix.valid_lifetime -e icmpv6.opt.prefix.preferred_lifetime
```
- Expected: M=1, O=1, router lifetime 30, PIO `2001:db8:1111::` /64, A=0.

**Step 4: Check WAN address and default route (DUT)**
```bash
ip -6 addr show dev <dut_wan_interface>
ip -6 route show default
```
- Expected: a DHCPv6 `/128` WAN address; `default via <upstream router link-local> dev `<dut_wan_interface>` proto ra`.

###### Expected Results

1. WAN RAs carry M=1 and O=1 and the configured router lifetime.
2. The PIO has A=0, so the DUT does not form a SLAAC address from it.
3. The DUT WAN address comes from DHCPv6 (IA_NA).
4. The DUT default route points to the upstream router link-local address, learned from RA.

###### Post Condition

1. The capture is stopped.
2. The Simulator `radvd` configuration is unchanged (read-only test).


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-07: DHCPv6 Server Unavailable and Recovery</b></summary>


##### Test Case ID: DHCPV6-TC-07
##### Test Case : DHCPv6 Server Unavailable and Recovery

###### Objective

Verify that the DUT keeps retransmitting DHCPv6 Solicit messages while the server is unavailable, does not crash, and recovers (full exchange and client status `Enabled`) once the server is restored.

###### Preconditions

1. DUT is running an RDK-B image and is fully booted; `Device.DHCPv6.Client.1` is enabled.
2. IPv6 Simulator runs the Dibbler DHCPv6 server (`dibbler-server` active) with IA_NA pool `2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60`; `sudo` access is available on the Simulator.
3. `tcpdump` is available on the Simulator and LAN client; `dmcli` is available on the DUT.

###### Test Steps

**Step 1: Stop the DHCPv6 server (Simulator)**
```bash
sudo systemctl stop dibbler-server
sudo systemctl is-active dibbler-server
```
- Expected: `inactive`.

**Step 2: Start the outage capture (Simulator)**
```bash
sudo tcpdump -U -ni "<simulator_wan_interface>" -s 0 -w wan-no-server.pcap 'ip6 and (udp port 546 or udp port 547)' >wan-no-server.pcap.log 2>&1 &
echo $! >wan-no-server.pcap.pid
```

**Step 3: Restart the DHCPv6 client and inspect state (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false
sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true
dmcli eRT getv Device.DHCPv6.Client.1.Status
ip -6 addr show
ip -6 route show
```
- Expected: no new WAN address or PD route while the server is down.

**Step 4: Stop capture and check retries (Simulator)**
```bash
CAPTURE_PID=$(cat wan-no-server.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r wan-no-server.pcap 'ip6 and (udp port 546 or udp port 547)'
```
- Expected: repeated Solicit messages and no Advertise or Reply.

**Step 5: Restore the server and start the recovery capture (Simulator)**
```bash
sudo systemctl start dibbler-server
sudo systemctl is-active dibbler-server
sudo tcpdump -U -ni "<simulator_wan_interface>" -s 0 -w wan-recovery.pcap 'ip6 and (udp port 546 or udp port 547)' >wan-recovery.pcap.log 2>&1 &
echo $! >wan-recovery.pcap.pid
```

**Step 6: Restart the DHCPv6 client again (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false
sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true
```

**Step 7: Verify recovery (Simulator, then DUT)**
```bash
CAPTURE_PID=$(cat wan-recovery.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r wan-recovery.pcap 'ip6 and (udp port 546 or udp port 547)'
```
```bash
dmcli eRT getv Device.DHCPv6.Client.1.Status
```
- Expected: Solicit, Advertise, Request and Reply are captured; client status `Enabled`.

###### Expected Results

1. During the outage the DUT sends repeated Solicit messages and receives no Advertise or Reply.
2. The DUT stays up and the DHCPv6 client keeps running.
3. After the server is restored the full Solicit, Advertise, Request, Reply exchange completes.
4. `Device.DHCPv6.Client.1.Status` returns to `Enabled`.

###### Post Condition

1. `dibbler-server` is `active`.
2. The DUT DHCPv6 client is `Enabled` with its lease restored.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-08: Reboot Recovery of DHCPv6 WAN and LAN SLAAC Service</b></summary>


##### Test Case ID: DHCPV6-TC-08
##### Test Case : Reboot Recovery of DHCPv6 WAN and LAN SLAAC Service

###### Objective

Verify that DHCPv6 IA_NA/IA_PD on the WAN, and the LAN prefix, RA and client SLAAC connectivity, recover after a DUT reboot.

###### Preconditions

1. DUT is running an RDK-B image and is fully booted; `Device.DHCPv6.Client.1` is enabled.
2. IPv6 Simulator runs the Dibbler DHCPv6 server (`dibbler-server` active) with IA_NA pool `2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60`; `sudo` access is available on the Simulator.
3. `tcpdump` is available on the Simulator and LAN client; `dmcli` is available on the DUT.
4. LAN client interface is `<lan_client_interface>` and holds a SLAAC address and default route.

###### Test Steps

**Step 1: Record pre-reboot state (DUT)**
```bash
ip -6 addr show
ip -6 route show
dmcli eRT getv Device.DHCPv6.Client.1.X_RDK_Dhcp6cPdPrefix
```

**Step 2: Record pre-reboot state (LAN client)**
```bash
ip -6 addr show dev <lan_client_interface>
ip -6 route show
```

**Step 3: Start captures (Simulator and LAN client)**
- Simulator:
```bash
sudo tcpdump -U -ni <simulator_wan_interface> -s 0 -w wan-after-reboot.pcap 'ip6 and (udp port 546 or udp port 547)' >wan-after-reboot.pcap.log 2>&1 &
echo $! >wan-after-reboot.pcap.pid
```
- LAN client:
```bash
sudo tcpdump -U -ni "<lan_client_interface>" -s 0 -w lan-after-reboot.pcap 'ip6 and icmp6' >lan-after-reboot.pcap.log 2>&1 &
echo $! >lan-after-reboot.pcap.pid
```

**Step 4: Reboot the DUT (DUT)**
```bash
reboot
```
- Wait until the DUT is fully booted and the WAN and LAN are up.

**Step 5: Stop captures and decode (Simulator and LAN client)**
- Simulator:
```bash
CAPTURE_PID=$(cat wan-after-reboot.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r wan-after-reboot.pcap 'ip6 and (udp port 546 or udp port 547)'
```
- LAN client:
```bash
CAPTURE_PID=$(cat lan-after-reboot.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r lan-after-reboot.pcap 'ip6 and icmp6'
```

**Step 6: Verify post-reboot state (LAN client)**
```bash
ip -6 route show
ip -6 addr show dev <lan_client_interface>
```
- Expected: SLAAC address from the delegated prefix and a default route via the DUT link-local address.

**Step 7: Verify post-reboot state and reachability (DUT)**
```bash
ping6 google.com
ip -6 addr show
ip -6 route show
dmcli eRT getv Device.DHCPv6.Client.1.Status
```
- Expected: WAN IA_NA address, LAN prefix on `<dut_lan_interface>`, default route via the upstream router, status `Enabled`.

###### Expected Results

1. After the reboot the DUT completes a DHCPv6 exchange for IA_NA and IA_PD.
2. The WAN address, the LAN prefix on `<dut_lan_interface>` and the default routes are restored.
3. The DUT sends RAs on the LAN and the LAN client holds a SLAAC address and default route.
4. IPv6 reachability works from the DUT and the LAN client.
5. `Device.DHCPv6.Client.1.Status` is `Enabled`.

###### Post Condition

1. Captures are stopped.
2. The DUT is fully booted with its WAN address, PD prefix and LAN service restored.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-09: SLAAC Duplicate Address Detection on Wired and WiFi Clients</b></summary>


##### Test Case ID: DHCPV6-TC-09
##### Test Case : SLAAC Duplicate Address Detection on Wired and WiFi Clients

###### Objective

Verify that a client receiving an autonomous PIO performs Duplicate Address Detection (DAD) with Neighbor Solicitations from `::`, and that the resulting SLAAC address becomes usable without `tentative` or `dadfailed`.

###### Preconditions

1. DUT is running an RDK-B image with LAN RAs enabled and a delegated prefix installed.
2. Wired LAN client interface is `<lan_client_interface>`; `tcpdump`, `tshark` and `rdisc6` (ndisc6) are installed on the client.

###### Test Steps

**Step 1: Confirm DAD and RA settings (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sysctl net.ipv6.conf.<lan_client_interface>.accept_dad
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.accept_ra=2
```
- Expected: `accept_dad = 1` (or higher).

**Step 2: Start ICMPv6 capture (LAN client)**
```bash
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc09_dad.pcap 'icmp6' & echo $! > /tmp/tc09_dad.pid
```

**Step 3: Clear global addresses and solicit an RA (LAN client)**
```bash
sudo ip -6 addr flush dev <lan_client_interface> scope global
rdisc6 -1 <lan_client_interface>
sleep 2
ip -6 addr show dev <lan_client_interface> scope global | tee /tmp/tc09_addr.txt
```

**Step 4: Stop capture (LAN client)**
```bash
sudo kill $(cat /tmp/tc09_dad.pid)
```

**Step 5: Verify address state and DAD probes (LAN client)**
```bash
grep -E 'inet6 |tentative|dadfailed' /tmp/tc09_addr.txt
tshark -r /tmp/tc09_dad.pcap -Y 'icmpv6.type==135 || icmpv6.type==136' \
  -T fields -e frame.number -e ipv6.src -e ipv6.dst -e icmpv6.type -e icmpv6.nd.ns.target_address
```
- Expected: SLAAC global addresses without `tentative` or `dadfailed`; Neighbor Solicitations from `::` for the tentative addresses; no Neighbor Advertisement defending them.

**Step 6: Repeat on the WiFi client (former DHCPV6-026)**
```bash
export WIFI_IF=<wifi_client_interface>   # or <wifi_client_interface>; use the actual interface
sysctl net.ipv6.conf.<wifi_client_interface>.accept_dad
sudo sysctl -w net.ipv6.conf.<wifi_client_interface>.accept_ra=2 net.ipv6.conf.<wifi_client_interface>.autoconf=1
sudo tcpdump -i <wifi_client_interface> -U -s0 -w /tmp/tc09_wifi_dad.pcap 'icmp6 or (udp port 546 or udp port 547)' & echo $! > /tmp/tc09_wifi.pid
sleep 2
sudo ip -6 addr flush dev <wifi_client_interface> scope global
rdisc6 -1 <wifi_client_interface>; sleep 10
ip -6 addr show dev <wifi_client_interface> scope global | tee /tmp/tc09_wifi_addr.txt
sudo kill -INT $(cat /tmp/tc09_wifi.pid)
grep -E 'tentative|dadfailed' /tmp/tc09_wifi_addr.txt || echo "NO_DAD_FAILURE"
tshark -r /tmp/tc09_wifi_dad.pcap -Y 'icmpv6.type==135 && ipv6.src==::' -T fields -e frame.number -e icmpv6.nd.ns.target_address
```

**Step 7: Confirm no delegated prefix reaches either client (wired and WiFi captures)**
Step 2 on the wired client must also include DHCPv6 (`'icmp6 or (udp port 546 or udp port 547)'`).

```bash
tshark -r /tmp/tc09_dad.pcap      -Y 'dhcpv6.option.type == 25' | wc -l
tshark -r /tmp/tc09_wifi_dad.pcap -Y 'dhcpv6.option.type == 25' | wc -l
```
- Expected: `0` for both captures (no IA_PD delivered to a LAN client).

###### Expected Results

1. DAD is enabled on the client interface.
2. Neighbor Solicitations with source `::` are sent for the new SLAAC addresses.
3. The final global addresses carry no `tentative` or `dadfailed` flag.
4. No duplicate-address conflict is detected.
5. The same holds on the WiFi client (Step 6); each leg is reported separately.
6. No IA_PD (option 25) is seen in either client capture.

###### Post Condition

1. The capture is stopped.
2. The LAN client holds valid SLAAC global addresses.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-10: Periodic Unsolicited RA Interval</b></summary>


##### Test Case ID: DHCPV6-TC-10
##### Test Case : Periodic Unsolicited RA Interval

###### Objective

Validate that the DUT sends unsolicited RAs (to `ff02::1`) at intervals no longer than the configured MaxRtrAdvInterval and shorter than the router lifetime.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. `tcpdump` and `tshark` are installed on the LAN client; the client is idle and sends no Router Solicitations for 15 minutes.

###### Test Steps

**Step 1: Note configured bounds (DUT)**
```bash
dmcli eRT getv Device.RouterAdvertisement.InterfaceSetting.1.MaxRtrAdvInterval Device.RouterAdvertisement.InterfaceSetting.1.AdvDefaultLifetime
```

**Step 2: Start passive RA capture, no solicitations (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i $LAN_IF -U -s0 -w /tmp/tc10_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc10.pid
```

**Step 3: Wait 15 minutes and stop capture (LAN client)**
```bash
sleep 900; sudo kill -INT $(cat /tmp/tc10.pid)
```

**Step 4: Analyze intervals (LAN client)**
```bash
tshark -r /tmp/tc10_ra.pcap -Y 'icmpv6.type==134 && ipv6.dst==ff02::1' -T fields -e frame.time_epoch -e icmpv6.nd.ra.router_lifetime \
 | awk 'NR>1{printf "interval=%.0fs lifetime=%s\n",$1-p,$2} {p=$1}'
```

###### Expected Results

1. At least 2 unsolicited RAs (dst `ff02::1`) in 15 minutes
2. Every interval <= MaxRtrAdvInterval and less than the router lifetime (`AdvDefaultLifetime`)

###### Post Condition

1. The RA captures are stopped.
2. DUT RA settings are unchanged (read-only test).


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-11: RA M/O Flags</b></summary>


##### Test Case ID: DHCPV6-TC-11
##### Test Case : RA M/O Flags

###### Objective

Validate that a captured LAN RA has M/O flags that match the approved expected values. No other RA fields or options (including RDNSS/DNSSL), client resolver behavior, or DHCPv6 exchange behavior are acceptance criteria for this test.

###### Preconditions

1. The intended M/O flag values are documented for the DUT configuration.
2. `tcpdump`, `tshark`, and `rdisc6` are available on the LAN client.

###### Test Steps

**Step 1: Record the configured M/O flags (DUT)**
```bash
dmcli eRT getv Device.RouterAdvertisement.InterfaceSetting.1.AdvManagedFlag Device.RouterAdvertisement.InterfaceSetting.1.AdvOtherConfigFlag
```
- Expected: both values are `true` (approved values for this DUT configuration).

**Step 2: Start RA capture (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i $LAN_IF -c 1 -U -s0 -w /tmp/tc11_ra.pcap 'icmp6 and ip6[40]==134' & sleep 1
```

**Step 3: Solicit an RA (LAN client)**
```bash
rdisc6 -1 $LAN_IF; wait
```
- Expected: `rdisc6` shows `Stateful address conf. : Yes` and `Stateful other conf. : Yes`; tcpdump reports 1 packet captured.

**Step 4: Decode the M/O flags from the capture (LAN client)**
```bash
tshark -r /tmp/tc11_ra.pcap -V -Y 'icmpv6.type==134' | grep -E 'Managed|Other'
```
- Expected: `Managed address configuration: Set` and `Other configuration: Set`.

**Step 5: Compare with the configured values**
- The M and O flags decoded in Step 4 must match the DUT values recorded in Step 1.

###### Expected Results

1. The RA's M/O flag values are recorded and match the approved expected values (M=1, O=1); a mismatch is logged as a finding.

###### Post Condition

1. The captures are stopped.
2. DUT RA settings are unchanged (read-only test).


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-12: Privacy (Temporary) Address Lifetimes</b></summary>


##### Test Case ID: DHCPV6-TC-12
##### Test Case : Privacy (Temporary) Address Lifetimes

###### Objective

Validate that temporary SLAAC addresses are in the advertised /64, differ from the stable address, and their lifetimes do not exceed the PIO and sysctl limits.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. The LAN client supports the `use_tempaddr` sysctl; `rdisc6` is installed.

###### Test Steps

**Step 1: Enable privacy addresses and regenerate (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sysctl net.ipv6.conf.<lan_client_interface>.use_tempaddr net.ipv6.conf.<lan_client_interface>.temp_prefered_lft net.ipv6.conf.<lan_client_interface>.temp_valid_lft
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.use_tempaddr=2
sudo ip -6 addr flush dev <lan_client_interface> scope global
rdisc6 -1 <lan_client_interface>; sleep 5
```

**Step 2: Inspect (LAN client)**
```bash
ip -6 addr show dev <lan_client_interface> scope global
ip -6 addr show dev <lan_client_interface> scope global | grep -c temporary
```

###### Expected Results

1. At least one `temporary` address in `2601:9c0:d00:1170::/64`, with an interface ID different from the stable address
2. Temporary valid_lft <= min(PIO valid 172800, `temp_valid_lft`); preferred_lft <= min(PIO preferred 86400, `temp_prefered_lft`)

###### Post Condition

1. The capture is stopped.
2. The LAN client keeps its addresses; no settings were changed.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-13: End-to-End IPv6 Reachability from Wired and WiFi Clients to a WAN-Side Target</b></summary>


##### Test Case ID: DHCPV6-TC-13
##### Test Case : End-to-End IPv6 Reachability from Wired and WiFi Clients to a WAN-Side Target

###### Objective

Prove connectivity beyond link-local: both the wired and WiFi clients reach a WAN-side IPv6 target using their SLAAC global addresses and the DUT as default router.

###### Preconditions

1. Both clients have a global IPv6 address and a default route via the DUT.
2. `WAN_IPV6_TARGET` is a WAN-side address known to answer ICMPv6 echo requests; DUT IPv6 forwarding and a WAN route are in place.
3. SSH/SCP access to the clients for capture collection.

###### Test Steps

**Step 1: Start ICMPv6 captures on each originating host**
```bash
# WAN-side host (Simulator)
sudo tcpdump -i <simulator_wan_interface> -s0 -w /tmp/tc13_wan_icmp6.pcap 'icmp6' & echo $! > /tmp/tc13_wan_icmp6.pid
# Wired client
sudo tcpdump -i <lan_client_interface> -s0 -w /tmp/tc13_lan_icmp6.pcap 'icmp6' & echo $! > /tmp/tc13_lan_icmp6.pid
# WiFi client
sudo tcpdump -i <wifi_client_interface> -s0 -w /tmp/tc13_wifi_icmp6.pcap 'icmp6' & echo $! > /tmp/tc13_wifi_icmp6.pid
```

**Step 2: Check the route and ping from the wired client**
```bash
ip -6 route get ${WAN_IPV6_TARGET}        # expect "via fe80:"
ping -6 -c 5 -I <lan_client_interface> ${WAN_IPV6_TARGET} | tee /tmp/tc13_ping_wired.log
```

**Step 3: Check the route and ping from the WiFi client**
```bash
ip -6 route get ${WAN_IPV6_TARGET}        # expect "via fe80:"
ping -6 -c 5 -I <wifi_client_interface> ${WAN_IPV6_TARGET} | tee /tmp/tc13_ping_wifi.log
```

**Step 4: Stop captures and collect evidence**
```bash
kill $(cat /tmp/tc13_wan_icmp6.pid)    # on the Simulator / WAN-side host
kill $(cat /tmp/tc13_lan_icmp6.pid)    # on the wired client
kill $(cat /tmp/tc13_wifi_icmp6.pid)   # on the WiFi client
scp ${LAN_CLIENT_SSH}:/tmp/tc13_lan_icmp6.pcap  ${LAN_CLIENT_SSH}:/tmp/tc13_ping_wired.log ${PCAP_DIR}/
scp ${WLAN_CLIENT_SSH}:/tmp/tc13_wifi_icmp6.pcap ${WLAN_CLIENT_SSH}:/tmp/tc13_ping_wifi.log ${PCAP_DIR}/
```

**Step 5: Verify replies**
```bash
grep -E ' 0% packet loss' -q ${PCAP_DIR}/tc13_ping_wired.log && echo WIRED_OK
grep -E ' 0% packet loss' -q ${PCAP_DIR}/tc13_ping_wifi.log  && echo WIFI_OK
tshark -r ${PCAP_DIR}/tc13_wan_icmp6.pcap -Y 'icmpv6.type==128 || icmpv6.type==129'
```

###### Expected Results

1. Both `ip -6 route get` outputs go via the DUT link-local (`via fe80:`).
2. Both pings report 0% packet loss; report each client independently (a pass on one does not cover the other).
3. The WAN-side capture shows echo requests and replies for both clients.

###### Post Condition

1. All captures are stopped and the pcaps are non-empty and collected.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-14: DUT DHCPv6 Server Process Status</b></summary>


##### Test Case ID: DHCPV6-TC-14
##### Test Case : DUT DHCPv6 Server Process Status (NS-01)

###### Objective

Verify that the configured LAN DHCPv6 server is enabled and its Dibbler server process is running. This is a process-health check; it does not prove that the server successfully allocates leases.

###### Preconditions

1. DUT is booted and configured to provide LAN DHCPv6 service.
2. The DHCPv6 server and intended pool instances are identified for this firmware.
3. Root shell access and `dmcli`, `dibbler-server`, and `ps` are available on the DUT.

###### Test Steps

**Step 1: Read server and pool state (DUT)**
```bash
dmcli eRT getv Device.DHCPv6.Server.Enable Device.DHCPv6.Server.Pool.1.Enable Device.DHCPv6.Server.Pool.1.Status
```

**Step 2: Check Dibbler server status and process (DUT)**
```bash
dibbler-server status
ps w | grep '[d]ibbler-server'
```

**Step 3: Correlate process identity**

Record the PID from the server-specific `dibbler-server status` line and verify that the same PID belongs to the `dibbler-server` process in `ps` output. If the process uses a non-default working directory, query status against that directory.

###### Expected Results

1. `Device.DHCPv6.Server.Enable` and the selected pool's `Enable` are `true`; the supplied firmware reports pool `Status` as `Enabled`.
2. The server-specific status line reports `Dibbler server: RUNNING, pid=<PID>`.
3. The reported PID matches the expected server process. Other role lines in the status output do not determine WAN client health.

###### Post Condition

1. No configuration is changed; the original server and pool states are preserved.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-15: DUT DHCPv6 Client Process Status</b></summary>


##### Test Case ID: DHCPV6-TC-15
##### Test Case : DUT DHCPv6 Client Process Status (NS-02)

###### Objective

Verify that the enabled WAN DHCPv6 client maps to the active WAN interface and that its Dibbler client process is running from the corresponding working directory. Administrative status alone does not prove a valid lease or prefix delegation.

###### Preconditions

1. DUT is booted with WAN DHCPv6 enabled and a configured active WAN interface.
2. The WAN client instance for the active interface is identified for this firmware.
3. Root shell access and `sysevent`, `dmcli`, `ps`, and `dibbler-client` are available on the DUT.
4. `DHCP_CLIENT_DIR` is populated from the active client process arguments and corresponds to the selected WAN client instance.

###### Test Steps

**Step 1: Identify the active WAN and client mapping (DUT)**
```bash
sysevent get current_wan_ifname
dmcli eRT getv Device.X_RDK_WanManager.CurrentActiveInterface Device.DHCPv6.Client.1.X_RDK_LinuxInterface
dmcli eRT getv Device.DHCPv6.Client.1.Enable Device.DHCPv6.Client.1.Status
```

**Step 2: Check the client process and its working directory (DUT)**
```bash
ps w | grep '[d]ibbler-client'
dibbler-client status -w "$DHCP_CLIENT_DIR"
```

For the supplied firmware, `DHCP_CLIENT_DIR` is `/etc/dibbler/erouter0/`; use the directory shown by the running process when it differs.

**Step 3: Correlate process identity**

Record the PID from the client-specific status line and verify that the same PID and expected interface-specific arguments appear in the process list.

###### Expected Results

1. The current WAN, WanManager active interface, and selected DHCPv6 client interface agree.
2. The client `Enable` is `true` and its documented administrative `Status` is `Enabled` on the supplied firmware.
3. The client-specific status line reports `Dibbler client: RUNNING, pid=<PID>`, and the PID matches the process list.
4. A `Dibbler server: NOT RUNNING` line from the client working directory is not treated as evidence that the LAN DHCPv6 server is down.

###### Post Condition

1. No configuration is changed; the original WAN client state is preserved.


</details>


</details>

<details style="margin-left: 1.25em;">
<summary><strong><span style="font-size: 1.15em;">Set 2 - Intermediate Test Cases (TC-16–TC-25)</span></strong></summary>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-16: LAN Router Advertisement After Wired Client Link-Up</b></summary>


##### Test Case ID: DHCPV6-TC-16
##### Test Case : LAN Router Advertisement After Wired Client Link-Up

###### Objective

Validate that the DUT sends a valid Router Advertisement (RA) containing the SLAAC-delegated prefix to a wired LAN client within T_RA_FIRST seconds after the client interface link comes up, enabling the client to generate a SLAAC address within the delegated prefix.

###### Preconditions

1. DHCPV6-TC-01 (Baseline PD Acquisition) has been completed successfully
2. Reference prefix file exists: `/tmp/tc01_pd_ref.txt` from DHCPV6-TC-01
3. DUT LAN interface (`<dut_lan_interface>`) is operational
4. Wired LAN client is connected to DUT LAN
5. LAN client interface has IPv6 enabled with accept_ra >= 1
6. tcpdump available on both DUT and LAN client
7. T_RA_FIRST timing parameter defined (default: 10 seconds)

###### Test Steps

**Step 1: Prepare LAN Client Interface**
- On **LAN Client**:
```bash
export LAN_IF=<lan_client_interface>
export T_RA_FIRST=10
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.accept_ra=2
```

**Step 2: Start DUT LAN Capture**
- On **DUT**:
```bash
tcpdump -i <dut_lan_interface> -U -s0 -w /tmp/tc16_dut_lan_rs_ra.pcap 'icmp6 and (ip6[40] == 133 or ip6[40] == 134)' & echo $! > /tmp/tc16_dut_lan_rs_ra.pid
```

**Step 3: Bring LAN Client Link Down**
- On **LAN Client**:
```bash
sudo ip link set dev <lan_client_interface> down
sleep 3
```

**Step 4: Record Link-Up Timestamp**
- On **LAN Client**:
```bash
date +%s.%N > /tmp/tc16_t0.txt
```

**Step 5: Bring LAN Client Link Up & Start Capture**
- On **LAN Client**:
```bash
sudo ip link set dev <lan_client_interface> up
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc16_lan_rs_ra.pcap 'icmp6 and (ip6[40] == 133 or ip6[40] == 134)' & echo $! > /tmp/tc16_lan_rs_ra.pid
```

**Step 6: Wait for RA Within Timing Bound**
- On **LAN Client**:
```bash
timeout $T_RA_FIRST sh -c 'until tcpdump -nn -r /tmp/tc16_lan_rs_ra.pcap "icmp6 and ip6[40] == 134" 2>/dev/null | grep -q "router advertisement"; do sleep 1; done'; echo "exit=$?"
```
- Expected output: `exit=0` (RA received within T_RA_FIRST)

**Step 7: Stop Captures After Delay**
- On **LAN Client**:
```bash
sleep 5
sudo kill $(cat /tmp/tc16_lan_rs_ra.pid)
```

**Step 8: Stop DUT Capture**
- On **DUT**:
```bash
kill $(cat /tmp/tc16_dut_lan_rs_ra.pid)
```

**Step 9: Verify RA Validity & Timing**
- On **LAN Client**:
```bash
export PCAP=/tmp/tc16_lan_rs_ra.pcap
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1 | awk '{print "RA_SRC=" $3}'
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -o 'router lifetime [0-9]*s' | head -n 1
```
- Expected output: RA_SRC starts with fe80, router lifetime > 0

**Step 10: Verify RA Prefix is Delegated Prefix**
- On **LAN Client**:
```bash
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -A1 'prefix info option' | grep -o '[0-9a-fA-F:]*::/[0-9]*' | head -n 1
```
- Expected output: Prefix matching DHCPV6-TC-01 delegated prefix (e.g., `2601:9c0:d00:1170::/64`)

**Step 11: Packet Analysis and Verification**
**Validation Commands:**
```bash
# Verify first RA source and lifetime
export PCAP=/tmp/tc16_lan_rs_ra.pcap
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1

# Verify prefix in RA
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep 'prefix info'
```

**PCAP Analysis Points:**
- First RA from DUT link-local address within T_RA_FIRST
- Prefix option contains /64 subnet of delegated /60
- Autonomous flag (auto) set on prefix option
- Router lifetime positive (reference test bed: 180 seconds)
- Link-local source matches DUT `<dut_lan_interface>` link-local address


**Offline Packet Analysis Methods:**

**Option 1: Manual tcpdump/tshark Commands**
```bash
export PCAP=/tmp/tc16_lan_rs_ra.pcap
T_RA_FIRST=10

# Verify RS/RA sequence
tcpdump -nn -tttt -r "$PCAP" 'icmp6 and (ip6[40]==133 or ip6[40]==134)' 2>/dev/null
# Expected: At least one RA from DUT link-local

# Extract first RA details
tcpdump -nn -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | head -n 1

# Check router lifetime
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -o 'router lifetime [0-9]*s' | head -n 1
# Expected: > 0

# Verify prefix is autonomous and in correct range
tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -A1 'prefix info'
# Expected: Contains "auto", /64 within delegated /60

# Compare with DHCPV6-TC-01 reference (copy to LAN Client first)
PFX=$(tcpdump -nn -vv -r "$PCAP" 'icmp6 and ip6[40]==134' 2>/dev/null | grep -o '[0-9a-fA-F:]*::/[0-9]*' | head -n 1)
python3 -c 'import ipaddress; ref=ipaddress.IPv6Network(open("/tmp/tc01_pd_ref.txt").read().split()[0],strict=False); p=ipaddress.IPv6Network("'$PFX'",strict=False); print("Prefix within delegated:" if p.subnet_of(ref) else "ERROR")'
```


###### Expected Results

1. **RA Received:** RA present in capture before timeout expires (exit code 0)
2. **RA Source Valid:** Source address is link-local (fe80::...)
3. **Router Lifetime Positive:** Router lifetime > 0 seconds (e.g., 180s)
4. **Prefix Correct:** Advertised prefix is /64 within delegated /60 prefix
5. **Prefix Flags Correct:** Prefix has autonomous (auto) flag set
6. **Timing Within Bound:** RA arrival time within T_RA_FIRST seconds of link-up

###### Post Condition

1. Packet captures are stopped on the DUT and the LAN client.
2. The LAN client link is up and `accept_ra` is back at its original value.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-17: DHCPv6 PD Lease Renewal with LAN Connectivity Resilience</b></summary>


##### Test Case ID: DHCPV6-TC-17
##### Test Case : DHCPv6 PD Lease Renewal with LAN Connectivity Resilience

###### Objective

Validate that the DUT renews the DHCPv6 delegated prefix before lease expiration (using configurable T1/T2 timers) while continuing to send Router Advertisements on LAN interfaces and maintaining IPv6 connectivity to both wired and WiFi clients. The renewal must not cause service disruption beyond brief transient gaps.

###### Preconditions

1. DHCPV6-TC-01 (Baseline PD Acquisition) has been completed successfully
2. DHCPV6-TC-03 (Wired LAN Client SLAAC) has been completed successfully
3. DMS/dmcli access available on DUT to trigger DHCPv6 renew
4. DHCPv6 server (Simulator) is configured and operational
5. Dibbler server configuration allows T1/T2 adjustment (or use default lifespan)
6. tcpdump available on Simulator, DUT, LAN Client, and WiFi Client
7. ping available on LAN Client and WiFi Client for reachability testing
8. tshark available on analysis machine
9. Python 3 available on LAN/WiFi clients for log analysis

###### Test Steps

**Step 1: Configure DHCPv6 Server for Rapid Renewal**
- On **Simulator**:
```bash
export RENEW_WINDOW_WAIT_SEC=300
export PING_MAX_CONSEC_FAILS=3

# Backup and modify Dibbler server config
DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
echo "DIB_CONF=$DIB_CONF"

sudo systemctl is-active dibbler-server
# Expected: active

sudo cp "$DIB_CONF" "$DIB_CONF.tc17.bak"

# Remove existing timer entries
sudo sed -i -E '/^[[:space:]]*(t1|T1|t2|T2|prefered-lifetime|preferred-lifetime|valid-lifetime)[[:space:]]/d' "$DIB_CONF"

# Add short timers to iface section: t1=60s, t2=96s, preferred=120s, valid=240s
sudo sed -i -E '/^[[:space:]]*iface[[:space:]].*\{/a\ t1 60\n t2 96\n prefered-lifetime 120\n valid-lifetime 240' "$DIB_CONF"

# Verify config
sudo grep -n -i -B1 -A5 'iface' "$DIB_CONF"
# Expected: Shows t1, t2, prefered-lifetime, valid-lifetime entries under iface block

# Restart server
sudo systemctl restart dibbler-server
sleep 2
sudo systemctl is-active dibbler-server
# Expected: active
```

**Step 2: Start WAN-Side DHCPv6 Capture**
- On **Simulator**:
```bash
sudo rm -f /tmp/tc17_wan_renew.pcap /tmp/tc17_wan_renew.pid
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc17_wan_renew.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc17_wan_renew.pid
sleep 2
```

**Step 3: Start DUT WAN DHCPv6 Capture**
- On **DUT**:
```bash
rm -f /tmp/tc17_dut_wan_dhcpv6.pcap /tmp/tc17_dut_wan_dhcpv6.pid
tcpdump -i $(sysevent get current_wan_ifname) -U -s0 -w /tmp/tc17_dut_wan_dhcpv6.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc17_dut_wan_dhcpv6.pid
```

**Step 4: Start LAN Client RA Capture and Reachability Probe**
- On **LAN Client**:
```bash
export LAN_IF=<lan_client_interface>
export WAN_IPV6_TARGET=<wan_ipv6_target>

sudo rm -f /tmp/tc17_lan_ra_wired.pcap /tmp/tc17_lan_ra_wired.pid /tmp/tc17_ping_wired.log /tmp/tc17_ping_wired.pid

sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc17_lan_ra_wired.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc17_lan_ra_wired.pid
sleep 2

# Start continuous ping; capture output to log
ping -6 -i 1 $WAN_IPV6_TARGET | tee /tmp/tc17_ping_wired.log & echo $! > /tmp/tc17_ping_wired.pid
```

**Step 5: Start WiFi Client RA Capture and Reachability Probe**
- On **WiFi Client**:
```bash
export WIFI_IF=<wifi_client_interface>
export WAN_IPV6_TARGET=<wan_ipv6_target>

sudo rm -f /tmp/tc17_lan_ra_wifi.pcap /tmp/tc17_lan_ra_wifi.pid /tmp/tc17_ping_wifi.log /tmp/tc17_ping_wifi.pid

sudo tcpdump -i <wifi_client_interface> -U -s0 -w /tmp/tc17_lan_ra_wifi.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc17_lan_ra_wifi.pid
sleep 2

# Start continuous ping; capture output to log
ping -6 -i 1 $WAN_IPV6_TARGET | tee /tmp/tc17_ping_wifi.log & echo $! > /tmp/tc17_ping_wifi.pid
```

**Step 6: Wait for Renewal Window**
- On **Simulator** (or any machine with timing):
```bash
sleep $RENEW_WINDOW_WAIT_SEC
# Wait for T1 (60s) to trigger Renew, plus margin
```

**Step 7: Stop All Probes and Captures**
- On **LAN Client**:
```bash
kill $(cat /tmp/tc17_ping_wired.pid)
sudo kill $(cat /tmp/tc17_lan_ra_wired.pid)
```

- On **WiFi Client**:
```bash
kill $(cat /tmp/tc17_ping_wifi.pid)
sudo kill $(cat /tmp/tc17_lan_ra_wifi.pid)
```

- On **Simulator**:
```bash
sudo kill $(cat /tmp/tc17_wan_renew.pid)
```

- On **DUT**:
```bash
kill $(cat /tmp/tc17_dut_wan_dhcpv6.pid)
```

**Step 8: Restore the Dibbler configuration (Simulator)**
```bash
sudo cp "$DIB_CONF.tc17.bak" "$DIB_CONF"
sudo systemctl restart dibbler-server
sudo systemctl is-active dibbler-server
```
- Expected: `active`; the original timers are back.

**Step 9: Packet Analysis and Verification**
**On Analysis Machine (after collecting pcap and log files):**

Verify Renew/Rebind message in capture:
```bash
export PCAP=/tmp/tc17_wan_renew.pcap
tshark -r "$PCAP" -Y 'dhcpv6.msgtype==5 || dhcpv6.msgtype==6' -c 1 >/dev/null; echo "renew_found=$?"
# Expected: renew_found=0
```

Verify Reply message received:
```bash
tshark -r "$PCAP" -Y 'dhcpv6.msgtype==7' -c 1 >/dev/null; echo "reply_found=$?"
# Expected: reply_found=0
```

Extract initial delegated prefix from first Reply:
```bash
tshark -r "$PCAP" -Y 'dhcpv6.msgtype==7' -T fields -e dhcpv6.option -c 1 2>/dev/null | grep -o '2[0-9a-fA-F:]*::/[0-9]*' | head -n 1 > /tmp/tc17_pd_old.txt
cat /tmp/tc17_pd_old.txt
# Expected: 2601:9c0:d00:1170::/60 or similar
```

Verify wired client ping resilience:
```bash
export PING_MAX_CONSEC_FAILS=3
python3 -c "max_fail=int('${PING_MAX_CONSEC_FAILS}');c=0;m=0
for l in open('/tmp/tc17_ping_wired.log',errors='ignore'):
    if any(x in l for x in ['Destination unreachable','100% packet loss','timeout','no answer','Request timeout']):
        c+=1;m=max(m,c)
    elif 'bytes from' in l:
        c=0
print('MAX_CONSECUTIVE_LOSSES=' + str(m))
raise SystemExit(0 if m<=max_fail else 1)"; echo "ping_wired_exit=$?"
# Expected: ping_wired_exit=0 (losses within tolerance)
```

Verify WiFi client ping resilience:
```bash
python3 -c "max_fail=int('${PING_MAX_CONSEC_FAILS}');c=0;m=0
for l in open('/tmp/tc17_ping_wifi.log',errors='ignore'):
    if any(x in l for x in ['Destination unreachable','100% packet loss','timeout','no answer','Request timeout']):
        c+=1;m=max(m,c)
    elif 'bytes from' in l:
        c=0
print('MAX_CONSECUTIVE_LOSSES=' + str(m))
raise SystemExit(0 if m<=max_fail else 1)"; echo "ping_wifi_exit=$?"
# Expected: ping_wifi_exit=0 (losses within tolerance)
```

Verify LAN RAs present during renewal:
```bash
tshark -r /tmp/tc17_lan_ra_wired.pcap -Y 'icmpv6.type==134' -c 1 >/dev/null; echo "lan_ra_exit=$?"
# Expected: lan_ra_exit=0
```

Verify WiFi RAs present during renewal:
```bash
tshark -r /tmp/tc17_lan_ra_wifi.pcap -Y 'icmpv6.type==134' -c 1 >/dev/null; echo "wifi_ra_exit=$?"
# Expected: wifi_ra_exit=0
```


**Offline Packet Analysis Methods:**

**Option 1: Manual tcpdump/tshark Commands**
```bash
export PCAP=/tmp/tc17_wan_renew.pcap

# Verify DHCPv6 message sequence
tcpdump -nn -tttt -r "$PCAP" 2>/dev/null | grep -E 'dhcpv6|DHCP'
# Expected: Shows Request/Renew/Rebind, Reply sequence

# Count Renew and Reply messages
tshark -r "$PCAP" -Y 'dhcpv6.msgtype==5' 2>/dev/null | wc -l
# Expected: At least 1 Renew message

# Extract prefix from last Reply
tshark -r "$PCAP" -Y 'dhcpv6.msgtype==7' -T fields -e dhcpv6.option 2>/dev/null | grep -o '2[0-9a-fA-F:]*::/[0-9]*' | tail -n 1
# Expected: Same prefix as first Reply
```


###### Expected Results

1. **DHCPv6 Renew Triggered:** T1 (60s) expires and DUT sends Renew/Rebind message
2. **DHCPv6 Reply Received:** Simulator responds with Reply containing IA_PD
3. **Prefix Unchanged:** Delegated prefix remains same as initial allocation
4. **Renew Window Captured:** Packet capture shows Renew (msgtype=5) or Rebind (msgtype=6)
5. **LAN RAs Continuous:** RA capture on LAN shows uninterrupted RA stream
6. **WiFi RAs Continuous:** RA capture on WiFi shows uninterrupted RA stream
7. **Wired Ping Resilient:** Ping loss from wired client ≤ 3 consecutive failures (bounded transient)
8. **WiFi Ping Resilient:** Ping loss from WiFi client ≤ 3 consecutive failures (bounded transient)
9. **DHCPv6 Client Operational:** DUT DHCPv6 client status remains non-error after renewal
10. **Lifespan Updated:** New lease lifetimes reflect server configuration (T1=60, preferred=120, valid=240)

###### Post Condition

1. Packet captures and ping probes are stopped on all hosts.
2. The Dibbler configuration is restored from `$DIB_CONF.tc17.bak` and `dibbler-server` is `active` (see Step 8).
3. The DUT holds the baseline delegated prefix `2601:9c0:d00:1170::/60`.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-18: DHCPv6-Provided DNS Configuration</b></summary>


##### Test Case ID: DHCPV6-TC-18
##### Test Case : DHCPv6-Provided DNS Configuration

###### Objective

Verify that the DUT processes the DNS server option supplied in the DHCPv6 Reply and uses it in its resolver configuration.

###### Preconditions

1. DUT is running an RDK-B image and is fully booted; `Device.DHCPv6.Client.1` is enabled.
2. IPv6 Simulator runs the Dibbler DHCPv6 server (`dibbler-server` active) with IA_NA pool `2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60`; `sudo` access is available on the Simulator.
3. `tcpdump` is available on the Simulator and LAN client; `dmcli` is available on the DUT.
4. The Dibbler server config has an `option dns-server` entry (`2001:4860:4860::8888`, `2000::ff`, `2000::fe`).

###### Test Steps

**Step 1: Confirm DNS option and restart server (Simulator)**
```bash
sudo grep -n 'option dns-server' /etc/dibbler/server.conf
sudo systemctl restart dibbler-server
sudo systemctl is-active dibbler-server
```
- Expected: the DNS option is listed; `active`.

**Step 2: Start WAN capture (Simulator)**
```bash
sudo tcpdump -U -ni "<simulator_wan_interface>" -s 0 -w wan-dns-option.pcap 'ip6 and (udp port 546 or udp port 547)' >wan-dns-option.pcap.log 2>&1 &
echo $! >wan-dns-option.pcap.pid
```

**Step 3: Restart the DHCPv6 client (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false
sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true
```

**Step 4: Inspect DUT DNS state (DUT)**
```bash
dmcli eRT getv Device.DHCPv6.Client.1.DNSServers
dmcli eRT getv Device.DHCPv6.Client.1.
cat /etc/resolv.conf
```
- Expected: the configured DNS servers appear in `/etc/resolv.conf` (the data-model query may be unsupported on this build).

**Step 5: Stop capture and inspect the Reply (Simulator)**
```bash
CAPTURE_PID=$(cat wan-dns-option.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r wan-dns-option.pcap 'ip6 and (udp port 546 or udp port 547)'
```
- Expected: the Reply carries `(DNS-server 2001:4860:4860::8888 2000::ff 2000::fe)`.

**Step 6: Check LAN client resolver (LAN client, optional)**
```bash
resolvectl status "<lan_client_interface>"
ifconfig "<lan_client_interface>"
```

###### Expected Results

1. The DHCPv6 Reply contains all three configured DNS servers.
2. The DUT `/etc/resolv.conf` lists the DHCPv6-provided DNS servers.
3. The LAN client resolver state is recorded for reference.

###### Post Condition

1. The capture is stopped.
2. The DUT keeps its DHCPv6 lease and DNS configuration.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-19: LAN RA Prefix and Lifetime Consistency Across DHCPv6 Restart</b></summary>


##### Test Case ID: DHCPV6-TC-19
##### Test Case : LAN RA Prefix and Lifetime Consistency Across DHCPv6 Restart

###### Objective

Verify that the prefix and lifetimes in the LAN Router Advertisement stay consistent, and the LAN client keeps its SLAAC address and default route, after the Simulator DHCPv6 server and the DUT DHCPv6 client are restarted.

###### Preconditions

1. DUT is running an RDK-B image and is fully booted; `Device.DHCPv6.Client.1` is enabled.
2. IPv6 Simulator runs the Dibbler DHCPv6 server (`dibbler-server` active) with IA_NA pool `2001:db8:1111::/64` and `pd-pool 2601:9c0:d00:1170::/60`; `sudo` access is available on the Simulator.
3. `tcpdump` is available on the Simulator and LAN client; `dmcli` is available on the DUT.
4. LAN client interface is `<lan_client_interface>` and holds a SLAAC address from the delegated prefix.

###### Test Steps

**Step 1: Capture the initial LAN RA (LAN client)**
```bash
sudo tcpdump -U -ni "<lan_client_interface>" -s 0 -w lan-prefix-before.pcap 'ip6 and icmp6' >lan-prefix-before.pcap.log 2>&1 &
echo $! >lan-prefix-before.pcap.pid
sleep 10
CAPTURE_PID=$(cat lan-prefix-before.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r lan-prefix-before.pcap 'ip6 and icmp6'
```
- Expected: RA with PIO `2601:9c0:d00:1170::/64`, flags `[onlink, auto]`; record the lifetimes.

**Step 2: Restart the DHCPv6 server (Simulator)**
```bash
sudo systemctl restart dibbler-server
sudo systemctl is-active dibbler-server
```

**Step 3: Restart the DHCPv6 client (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false
sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true
```

**Step 4: Capture the LAN RA after restart (LAN client)**
```bash
sudo tcpdump -U -ni "<lan_client_interface>" -s 0 -w lan-prefix-after.pcap 'ip6 and icmp6' >lan-prefix-after.pcap.log 2>&1 &
echo $! >lan-prefix-after.pcap.pid
sleep 10
CAPTURE_PID=$(cat lan-prefix-after.pcap.pid)
sudo kill -INT "$CAPTURE_PID"
while sudo kill -0 "$CAPTURE_PID" 2>/dev/null; do sleep 1; done
tcpdump -nn -vv -r lan-prefix-after.pcap 'ip6 and icmp6'
```

**Step 5: Check client address and routes (LAN client)**
```bash
ip -6 addr show dev <lan_client_interface>
ip -6 route show
```
- Expected: same PIO prefix and lifetimes as before; SLAAC address retained; default route via the DUT link-local address.

###### Expected Results

1. The PIO prefix and lifetimes in the RAs before and after the restart are identical.
2. The LAN client keeps its SLAAC address from the same /64.
3. The LAN client keeps its default route via the DUT link-local address.

###### Post Condition

1. Captures are stopped.
2. `dibbler-server` is `active` and the DUT holds its delegated prefix again.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-20: PD Valid Lifetime Expiry Withdraws LAN Prefix</b></summary>


##### Test Case ID: DHCPV6-TC-20
##### Test Case : PD Valid Lifetime Expiry Withdraws LAN Prefix

###### Objective

Validate that after the valid lifetime expires without renewal, the DUT removes the delegated prefix from `<dut_lan_interface>`, stops advertising it, and the LAN client deprecates then removes its SLAAC address.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Dibbler server on Simulator (sudo access)
3. LAN client holds a SLAAC address in the delegated prefix

###### Test Steps

**Step 1: Set short lifetimes on server (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc20.bak
sudo sed -i -E '/^[[:space:]]*(t1|T1|t2|T2|prefered-lifetime|preferred-lifetime|valid-lifetime)[[:space:]]/d' $DIB_CONF
sudo sed -i -E '/^[[:space:]]*iface[[:space:]].*\{/a\ t1 60\n t2 96\n prefered-lifetime 120\n valid-lifetime 240' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2; sudo systemctl is-active dibbler-server
```

**Step 2: Re-acquire PD (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Renew bool true
sleep 15
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 3: Start LAN RA capture (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc20_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc20.pid
```

**Step 4: Stop server so renewal cannot succeed (Simulator)**
```bash
sudo systemctl stop dibbler-server
```

**Step 5: Check deprecation after preferred lifetime, removal after valid lifetime**
- LAN client:
```bash
sleep 130; ip -6 addr show dev <lan_client_interface> scope global | grep -E 'deprecated|2601:9c0'
sleep 125; ip -6 addr show dev <lan_client_interface> scope global | grep 2601:9c0 || echo "ADDR_REMOVED"
```
- DUT (run at the same time as the client commands above; no `sudo` on the DUT):
```bash
sleep 255
ip -6 addr show dev <dut_lan_interface> scope global | grep 2601:9c0 || echo "PREFIX_REMOVED"
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
ip -6 route show | grep 2601:9c0 || echo "ROUTE_REMOVED"
```

**Step 6: Stop capture and inspect RAs (LAN client)**
```bash
sudo kill -INT $(cat /tmp/tc20.pid)
tshark -r /tmp/tc20_lan_ra.pcap -Y 'icmpv6.type==134' -T fields -e frame.time_relative -e icmpv6.nd.ra.router_lifetime -e icmpv6.opt.prefix -e icmpv6.opt.prefix.valid_lifetime -e icmpv6.opt.prefix.preferred_lifetime
```

**Step 7: Restore (Simulator, then DUT)**
```bash
sudo cp $DIB_CONF.tc20.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 15
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. Client address shows `deprecated` after preferred lifetime and is removed after valid lifetime
2. DUT `<dut_lan_interface>` has no address from the delegated prefix; PD route removed
3. RAs after expiry carry no PIO for the old prefix, or carry it with lifetimes 0
4. Baseline restore reacquires `2601:9c0:d00:1170::/60`

###### Post Condition

1. The Dibbler configuration is restored from `$DIB_CONF.tc20.bak` and `dibbler-server` is `active`.
2. The DUT re-acquires the baseline prefix `2601:9c0:d00:1170::/60` after the client Enable cycle.
3. The RA capture is stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-21: Server Changes Delegated Prefix (LAN Renumbering)</b></summary>


##### Test Case ID: DHCPV6-TC-21
##### Test Case : Server Changes Delegated Prefix (LAN Renumbering)

###### Objective

Validate that when the server delegates a new prefix, the DUT installs it on `<dut_lan_interface>`, advertises the new PIO, and retires the old prefix (preferred lifetime 0 or no longer advertised).

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Dibbler `pd-pool` editable (sudo on Simulator)
3. LAN client has a SLAAC address in the old prefix

###### Test Steps

**Step 1: Record old state (DUT)**
```bash
sysevent get ipv6_prefix; ip -6 addr show dev <dut_lan_interface> scope global
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 2: Start captures**
- LAN client:
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc21_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc21_lan.pid
```
- Simulator:
```bash
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc21_wan.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc21_wan.pid
```

**Step 3: Change the pool and restart server (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc21.bak
sudo grep -n -i 'pd-pool' $DIB_CONF
sudo sed -i -E 's/pd-pool[[:space:]]+2601:9c0:d00:1170::/pd-pool 2601:9c0:d00:1180::/' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2; sudo systemctl is-active dibbler-server
```

**Step 4: Force new exchange (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix; ip -6 addr show dev <dut_lan_interface> scope global
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 5: Verify client, stop captures**
- LAN client:
```bash
ip -6 addr show dev <lan_client_interface> scope global; ip -6 route show default
sudo kill -INT $(cat /tmp/tc21_lan.pid)
tshark -r /tmp/tc21_lan_ra.pcap -Y 'icmpv6.type==134' -T fields -e frame.time_relative -e icmpv6.opt.prefix -e icmpv6.opt.prefix.preferred_lifetime
```
- Simulator:
```bash
sudo kill -INT $(cat /tmp/tc21_wan.pid)
tcpdump -nn -vv -r /tmp/tc21_wan.pcap 2>/dev/null | grep -oE 'dhcp6 [a-z]+|IA_PD-prefix [0-9a-f:]+/[0-9]+'
```

**Step 6: Restore (Simulator, then DUT)**
```bash
sudo cp $DIB_CONF.tc21.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. DUT `ipv6_prefix` = `2601:9c0:d00:1180::/60`; `<dut_lan_interface>` address in the new /64
2. RA has PIO for the new /64 (A=1, L=1)
3. Old /64 advertised with preferred lifetime 0, or no longer advertised
4. LAN client has a SLAAC address in the new /64 and a working default route
5. Restore returns `2601:9c0:d00:1170::/60`

###### Post Condition

1. The Dibbler configuration is restored from `$DIB_CONF.tc21.bak` and `dibbler-server` is `active`.
2. The DUT re-acquires `2601:9c0:d00:1170::/60`; `<dut_lan_interface>` carries no stale `1180` address.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-22: Renew Fails, DUT Rebinds After T2</b></summary>


##### Test Case ID: DHCPV6-TC-22
##### Test Case : Renew Fails, DUT Rebinds After T2

###### Objective

Validate the DUT sends Renew at T1, then multicast Rebind at T2 when no Reply arrives, and keeps the prefix until the valid lifetime.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Dibbler server on Simulator (sudo access)

###### Test Steps

**Step 1: Set short timers T1=60, T2=96 (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc22.bak
sudo sed -i -E '/^[[:space:]]*(t1|T1|t2|T2|prefered-lifetime|preferred-lifetime|valid-lifetime)[[:space:]]/d' $DIB_CONF
sudo sed -i -E '/^[[:space:]]*iface[[:space:]].*\{/a\ t1 60\n t2 96\n prefered-lifetime 120\n valid-lifetime 240' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2
```

**Step 2: Start DUT capture, re-acquire PD (DUT)**
```bash
tcpdump -i $(sysevent get current_wan_ifname) -U -s0 -w /tmp/tc22_dut.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc22_dut.pid
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 15
```

**Step 3: Silence the server right after the Reply (Simulator)**
```bash
sudo systemctl stop dibbler-server
```

**Step 4: Wait through T1 and T2, then verify (DUT)**
```bash
sleep 130
sysevent get ipv6_prefix; ip -6 addr show dev <dut_lan_interface> scope global
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
kill -INT $(cat /tmp/tc22_dut.pid)
tcpdump -nn -tt -r /tmp/tc22_dut.pcap 'udp port 546 or udp port 547' 2>/dev/null | grep -E 'dhcp6 (solicit|renew|rebind|request|reply)' | awk '{print $1, $0}' | grep -oE '^[0-9.]+|dhcp6 [a-z]+' | paste - -
```

**Step 5: Restore (Simulator, then DUT)**
```bash
sudo cp $DIB_CONF.tc22.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 15
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. First Renew about 60 s after the Reply, retransmitted with backoff
2. First Rebind about 96 s after the Reply, sent to `ff02::1:2`
3. Prefix still installed at about 130 s (before valid lifetime 240 s)
4. After server restore, normal exchange resumes

###### Post Condition

1. The Dibbler configuration is restored from its `.tc22.bak` backup and `dibbler-server` is `active`.
2. The DUT holds a valid lease for the baseline prefix.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-23: No Prefix Available (NoPrefixAvail)</b></summary>


##### Test Case ID: DHCPV6-TC-23
##### Test Case : No Prefix Available (NoPrefixAvail)

###### Objective

Validate that when the server returns status `NoPrefixAvail` for IA_PD, the DUT installs no LAN prefix, keeps retrying, and recovers once a prefix is available.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Dibbler config editable (sudo on Simulator)

###### Test Steps

**Step 1: Start Simulator capture**
```bash
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc23.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc23.pid
```

**Step 2: Remove the PD pool (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc23.bak
sudo grep -n -i -E 'pd-class|pd-pool|pd-length' $DIB_CONF
sudo sed -i -E '/pd-class/,/^[[:space:]]*\}/ s/^/#/' $DIB_CONF
sudo grep -n -i -E 'pd-class|pd-pool|pd-length|\}' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2; sudo systemctl is-active dibbler-server
```
> The `sed` range comments the whole `pd-class { ... }` block, including the closing brace. Verify with the `grep` that every line of the block starts with `#`.

**Step 3: Restart DUT client and observe (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 40
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
ip -6 addr show dev <dut_lan_interface> scope global
dmcli eRT getv Device.DHCPv6.Client.1.Status
```

**Step 4: LAN client RA check**
```bash
export LAN_IF=<lan_client_interface>
rdisc6 -1 <lan_client_interface> | grep -E 'Prefix|Router lifetime'
```

**Step 5: Stop capture and inspect status (Simulator)**
```bash
sudo kill -INT $(cat /tmp/tc23.pid)
tshark -r /tmp/tc23.pcap -Y 'dhcpv6' -T fields -e frame.time_relative -e dhcpv6.msgtype -e dhcpv6.iaid -e dhcpv6.status_code
```

**Step 6: Restore (Simulator, then DUT)**
```bash
sudo cp $DIB_CONF.tc23.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 20
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. Server message carries IA_PD status code 6 (NoPrefixAvail)
2. DUT installs no delegated prefix on `<dut_lan_interface>`; no stale prefix in LAN RA
3. DUT keeps retrying (Solicit repeats) with no crash
4. After restore, PD is acquired and LAN RA returns

###### Post Condition

1. The Dibbler configuration (including the `pd-pool` line) is restored from its backup and `dibbler-server` is `active`.
2. The DUT re-acquires the baseline prefix `2601:9c0:d00:1170::/60`.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-24: DHCPv6 Release on Client Disable</b></summary>


##### Test Case ID: DHCPV6-TC-24
##### Test Case : DHCPv6 Release on Client Disable

###### Objective

Validate that disabling the DHCPv6 client sends a Release with IA_PD, the server accepts it, and the DUT removes the prefix; re-enabling reacquires it.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. DUT DHCPv6 client is `Enabled` and holds a lease; `tcpdump` is available on the DUT and the Simulator.

###### Test Steps

**Step 1: Start captures**
- Simulator:
```bash
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc24.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc24.pid
```
- DUT:
```bash
tcpdump -i $(sysevent get current_wan_ifname) -U -s0 -w /tmp/tc24_dut.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc24_dut.pid
```

**Step 2: Disable client and check state (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 10
sysevent get ipv6_prefix; ip -6 addr show dev <dut_lan_interface> scope global
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 3: Re-enable (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 20
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 4: Stop captures and analyze**
- DUT:
```bash
kill -INT $(cat /tmp/tc24_dut.pid)
tcpdump -nn -vv -r /tmp/tc24_dut.pcap 2>/dev/null | grep -E 'dhcp6 (release|reply|solicit|request)|IA_PD|status'
```
- Simulator:
```bash
sudo kill -INT $(cat /tmp/tc24.pid)
tshark -r /tmp/tc24.pcap -Y 'dhcpv6.msgtype==8 || dhcpv6.msgtype==7' -V | grep -E 'Message type|Identity Association for Prefix|Status Code|IAPD-prefix|Prefix address'
```

###### Expected Results

1. `dhcp6 release` (msgtype 8) containing IA_PD is sent; Reply with Success follows
2. Prefix removed from DUT/`<dut_lan_interface>` after disable
3. Re-enable runs Solicit to Reply and restores `2601:9c0:d00:1170::/60`
4. Note: If no Release is sent, record as a finding (RFC 8415 s18.2.7: client SHOULD release).

###### Post Condition

1. The DHCPv6 client is `Enabled` again and holds a valid lease.
2. The captures are stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-25: Stateless DHCPv6 (Information-Request) on LAN</b></summary>


##### Test Case ID: DHCPV6-TC-25
##### Test Case : Stateless DHCPv6 (Information-Request) on LAN

###### Objective

Validate that a LAN client gets DNS/other config from the DUT via stateless DHCPv6 (Information-Request/Reply) without an IA_NA address.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. LAN RA has O=1 (see DHCPV6-TC-11)
3. `dhclient` on the LAN client

###### Test Steps

**Step 1: Start DHCPv6 capture (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i $LAN_IF -U -s0 -w /tmp/tc25.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc25.pid
```

**Step 2: Send Information-Request (LAN client)**
```bash
sudo dhclient -6 -S -v $LAN_IF
```
- Expected: `dhclient` reports a Reply with DNS configuration and no IA_NA address.

**Step 3: Stop capture (LAN client)**
```bash
sudo kill -INT $(cat /tmp/tc25.pid)
```

**Step 4: Analyze the exchange (LAN client)**
```bash
tshark -r /tmp/tc25.pcap -Y 'dhcpv6' -T fields -e frame.time_relative -e dhcpv6.msgtype -e ipv6.src -e dhcpv6.option.type
```

**Step 5: Check resolver and addresses (LAN client)**
```bash
cat /etc/resolv.conf
ip -6 addr show dev $LAN_IF scope global
```

**Step 6: Cleanup (LAN client)**
```bash
sudo dhclient -6 -r $LAN_IF
```

###### Expected Results

1. Information-Request (msgtype 11) sent; Reply (msgtype 7) from DUT link-local
2. Reply carries DNS servers (option 23); no IA_NA address assigned
3. If there is no Reply, record as a finding (stateless DHCPv6 not served on LAN)

###### Post Condition

1. The captures are stopped.
2. The LAN client keeps its original resolver configuration.


</details>

</details>

</details>

<details>
<summary><strong><span style="font-size: 1.25em;">Advanced/Manual intervention tests (10)</span></strong></summary>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-26: No IA_PD offered, no global /64 on LAN</b></summary>


##### Test Case ID: DHCPV6-TC-26
##### Test Case : No IA_PD offered, no global /64 on LAN

###### Objective

Validate that when the upstream server grants no IA_PD, the DUT advertises no delegated global /64 on the LAN and the LAN client configures no delegated global address.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Dibbler config editable (sudo on Simulator); `tcpdump` and `tshark` available on the Simulator and LAN client.
3. Test is run on an isolated lab; no other source of a global prefix (for example a second RA source) exists on the LAN.

###### Test Steps

**Step 1: Start captures**
- Simulator:
```bash
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc26_wan.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc26_wan.pid
```
- LAN client:
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc26_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc26_lan.pid
```

**Step 2: Remove the PD pool (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc26.bak
sudo sed -i -E '/pd-class/,/^[[:space:]]*\}/ s/^/#/' $DIB_CONF
sudo grep -n -i -E 'pd-class|pd-pool|pd-length|\}' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2; sudo systemctl is-active dibbler-server
```

**Step 3: Restart DUT client and wait (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 40
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
ip -6 addr show dev <dut_lan_interface> scope global
```

**Step 4: Solicit RA and record client state (LAN client)**
```bash
rdisc6 -1 <lan_client_interface> | grep -E 'Prefix|Pref. time|Router lifetime'
sleep $SLAAC_WAIT_SEC
ip -6 -o addr show dev <lan_client_interface> scope global | tee /tmp/tc26_addr.txt
sudo kill -INT $(cat /tmp/tc26_lan.pid)
```

**Step 5: Verify no IA_PD and no global PIO**
- Simulator:
```bash
sudo kill -INT $(cat /tmp/tc26_wan.pid)
tshark -r /tmp/tc26_wan.pcap -Y 'dhcpv6.msgtype==7 && dhcpv6.option.type==26' -c 1 | wc -l
tshark -r /tmp/tc26_wan.pcap -Y 'dhcpv6' -T fields -e dhcpv6.msgtype -e dhcpv6.status_code
```
- LAN client:
```bash
tshark -r /tmp/tc26_lan_ra.pcap -Y 'icmpv6.type==134 && icmpv6.nd.opt.type==3' -T fields -e icmpv6.nd.opt.prefix_info.prefix -e icmpv6.nd.opt.prefix_info.prefix_length -e icmpv6.nd.opt.prefix_info.preferred_lifetime
python3 -c 'import re,ipaddress; t=open("/tmp/tc26_addr.txt").read(); a=[x for x in re.findall(r"inet6\s+([0-9a-f:]+)/",t,re.I) if ipaddress.IPv6Address(x) in ipaddress.IPv6Network("2000::/3")]; print("GUA="+(",".join(a) if a else "NONE"))'
```

**Step 6: Restore (Simulator, then DUT)**
```bash
sudo cp $DIB_CONF.tc26.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. No Reply carries an IA Prefix (option 26) with a granted prefix; step 5 count is `0`
2. `sysevent get ipv6_prefix` is empty and no global `/64` is configured on `<dut_lan_interface>`
3. LAN RA contains no global-unicast `/64` PIO with preferred lifetime greater than 0
4. LAN client output is `GUA=NONE`; no delegated global address is configured
5. After restore, PD is acquired again and the LAN RA returns with a `/64` in `2601:9c0:d00:1170::/60`

###### Post Condition

1. The Dibbler configuration is restored from its `.tc26.bak` backup and `dibbler-server` is `active`.
2. The DUT re-acquires the baseline prefix `2601:9c0:d00:1170::/60`.
3. The captures are stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-27: PD acquisition and LAN /64 derivation for a /56 prefix</b></summary>


##### Test Case ID: DHCPV6-TC-27
##### Test Case : PD acquisition and LAN /64 derivation for a /56 prefix

###### Objective

Validate that the DUT accepts a /56 delegation, derives a LAN /64 inside it, advertises it in RA, and the LAN client autoconfigures within that /64.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Dibbler config editable (sudo on Simulator); the `pd-pool` and `pd-length` lines are present in `DIB_CONF`.
3. `tcpdump`, `tshark`, `rdisc6` available.

###### Test Steps

**Step 1: Start captures**
- Simulator:
```bash
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc27_wan.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc27_wan.pid
```
- LAN client:
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc27_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc27_lan.pid
```

**Step 2: Configure a /56 pool and restart server (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc27.bak
sudo sed -i -E 's/pd-pool[[:space:]]+[0-9a-f:]+::\/[0-9]+/pd-pool 2601:9c0:d00:1100::\/56/; s/pd-length[[:space:]]+[0-9]+/pd-length 56/' $DIB_CONF
sudo grep -n -i -E 'pd-pool|pd-length' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2; sudo systemctl is-active dibbler-server
```

**Step 3: Force a new exchange (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
ip -6 addr show dev <dut_lan_interface> scope global
```

**Step 4: Solicit RA and check SLAAC (LAN client)**
```bash
rdisc6 -1 <lan_client_interface> | grep -E 'Prefix|Autonomous|Valid time|Pref. time'
timeout $SLAAC_WAIT_SEC sh -c 'until ip -6 addr show dev <lan_client_interface> scope global | grep -q "2601:9c0:d00:11"; do sleep 1; done'; echo "exit=$?"
ip -6 -o addr show dev <lan_client_interface> scope global
sudo kill -INT $(cat /tmp/tc27_lan.pid)
```

**Step 5: Verify delegated length and derived /64**
```bash
sudo kill -INT $(cat /tmp/tc27_wan.pid)
tshark -r /tmp/tc27_wan.pcap -Y 'dhcpv6.msgtype==7 && dhcpv6.option.type==26' -T fields -e dhcpv6.iaprefix.pref_addr -e dhcpv6.iaprefix.pref_len | tail -n 1
tshark -r /tmp/tc27_lan_ra.pcap -Y 'icmpv6.type==134 && icmpv6.nd.opt.type==3' -T fields -e icmpv6.nd.opt.prefix_info.prefix -e icmpv6.nd.opt.prefix_info.prefix_length -e icmpv6.nd.opt.prefix_info.flag.a | tail -n 1
```

**Step 6: Restore (Simulator, then DUT)**
```bash
sudo cp $DIB_CONF.tc27.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. Reply carries an IA_PD prefix with prefix length `56` inside `2601:9c0:d00:1100::/56`
2. `sysevent get ipv6_prefix` shows the /56 and a `/64` inside it is configured on `<dut_lan_interface>`
3. LAN RA PIO has prefix length `64`, Autonomous flag `1`, and the prefix is a subnet of the delegated /56
4. LAN client has a global SLAAC address inside the advertised /64 (`exit=0`)

###### Post Condition

1. The Dibbler configuration is restored from its `.tc27.bak` backup and `dibbler-server` is `active`.
2. The DUT re-acquires the baseline prefix `2601:9c0:d00:1170::/60`.
3. The captures are stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-28: Unique LAN and WLAN /64 prefixes </b></summary>


##### Test Case ID: DHCPV6-TC-28
##### Test Case : Unique LAN and WLAN /64 prefixes (review required)

###### Objective

Validate that the wired LAN and the WLAN each receive a distinct autonomous /64 PIO, both contained in the active delegated prefix, and that each client address matches its own link's /64.

###### Preconditions

1. DHCPV6-TC-01 has passed and DHCPV6-TC-04 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the reference is saved in `/tmp/tc01_pd_ref.txt` on the analysis host.
2. Wired LAN and WLAN are both enabled, with one connected client each; the wired and WiFi captures are taken on separate links.
3. Review required: confirm the DUT is expected to derive separate /64s for LAN and WLAN (separate bridges); if both clients share one bridge, record the result as not applicable.

###### Test Steps

**Step 1: Prepare wired client and start RA capture (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo sysctl -w net.ipv6.conf.$LAN_IF.accept_ra=2
sudo tcpdump -i $LAN_IF -U -s0 -w /tmp/tc28_wired_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc28_wired.pid
```

**Step 2: Solicit RA and record the address (LAN client)**
```bash
sleep 2; rdisc6 -1 $LAN_IF; sleep $SLAAC_WAIT_SEC
ip -6 addr show dev $LAN_IF scope global | tee /tmp/tc28_wired_addr.txt
```

**Step 3: Stop wired capture (LAN client)**
```bash
sudo kill -INT $(cat /tmp/tc28_wired.pid)
```

**Step 4: Prepare WiFi client and start RA capture (WiFi client)**
```bash
export WIFI_IF=<wifi_client_interface>
sudo sysctl -w net.ipv6.conf.$WIFI_IF.accept_ra=2
sudo tcpdump -i $WIFI_IF -U -s0 -w /tmp/tc28_wifi_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc28_wifi.pid
```

**Step 5: Solicit RA and record the address (WiFi client)**
```bash
sleep 2; rdisc6 -1 $WIFI_IF; sleep $SLAAC_WAIT_SEC
ip -6 addr show dev $WIFI_IF scope global | tee /tmp/tc28_wifi_addr.txt
```

**Step 6: Stop WiFi capture (WiFi client)**
```bash
sudo kill -INT $(cat /tmp/tc28_wifi.pid)
```

**Step 7: Extract the PIO prefixes (analysis host)**
```bash
for link in wired wifi; do
  tshark -r /tmp/tc28_${link}_ra.pcap -Y 'icmpv6.type==134 && icmpv6.nd.opt.type==3' -T fields -e icmpv6.nd.opt.prefix_info.prefix -e icmpv6.nd.opt.prefix_info.prefix_length -e icmpv6.nd.opt.prefix_info.flag.a | head -n 1 | tee /tmp/tc28_${link}_pio.txt
done
```

**Step 8: Validate uniqueness, containment and address match (analysis host)**
```bash
python3 -c 'import ipaddress,re
pd=ipaddress.IPv6Network(open("/tmp/tc01_pd_ref.txt").read().split()[0],strict=False)
nets={}
for l in ("wired","wifi"):
    p,plen,a=open("/tmp/tc28_"+l+"_pio.txt").read().split()
    n=ipaddress.IPv6Network(p+"/"+plen,strict=False)
    assert plen=="64" and a=="1" and n.subnet_of(pd),(l,n)
    addrs=re.findall(r"inet6\s+([0-9a-f:]+)/",open("/tmp/tc28_"+l+"_addr.txt").read(),re.I)
    assert any(ipaddress.IPv6Address(x) in n for x in addrs),(l,addrs)
    nets[l]=n
assert nets["wired"]!=nets["wifi"],nets
print("PASS")'
```

###### Expected Results

1. Wired and WiFi RAs each carry a `/64` PIO with Autonomous flag `1`
2. The wired and WiFi /64 prefixes are different
3. Both /64s are subnets of `2601:9c0:d00:1170::/60`
4. Each client has a global SLAAC address inside its own link's /64; step 8 prints `PASS`

###### Post Condition

1. The captures are stopped.
2. Client interface settings are unchanged from the baseline.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-29: DHCPv6 prefix request disabled</b></summary>


##### Test Case ID: DHCPV6-TC-29
##### Test Case : DHCPv6 prefix request disabled

###### Objective

Validate that with `RequestPrefixes` set to false the DUT's DHCPv6 client messages carry no IA_PD and no new prefix is installed.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. `dmcli` and `tcpdump` available on the DUT; the original `RequestPrefixes` value is recorded in Step 1.
3. For a clean result the DUT client state should have no active lease; an existing lease can remain visible after the setting is disabled.

###### Test Steps

**Step 1: Record state and start capture (DUT)**
```bash
dmcli eRT getv Device.DHCPv6.Client.1.RequestPrefixes
sysevent get ipv6_prefix; ip -6 route show
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
tcpdump -i $(sysevent get current_wan_ifname) -U -s0 -w /tmp/tc29_dut.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc29_dut.pid
```

**Step 2: Disable prefix request and restart the client (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.RequestPrefixes bool false
dmcli eRT getv Device.DHCPv6.Client.1.RequestPrefixes
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 20
kill -INT $(cat /tmp/tc29_dut.pid)
```

**Step 3: Inspect client messages (DUT)**
```bash
tcpdump -nn -tttt -vvv -r /tmp/tc29_dut.pcap 'udp src port 546 and udp dst port 547' | tee /tmp/tc29_client_msgs.txt
printf "Client DHCPv6 messages: "; grep -c 'dhcp6 ' /tmp/tc29_client_msgs.txt
printf "IA_PD occurrences: "; grep -c 'IA_PD' /tmp/tc29_client_msgs.txt
```
> If no client message is decoded, the result is inconclusive, not a pass.

**Step 4: Verify state (DUT)**
```bash
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
ip -6 route show
ip -6 addr show dev <dut_lan_interface> scope global
```

**Step 5: Restore and reacquire (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.RequestPrefixes bool true
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. `RequestPrefixes` reads `false` during the capture
2. At least one client Solicit/Request is decoded and the IA_PD count is `0`
3. No new delegated prefix or route from a new delegation is installed by this exchange
4. After restore, the DUT requests IA_PD again and holds `2601:9c0:d00:1170::/60`

###### Post Condition

1. `RequestPrefixes` is set back to its recorded original value (`true`).
2. The DUT holds a valid lease for the baseline prefix.
3. The capture is stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-30: SLAAC-only RA profile (A=1, M=0, O=0) (blocked: RA flags not configurable on DUT)</b></summary>


##### Test Case ID: DHCPV6-TC-30
##### Test Case : SLAAC-only RA profile (A=1, M=0, O=0) (blocked: RA flags not configurable on DUT)

###### Objective

Validate that with an RA profile of A=1, M=0, O=0 and a non-zero router lifetime, the client self-configures by SLAAC and sends no DHCPv6 packets.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Blocked: the DUT must allow M and O flags to be cleared through `Device.RouterAdvertisement.InterfaceSetting.1.AdvManagedFlag` and `AdvOtherConfigFlag`. Execute only when this is supported.
3. The original flag values are recorded in Step 1.
4. No always-on DHCPv6 client policy is configured on the LAN client.

###### Test Steps

**Step 1: Record the original RA flags (DUT)**
```bash
dmcli eRT getv Device.RouterAdvertisement.InterfaceSetting.1.AdvManagedFlag
dmcli eRT getv Device.RouterAdvertisement.InterfaceSetting.1.AdvOtherConfigFlag
```

**Step 2: Set the SLAAC-only RA profile (DUT)**
```bash
dmcli eRT setv Device.RouterAdvertisement.InterfaceSetting.1.AdvManagedFlag bool false
dmcli eRT setv Device.RouterAdvertisement.InterfaceSetting.1.AdvOtherConfigFlag bool false
```

**Step 3: Prepare client and start capture (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo sysctl -w net.ipv6.conf.$LAN_IF.accept_ra=2
sudo sysctl -w net.ipv6.conf.$LAN_IF.autoconf=1
sudo tcpdump -i $LAN_IF -U -s0 -w /tmp/tc30.pcap 'icmp6 or udp port 546 or udp port 547' & echo $! > /tmp/tc30.pid
```

**Step 4: Solicit RA and record address and route (LAN client)**
```bash
sleep 2; rdisc6 -1 $LAN_IF; sleep $SLAAC_WAIT_SEC
ip -6 addr show dev $LAN_IF | tee /tmp/tc30_addr.txt
ip -6 route show default dev $LAN_IF | tee /tmp/tc30_route.txt
```

**Step 5: Stop capture (LAN client)**
```bash
sudo kill -INT $(cat /tmp/tc30.pid)
```

**Step 6: Verify RA flags and absence of DHCPv6**
```bash
tshark -r /tmp/tc30.pcap -Y 'icmpv6.type==134' -T fields -e ipv6.src -e icmpv6.nd.ra.flag.m -e icmpv6.nd.ra.flag.o -e icmpv6.nd.ra.router_lifetime -e icmpv6.nd.opt.prefix_info.flag.a | head -n 1
tshark -r /tmp/tc30.pcap -Y 'dhcpv6' -T fields -e frame.number | wc -l
```

**Step 7: Restore RA profile (DUT)**
```bash
dmcli eRT setv Device.RouterAdvertisement.InterfaceSetting.1.AdvManagedFlag bool <original_M>
dmcli eRT setv Device.RouterAdvertisement.InterfaceSetting.1.AdvOtherConfigFlag bool <original_O>
```

###### Expected Results

1. RA shows M=`0`, O=`0`, PIO Autonomous flag `1` and router lifetime greater than `0`
2. Client has a global SLAAC address inside the advertised /64 and a default route via the DUT link-local
3. DHCPv6 packet count in the capture is `0`
4. If the M/O flags cannot be set, record the test as blocked

###### Post Condition

1. `AdvManagedFlag` and `AdvOtherConfigFlag` are restored to their recorded original values.
2. The capture is stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-31: Deprecated prefix (preferred lifetime 0) handling (blocked: RA lifetimes not configurable on DUT)</b></summary>


##### Test Case ID: DHCPV6-TC-31
##### Test Case : Deprecated prefix (preferred lifetime 0) handling (blocked: RA lifetimes not configurable on DUT)

###### Objective

Validate that when the DUT advertises the same /64 PIO with preferred lifetime 0 and a positive valid lifetime, the client marks the SLAAC address `deprecated` without removing it.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. Blocked: the DUT must allow the PIO preferred and valid lifetimes to be set through a supported certification configuration path. Execute only when this is supported.
3. The initial RA advertises the /64 with A=1, preferred lifetime greater than 0 and valid lifetime greater than preferred.

###### Test Steps

**Step 1: Record the initial SLAAC address (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.accept_ra=2
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.autoconf=1
rdisc6 -1 <lan_client_interface>; sleep 10
ip -6 addr show dev <lan_client_interface> scope global | tee /tmp/tc31_addr_before.txt
```

**Step 2: Apply the preferred-lifetime-0 profile (DUT)**
- Apply the prepared RA profile for the same /64 with preferred lifetime `0`, valid lifetime greater than `0` and A=1 using the supported configuration path; record the setting that was changed so it can be restored.

**Step 3: Capture the updated RA (LAN client)**
```bash
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc31.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc31.pid
sleep 2; rdisc6 -1 <lan_client_interface>; sleep 10
ip -6 addr show dev <lan_client_interface> scope global | tee /tmp/tc31_addr_after.txt
sudo kill -INT $(cat /tmp/tc31.pid)
```

**Step 4: Verify lifetimes and address state**
```bash
tshark -r /tmp/tc31.pcap -Y 'icmpv6.type==134 && icmpv6.nd.opt.type==3' -T fields -e icmpv6.nd.opt.prefix_info.prefix -e icmpv6.nd.opt.prefix_info.flag.a -e icmpv6.nd.opt.prefix_info.preferred_lifetime -e icmpv6.nd.opt.prefix_info.valid_lifetime | tail -n 1
grep -E 'inet6|deprecated|preferred_lft|valid_lft' /tmp/tc31_addr_after.txt
```

**Step 5: Restore (DUT, then LAN client)**
- Restore the original RA lifetime profile on the DUT, then:
```bash
sudo ip -6 addr flush dev <lan_client_interface> scope global
rdisc6 -1 <lan_client_interface>; sleep 10
ip -6 addr show dev <lan_client_interface> scope global
```

###### Expected Results

1. Updated RA PIO has the same /64, A flag `1`, preferred lifetime `0` and valid lifetime greater than `0`
2. The client address remains present with the `deprecated` flag (or `preferred_lft 0sec`)
3. The address is not removed, `invalid` or `dadfailed`
4. If the lifetimes cannot be set, record the test as blocked

###### Post Condition

1. The DUT RA lifetime profile is restored to its original values.
2. The LAN client holds a non-deprecated global SLAAC address from the baseline prefix.
3. The capture is stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-32: WiFi client renumbering after PD pool change</b></summary>


##### Test Case ID: DHCPV6-TC-32
##### Test Case : WiFi client renumbering after PD pool change

###### Objective

Validate that after the delegated prefix changes, the WiFi client receives the new /64 PIO within the bounded time, renumbers by SLAAC and keeps IPv6 connectivity without manual action.

###### Preconditions

1. DHCPV6-TC-01 and DHCPV6-TC-04 have passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the WiFi client has a SLAAC address.
2. Dibbler config editable (sudo on Simulator); `WAN_IPV6_TARGET` answers ICMPv6 echo.
3. RA update bound is defined for the run: `export T_RA_UPDATE=60`.

###### Test Steps

**Step 1: Record old state and start captures**
- DUT:
```bash
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```
- WiFi client:
```bash
export WIFI_IF=<wifi_client_interface>
ip -6 addr show dev <wifi_client_interface> scope global | tee /tmp/tc32_addr_before.txt
sudo tcpdump -i <wifi_client_interface> -U -s0 -w /tmp/tc32_wifi_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc32_wifi.pid
```
- Simulator:
```bash
sudo tcpdump -i <simulator_wan_interface> -U -s0 -w /tmp/tc32_wan.pcap 'udp port 546 or udp port 547' & echo $! > /tmp/tc32_wan.pid
```

**Step 2: Change the pool and restart server (Simulator)**
```bash
export DIB_CONF=$(ls /etc/dibbler/server.conf /var/lib/dibbler/server.conf 2>/dev/null | head -n 1)
sudo cp $DIB_CONF $DIB_CONF.tc32.bak
sudo sed -i -E 's/pd-pool[[:space:]]+2601:9c0:d00:1170::/pd-pool 2601:9c0:d00:1180::/' $DIB_CONF
sudo grep -n -i 'pd-pool' $DIB_CONF
sudo systemctl restart dibbler-server; sleep 2; sudo systemctl is-active dibbler-server
```

**Step 3: Force a new exchange (DUT)**
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 4: Verify WiFi client renumbering (WiFi client)**
```bash
timeout $T_RA_UPDATE sh -c 'until tshark -r /tmp/tc32_wifi_ra.pcap -Y "icmpv6.type==134 && icmpv6.nd.opt.prefix_info.prefix==2601:9c0:d00:1180::" -c 1 | grep -q .; do sleep 2; done'; echo "exit=$?"
sudo kill -INT $(cat /tmp/tc32_wifi.pid)
tshark -r /tmp/tc32_wifi_ra.pcap -Y 'icmpv6.type==134 && icmpv6.nd.opt.type==3' -T fields -e frame.time_relative -e icmpv6.nd.opt.prefix_info.prefix -e icmpv6.nd.opt.prefix_info.prefix_length -e icmpv6.nd.opt.prefix_info.flag.a -e icmpv6.nd.opt.prefix_info.preferred_lifetime
ip -6 addr show dev <wifi_client_interface> scope global
ping -6 -c 3 -I <wifi_client_interface> $WAN_IPV6_TARGET
```

**Step 5: Stop WAN capture and restore (Simulator, then DUT)**
```bash
sudo kill -INT $(cat /tmp/tc32_wan.pid)
sudo cp $DIB_CONF.tc32.bak $DIB_CONF && sudo systemctl restart dibbler-server
```
```bash
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool false; sleep 3
dmcli eRT setv Device.DHCPv6.Client.1.Enable bool true; sleep 25
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. The Reply grants a prefix from `2601:9c0:d00:1180::/60` and the DUT installs it
2. The WiFi client sees an RA with a `/64` PIO in the new prefix, Autonomous `1`, within `T_RA_UPDATE` seconds (`exit=0`)
3. The WiFi client has a global address in the new /64 and the old address is deprecated or removed
4. `ping -6` to `WAN_IPV6_TARGET` succeeds with 0% loss

###### Post Condition

1. The Dibbler configuration is restored from its `.tc32.bak` backup and `dibbler-server` is `active`.
2. The DUT re-acquires the baseline prefix `2601:9c0:d00:1170::/60` and the WiFi client is back on its baseline /64.
3. The captures are stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-33: Stale prefix withdrawn on WAN link down</b></summary>


##### Test Case ID: DHCPV6-TC-33
##### Test Case : Stale prefix withdrawn on WAN link down

###### Objective

Validate that after the WAN link goes down, the previously advertised delegated prefix is withdrawn or deprecated on the wired and WiFi clients within the bounded time and the clients lose IPv6 reachability.

###### Preconditions

1. DHCPV6-TC-01 and DHCPV6-TC-04 have passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60`; both clients have SLAAC addresses.
2. Out-of-band DUT access (serial or LAN-side SSH) is available, since the WAN interface is brought down.
3. Withdrawal bound is defined for the run: `export T_WITHDRAW=120`.

###### Test Steps

**Step 1: Start captures**
- LAN client:
```bash
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc33_lan_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc33_lan.pid
```
- WiFi client:
```bash
sudo tcpdump -i <wifi_client_interface> -U -s0 -w /tmp/tc33_wifi_ra.pcap 'icmp6 and ip6[40]==134' & echo $! > /tmp/tc33_wifi.pid
```
- Confirm baseline on both clients:
```bash
ip -6 addr show dev <lan_client_interface> scope global | grep inet6
ip -6 addr show dev <wifi_client_interface> scope global | grep inet6
```

**Step 2: Bring the WAN down (DUT)**
```bash
ip link set dev <dut_wan_interface> down
ip link show dev <dut_wan_interface> | grep -c 'state DOWN'
```
Do not use `Device.Ethernet.Interface.<i>.Enable` to bring the link down; it is not supported for this on this platform.

**Step 3: Wait the withdrawal bound and observe**
```bash
sleep $T_WITHDRAW
sysevent get ipv6_prefix; ip -6 addr show dev <dut_lan_interface> scope global
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```
- LAN client and WiFi client:
```bash
rdisc6 -1 <lan_client_interface>
ip -6 addr show dev <lan_client_interface> scope global
ping -6 -c 3 -I <lan_client_interface> $WAN_IPV6_TARGET; echo "exit=$?"
```
```bash
rdisc6 -1 <wifi_client_interface>
ip -6 addr show dev <wifi_client_interface> scope global
ping -6 -c 3 -I <wifi_client_interface> $WAN_IPV6_TARGET; echo "exit=$?"
```

**Step 4: Stop captures and analyze**
```bash
sudo kill -INT $(cat /tmp/tc33_lan.pid)
sudo kill -INT $(cat /tmp/tc33_wifi.pid)
for f in /tmp/tc33_lan_ra.pcap /tmp/tc33_wifi_ra.pcap; do
  tshark -r $f -Y 'icmpv6.type==134 && icmpv6.nd.opt.type==3' -T fields -e frame.time_relative -e icmpv6.nd.opt.prefix_info.prefix -e icmpv6.nd.opt.prefix_info.preferred_lifetime -e icmpv6.nd.opt.prefix_info.valid_lifetime
done
```

**Step 5: Restore the WAN (DUT)**
```bash
ip link set dev <dut_wan_interface> up
```
Then:
```bash
sleep 40
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

###### Expected Results

1. A PIO with preferred lifetime `0` (or no further PIO for the old prefix) is seen within `T_WITHDRAW` seconds on both links
2. The old global address is `deprecated` or removed on the wired and WiFi clients and the DUT no longer advertises it as preferred
3. `ping -6` to `WAN_IPV6_TARGET` fails (`exit` non-zero) on both clients after withdrawal
4. If the stale prefix is still advertised as preferred after `T_WITHDRAW`, record as a finding
5. After the WAN is restored, PD is re-acquired and `ip -6 addr` on both clients shows an address in `2601:9c0:d00:1170::/60`

###### Post Condition

1. The DUT WAN interface is `up` and the DUT holds the baseline prefix `2601:9c0:d00:1170::/60`.
2. Both clients have a global SLAAC address again and IPv6 reachability is restored.
3. The captures are stopped.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-34: Cold boot time to PD, RA and IPv6 connectivity</b></summary>


##### Test Case ID: DHCPV6-TC-34
##### Test Case : Cold boot time to PD, RA and IPv6 connectivity

###### Objective

Validate that after a power cycle the DUT acquires PD, sends the first correct RA and gives the LAN client IPv6 connectivity within the configured limits.

###### Preconditions

1. DHCPV6-TC-01 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. The DUT can be power-cycled from a fully off state (PDU or manual); out-of-band access to the DUT console/SSH is available after boot.
3. Limits are defined for the run: `export BOOT_PD_MAX_SECONDS=<value>`, `export PD_TO_RA_MAX_SECONDS=<value>`, `export BOOT_TO_IPV6_MAX_SECONDS=<value>` (certification policy values).
4. The Simulator Dibbler server is `active` and unchanged.

###### Test Steps

**Step 1: Start LAN capture and a continuous probe (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc34_lan.pcap 'icmp6' & echo $! > /tmp/tc34_lan.pid
date +%s.%N | tee /tmp/tc34_t_start.txt
```

**Step 2: Power-cycle the DUT**
- Power the DUT off fully, wait 10 seconds, power on, and record the moment of power-on as `T0` (controller monotonic time).

**Step 3: Wait for management access and read uptime (DUT)**
```bash
cat /proc/uptime | cut -d' ' -f1
dmcli eRT getv Device.DHCPv6.Client.1.Interface
```

**Step 4: Record PD acquisition time (DUT)**
```bash
until [ "$(dmcli eRT getv Device.DHCPv6.Client.1.ReceivedOptionNumberOfEntries | grep -o 'value:[ ]*[0-9]*' | grep -o '[0-9]*$')" -gt 0 ] 2>/dev/null; do sleep 1; done
export T_PD_UPTIME=$(cut -d' ' -f1 /proc/uptime); echo T_PD_UPTIME=$T_PD_UPTIME
sysevent get ipv6_prefix
dmcli eRT getv Device.X_RDK_WanManager.Interface.<i>.VirtualInterface.<j>.IP.IPv6Prefix
```

**Step 5: Record first RA and SLAAC time (LAN client)**
```bash
until tshark -r /tmp/tc34_lan.pcap -Y 'icmpv6.type==134 && icmpv6.nd.opt.prefix_info.prefix==2601:9c0:d00:1170::' -c 1 2>/dev/null | grep -q .; do sleep 1; done; date +%s.%N | tee /tmp/tc34_t_ra.txt
until ip -6 addr show dev <lan_client_interface> scope global | grep -q '2601:9c0:d00:1170:'; do sleep 1; done; date +%s.%N | tee /tmp/tc34_t_slaac.txt
```
- Record the DUT uptime at each moment (`cat /proc/uptime` on the DUT) as `T_RA_UPTIME` and `T_SLAAC_UPTIME`.

**Step 6: Record IPv6 connectivity time (LAN client)**
```bash
until ping -6 -c 3 $WAN_IPV6_TARGET | grep -q ' 0% packet loss'; do sleep 2; done; date +%s.%N | tee /tmp/tc34_t_ipv6.txt
```
- Record DUT uptime as `T_IPV6_UPTIME`.

**Step 7: Evaluate limits and stop capture**
```bash
sudo kill -INT $(cat /tmp/tc34_lan.pid)
python3 -c 'print("PD->RA:", <T_RA_UPTIME> - <T_PD_UPTIME>)'
```
- Compare: `T_PD_UPTIME <= BOOT_PD_MAX_SECONDS`, `T_RA_UPTIME - T_PD_UPTIME <= PD_TO_RA_MAX_SECONDS`, `T_IPV6_UPTIME <= BOOT_TO_IPV6_MAX_SECONDS`.

###### Expected Results

1. `ReceivedOptionNumberOfEntries` becomes greater than `0` with PD `2601:9c0:d00:1170::/60`, and `T_PD_UPTIME <= BOOT_PD_MAX_SECONDS`
2. The first RA with the delegated /64 arrives and `T_RA_UPTIME - T_PD_UPTIME <= PD_TO_RA_MAX_SECONDS`
3. The LAN client forms a SLAAC address in the delegated prefix
4. `ping -6` succeeds with 0% packet loss and `T_IPV6_UPTIME <= BOOT_TO_IPV6_MAX_SECONDS`
5. Measured values are recorded in the report

###### Post Condition

1. The DUT is fully booted and holds the baseline prefix `2601:9c0:d00:1170::/60`.
2. The capture is stopped and the LAN client has a valid SLAAC address.


</details>

<details style="margin-left: 1.5em;">
<summary><b>DHCPV6-TC-35: DAD conflict handling on an isolated segment</b></summary>


##### Test Case ID: DHCPV6-TC-35
##### Test Case : DAD conflict handling on an isolated segment

###### Objective

Validate that a client does not use a SLAAC address defended by another host, and that a fresh address passes DAD once the conflict is removed.

###### Preconditions

1. DHCPV6-TC-03 has passed: the DUT holds the delegated prefix `2601:9c0:d00:1170::/60` and the LAN client has a SLAAC address.
2. The segment is isolated; no production or shared clients are attached. Never create duplicate addresses on a shared network.
3. A responder host on the same segment (interface `<responder_interface>`) with sudo access can claim a chosen address.
4. Client address generation is predictable (EUI-64, no temporary addresses) for the test interface.

###### Test Steps

**Step 1: Prepare client and start capture (LAN client)**
```bash
export LAN_IF=<lan_client_interface>
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.accept_dad=1
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.accept_ra=2
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.autoconf=1
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.addr_gen_mode=0
sudo sysctl -w net.ipv6.conf.<lan_client_interface>.use_tempaddr=0
sudo tcpdump -i <lan_client_interface> -U -s0 -w /tmp/tc35_dad.pcap icmp6 & echo $! > /tmp/tc35.pid
rdisc6 -1 <lan_client_interface> | grep 'Prefix'
cat /sys/class/net/<lan_client_interface>/address
```

**Step 2: Compute the candidate EUI-64 address (analysis host)**
```bash
python3 -c 'import ipaddress; p=ipaddress.ip_network("<lan_prefix>/64"); m=bytes.fromhex("<client_mac>".replace(":","")); iid=int.from_bytes(bytes([m[0]^2])+m[1:3]+b"\xff\xfe"+m[3:],"big"); print(ipaddress.IPv6Address(int(p.network_address)|iid))'
```

**Step 3: Claim the candidate on the responder**
```bash
export CANDIDATE=<candidate_ipv6>
sudo ip -6 addr add $CANDIDATE/64 dev <responder_interface> nodad
ip -6 addr show dev <responder_interface> scope global
```

**Step 4: Trigger fresh SLAAC and observe the conflict (LAN client)**
```bash
sudo ip -6 addr flush dev <lan_client_interface> scope global
rdisc6 -1 <lan_client_interface>; sleep 5
ip -6 addr show dev <lan_client_interface> scope global
sudo dmesg | tail -n 50 | grep -i -E 'dad|duplicate'
```

**Step 5: Remove the conflict and retry (Responder, then LAN client)**
```bash
sudo ip -6 addr del $CANDIDATE/64 dev <responder_interface>
```
```bash
sudo ip -6 addr flush dev <lan_client_interface> scope global
rdisc6 -1 <lan_client_interface>; sleep 5
ip -6 addr show dev <lan_client_interface> scope global
sudo kill -INT $(cat /tmp/tc35.pid)
```

**Step 6: Analyze the capture**
```bash
tshark -r /tmp/tc35_dad.pcap -Y 'icmpv6.type==135 || icmpv6.type==136' -T fields -e frame.time_relative -e ipv6.src -e ipv6.dst -e icmpv6.nd.ns.target_address -e icmpv6.nd.na.flag.s
```

###### Expected Results

1. A DAD Neighbor Solicitation (source `::`, target `$CANDIDATE`) and a Neighbor Advertisement from the responder are visible
2. The client does not keep `$CANDIDATE`; the address shows `dadfailed` or is absent, and a DAD failure is logged
3. After the responder removes the address, the client forms a global address that passes DAD (no `tentative` or `dadfailed` flag) and is usable
4. No DAD conflict is reported for the new address in the capture

###### Post Condition

1. `$CANDIDATE` is removed from the responder and no duplicate address remains on the segment.
2. The LAN client holds a valid SLAAC address in `2601:9c0:d00:1170::/60`.
3. The capture is stopped.


</details>

</details>
