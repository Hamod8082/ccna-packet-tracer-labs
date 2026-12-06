# CCNA Packet Tracer Lab Pack

A set of five hands-on Cisco IOS labs for CCNA study, written so each one can be built in Cisco Packet Tracer from the documentation alone: a topology diagram, an addressing table, the full configuration for every device, the exact verification commands with the output you should see, and a fault-injection section to practise troubleshooting.

## What is in here

| Path | What it is |
|---|---|
| `labs/01-basic-switch-config.md` | One 2960 switch: hostname, passwords, banner, port security, SSH, two PCs pinging |
| `labs/02-vlans-and-trunks.md` | Two switches, three VLANs, 802.1Q trunks, router-on-a-stick inter-VLAN routing |
| `labs/03-static-routing.md` | Three routers in a line, loopback stub networks, static routes both ways, traceroute |
| `labs/04-ospf-single-area.md` | Three routers in OSPF area 0, neighbour checks, link failure and reconvergence |
| `labs/05-nat-pat.md` | Inside LAN, outside interface, PAT overload to a one-address pool, `show ip nat translations` |
| `tools/subnet_calc.py` | IPv4 subnet and VLSM calculator, Python 3 standard library only |

The labs build on each other in difficulty, but each one is self-contained: you can do lab 04 without doing lab 02.

**The `.pkt` files are not included.** Build every topology yourself in Packet Tracer from the diagram and the addressing table; that is the point of the exercise. This repo is the documentation that goes with the files you build.

## Lab index

| Lab | Goal in one line | Devices | New skills |
|---|---|---|---|
| [01 - Basic switch config](labs/01-basic-switch-config.md) | Bring up one switch securely and prove two PCs can ping | 1 switch, 2 PCs | passwords, banner, port security, SSH |
| [02 - VLANs and trunks](labs/02-vlans-and-trunks.md) | Split one network into three VLANs and route between them | 2 switches, 1 router, 3 PCs | VLANs, 802.1Q trunks, subinterfaces |
| [03 - Static routing](labs/03-static-routing.md) | Make three loopback networks reachable with static routes | 3 routers | static routes, next hops, traceroute |
| [04 - OSPF single area](labs/04-ospf-single-area.md) | Run OSPF area 0 and watch it reconverge after a link fails | 3 routers | OSPF neighbours, network statements, reconvergence |
| [05 - NAT and PAT](labs/05-nat-pat.md) | Share one public address between two private hosts | 2 routers, 1 switch, 2 PCs | NAT inside/outside, pools, overload |

## How to use a lab

1. **Build the topology.** Open Packet Tracer and place the devices the diagram lists, using the models named in the lab (2960 switches, 2911 routers, PC-PT hosts). Connect the cables as the diagram shows, using the port names in the diagram and the port map table.
2. **Address the hosts.** For each PC open Desktop, IP Configuration, choose Static, and enter the IP, mask and gateway from the addressing table.
3. **Paste the configurations.** Click a device, open its CLI tab, press Enter to get `Router>` or `Switch>`, then paste the whole block for that device from `enable` down to `write memory`. Paste one device at a time. `crypto key generate rsa` may ask for a modulus size; answer `1024` if it prompts.
4. **Verify.** Run the `show` commands in the Verification section in order and compare with the expected output. Fix the first mismatch before moving on: a wrong VLAN or interface name makes everything after it fail for a reason that has nothing to do with the next step.
5. **Break it and fix it.** Each lab ends with three faults to inject. Inject one, work out what changed using only `show` commands, fix it, and re-run the verification. This is the part that maps to the troubleshooting questions in the CCNA exam.

Save your own Packet Tracer file per lab (`01-basic-switch.pkt`, and so on). If a paste goes wrong, the cleanest reset is to delete the device and drop in a fresh one.

Tested device models: Packet Tracer 8.x, Cisco 2960 switches and Cisco 2911 routers. The switch commands avoid `switchport trunk encapsulation dot1q`, which exists on 3560/3650 switches but not on the 2960; lab 02 notes where to add it if you use a multilayer switch.

## tools/subnet_calc.py

A subnet calculator with no dependencies, so you can check your own working instead of trusting a website. Python 3 standard library only.

```
python3 tools/subnet_calc.py 192.168.10.37/26
python3 tools/subnet_calc.py --ip 192.168.10.37 --prefix 26
python3 tools/subnet_calc.py --vlsm 192.168.10.0/24 --hosts 50,20,10
python3 tools/subnet_calc.py --vlsm 172.16.0.0/16 --hosts 500 200 100 2
```

Single subnet mode prints the network address, broadcast address, first and last usable host, subnet mask, wildcard mask, total addresses, usable hosts and the address class.

VLSM mode takes a base network and a list of required host counts, allocates from the largest requirement down (which is what keeps the blocks aligned), and prints the plan with each subnet's mask and wildcard, plus how much of the base network is left.

### Real output: one subnet

`python3 tools/subnet_calc.py 192.168.10.37/26`

```
Address        : 192.168.10.37
Prefix         : /26
Network        : 192.168.10.0
Broadcast      : 192.168.10.63
First usable   : 192.168.10.1
Last usable    : 192.168.10.62
Subnet mask    : 255.255.255.192
Wildcard mask  : 0.0.0.63
Total addresses: 64
Usable hosts   : 62
Class          : C
```

### Real output: VLSM plan

`python3 tools/subnet_calc.py --vlsm 192.168.10.0/24 --hosts 50,20,10`

```
Base network   : 192.168.10.0/24
Requested hosts: 50, 20, 10

Subnet    Prefix Network            Broadcast          First usable     Last usable        Need   Have
------------------------------------------------------------------------------------------------------
Subnet 1  /26    192.168.10.0       192.168.10.63      192.168.10.1     192.168.10.62        50     62
Subnet 2  /27    192.168.10.64      192.168.10.95      192.168.10.65    192.168.10.94        20     30
Subnet 3  /28    192.168.10.96      192.168.10.111     192.168.10.97    192.168.10.110       10     14

Subnet 1 mask: 255.255.255.192   wildcard: 0.0.0.63
Subnet 2 mask: 255.255.255.224   wildcard: 0.0.0.31
Subnet 3 mask: 255.255.255.240   wildcard: 0.0.0.15

Addresses used : 112 of 256
Next free      : 192.168.10.112
```

Notes on behaviour: a `/31` reports 2 usable addresses (RFC 3021 point-to-point links) and a `/32` reports 1. VLSM mode exits with an error message if a requirement does not fit in the base network, rather than silently overlapping subnets.

## Requirements

- Cisco Packet Tracer 8.x (7.x works for labs 01 to 04; the SSH steps in lab 01 need a 2960 image with SSH support)
- No hardware, no licences, nothing to install for the Python script beyond Python 3
