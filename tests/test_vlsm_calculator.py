"""
test_vlsm_calculator.py - Unit tests for VLSMCalculator and SubnetRequest.
Covers: prefix calculation, non-overlapping allocation, exhaustion errors, edge cases.
"""

import ipaddress
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

from vlsm_calculator import SubnetRequest, VLSMCalculator


class TestSubnetRequest(unittest.TestCase):

    def test_valid_request(self):
        req = SubnetRequest("SALES", 50)
        self.assertEqual(req.hosts_needed, 50)

    def test_zero_hosts_raises(self):
        with self.assertRaises(ValueError):
            SubnetRequest("EMPTY", 0)

    def test_negative_hosts_raises(self):
        with self.assertRaises(ValueError):
            SubnetRequest("INVALID", -5)


class TestVLSMCalculatorPrefix(unittest.TestCase):

    def test_required_prefix_small(self):
        # 2 hosts needed -> /30 (2 usable)
        self.assertEqual(VLSMCalculator._required_prefix(2), 30)

    def test_required_prefix_exact_boundary(self):
        # 30 hosts -> /27 (30 usable)
        self.assertEqual(VLSMCalculator._required_prefix(30), 27)

    def test_required_prefix_just_over_boundary(self):
        # 31 hosts -> needs /26 (62 usable)
        self.assertEqual(VLSMCalculator._required_prefix(31), 26)

    def test_required_prefix_100_hosts(self):
        # 100 hosts -> /25 (126 usable)
        self.assertEqual(VLSMCalculator._required_prefix(100), 25)

    def test_required_prefix_single_host(self):
        self.assertEqual(VLSMCalculator._required_prefix(1), 30)


class TestVLSMCalculatorInit(unittest.TestCase):

    def test_valid_base_network(self):
        calc = VLSMCalculator("192.168.0.0/24")
        self.assertEqual(str(calc._base_network), "192.168.0.0/24")

    def test_invalid_base_network_raises(self):
        with self.assertRaises(ValueError):
            VLSMCalculator("not-an-ip/24")

    def test_non_strict_network_raises(self):
        # 192.168.0.5/24 isn't a valid network address (has host bits set)
        with self.assertRaises(ValueError):
            VLSMCalculator("192.168.0.5/24")


class TestVLSMCalculatorAllocation(unittest.TestCase):

    def setUp(self):
        self.calc = VLSMCalculator("172.16.0.0/22")

    def test_allocates_correct_count(self):
        requests = [SubnetRequest("A", 100), SubnetRequest("B", 50)]
        allocations = self.calc.allocate(requests)
        self.assertEqual(len(allocations), 2)

    def test_preserves_original_request_order(self):
        requests = [SubnetRequest("SMALL", 2), SubnetRequest("BIG", 100)]
        allocations = self.calc.allocate(requests)
        self.assertEqual(allocations[0].name, "SMALL")
        self.assertEqual(allocations[1].name, "BIG")

    def test_subnets_are_non_overlapping(self):
        requests = [
            SubnetRequest("ENGINEERING", 100),
            SubnetRequest("SALES", 50),
            SubnetRequest("MGMT", 20),
            SubnetRequest("WAN", 2),
        ]
        allocations = self.calc.allocate(requests)
        networks = [a.network for a in allocations]
        for i in range(len(networks)):
            for j in range(i + 1, len(networks)):
                self.assertFalse(
                    networks[i].overlaps(networks[j]),
                    f"{networks[i]} overlaps {networks[j]}",
                )

    def test_subnets_within_base_network(self):
        requests = [SubnetRequest("A", 50), SubnetRequest("B", 20)]
        allocations = self.calc.allocate(requests)
        for a in allocations:
            self.assertTrue(a.network.subnet_of(self.calc._base_network))

    def test_sufficient_usable_hosts(self):
        requests = [SubnetRequest("ENGINEERING", 100)]
        allocations = self.calc.allocate(requests)
        self.assertGreaterEqual(allocations[0].usable_hosts, 100)

    def test_exhaustion_raises_value_error(self):
        small_calc = VLSMCalculator("192.168.1.0/29")  # only 6 usable hosts total
        requests = [SubnetRequest("TOO_BIG", 100)]
        with self.assertRaises(ValueError):
            small_calc.allocate(requests)

    def test_multiple_subnets_exceeding_capacity_raises(self):
        small_calc = VLSMCalculator("192.168.1.0/28")  # 14 usable
        requests = [SubnetRequest("A", 10), SubnetRequest("B", 10)]
        with self.assertRaises(ValueError):
            small_calc.allocate(requests)

    def test_first_last_usable_correct(self):
        requests = [SubnetRequest("WAN", 2)]
        allocations = self.calc.allocate(requests)
        alloc = allocations[0]
        hosts = list(alloc.network.hosts())
        self.assertEqual(alloc.first_usable, str(hosts[0]))
        self.assertEqual(alloc.last_usable, str(hosts[-1]))

    def test_to_dict_contains_expected_keys(self):
        requests = [SubnetRequest("A", 10)]
        allocations = self.calc.allocate(requests)
        d = allocations[0].to_dict()
        for key in ("name", "hosts_needed", "network", "netmask", "usable_hosts", "first_usable", "last_usable"):
            self.assertIn(key, d)


class TestUtilizationReport(unittest.TestCase):

    def test_utilization_percent_calculated(self):
        calc = VLSMCalculator("172.16.0.0/22")
        requests = [SubnetRequest("A", 100)]
        calc.allocate(requests)
        report = calc.utilization_report()
        self.assertIn("utilization_percent", report)
        self.assertGreater(report["utilization_percent"], 0)
        self.assertLessEqual(report["utilization_percent"], 100)

    def test_total_addresses_matches_base_network(self):
        calc = VLSMCalculator("10.0.0.0/24")
        calc.allocate([SubnetRequest("A", 10)])
        report = calc.utilization_report()
        self.assertEqual(report["total_addresses"], 256)


if __name__ == "__main__":
    unittest.main()
