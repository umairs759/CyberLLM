# C11: Distributed Systems Security

- **Source Document**: The Cyber Security Body of Knowledge (CyBOK) v1.2.0 (OGL-3.0)
- **Knowledge Area**: C11 — Distributed Systems Security (Systems Security)
- **Page Reference**: pp. 437–468
- **Verification**: Core content `SOURCE_SUPPORTED`; supplementary defensive context `GENERAL_MODEL_KNOWLEDGE`

## Definition (Source-Supported)
Distributed Systems Security (C11) is a core Knowledge Area in The Cyber Security Body of Knowledge (CyBOK) v1.2.0 within the 'Systems Security' category. INTRODUCTION A distributed system is typically a composition of geo-dispersed resources (computing and communication) that collectively (a) provides services that link dispersed data producers and consumers, (b) provides on-demand, highly reliable, highly available, and consistent resource access, often using replication schemas to handle resource failures, and (c) enables a collective aggregated capability (computational or services) from the distributed resources to provide (an illusion of) a logically centralised/coordinated resource or service. Expanding on the above, the distributed resources are typically dispersed (for example, in an Azure or Amazon Cloud, in Peer-to-Peer Systems such as Gnutella or BitTorrent, or in a Blockchain implementation such as Bitcoin or Ethereum) to provide various features to the users. These include geo-proximate and low-latency access to computing elements, high-bandwidth and high-performance resource access, and especially highly-available unin- terrupted services in the case of resource failure

## Explanation (Source-Supported)
In CyBOK v1.2.0, this Knowledge Area spans pages 437–468 across 24 indexed sections. gh-performance resource access, and especially highly-available unin- terrupted services in the case of resource failure or deliberate breaches. The overall technical needs in a distributed system consequently relate to the orchestration of the distributed resources such that the user can transparently access the enhanced services arising from the distribution of resources without having to deal with the technical mechanisms providing the varied forms of distributed resource and service orchestrations. To support these functionalities, a distributed system commonly entails a progression of four elements.

## Important Terminology
- Classes of Distributed Systems and Vulnerabilities
- Classes of Distributed Systems
- Classes of Vulnerabilities & Threats
- Access/Admission Control & ID Management
- Data Transportation
- Resource Management and Coordination Services

## Technical Concepts & Sections
- 12.1 Classes of Distributed Systems and Vulnerabilities (pp. 439–441)
- 12.1.1 Classes of Distributed Systems (pp. 439–439)
- 12.1.2 Classes of Vulnerabilities & Threats (pp. 440–441)
- 12.1.2.1 Access/Admission Control & ID Management (pp. 440–440)
- 12.1.2.2 Data Transportation (pp. 441–441)
- 12.1.2.3 Resource Management and Coordination Services (pp. 441–441)
- 12.1.2.4 Data Security (pp. 442–442)
- 12.2 Distributed Systems: Decentralised P2P Models (pp. 442–444)

## Defensive Applications (General Model Knowledge)
- Byzantine-resilient consensus
- Zero Trust service-to-service mTLS
- Cloud IAM & isolation

## Practical Examples
- Referenced in CyBOK C11 section '12.1 Classes of Distributed Systems and Vulnerabilities' (p.439)
- Referenced in CyBOK C11 section '12.1.1 Classes of Distributed Systems' (p.439)
- Referenced in CyBOK C11 section '12.1.2 Classes of Vulnerabilities & Threats' (p.440)

## Common Misconceptions (General Model Knowledge)
- Perimeter firewalls do not protect internal east-west traffic in distributed microservices.

## Related Cybersecurity Topics
- Network Security (E18)
- Authentication, Authorisation & Accountability (C13)

> Attribution: CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence: http://www.nationalarchives.gov.uk/doc/open-government-licence/.
