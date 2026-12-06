# Lab 03 - Static routing between three routers

**Goal:** connect three routers in a line, advertise each router's loopback as a stub network, and make every stub reachable with static routes in both directions, verified with ping and traceroute.

## Topology

```
   172.16.1.0/24        10.0.12.0/30          10.0.23.0/30        172.16.3.0/24
        |                    |                     |                    |
   +----+----+          +----+----+           +----+----+          +----+----+
   |  R1     |          |  R2     |           |  R3     |          |         |
   |  Lo0    |          |  Lo0    |           |  Lo0    |          |         |
   | .1      |          | .1      |           | .1      |          |         |
   |         |          |         |           |         |          |         |
   | G0/0    |----------| G0/0    |           |         |          |         |
   | .1      |          | .2      |           |         |          |         |
   |         |          | G0/1    |-----------| G0/0    |          |         |
   |         |          | .1      |           | .2      |          |         |
   +---------+          +---------+           +---------+          +---------+

   Loopback0 is a stub network on each router: it simulates a LAN behind it.
   No hosts and no switches are needed for this lab.
```

Cabling: R1 G0/0 to R2 G0/0, R2 G0/1 to R3 G0/0. Use GigabitEthernet ports and straight-through cables (auto-MDIX handles it if your model needs crossover).

## Addressing table

| Device | Interface | IP address | Subnet mask | Default gateway |
|---|---|---|---|---|
| R1 | G0/0 | 10.0.12.1 | 255.255.255.252 | n/a (router) |
| R1 | Loopback0 | 172.16.1.1 | 255.255.255.0 | n/a |
| R2 | G0/0 | 10.0.12.2 | 255.255.255.252 | n/a (router) |
| R2 | G0/1 | 10.0.23.1 | 255.255.255.252 | n/a (router) |
| R2 | Loopback0 | 172.16.2.1 | 255.255.255.0 | n/a |
| R3 | G0/0 | 10.0.23.2 | 255.255.255.252 | n/a (router) |
| R3 | Loopback0 | 172.16.3.1 | 255.255.255.0 | n/a |

Link subnets:

| Link | Subnet | R1 side | R2 side | R3 side |
|---|---|---|---|---|
| R1 - R2 | 10.0.12.0/30 | G0/0 .1 | G0/0 .2 | - |
| R2 - R3 | 10.0.23.0/30 | - | G0/1 .1 | G0/0 .2 |

Stub networks:

| Network | Lives on | Advertised to |
|---|---|---|
| 172.16.1.0/24 | R1 Loopback0 | R2, R3 |
| 172.16.2.0/24 | R2 Loopback0 | R1, R3 |
| 172.16.3.0/24 | R3 Loopback0 | R1, R2 |

Static route plan:

| Router | Destination | Mask | Next hop | Meaning |
|---|---|---|---|---|
| R1 | 10.0.23.0 | 255.255.255.252 | 10.0.12.2 | R2-R3 link |
| R1 | 172.16.2.0 | 255.255.255.0 | 10.0.12.2 | R2 loopback |
| R1 | 172.16.3.0 | 255.255.255.0 | 10.0.12.2 | R3 loopback |
| R2 | 172.16.1.0 | 255.255.255.0 | 10.0.12.1 | R1 loopback |
| R2 | 172.16.3.0 | 255.255.255.0 | 10.0.23.2 | R3 loopback |
| R3 | 10.0.12.0 | 255.255.255.252 | 10.0.23.1 | R1-R2 link |
| R3 | 172.16.1.0 | 255.255.255.0 | 10.0.23.1 | R1 loopback |
| R3 | 172.16.2.0 | 255.255.255.0 | 10.0.23.1 | R2 loopback |

## Configuration

### R1

```
enable
configure terminal
hostname R1
no ip domain-lookup

interface gigabitEthernet0/0
 description link to R2 G0/0
 ip address 10.0.12.1 255.255.255.252
 no shutdown
 exit

interface loopback0
 description stub network for R1
 ip address 172.16.1.1 255.255.255.0
 exit

ip route 10.0.23.0 255.255.255.252 10.0.12.2
ip route 172.16.2.0 255.255.255.0 10.0.12.2
ip route 172.16.3.0 255.255.255.0 10.0.12.2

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
 description link to R1 G0/0
 ip address 10.0.12.2 255.255.255.252
 no shutdown
 exit

interface gigabitEthernet0/1
 description link to R3 G0/0
 ip address 10.0.23.1 255.255.255.252
 no shutdown
 exit

interface loopback0
 description stub network for R2
 ip address 172.16.2.1 255.255.255.0
 exit

ip route 172.16.1.0 255.255.255.0 10.0.12.1
ip route 172.16.3.0 255.255.255.0 10.0.23.2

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
 description link to R2 G0/1
 ip address 10.0.23.2 255.255.255.252
 no shutdown
 exit

interface loopback0
 description stub network for R3
 ip address 172.16.3.1 255.255.255.0
 exit

ip route 10.0.12.0 255.255.255.252 10.0.23.1
ip route 172.16.1.0 255.255.255.0 10.0.23.1
ip route 172.16.2.0 255.255.255.0 10.0.23.1

end
write memory
```

