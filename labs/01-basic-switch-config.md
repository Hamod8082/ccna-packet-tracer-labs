# Lab 01 - Basic switch configuration

**Goal:** bring up one 2960 switch with a management IP, lock it down with passwords, a login banner, port security on one access port and SSH-only remote access, then prove the two attached PCs can ping each other.

## Topology

```
                        +---------------------------+
                        |           SW1             |
                        |        Cisco 2960         |
                        |                           |
                        |  Fa0/1            Fa0/2   |
                        +----+----------------+-----+
                             |                |
                    +--------+                +--------+
                    |                                  |
              +-----+------+                    +------+-----+
              |    PC1     |                    |    PC2     |
              | .11        |                    | .12        |
              +------------+                    +------------+

SW1 management (VLAN 1 SVI): 192.168.10.10/24
```

Cabling: straight-through copper from PC1 FastEthernet0 to SW1 Fa0/1, and from PC2 FastEthernet0 to SW1 Fa0/2.

## Addressing table

| Device | Interface | IP address | Subnet mask | Default gateway |
|---|---|---|---|---|
| SW1 | Vlan1 (SVI) | 192.168.10.10 | 255.255.255.0 | none (management only) |
| PC1 | FastEthernet0 | 192.168.10.11 | 255.255.255.0 | none (PC2 is in the same subnet) |
| PC2 | FastEthernet0 | 192.168.10.12 | 255.255.255.0 | none (PC1 is in the same subnet) |

Port map:

| Switch port | Connects to | Mode | VLAN | Notes |
|---|---|---|---|---|
| Fa0/1 | PC1 | access | 1 | |
| Fa0/2 | PC2 | access | 1 | port security: 1 MAC, sticky, restrict |
| Fa0/3 - Fa0/24 | unused | access | 1 | shut down |

Passwords used in this lab: enable secret `EnablePass1`, console `ConsolePass1`, vty `VtyPass1`, local user `admin` / `AdminPass1`. Change them on your own copy.

## Configuration

### SW1

```
enable
configure terminal

! --- identity and banner ---
hostname SW1
no ip domain-lookup
service password-encryption
banner motd # Authorised access only. Lab 01 - CCNA practice switch. #

! --- passwords ---
enable secret EnablePass1
line console 0
 password ConsolePass1
 login
 exit

! --- management IP on VLAN 1 ---
interface vlan 1
 ip address 192.168.10.10 255.255.255.0
 no shutdown
 exit

! --- access ports ---
interface range fastEthernet0/1 - 24
 switchport mode access
 exit

interface fastEthernet0/1
 description PC1
 spanning-tree portfast
 exit

! --- port security on Fa0/2 ---
interface fastEthernet0/2
 description PC2
 spanning-tree portfast
 switchport port-security
 switchport port-security maximum 1
 switchport port-security mac-address sticky
 switchport port-security violation restrict
 exit

! --- shut the unused ports ---
interface range fastEthernet0/3 - 24
 shutdown
 exit

! --- SSH access ---
ip domain-name lab.local
username admin privilege 15 secret AdminPass1
crypto key generate rsa modulus 1024
ip ssh version 2
line vty 0 15
 login local
 transport input ssh
 exit

end
write memory
```

Notes:

- `switchport mode access` must come before the port-security commands, or IOS rejects them.
- `crypto key generate rsa` asks for the modulus size. If you paste the line with `modulus 1024` included it does not prompt. If it does prompt, type `1024` and press Enter.
- Packet Tracer's 2960 image supports SSH. If `ip ssh version 2` is rejected, your device is an older switch model; use a 2960 instead.

### PC1 and PC2

Set these in the PC desktop GUI: IP Configuration, then Static.

| PC | IP address | Subnet mask | Default gateway |
|---|---|---|---|
| PC1 | 192.168.10.11 | 255.255.255.0 | leave blank |
| PC2 | 192.168.10.12 | 255.255.255.0 | leave blank |

## Verification

**1. Ports are up and in the right VLAN**

```
SW1# show interfaces status
```

Correct output shows Fa0/1 and Fa0/2 as `connected` in VLAN 1, and Fa0/3 onwards as `disabled`:

