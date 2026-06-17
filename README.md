# Enterprise Network Design & Security Implementation

A multi-tier enterprise network topology designed in Cisco Packet Tracer, featuring routers, L2/L3 switches, VLANs, inter-VLAN routing, static and RIP routing, ACL-based traffic filtering, and simulated VPN/firewall security. Includes a Python-based subnetting/VLSM calculator and configuration generator to make the design reproducible.

## Network Topology

```
                              [ISP Cloud]
                                   |
                          ┌────────────────┐
                          │   EDGE-RTR      │  (NAT, default route, perimeter ACL)
                          │  Gi0/0 -> ISP   │
                          │  Gi0/1 -> CORE  │
                          └────────┬────────┘
                                   │ 10.10.0.0/30
                          ┌────────┴────────┐
                          │   CORE-RTR      │  (Inter-VLAN routing, RIP)
                          │  Router-on-a-Stick / L3 │
                          └──┬─────┬─────┬──┘
                 VLAN10      │     │     │ VLAN30
                (SALES)      │     │     │ (MGMT)
              ┌──────────────┘     │     └──────────────┐
              │              VLAN20│(ENGINEERING)        │
        ┌─────┴─────┐        ┌─────┴─────┐         ┌─────┴─────┐
        │  SW-SALES │        │  SW-ENG   │         │  SW-MGMT  │
        │ (L2, 24p) │        │ (L2, 24p) │         │ (L2, 24p) │
        └─────┬─────┘        └─────┬─────┘         └─────┬─────┘
          PCs x N              PCs x N               Servers/AP
```

## Project Structure

```
enterprise-network-security/
├── configs/
│   ├── edge_router.txt        # EDGE-RTR running-config
│   ├── core_router.txt        # CORE-RTR running-config (inter-VLAN + RIP)
│   ├── sw_sales.txt           # Access switch config
│   ├── sw_engineering.txt
│   ├── sw_mgmt.txt
│   └── firewall_acl.txt       # Standalone ACL reference
├── scripts/
│   ├── vlsm_calculator.py     # VLSM subnet calculator
│   ├── config_generator.py    # Generates Cisco IOS configs from a topology spec
│   └── topology.yaml          # Topology + IP schema definition (source of truth)
├── docs/
│   ├── ip_schema.md           # Documented IP addressing plan
│   └── design_decisions.md    # ACL, VLAN, routing design rationale
└── tests/
    └── test_vlsm_calculator.py
```

## Cisco Packet Tracer File

This repo contains the exported IOS configuration files and the IP/VLAN design,
which can be reconstructed in Cisco Packet Tracer by creating the topology above and
pasting each device's config from `configs/`. (The binary `.pkt` file itself is not
checked in since it's a binary format best maintained locally in Packet Tracer.)

## Key Design Elements

- **VLANs**: 10 (Sales), 20 (Engineering), 30 (Management) — isolated broadcast domains
- **Inter-VLAN Routing**: Router-on-a-stick using 802.1Q trunking + sub-interfaces on CORE-RTR
- **Routing**: Static default route on EDGE-RTR, RIPv2 between EDGE-RTR and CORE-RTR
- **VLSM**: Efficient IP allocation — see `docs/ip_schema.md`
- **ACLs**: Standard + extended ACLs restricting MGMT VLAN access and blocking Telnet
- **VPN/Firewall concepts**: Simulated IPsec site-to-site tunnel and zone-based firewall policy (documented in `configs/firewall_acl.txt`)

## Running the Tools

```bash
cd scripts
python3 vlsm_calculator.py
python3 config_generator.py
```

## Run Tests

```bash
python -m pytest tests/ -v
```

## Skills Demonstrated

- Multi-tier enterprise topology design (Cisco Packet Tracer)
- VLANs, trunking, inter-VLAN routing (router-on-a-stick)
- Static and RIP routing, ping/traceroute verification methodology
- VLSM subnetting for efficient IP allocation
- ACL design for traffic filtering and security enforcement
- IPsec/TLS and firewall/VPN concepts
- Reproducible documentation for peer review and redeployment
