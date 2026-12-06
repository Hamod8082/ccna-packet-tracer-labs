# Lab 05 - NAT with PAT (overload) to a pool of one

**Goal:** give two private hosts internet access through one public address by translating them with a one-address NAT pool and `overload`, then read the translation table to see the port numbers that keep the two conversations apart.

## Topology

```
   INSIDE 192.168.10.0/24                                  OUTSIDE 209.165.200.224/30
                                                                  |
  +-----------+      +-----------+                          +------+------+
  |    PC1    |      |    PC2    |                          |    ISP      |
  |  .10      |      |  .11      |                          |  2911       |
  +-----+-----+      +-----+-----+                          |             |
        | Fa0              | Fa0                            | Lo0 8.8.8.8 |
     Fa0/1             Fa0/2                               | G0/0 .226   |
  +-----+------------------+-----+                          +------+------+
  |            SW1               |                                 |
  |           Cisco 2960         |                                 |
  |          Fa0/24              |                                 |
  +------------+-----------------+                                 |
               |                                                   |
          G0/1 | .1                                     G0/0 .225 |
        +------+------+                                            |
        |     R1      |--------------------------------------------+
        |   2911      |      209.165.200.224/30
        |  NAT router |
        +-------------+

R1 does NAT. G0/1 is ip nat inside, G0/0 is ip nat outside.
8.8.8.8 on the ISP router's loopback stands in for a host on the internet.
```

Cabling: PC1 Fa0 - SW1 Fa0/1, PC2 Fa0 - SW1 Fa0/2, SW1 Fa0/24 - R1 G0/1, R1 G0/0 - ISP G0/0.

## Addressing table

| Device | Interface | IP address | Subnet mask | Default gateway |
|---|---|---|---|---|
| R1 | G0/1 (inside) | 192.168.10.1 | 255.255.255.0 | n/a (router) |
| R1 | G0/0 (outside) | 209.165.200.225 | 255.255.255.252 | n/a (router) |
| ISP | G0/0 | 209.165.200.226 | 255.255.255.252 | n/a (router) |
| ISP | Loopback0 | 8.8.8.8 | 255.255.255.255 | n/a |
| SW1 | Vlan1 (SVI) | 192.168.10.2 | 255.255.255.0 | 192.168.10.1 |
| PC1 | FastEthernet0 | 192.168.10.10 | 255.255.255.0 | 192.168.10.1 |
| PC2 | FastEthernet0 | 192.168.10.11 | 255.255.255.0 | 192.168.10.1 |

NAT plan:

| Item | Value |
|---|---|
| Inside local addresses | 192.168.10.10, 192.168.10.11 |
| Inside global address | 209.165.200.225 (pool `PUBLIC`, one address) |
| NAT pool | `ip nat pool PUBLIC 209.165.200.225 209.165.200.225 netmask 255.255.255.252` |
| Match list | `access-list 1 permit 192.168.10.0 0.0.0.255` |
| Translation rule | `ip nat inside source list 1 pool PUBLIC overload` |

Port map:

| Switch port | Connects to | Mode | VLAN |
|---|---|---|---|
| Fa0/1 | PC1 | access | 1 |
| Fa0/2 | PC2 | access | 1 |
| Fa0/24 | R1 G0/1 | access | 1 |

## Configuration

### R1 (the NAT router)

```
enable
configure terminal
hostname R1
no ip domain-lookup

interface gigabitEthernet0/1
 description inside LAN
 ip address 192.168.10.1 255.255.255.0
 ip nat inside
 no shutdown
 exit

interface gigabitEthernet0/0
 description outside towards the ISP
 ip address 209.165.200.225 255.255.255.252
 ip nat outside
 no shutdown
 exit

! --- which inside addresses are allowed to be translated ---
access-list 1 permit 192.168.10.0 0.0.0.255

! --- a pool with exactly one public address ---
ip nat pool PUBLIC 209.165.200.225 209.165.200.225 netmask 255.255.255.252

! --- translate with port overload so both hosts share that one address ---
ip nat inside source list 1 pool PUBLIC overload

! --- route out to the ISP ---
ip route 0.0.0.0 0.0.0.0 209.165.200.226

end
write memory
```

### ISP (stands in for the internet)

```
enable
configure terminal
hostname ISP
no ip domain-lookup

interface gigabitEthernet0/0
 description link to R1 G0/0
 ip address 209.165.200.226 255.255.255.252
 no shutdown
 exit

interface loopback0
 description simulated internet host
 ip address 8.8.8.8 255.255.255.255
 exit

end
write memory
```

The ISP needs no route back to 192.168.10.0/24. Every packet it sees from the inside carries the translated source 209.165.200.225, which is directly connected, so replies go straight back to R1.

### SW1

```
enable
configure terminal
hostname SW1
no ip domain-lookup

interface vlan 1
 ip address 192.168.10.2 255.255.255.0
 no shutdown
 exit
ip default-gateway 192.168.10.1

interface range fastEthernet0/1 - 2, fastEthernet0/24
 switchport mode access
 exit

end
write memory
```