```
Port      Name               Status       Vlan       Duplex  Speed Type
Fa0/1     PC1                connected    1            a-full  a-100 10/100BaseTX
Fa0/2     PC2                connected    1            a-full  a-100 10/100BaseTX
Fa0/3                        disabled     1              auto   auto 10/100BaseTX
```

**2. Port security is armed on Fa0/2 and learned the PC's MAC**

```
SW1# show port-security interface fastEthernet0/2
```

Correct output:

```
Port Security              : Enabled
Port Status                : Secure-up
Violation Mode             : Restrict
Maximum MAC Addresses      : 1
Total MAC Addresses        : 1
Sticky MAC Addresses       : 1
Security Violation Count   : 0
```

```
SW1# show port-security address
```

Correct output lists one secure sticky MAC on Fa0/2 in VLAN 1 - it must be PC2's MAC address (check it in the PC's command prompt with `ipconfig /all`).

**3. The management IP answers**

From PC1's command prompt:

```
ping 192.168.10.10
```

Four replies, 0% loss. The first packet may drop while ARP resolves; that is normal, re-run the ping to see four of four.

**4. SSH works and telnet does not**

From PC1's command prompt (Packet Tracer's PC supports ssh):

```
ssh -l admin 192.168.10.10
```

You are prompted for `AdminPass1` and land at `SW1>`. Type `enable` and use `EnablePass1`.

```
SW1# show ip ssh
```

Correct output:

```
SSH Enabled - version 2.0
Authentication timeout: 120 secs; Authentication retries: 3
```

**5. The running config matches the plan**

```
SW1# show running-config | include hostname|enable secret|username|transport input
SW1# show vlan brief
```

`show vlan brief` must show Fa0/1 and Fa0/2 under VLAN 1 and no other VLANs with ports in them.

## Break it and fix it

Inject one fault at a time, work out what is wrong from the show commands, then fix it and re-verify. Reset with `no` commands or reload the switch.

### Fault 1 - a second device on the secure port

Plug a third PC (or change PC2's MAC by swapping the FastEthernet module) into Fa0/2, then ping from that device.

- **Symptom:** the new device cannot ping anything; PC2's traffic also stops.
- **Spot it:** `show port-security interface fastEthernet0/2` shows `Security Violation Count` climbing (1, 2, 3...) and `Last Source Address` set to the intruder MAC. `show port-security address` still lists only the sticky MAC. The switch logs `%PORT_SECURITY-2-PSECURE_VIOLATION`.
- **Why:** violation mode `restrict` drops the offending frames and counts them, but keeps the port up.
- **Fix:** remove the rogue device. To re-arm the port for a legitimately replaced PC: `interface fa0/2`, `no switchport port-security mac-address sticky`, `shutdown`, `no shutdown`, then let it learn the new MAC. Check with `show port-security interface fa0/2` that the count stops rising.

### Fault 2 - SSH refuses the connection

On SW1: `line vty 0 15`, `no login local`, `transport input telnet`, `exit`.

- **Symptom:** `ssh -l admin 192.168.10.10` from PC1 fails immediately ("connection refused" or timeout), while the switch is still pingable.
- **Spot it:** `show running-config | section line vty` shows `transport input telnet` and no `login local`. `show ip ssh` may still say SSH is enabled, which is why you check the vty lines, not the SSH status.
- **Why:** SSH is enabled globally but the vty lines only accept telnet, and without `login local` there is no username to authenticate against.
- **Fix:** `line vty 0 15`, `login local`, `transport input ssh`, `end`. Re-test the SSH login from PC1.

### Fault 3 - a PC port goes dark

On SW1: `interface fa0/1`, `shutdown`, `exit`.

- **Symptom:** PC1 cannot ping PC2 or the switch. PC2 can still ping the switch and itself.
- **Spot it:** `show interfaces status` shows Fa0/1 as `disabled` instead of `connected`. `show interfaces fa0/1` shows `line protocol is down`. `show mac address-table` no longer has an entry for PC1's MAC on Fa0/1.
- **Why:** an administratively shut port passes no frames, so PC1's link light is down.
- **Fix:** `interface fa0/1`, `no shutdown`, `end`. Wait a few seconds, then confirm `show interfaces status` says `connected` and re-run the ping from PC1.
