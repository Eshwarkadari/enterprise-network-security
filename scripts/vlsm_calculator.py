"""
vlsm_calculator.py - Variable Length Subnet Mask (VLSM) calculator.

Given a base network and a list of subnets with required host counts,
allocates the smallest sufficient subnet for each, sorted largest-first
(the standard VLSM allocation strategy) to minimise address waste.

Demonstrates: bitwise subnetting math, input validation, clean OOP design.
"""

import ipaddress
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SubnetRequest:
    name: str
    hosts_needed: int

    def __post_init__(self):
        if self.hosts_needed <= 0:
            raise ValueError(f"hosts_needed must be positive for {self.name!r}, got {self.hosts_needed}")


@dataclass
class SubnetAllocation:
    name: str
    hosts_needed: int
    network: ipaddress.IPv4Network
    usable_hosts: int = field(init=False)
    first_usable: str = field(init=False)
    last_usable: str = field(init=False)
    broadcast: str = field(init=False)

    def __post_init__(self):
        hosts = list(self.network.hosts())
        self.usable_hosts = len(hosts)
        self.first_usable = str(hosts[0]) if hosts else "N/A"
        self.last_usable = str(hosts[-1]) if hosts else "N/A"
        self.broadcast = str(self.network.broadcast_address)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "hosts_needed": self.hosts_needed,
            "network": str(self.network),
            "netmask": str(self.network.netmask),
            "usable_hosts": self.usable_hosts,
            "first_usable": self.first_usable,
            "last_usable": self.last_usable,
            "broadcast": self.broadcast,
        }


class VLSMCalculator:
    """
    Allocates non-overlapping subnets of variable size from a base supernet,
    using the largest-requirement-first VLSM strategy.
    """

    def __init__(self, base_network: str):
        try:
            self._base_network = ipaddress.ip_network(base_network, strict=True)
        except ValueError as e:
            raise ValueError(f"Invalid base network {base_network!r}: {e}")
        self._allocations: list = []

    @staticmethod
    def _required_prefix(hosts_needed: int) -> int:
        """Find the smallest subnet (largest prefix length) that fits hosts_needed usable hosts."""
        # Need hosts_needed usable addresses; a /n subnet gives 2^(32-n) - 2 usable hosts.
        host_bits = 1
        while (2 ** host_bits) - 2 < hosts_needed:
            host_bits += 1
        return 32 - host_bits

    def allocate(self, requests: list) -> list:
        """
        Allocate subnets for a list of SubnetRequest, largest-first.
        Returns list of SubnetAllocation in the ORIGINAL request order.
        Raises ValueError if the base network cannot fit all requested subnets.
        """
        sorted_requests = sorted(requests, key=lambda r: r.hosts_needed, reverse=True)
        available = [self._base_network]
        results_by_name = {}

        for req in sorted_requests:
            prefix = self._required_prefix(req.hosts_needed)
            allocated_net: Optional[ipaddress.IPv4Network] = None
            allocated_idx = None

            for idx, candidate_supernet in enumerate(available):
                if candidate_supernet.prefixlen > prefix:
                    continue  # too small to contain a /prefix subnet
                # Take the first /prefix subnet out of this block
                subnets = list(candidate_supernet.subnets(new_prefix=prefix))
                if subnets:
                    allocated_net = subnets[0]
                    allocated_idx = idx
                    break

            if allocated_net is None:
                raise ValueError(
                    f"Cannot allocate /{prefix} for '{req.name}' "
                    f"({req.hosts_needed} hosts) — base network exhausted"
                )

            # Replace the consumed supernet with its remaining fragments
            remaining_supernet = available.pop(allocated_idx)
            remainder = self._subtract_subnet(remaining_supernet, allocated_net)
            available.extend(remainder)
            # Keep available sorted smallest-supernet-first isn't required; any order works.

            results_by_name[req.name] = SubnetAllocation(
                name=req.name,
                hosts_needed=req.hosts_needed,
                network=allocated_net,
            )

        # Return in original request order for predictable output
        self._allocations = [results_by_name[r.name] for r in requests]
        return self._allocations

    @staticmethod
    def _subtract_subnet(supernet: ipaddress.IPv4Network, taken: ipaddress.IPv4Network) -> list:
        """Return the list of address blocks remaining in supernet after removing `taken`."""
        if taken == supernet:
            return []
        remainder = []
        current = supernet
        while current.prefixlen < taken.prefixlen:
            halves = list(current.subnets(prefixlen_diff=1))
            if taken.subnet_of(halves[0]):
                remainder.append(halves[1])
                current = halves[0]
            else:
                remainder.append(halves[0])
                current = halves[1]
        return remainder

    def utilization_report(self) -> dict:
        total_addresses = self._base_network.num_addresses
        used_addresses = sum(a.network.num_addresses for a in self._allocations)
        return {
            "base_network": str(self._base_network),
            "total_addresses": total_addresses,
            "allocated_addresses": used_addresses,
            "utilization_percent": round(100 * used_addresses / total_addresses, 2),
            "subnets": [a.to_dict() for a in self._allocations],
        }


def main():
    print("=== VLSM Calculator — Enterprise Network Design ===\n")

    calc = VLSMCalculator("172.16.0.0/22")
    requests = [
        SubnetRequest("ENGINEERING", 100),
        SubnetRequest("SALES", 50),
        SubnetRequest("MGMT", 20),
        SubnetRequest("EDGE_TO_CORE", 2),
    ]

    allocations = calc.allocate(requests)

    print(f"{'Subnet':<14}{'Needed':<8}{'Network':<20}{'Mask':<16}{'Usable':<8}{'Range'}")
    print("-" * 95)
    for a in allocations:
        rng = f"{a.first_usable} - {a.last_usable}"
        print(f"{a.name:<14}{a.hosts_needed:<8}{str(a.network):<20}"
              f"{str(a.network.netmask):<16}{a.usable_hosts:<8}{rng}")

    report = calc.utilization_report()
    print(f"\nTotal addresses in {report['base_network']}: {report['total_addresses']}")
    print(f"Allocated: {report['allocated_addresses']} ({report['utilization_percent']}%)")


if __name__ == "__main__":
    main()
