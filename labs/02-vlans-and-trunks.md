# Lab 02 - VLANs, 802.1Q trunks and router-on-a-stick

**Goal:** split one physical network into three VLANs across two switches, carry them over an 802.1Q trunk, and route between them with subinterfaces on a single router.

## Topology

```
        VLAN 10 SALES        VLAN 20 ENGINEERING      VLAN 30 MANAGEMENT
        192.168.10.0/24      192.168.20.0/24          192.168.30.0/24

        +-----------+        +-----------+
        |    PC1    |        |    PC2    |
        |  .10      |        |  .10      |
        +-----+-----+        +-----+-----+
              | Fa0                  | Fa0
           Fa0/1                 Fa0/2
        +-----+--------------------+-----+
        |                SW1              |
        |            Cisco 2960           |
        |  Fa0/24                 Fa0/23   |
        +----+----------------------+-----+
             | 802.1Q trunk          | 802.1Q trunk
             | (all three VLANs)     |
        +----+-----+           +----+-----+
        |  G0/0    |           |  Fa0/23  |
        |          |           |          |
        |    R1    |           |   SW2    |
        | 2911     |           | 2960     |
        |          |           |  Fa0/1   |
        +----------+           +----+-----+
                                    |
                              +-----+-----+
                              |    PC3    |
                              |  .10      |
                              +-----------+

R1 G0/0 is the trunk port: G0/0.10, G0/0.20 and G0/0.30 are the VLAN gateways.
```

Cabling: PC1 Fa0 to SW1 Fa0/1, PC2 Fa0 to SW1 Fa0/2, SW1 Fa0/24 to R1 G0/0, SW1 Fa0/23 to SW2 Fa0/23, PC3 Fa0 to SW2 Fa0/1.

## Addressing table

| Device | Interface | IP address | Subnet mask | Default gateway |
|---|---|---|---|---|
| R1 | G0/0.10 | 192.168.10.1 | 255.255.255.0 | n/a (router) |
| R1 | G0/0.20 | 192.168.20.1 | 255.255.255.0 | n/a (router) |
| R1 | G0/0.30 | 192.168.30.1 | 255.255.255.0 | n/a (router) |
| R1 | G0/0 | no IP address | - | n/a (trunk parent) |
| SW1 | Vlan1 (SVI) | 192.168.10.50 | 255.255.255.0 | 192.168.10.1 |
| SW2 | Vlan1 (SVI) | 192.168.10.51 | 255.255.255.0 | 192.168.10.1 |
| PC1 | FastEthernet0 | 192.168.10.10 | 255.255.255.0 | 192.168.10.1 |
| PC2 | FastEthernet0 | 192.168.20.10 | 255.255.255.0 | 192.168.20.1 |
| PC3 | FastEthernet0 | 192.168.30.10 | 255.255.255.0 | 192.168.30.1 |

The switch SVIs sit in VLAN 1 on purpose: they are only for managing the switches, so they use addresses in the VLAN 10 subnet that no host has. Do not put them in VLAN 10 itself unless you also change the VLAN 1 interface.

VLAN and port map:

| VLAN | Name | Subnet | Gateway | Access ports |
|---|---|---|---|---|
| 10 | SALES | 192.168.10.0/24 | 192.168.10.1 (R1 G0/0.10) | SW1 Fa0/1 (PC1) |
| 20 | ENGINEERING | 192.168.20.0/24 | 192.168.20.1 (R1 G0/0.20) | SW1 Fa0/2 (PC2) |
| 30 | MANAGEMENT | 192.168.30.0/24 | 192.168.30.1 (R1 G0/0.30) | SW2 Fa0/1 (PC3) |
| 1 | default | 192.168.10.0/24 | 192.168.10.1 | none (switch management only) |

Trunks:

| Link | Ports | Mode | Encapsulation | Allowed VLANs |
|---|---|---|---|---|
| SW1 to R1 | SW1 Fa0/24 - R1 G0/0 | trunk / 802.1Q subinterfaces | 802.1Q | 10, 20, 30 |
| SW1 to SW2 | SW1 Fa0/23 - SW2 Fa0/23 | trunk | 802.1Q | 10, 20, 30 |