Notes:

- A static route to a destination two hops away still uses the *nearest* next hop. R1 reaches 172.16.3.0/24 through 10.0.12.2 (R2), never through R3 directly, because R1 has no link to R3.
- `ip route 0.0.0.0 0.0.0.0 10.0.12.2` on R1 would also work here because R1 is a stub router with one exit. The explicit routes above are used so you can see exactly which destination each route covers.

## Verification

**1. Interfaces and loopbacks are up**

```
R1# show ip interface brief
```

Correct output:

```
GigabitEthernet0/0       10.0.12.1       YES manual up                    up
Loopback0                172.16.1.1      YES manual up                    up
```

Repeat on R2 and R3. Every interface in the addressing table must read `up / up`.

**2. The static routes are in the routing table**

```
R1# show ip route static
```

Correct output:

```
     10.0.0.0/30 is subnetted, 1 subnets
S       10.0.23.0 [1/0] via 10.0.12.2
     172.16.0.0/24 is subnetted, 2 subnets
S       172.16.2.0 [1/0] via 10.0.12.2
S       172.16.3.0 [1/0] via 10.0.12.2
```

`S` means static, `[1/0]` is administrative distance 1 and metric 0. Check R2 and R3 the same way; R3 must show its three routes via 10.0.23.1.

**3. Every stub answers from every router**

From R1:

```
ping 172.16.2.1
ping 172.16.3.1
```

Five of five replies each (Packet Tracer often drops the first while ARP resolves; re-run if the first ping shows a timeout). From R3:

```
ping 172.16.1.1
```

Also five of five.

**4. Traceroute shows the path**

From R1:

```
traceroute 172.16.3.1
```

Correct output:

```
Type escape sequence to abort.
Tracing the route to 172.16.3.1

  1 10.0.12.2 0 msec 0 msec 0 msec
  2 10.0.23.2 0 msec 0 msec 0 msec
  3 172.16.3.1 0 msec 0 msec 0 msec
```

Hop 1 is R2's near interface, hop 2 is R3's near interface, hop 3 is the destination loopback. If hop 1 is missing or the trace stops early, look at the routing table on the router before the stop.

**5. Which route is actually used**

```
R1# show ip route 172.16.3.1
```

Correct output:

```
Routing entry for 172.16.3.0/24
  Known via "static", distance 1, metric 0
  Routing Descriptor Blocks:
  * 10.0.12.2
      Route metric is 0, traffic share count is 1
```

## Break it and fix it

### Fault 1 - the return route is missing

On R3: `no ip route 172.16.1.0 255.255.255.0 10.0.23.1`, `end`.

- **Symptom:** from R1, `ping 172.16.3.1` fails (`.` or `U`), even though R1's own routing table is untouched and hop 1 of a traceroute still answers.
- **Spot it:** `R3# show ip route 172.16.1.1` returns "Network not in table". `show ip route static` on R3 is missing that line. R1's `show ip route` still lists its routes, so the fault is not on R1.
- **Why:** a ping needs a route in both directions. R1 can reach R3, but R3 has no route back to 172.16.1.0/24, so the replies are dropped.
- **Fix:** on R3, `ip route 172.16.1.0 255.255.255.0 10.0.23.1`. Re-run the ping from R1 and the traceroute.

### Fault 2 - a static route points at the wrong next hop

On R1: `no ip route 172.16.3.0 255.255.255.0 10.0.12.2`, then `ip route 172.16.3.0 255.255.255.0 10.0.12.1`, `end`.

- **Symptom:** `ping 172.16.3.1` from R1 fails with `U` or `TTL expired in transit`, while 172.16.2.1 still works.
- **Spot it:** `show ip route 172.16.3.1` on R1 shows the next hop as `10.0.12.1`, which is R1's own G0/0 address. A next hop equal to your own interface address is always wrong.
- **Why:** R1 forwards the packet out G0/0 to itself, the packet comes back, and the route matches again, so it loops until the TTL runs out.
- **Fix:** `no ip route 172.16.3.0 255.255.255.0 10.0.12.1`, then `ip route 172.16.3.0 255.255.255.0 10.0.12.2`. Confirm with `show ip route 172.16.3.1`.

### Fault 3 - the middle link goes down

On R2: `interface gigabitEthernet0/1`, `shutdown`, `end`.

- **Symptom:** R1 loses 172.16.3.1 and 10.0.23.2. R2 can still reach R1 and 172.16.1.1.
- **Spot it:** `show ip interface brief` on R2 shows G0/1 as `administratively down` with `down` protocol. `show ip route` on R2 shows 10.0.23.0/30 gone from the connected routes, and R1's static route via 10.0.12.2 stays in the table (static routes do not disappear when a remote link fails).
- **Why:** static routes do not detect a downstream failure. The route stays and the packets are dropped at R2.
- **Fix:** `interface gigabitEthernet0/1`, `no shutdown`, `end`. Wait for both ends to come up, then re-run the traceroute from R1.
