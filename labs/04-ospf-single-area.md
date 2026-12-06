# Lab 04 - OSPF single area

**Goal:** run OSPF area 0 on three routers connected in a triangle, confirm neighbours reach FULL state and each router learns the remote loopbacks as OSPF routes, then break a link and watch OSPF reconverge over the other side.

## Topology

```
                         172.16.1.0/24 (Lo0)
                                |
                          +-----+-----+
                          |    R1     |
                          |  2911     |
                          |           |
             G0/0 .1  ----+           +----  G0/1 .1
                          +-----------+
                               |    |
                10.0.12.0/30   |    |   10.0.13.0/30
                               |    |
                          +----+    +----+
                          |              |
        +-----------------+              +-----------------+
        |                                                   |
   +----+-----+                                        +----+-----+
   |    R2    |                                        |    R3    |
   |  2911    |                                        |  2911    |
   |          |                                        |          |
   | G0/0 .2  |                                        | G0/0 .2  |
   | G0/1 .1  +----------------------------------------+ G0/1 .1  |
   +----+-----+            10.0.23.0/30                +----+-----+
        |                                                   |
   172.16.2.0/24 (Lo0)                              172.16.3.0/24 (Lo0)

All three routers are in OSPF process 1, area 0.
```

Cabling: R1 G0/0 - R2 G0/0, R2 G0/1 - R3 G0/1, R1 G0/1 - R3 G0/0. The triangle is what makes reconvergence visible: when one link fails, traffic crosses the third side.

## Addressing table

| Device | Interface | IP address | Subnet mask | Default gateway | OSPF area |
|---|---|---|---|---|---|
| R1 | G0/0 | 10.0.12.1 | 255.255.255.252 | n/a | 0 |
| R1 | G0/1 | 10.0.13.1 | 255.255.255.252 | n/a | 0 |
| R1 | Loopback0 | 172.16.1.1 | 255.255.255.0 | n/a | 0 |
| R2 | G0/0 | 10.0.12.2 | 255.255.255.252 | n/a | 0 |
| R2 | G0/1 | 10.0.23.1 | 255.255.255.252 | n/a | 0 |
| R2 | Loopback0 | 172.16.2.1 | 255.255.255.0 | n/a | 0 |
| R3 | G0/0 | 10.0.13.2 | 255.255.255.252 | n/a | 0 |
| R3 | G0/1 | 10.0.23.2 | 255.255.255.252 | n/a | 0 |
| R3 | Loopback0 | 172.16.3.1 | 255.255.255.0 | n/a | 0 |

Link subnets and router IDs:

| Link | Subnet | Endpoints |
|---|---|---|
| R1 - R2 | 10.0.12.0/30 | R1 G0/0 .1, R2 G0/0 .2 |
| R1 - R3 | 10.0.13.0/30 | R1 G0/1 .1, R3 G0/0 .2 |
| R2 - R3 | 10.0.23.0/30 | R2 G0/1 .1, R3 G0/1 .2 |

| Router | OSPF router-id |
|---|---|
| R1 | 1.1.1.1 |
| R2 | 2.2.2.2 |
| R3 | 3.3.3.3 |

## Configuration

### R1

```
enable
configure terminal
hostname R1
no ip domain-lookup

interface gigabitEthernet0/0
 description link to R2
 ip address 10.0.12.1 255.255.255.252
 no shutdown
 exit

interface gigabitEthernet0/1
 description link to R3
 ip address 10.0.13.1 255.255.255.252
 no shutdown
 exit

interface loopback0
 ip address 172.16.1.1 255.255.255.0
 exit

router ospf 1
 router-id 1.1.1.1
 network 10.0.12.0 0.0.0.3 area 0
 network 10.0.13.0 0.0.0.3 area 0
 network 172.16.1.0 0.0.0.255 area 0
 passive-interface loopback0
 exit

end
write memory
```

### R2