## Configuration

### SW1

```
enable
configure terminal
hostname SW1
no ip domain-lookup

vlan 10
 name SALES
vlan 20
 name ENGINEERING
vlan 30
 name MANAGEMENT
exit

interface vlan 1
 ip address 192.168.10.50 255.255.255.0
 no shutdown
 exit
ip default-gateway 192.168.10.1

interface fastEthernet0/1
 description PC1 - VLAN 10
 switchport mode access
 switchport access vlan 10
 spanning-tree portfast
 exit

interface fastEthernet0/2
 description PC2 - VLAN 20
 switchport mode access
 switchport access vlan 20
 spanning-tree portfast
 exit

interface fastEthernet0/23
 description trunk to SW2
 switchport mode trunk
 switchport trunk allowed vlan 10,20,30
 exit

interface fastEthernet0/24
 description trunk to R1 G0/0
 switchport mode trunk
 switchport trunk allowed vlan 10,20,30
 exit

end
write memory
```

### SW2

```
enable
configure terminal
hostname SW2
no ip domain-lookup

vlan 10
 name SALES
vlan 20
 name ENGINEERING
vlan 30
 name MANAGEMENT
exit

interface vlan 1
 ip address 192.168.10.51 255.255.255.0
 no shutdown
 exit
ip default-gateway 192.168.10.1

interface fastEthernet0/1
 description PC3 - VLAN 30
 switchport mode access
 switchport access vlan 30
 spanning-tree portfast
 exit

interface fastEthernet0/23
 description trunk to SW1
 switchport mode trunk
 switchport trunk allowed vlan 10,20,30
 exit

end
write memory
```

### R1

```
enable
configure terminal
hostname R1
no ip domain-lookup

interface gigabitEthernet0/0
 description trunk to SW1 Fa0/24
 no ip address
 no shutdown
 exit

interface gigabitEthernet0/0.10
 description gateway for VLAN 10 SALES
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
 exit

interface gigabitEthernet0/0.20
 description gateway for VLAN 20 ENGINEERING
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
 exit

interface gigabitEthernet0/0.30
 description gateway for VLAN 30 MANAGEMENT
 encapsulation dot1Q 30
 ip address 192.168.30.1 255.255.255.0
 exit

end
write memory
```

Notes:

- On a 2960 there is no `switchport trunk encapsulation dot1q` command: 2960 ports only speak 802.1Q, so `switchport mode trunk` is enough. If you use a 3560/3650, add `switchport trunk encapsulation dot1Q` before `switchport mode trunk`.
- The subinterface numbers do not have to equal the VLAN ID, but making them match (`.10` for VLAN 10) keeps the config readable.
- The parent interface G0/0 gets no IP address. All addressing lives on the subinterfaces.

### PCs

| PC | IP address | Subnet mask | Default gateway |
|---|---|---|---|
| PC1 | 192.168.10.10 | 255.255.255.0 | 192.168.10.1 |
| PC2 | 192.168.20.10 | 255.255.255.0 | 192.168.20.1 |
| PC3 | 192.168.30.10 | 255.255.255.0 | 192.168.30.1 |

## Verification

**1. VLANs exist and the access ports are in them**

```
SW1# show vlan brief
```

Correct output includes:

```
10   SALES              active    Fa0/1
20   ENGINEERING        active    Fa0/2
30   MANAGEMENT         active
1    default            active    Fa0/23, Fa0/24
```

```
SW2# show vlan brief
```

Correct output includes VLAN 30 active with `Fa0/1` in it.

**2. The trunks are up and carrying exactly three VLANs**

```
SW1# show interfaces trunk
```

Correct output:

```
Port        Mode         Encapsulation  Status        Native vlan
Fa0/23      on           802.1q         trunking      1
Fa0/24      on           802.1q         trunking      1

Port        Vlans allowed on trunk
Fa0/23      10,20,30
Fa0/24      10,20,30
```

