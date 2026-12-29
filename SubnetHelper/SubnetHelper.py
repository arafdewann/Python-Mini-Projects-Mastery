"""Subnet calculator with a quiz, for practising networking.

Explain one:   python SubnetHelper/SubnetHelper.py 192.168.1.130/26
Split one:     python SubnetHelper/SubnetHelper.py 10.0.0.0/24 --hosts 100 50 10
Practise:      python SubnetHelper/SubnetHelper.py --quiz
"""
import argparse
import ipaddress
import random


def usable(network):
    """How many devices fit. /31 and /32 are special, they have no broadcast address."""
    return network.num_addresses if network.prefixlen >= 31 else network.num_addresses - 2


def explain(text):
    """Return the facts about an address like 192.168.1.130/26."""
    address = ipaddress.IPv4Interface(text)
    network = address.network
    first, last = network[0], network[-1]
    if network.prefixlen < 31:
        first, last = first + 1, last - 1
    return {
        "Address": str(address.ip),
        "Network": str(network),
        "Mask": str(network.netmask),
        "Wildcard": str(network.hostmask),
        "First device": str(first),
        "Last device": str(last),
        "Broadcast": str(network.broadcast_address) if network.prefixlen < 31 else "none",
        "Room for": f"{usable(network):,} devices",
        "Type": "private" if address.ip.is_private else "public",
        "In binary": ".".join(f"{part:08b}" for part in address.ip.packed),
    }


def smallest_prefix(devices):
    """The smallest network that fits this many devices."""
    if devices < 1:
        raise ValueError("A network needs at least 1 device.")
    for prefix in range(30, -1, -1):
        if 2 ** (32 - prefix) - 2 >= devices:
            return prefix
    raise ValueError("That is more devices than IPv4 has.")


def split(text, needs):
    """Give each group its own subnet, biggest group first (VLSM)."""
    parent = ipaddress.IPv4Network(text, strict=False)
    next_free = int(parent.network_address)
    plan = []
    for devices in sorted(needs, reverse=True):
        prefix = smallest_prefix(devices)
        if prefix < parent.prefixlen:
            raise ValueError(f"{devices} devices don't fit in {parent}.")
        subnet = ipaddress.IPv4Network((next_free, prefix))
        if subnet.broadcast_address > parent.broadcast_address:
            raise ValueError(f"{parent} is full before the group of {devices}.")
        plan.append((devices, subnet))
        next_free += subnet.num_addresses
    return plan


def question(rng):
    """Make one quiz question. Returns the question and the answer."""
    network = ipaddress.IPv4Interface(f"192.168.{rng.randrange(256)}.{rng.randrange(1, 255)}/{rng.randint(24, 30)}")
    return rng.choice([
        (f"What is the network address of {network}?", str(network.network.network_address)),
        (f"What is the broadcast address of {network}?", str(network.network.broadcast_address)),
        (f"How many devices fit in a /{network.network.prefixlen}?", str(usable(network.network))),
        (f"What is the mask of a /{network.network.prefixlen}?", str(network.netmask)),
    ])


def quiz(rounds=5):
    right = 0
    for number in range(1, rounds + 1):
        text, answer = question(random)
        if input(f"{number}. {text} ").strip() == answer:
            right += 1
            print("   Yes!")
        else:
            print(f"   Not quite. It's {answer}")
    print(f"\nYou got {right} of {rounds}.")


def main():
    options = argparse.ArgumentParser(description="Subnet calculator and quiz")
    options.add_argument("network", nargs="?", help="like 192.168.1.130/26")
    options.add_argument("--hosts", type=int, nargs="+", help="devices in each group")
    options.add_argument("--quiz", action="store_true")
    chosen = options.parse_args()
    if chosen.quiz:
        try:
            quiz()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
        return
    if not chosen.network:
        options.error("give me a network like 192.168.1.0/24, or use --quiz")
    try:
        if chosen.hosts:
            for devices, subnet in split(chosen.network, chosen.hosts):
                print(f"{devices:6} devices -> {str(subnet):18} room for {usable(subnet)}")
        else:
            for name, value in explain(chosen.network).items():
                print(f"{name:13} {value}")
    except ValueError as problem:
        options.error(str(problem))


if __name__ == "__main__":
    main()