```
enable
configure terminal
hostname R2
no ip domain-lookup

interface gigabitEthernet0/0
 description link to R1
 ip address 10.0.12.2 255.255.255.252
 no shutdown
 exit

interface gigabitEthernet0/1
 description link to R3
 ip address 10.0.23.1 255.255.255.252
 no shutdown
 exit

interface loopback0
 ip address 172.16.2.1 255.255.255.0
 exit

router ospf 1
 router-id 2.2.2.2
 network 10.0.12.0 0.0.0.3 area 0
 network 10.0.23.0 0.0.0.3 area 0
 network 172.16.2.0 0.0.0.255 area 0
 passive-interface loopback0
 exit

end
write memory
```

### R3

```
enable
configure terminal
hostname R3
no ip domain-lookup

interface gigabitEthernet0/0
 description link to R1
 ip address 10.0.13.2 255.255.255.252
 no shutdown
 exit

interface gigabitEthernet0/1
 description link to R2
 ip address 10.0.23.2 255.255.255.252
 no shutdown
 exit

interface loopback0
 ip address 172.16.3.1 255.255.255.0
 exit

router ospf 1
 router-id 3.3.3.3
 network 10.0.13.0 0.0.0.3 area 0
 network 10.0.23.0 0.0.0.3 area 0
 network 172.16.3.0 0.0.0.255 area 0
 passive-interface loopback0
 exit

end
write memory
```

Notes:

- The `network` command takes a **wildcard mask**, not a subnet mask. For a /30 the wildcard is 0.0.0.3; for a /24 it is 0.0.0.255.
- `passive-interface loopback0` stops OSPF sending hellos out of a stub interface where no neighbour can exist. It still advertises the network.
- Set the router-id before the neighbours form, or the router-id falls back to the highest loopback address, which is also fine but harder to read in `show` output.

## Verification

**1. Neighbours reach FULL state**

```
R1# show ip ospf neighbor
```

Correct output has two neighbours, both `FULL`:

```
Neighbor ID     Pri   State           Dead Time   Address         Interface
2.2.2.2           1   FULL/BDR        00:00:35    10.0.12.2       GigabitEthernet0/0
3.3.3.3           1   FULL/BDR        00:00:34    10.0.13.2       GigabitEthernet0/1
```

On a triangle, one router is DR and the other two are BDR or DROTHER on each segment; `FULL/DR`, `FULL/BDR` and `FULL/DROTHER` are all healthy. Anything stuck at `INIT`, `EXSTART` or `2WAY` on a segment with only two routers means a mismatch. R2 and R3 each show two neighbours as well.

**2. Every router learned the remote loopbacks**

```
R1# show ip route ospf
```

Correct output:

```
     172.16.0.0/24 is subnetted, 2 subnets
O       172.16.2.0 [110/2] via 10.0.12.2, 00:01:12, GigabitEthernet0/0
O       172.16.3.0 [110/2] via 10.0.13.2, 00:01:12, GigabitEthernet0/1
```

`O` is an OSPF intra-area route, `110` is the OSPF administrative distance. R2 and R3 must each show two `O` routes for the other two loopbacks.

**3. The process is advertising what you expect**

```
R1# show ip protocols
```

Correct output includes `Router ID: 1.1.1.1`, `Routing for Networks` listing 10.0.12.0/30, 10.0.13.0/30 and 172.16.1.0/24, and `Passive Interface(s): Loopback0`.

**4. End to end reachability**

From R1:

```
ping 172.16.2.1
ping 172.16.3.1
```

Five of five each. From R3: `ping 172.16.1.1` also succeeds.

**5. Reconvergence after a link failure**

Note the path first:

```
R2# traceroute 172.16.3.1
```