`Vlans allowed and active in management domain` must also read `10,20,30`. If a VLAN is missing from the active list, it has not been created on that switch.

**3. The router has one gateway per VLAN**

```
R1# show ip interface brief
```

Correct output:

```
GigabitEthernet0/0        unassigned      YES manual up                    up
GigabitEthernet0/0.10     192.168.10.1    YES manual up                    up
GigabitEthernet0/0.20     192.168.20.1    YES manual up                    up
GigabitEthernet0/0.30     192.168.30.1    YES manual up                    up
```

**4. Inter-VLAN routing works**

From PC1 (192.168.10.10):

```
ping 192.168.20.10
ping 192.168.30.10
```

Both must succeed. Then from PC3:

```
ping 192.168.10.10
```

Also succeeds, which proves VLAN 30 crosses the SW1-SW2 trunk, the SW1-R1 trunk and the router.

**5. The router learned the hosts' MAC addresses per subinterface**

```
R1# show arp
```

Correct output has PC1's MAC against 192.168.10.10 on G0/0.10, PC2's against 192.168.20.10 on G0/0.20, and PC3's against 192.168.30.10 on G0/0.30. Wrong interface for an address means the VLAN is tagged wrong somewhere.

## Break it and fix it

### Fault 1 - the trunk stops allowing VLAN 30

On SW1: `interface fastEthernet0/23`, `switchport trunk allowed vlan 10,20`, `exit`.

- **Symptom:** PC3 can still ping its own gateway (192.168.30.1) but cannot reach PC1 or PC2. PC1 and PC2 are unaffected.
- **Spot it:** `show interfaces trunk` on SW1 shows `Vlans allowed on trunk` as `10,20` for Fa0/23 while `Vlans allowed and active in management domain` still shows `10,20,30`. That difference is the tell: the VLAN exists, the trunk just refuses it.
- **Why:** 802.1Q tags survive the trunk only if the VLAN is in the allowed list, so VLAN 30 frames are dropped on the way to R1.
- **Fix:** `interface fa0/23`, `switchport trunk allowed vlan add 30`, `end`. Re-check `show interfaces trunk` and ping PC1 from PC3.

### Fault 2 - one subinterface tags the wrong VLAN

On R1: `interface gigabitEthernet0/0.30`, `no encapsulation dot1Q 30`, `encapsulation dot1Q 20`, `end`.

- **Symptom:** PC3 loses its gateway. PC1 and PC2 still work. The router may log `%IP-4-DUPADDR` or nothing at all, which is what makes this one hard.
- **Spot it:** `show running-config interface gigabitEthernet0/0.30` shows `encapsulation dot1Q 20` while the interface name, description and IP are all VLAN 30. `show ip interface brief` still shows the subinterface up, because the physical link is fine.
- **Why:** the subinterface now listens for VLAN 20 tags. Frames tagged VLAN 30 arrive and match no subinterface, so the router drops them.
- **Fix:** `interface gigabitEthernet0/0.30`, `no encapsulation dot1Q 20`, `encapsulation dot1Q 30`, `end`. Ping the gateway from PC3, then ping PC1.

### Fault 3 - an access port is left in the default VLAN

On SW1: `interface fastEthernet0/2`, `no switchport access vlan`, `exit`. (The port falls back to VLAN 1.)

- **Symptom:** PC2 cannot ping its gateway 192.168.20.1 or anything else, even though its link light is up and its IP settings are right.
- **Spot it:** `show vlan brief` lists Fa0/2 under VLAN 1 instead of VLAN 20. `show interfaces switchport` on Fa0/2 shows `Access Mode VLAN: 1 (default)`.
- **Why:** the port is in a different broadcast domain from the gateway address the PC is configured to use.
- **Fix:** `interface fastEthernet0/2`, `switchport access vlan 20`, `end`. Confirm with `show vlan brief`, then ping from PC2.
