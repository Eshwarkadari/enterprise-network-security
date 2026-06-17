# Design Decisions — Enterprise Network Security Implementation

## Topology Choice: Router-on-a-Stick

A single CORE-RTR with a trunked link to access switches (using 802.1Q sub-interfaces)
was chosen over a dedicated multilayer switch for inter-VLAN routing. This keeps the
design simple and reproducible in Cisco Packet Tracer with standard router/switch
images, while still demonstrating the same inter-VLAN routing concepts that a
production network would use with an L3 switch.

## Routing: Static (Edge) + RIPv2 (Internal)

- **EDGE-RTR**: Uses a static default route toward the ISP since there's only one
  exit path — running a dynamic protocol toward the ISP would be unnecessary overhead
  for a single-homed enterprise edge.
- **CORE-RTR ↔ EDGE-RTR**: RIPv2 was selected (over RIPv1 or OSPF) specifically
  because the certification syllabus this project targets (Cisco CCNA: Introduction
  to Networks) calls out "Routing (Static, RIP, OSPF basics)" — RIPv2 demonstrates
  classless routing (VLSM-compatible) without the complexity of OSPF area design,
  which is appropriate for a network this size (a single area would be a trivial OSPF
  case and wouldn't showcase additional understanding).

## VLAN Segmentation

Three VLANs separate traffic by department/function:
- **VLAN 10 (SALES)** and **VLAN 20 (ENGINEERING)**: standard user segments, isolated
  from each other so broadcast traffic and casual network scanning in one department
  doesn't reach the other.
- **VLAN 30 (MGMT)**: a dedicated management network for switch/router management
  interfaces and monitoring servers, kept separate from user VLANs and given the
  strictest ACL controls (see below).

## ACL Strategy

Two extended ACLs enforce the security policy:

1. **BLOCK_TELNET**: Denies all Telnet (TCP/23) traffic network-wide, forcing SSH
   for any remote device management — Telnet sends credentials in cleartext, which
   conflicts with the secure-coding principles this project follows throughout.
2. **RESTRICT_MGMT_VLAN**: Permits SSH (TCP/22) from SALES/ENGINEERING into the MGMT
   VLAN only, and denies all other traffic into MGMT. This means a compromised user
   workstation can't reach management interfaces except via the one audited service.

Both ACLs end with an explicit `permit ip any any` (or equivalent) after the specific
deny/permit rules — Cisco ACLs have an implicit deny-all at the end, so without this
final explicit permit, the rest of inter-VLAN traffic would be silently dropped.

## VPN / Firewall Concepts (Simulated)

A site-to-site IPsec VPN configuration is included as a reference (`configs/firewall_acl.txt`)
to demonstrate understanding of:
- **IKE Phase 1** (ISAKMP): AES-256 encryption, SHA-256 hashing, DH group 14 — current
  best-practice parameters rather than legacy DES/MD5/group 2, which are deprecated.
- **IKE Phase 2** (IPsec transform set): matching AES-256/SHA-256 with PFS (Perfect
  Forward Secrecy) enabled via the same DH group, so a compromised long-term key
  doesn't expose past session traffic.

This is a reference/teaching configuration — a production deployment would also need
NAT-T considerations, dead peer detection (DPD) tuning, and a documented key-rotation
policy, none of which are in scope for this lab-style project.

## Verification Methodology

Each configuration change was validated using:
- `ping` — basic reachability between VLANs and to the WAN link
- `traceroute` — confirms the expected path through CORE-RTR and EDGE-RTR
- `show ip route` — confirms RIP routes are learned and static/connected routes are correct
- `show vlan brief` / `show interfaces trunk` — confirms VLAN and trunk state on switches
- `show access-lists` with hit counters — confirms ACLs are actually matching traffic,
  not just present in the config

## Reproducibility

The entire design is captured in `scripts/topology.yaml` as a single source of truth.
Running `python3 scripts/config_generator.py` regenerates all device configs
deterministically — so the design can be peer-reviewed as a YAML diff rather than as
six separate hand-edited IOS configs, and the VLSM allocation is guaranteed to stay
mathematically consistent with whatever host-count requirements are declared.
