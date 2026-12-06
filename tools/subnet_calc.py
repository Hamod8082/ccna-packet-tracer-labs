#!/usr/bin/env python3
"""subnet_calc.py - IPv4 subnet and VLSM calculator.

Python 3 standard library only. No installs, no dependencies.

Usage
-----
  python3 subnet_calc.py 192.168.10.37/26
  python3 subnet_calc.py --ip 192.168.10.37 --prefix 26
  python3 subnet_calc.py --vlsm 192.168.10.0/24 --hosts 50,20,10
  python3 subnet_calc.py --vlsm 172.16.0.0/16 --hosts 500 200 100 2

Single subnet mode prints the network address, broadcast address, first and
last usable host, subnet mask, wildcard mask, total and usable host counts,
and the address class.

VLSM mode takes a base network and a list of host counts, sorts the
requirements from largest to smallest, and prints an allocation plan.
"""

import argparse
import math
import sys


def ip_to_int(address):
    """'192.168.10.37' -> 3232238117"""
    parts = address.split(".")
    if len(parts) != 4:
        raise ValueError("an IPv4 address needs four octets: %s" % address)
    value = 0
    for part in parts:
        if not part.isdigit():
            raise ValueError("not a number in the address: %s" % part)
        octet = int(part)
        if octet < 0 or octet > 255:
            raise ValueError("octet out of range 0-255: %s" % part)
        value = (value << 8) | octet
    return value


def int_to_ip(value):
    """3232238117 -> '192.168.10.37'"""
    return ".".join(str((value >> shift) & 255) for shift in (24, 16, 8, 0))


def prefix_to_mask(prefix):
    """26 -> 4294967232 (the mask as a 32-bit integer)"""
    if prefix < 0 or prefix > 32:
        raise ValueError("prefix must be between 0 and 32: %s" % prefix)
    if prefix == 0:
        return 0
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF


def mask_to_wildcard(mask):
    """The wildcard mask is the bitwise inverse of the subnet mask."""
    return 0xFFFFFFFF ^ mask


def parse_cidr(text):
    """'192.168.10.37/26' -> (3232238117, 26)"""
    if "/" not in text:
        raise ValueError("use address/prefix, for example 192.168.10.37/26")
    address, prefix_text = text.split("/", 1)
    if not prefix_text.isdigit():
        raise ValueError("the prefix must be a number: %s" % prefix_text)
    return ip_to_int(address), int(prefix_text)


def usable_hosts(prefix):
    """How many host addresses a prefix gives you."""
    total = 2 ** (32 - prefix)
    if prefix == 31:
        return 2       # RFC 3021 point-to-point link
    if prefix == 32:
        return 1       # a single host address
    return total - 2   # network and broadcast are not usable


def address_class(first_octet):
    """The old classful name of an address, which CCNA questions still ask for."""
    if 1 <= first_octet <= 126:
        return "A"
    if first_octet == 127:
        return "A (loopback range)"
    if 128 <= first_octet <= 191:
        return "B"
    if 192 <= first_octet <= 223:
        return "C"
    if 224 <= first_octet <= 239:
        return "D (multicast)"
    return "E (experimental)"


def subnet_info(address, prefix):
    """Everything about one subnet, as a dict."""
    mask = prefix_to_mask(prefix)
    network = address & mask
    broadcast = network | mask_to_wildcard(mask)
    total = 2 ** (32 - prefix)
    usable = usable_hosts(prefix)
    if prefix == 32:
        first_usable = last_usable = network
    elif prefix == 31:
        first_usable, last_usable = network, broadcast
    else:
        first_usable, last_usable = network + 1, broadcast - 1
    return {
        "address": address,
        "prefix": prefix,
        "network": network,
        "broadcast": broadcast,
        "first_usable": first_usable,
        "last_usable": last_usable,
        "mask": mask,
        "wildcard": mask_to_wildcard(mask),
        "total": total,
        "usable": usable,
        "class": address_class((address >> 24) & 255),
    }


def print_subnet(info):
    print("Address        : %s" % int_to_ip(info["address"]))
    print("Prefix         : /%d" % info["prefix"])
    print("Network        : %s" % int_to_ip(info["network"]))
    print("Broadcast      : %s" % int_to_ip(info["broadcast"]))
    print("First usable   : %s" % int_to_ip(info["first_usable"]))
    print("Last usable    : %s" % int_to_ip(info["last_usable"]))
    print("Subnet mask    : %s" % int_to_ip(info["mask"]))
    print("Wildcard mask  : %s" % int_to_ip(info["wildcard"]))
    print("Total addresses: %d" % info["total"])
    print("Usable hosts   : %d" % info["usable"])
    print("Class          : %s" % info["class"])


