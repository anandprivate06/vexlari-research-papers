# Blockchain for Multi-Robot Systems: Machine Identity, Byzantine Robustness and Limits

**Status:** Draft survey-style position paper. Citations are limited to works the author is confident exist; a full literature survey remains to be done before submission.

## Abstract
Multi-robot systems face problems where distributed ledgers are sometimes proposed: authenticating machines, agreeing on shared state, auditing actions, and tolerating malicious or faulty members. We assess which of these genuinely benefit from blockchain-style mechanisms and which are better served by conventional tools, and identify the latency constraint as the dominant limit.

## 1. Where it has been proposed
Ferrer (2016) suggested blockchains as a framework for robotic swarms; Strobel et al. (2018) used a blockchain to manage Byzantine robots in a swarm collective-decision scenario, with smart contracts filtering votes from faulty or malicious agents. These are proofs of concept, mostly in simulation or small labs.

## 2. Candidate roles
| Need | Ledger helps? | Notes |
|---|---|---|
| Machine identity / attestation | Partly | Public-key identity and certificates do most of the work; a ledger adds revocation transparency |
| Shared audit log of actions | Yes | Append-only, multi-party verifiable; no real-time requirement |
| Consensus on collective decisions | Sometimes | Classic BFT (Lamport et al., 1982; Castro & Liskov, 1999) is faster for small closed groups |
| Real-time control / coordination | No | Confirmation latency is orders of magnitude too slow |
| Payments between machines | Possible | Regulatory and key-management issues |
| Firmware/model provenance | Yes | Signed hashes anchored for supply-chain integrity |

## 3. Constraints
- **Latency and throughput:** control loops run at 10 Hz–kHz; ledger finality is seconds to minutes. Ledgers belong on the supervisory/audit plane.
- **Compute/energy:** onboard resources are limited; use light clients or gateways.
- **Key custody:** a robot holding signing keys is a physical-attack target; use secure elements.
- **Oracle problem:** the chain can only attest what sensors/software report; it cannot verify physical truth.
- **Permissioned vs public:** closed fleets rarely need public chains; permissioned BFT suffices, with periodic public anchoring for external credibility.

## 4. Proposed architecture
Three planes: a real-time control plane (no ledger), a fleet-coordination plane (BFT among known members), and an audit plane (append-only log with Merkle proofs, periodically anchored publicly). Identity via hardware-backed keys.

## 5. Research directions
Latency-aware hybrid designs; evaluating Byzantine robustness with fault-injection suites; standardising signed robot telemetry; legal liability allocation using verifiable logs.

## References
- Ferrer, E. C. (2016). The blockchain: a new framework for robotic swarm systems. arXiv:1608.00695.
- Strobel, V., Castelló Ferrer, E., Dorigo, M. (2018). Managing Byzantine robots via blockchain technology in a swarm robotics collective decision making scenario. AAMAS.
- Lamport, L., Shostak, R., Pease, M. (1982). The Byzantine generals problem. ACM TOPLAS.
- Castro, M., Liskov, B. (1999). Practical Byzantine fault tolerance. OSDI.