### PCs

| PC | IP address | Subnet mask | Default gateway |
|---|---|---|---|
| PC1 | 192.168.10.10 | 255.255.255.0 | 192.168.10.1 |
| PC2 | 192.168.10.11 | 255.255.255.0 | 192.168.10.1 |

## Verification

**1. The NAT interfaces are marked correctly**

```
R1# show ip nat statistics
```

Correct output begins:

```
Total active translations: 0 (0 static, 0 dynamic; 0 extended)
Outside interfaces:
  GigabitEthernet0/0
Inside interfaces:
  GigabitEthernet0/1
Hits: 0  Misses: 0
```

If the inside interface shows under `Outside interfaces`, the `ip nat inside` / `ip nat outside` commands are swapped.

**2. Generate traffic, then read the translation table**

From PC1's command prompt:

```
ping 8.8.8.8
```

Replies must come back (the first one may time out while ARP resolves). Now on R1:

```
R1# show ip nat translations
```

Correct output, one line per host:

```
Pro  Inside global         Inside local          Outside local         Outside global
icmp 209.165.200.225:1     192.168.10.10:1       8.8.8.8:1             8.8.8.8:1
icmp 209.165.200.225:2     192.168.10.11:2       8.8.8.8:2             8.8.8.8:2
```

The key thing to see: both hosts share the single inside global address `209.165.200.225` and are told apart by the port (or ICMP query id) after the colon.

**3. Both hosts at the same time**

From PC1 ping 8.8.8.8, and while it runs ping 8.8.8.8 from PC2. Then:

```
R1# show ip nat translations
R1# show ip nat statistics
```

The table holds both inside locals, and statistics show a non-zero `Hits` count with `Misses` only on the first packet of each new flow.

**4. The counter proves translation is happening**

```
R1# clear ip nat translation *
R1# show ip nat translations
```

The table is empty (no output). Ping from PC1 again and the entry reappears, which confirms the entry is dynamic and created on demand, not static.

**5. Reachability without translation on the outside**

On the ISP router:

```
ISP# ping 209.165.200.225
```

Succeeds (directly connected). `ISP# ping 192.168.10.10` fails, which is correct: the private network is hidden.

## Break it and fix it

### Fault 1 - the outside interface is not marked

On R1: `interface gigabitEthernet0/0`, `no ip nat outside`, `end`.

- **Symptom:** PC1 cannot ping 8.8.8.8 and `show ip nat translations` stays empty.
- **Spot it:** `show ip nat statistics` lists only `Inside interfaces: GigabitEthernet0/1` and no outside interface at all. `show running-config interface gigabitEthernet0/0` has no `ip nat outside`.
- **Why:** NAT needs one inside and one outside interface to know which direction to translate. Without an outside interface the router has nowhere to apply the translation.
- **Fix:** `interface gigabitEthernet0/0`, `ip nat outside`, `end`. Ping again and re-read `show ip nat translations`.

### Fault 2 - the access list no longer matches the inside subnet

On R1: `no access-list 1`, `access-list 1 deny 192.168.10.0 0.0.0.255`, `access-list 1 permit any`, `end`.

- **Symptom:** PC1 and PC2 cannot reach 8.8.8.8, yet they can still ping 209.165.200.226 (the ISP's near interface). No new translations appear.
- **Spot it:** `show ip nat statistics` shows `Misses` climbing while `Hits` stays flat, and `show access-lists` shows the deny line matching the inside subnet. `show ip nat translations` has no entry for the PC you tested.
- **Why:** the NAT rule only translates traffic permitted by access-list 1. A deny for the inside subnet means the traffic is routed but never translated, so the replies have nowhere to go.
- **Fix:** `no access-list 1`, `access-list 1 permit 192.168.10.0 0.0.0.255`, `end`. Confirm with `show access-lists` and a fresh ping.

### Fault 3 - overload is removed

On R1: `no ip nat inside source list 1 pool PUBLIC overload`, `ip nat inside source list 1 pool PUBLIC`, `end`, then `clear ip nat translation *`.

- **Symptom:** PC1 can still ping 8.8.8.8, but when PC2 pings at the same time one of the two hosts fails. Test one host at a time and everything looks fine, which is the trap.
- **Spot it:** `show ip nat translations` shows entries with no port numbers after the addresses (`209.165.200.225  192.168.10.10  8.8.8.8  8.8.8.8`), one per host, and only one host has an entry at a time. `show running-config | include ip nat inside source` shows the rule without the `overload` keyword.
- **Why:** without `overload` the router performs one-to-one NAT and a single-address pool can serve only one host at a time.
- **Fix:** `no ip nat inside source list 1 pool PUBLIC`, `ip nat inside source list 1 pool PUBLIC overload`, `end`, then `clear ip nat translation *`. Ping from both PCs and check that the translations now carry port numbers.