def bits_needed(host_count):
    """Smallest number of host bits that holds this many usable hosts."""
    if host_count < 1:
        raise ValueError("a host requirement must be 1 or more: %s" % host_count)
    bits = 2
    while (2 ** bits) - 2 < host_count:
        bits += 1
    return bits


def vlsm_plan(base_network, base_prefix, host_counts):
    """Allocate subnets from largest requirement to smallest.

    Returns a list of dicts, one per requirement, in allocation order.
    """
    if base_prefix >= 31:
        raise ValueError("VLSM needs a base network with room for more than one subnet")
    base_mask = prefix_to_mask(base_prefix)
    base_first = base_network & base_mask
    base_last = base_first | mask_to_wildcard(base_mask)

    # Largest first: that is what keeps the big blocks aligned.
    ordered = sorted(host_counts, reverse=True)
    cursor = base_first
    plan = []
    for index, need in enumerate(ordered, start=1):
        bits = bits_needed(need)
        prefix = 32 - bits
        if prefix < base_prefix:
            raise ValueError(
                "a subnet for %d hosts needs /%d, which is bigger than the base /%d"
                % (need, prefix, base_prefix)
            )
        size = 2 ** bits
        # Round the cursor up to the next block boundary.
        cursor = int(math.ceil(cursor / float(size))) * size
        last = cursor + size - 1
        if last > base_last:
            raise ValueError(
                "not enough space left in the base network for %d hosts" % need
            )
        info = subnet_info(cursor, prefix)
        info["requested"] = need
        info["name"] = "Subnet %d" % index
        plan.append(info)
        cursor = last + 1
    return plan, cursor, base_last


def print_vlsm(base_network, base_prefix, host_counts):
    plan, next_free, base_last = vlsm_plan(base_network, base_prefix, host_counts)
    base_info = subnet_info(base_network, base_prefix)

    print("Base network   : %s/%d" % (int_to_ip(base_info["network"]), base_prefix))
    print("Requested hosts: %s" % ", ".join(str(n) for n in host_counts))
    print("")
    header = "%-9s %-6s %-18s %-18s %-16s %-16s %6s %6s" % (
        "Subnet", "Prefix", "Network", "Broadcast", "First usable",
        "Last usable", "Need", "Have",
    )
    print(header)
    print("-" * len(header))
    for info in plan:
        print("%-9s %-6s %-18s %-18s %-16s %-16s %6d %6d" % (
            info["name"],
            "/%d" % info["prefix"],
            int_to_ip(info["network"]),
            int_to_ip(info["broadcast"]),
            int_to_ip(info["first_usable"]),
            int_to_ip(info["last_usable"]),
            info["requested"],
            info["usable"],
        ))

    print("")
    for info in plan:
        print("%s mask: %s   wildcard: %s" % (
            info["name"],
            int_to_ip(info["mask"]),
            int_to_ip(info["wildcard"]),
        ))

    used = next_free - base_info["network"]
    total = base_last - base_info["network"] + 1
    print("")
    print("Addresses used : %d of %d" % (used, total))
    if next_free <= base_last:
        print("Next free      : %s" % int_to_ip(next_free))
    else:
        print("Next free      : none, the base network is full")


def main(argv):
    parser = argparse.ArgumentParser(
        description="IPv4 subnet and VLSM calculator",
        epilog="examples: subnet_calc.py 192.168.10.37/26 | "
               "subnet_calc.py --vlsm 192.168.10.0/24 --hosts 50,20,10",
    )
    parser.add_argument("cidr", nargs="?", help="address/prefix, for example 192.168.10.37/26")
    parser.add_argument("--ip", help="address on its own, used with --prefix")
    parser.add_argument("--prefix", type=int, help="prefix length, used with --ip")
    parser.add_argument("--vlsm", help="base network for VLSM, for example 192.168.10.0/24")
    parser.add_argument("--hosts", help="required host counts, for example 50,20,10")
    args = parser.parse_args(argv)

    try:
        if args.vlsm:
            if not args.hosts:
                parser.error("--vlsm also needs --hosts, for example --hosts 50,20,10")
            base_network, base_prefix = parse_cidr(args.vlsm)
            counts = [int(part) for part in args.hosts.replace(",", " ").split()]
            if not counts:
                parser.error("--hosts needs at least one number")
            print_vlsm(base_network, base_prefix, counts)
            return 0

        if args.cidr:
            address, prefix = parse_cidr(args.cidr)
        elif args.ip and args.prefix is not None:
            address, prefix = ip_to_int(args.ip), args.prefix
        else:
            parser.print_help()
            return 1

        print_subnet(subnet_info(address, prefix))
        return 0
    except ValueError as error:
        print("error: %s" % error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