Hop 1 is 10.0.23.2 (R3's near interface). Now fail the direct link between R1 and R3:

```
R1(config)# interface gigabitEthernet0/1
R1(config-if)# shutdown
R1(config-if)# end
```

Wait up to 40 seconds (OSPF's default dead interval on a broadcast segment is 40s). Then:

```
R1# show ip ospf neighbor
R3# show ip route 172.16.1.0
```

Correct result: R1 now has one neighbour (2.2.2.2), R3 has one (2.2.2.2), and R3's route to 172.16.1.0/24 shows the next hop `10.0.23.1` through `GigabitEthernet0/1` instead of 10.0.13.1. Ping from R1 to 172.16.3.1 still succeeds, now through R2.

Bring the link back:

```
R1(config)# interface gigabitEthernet0/1
R1(config-if)# no shutdown
R1(config-if)# end
```

Within about 40 seconds R1 shows two FULL neighbours again, and R3's route to 172.16.1.0/24 returns to next hop 10.0.13.1 (equal-cost paths may show both).

## Break it and fix it

### Fault 1 - an interface is placed in the wrong area

On R2: `router ospf 1`, `no network 10.0.23.0 0.0.0.3 area 0`, `network 10.0.23.0 0.0.0.3 area 1`, `end`.

- **Symptom:** R2 and R3 lose each other. 172.16.3.1 becomes unreachable from R2, and R3 loses 172.16.2.0/24.
- **Spot it:** `show ip ospf neighbor` on R3 lists only 1.1.1.1. `show ip ospf interface gigabitEthernet0/1` on R2 shows `Area 1`, while every other interface shows `Area 0`. The router logs `%OSPF-4-ERRRCV` or simply never lists the neighbour.
- **Why:** two interfaces in different areas on the same link cannot become neighbours; the hello packets carry different area IDs.
- **Fix:** `router ospf 1`, `no network 10.0.23.0 0.0.0.3 area 1`, `network 10.0.23.0 0.0.0.3 area 0`, `end`. Confirm with `show ip ospf neighbor` that both routers show two FULL neighbours.

### Fault 2 - duplicate router IDs

On R2: `router ospf 1`, `router-id 1.1.1.1`, `end`, then `clear ip ospf process` and answer `yes`.

- **Symptom:** the R1-R2 adjacency will not stay up. Routes to 172.16.2.0/24 disappear from R1 and R3.
- **Spot it:** `show ip ospf neighbor` on R1 shows 1.1.1.1 on both G0/0 and G0/1, or a neighbour stuck in `INIT`. The console logs `%OSPF-4-DUP_RTRID_NBR: OSPF detected duplicate router-id`. `show ip protocols` on R2 shows `Router ID: 1.1.1.1`, the same as R1.
- **Why:** router IDs must be unique in an OSPF domain. Two routers claiming the same ID cannot form a stable adjacency.
- **Fix:** on R2, `router ospf 1`, `router-id 2.2.2.2`, `end`, then `clear ip ospf process` (answer `yes`). Check `show ip ospf neighbor` on all three routers.

### Fault 3 - hello timers no longer match

On R1: `interface gigabitEthernet0/0`, `ip ospf hello-interval 20`, `end`.

- **Symptom:** the R1-R2 adjacency drops within about 40 seconds and never comes back. 172.16.2.0/24 becomes unreachable from R1, and R1 reaches 172.16.3.0/24 through the R1-R3 link instead.
- **Spot it:** `show ip ospf interface gigabitEthernet0/0` on R1 shows `Hello 20, Dead 80`; the same command on R2's G0/0 shows `Hello 10, Dead 40`. `show ip ospf neighbor` on R1 no longer lists 2.2.2.2.
- **Why:** OSPF hellos must match on hello interval, dead interval, area and network type. Changing the hello interval automatically sets the dead interval to four times the new value, so both now differ.
- **Fix:** `interface gigabitEthernet0/0`, `no ip ospf hello-interval`, `end`. Confirm `Hello 10, Dead 40` on both sides and that the neighbour returns to FULL.
