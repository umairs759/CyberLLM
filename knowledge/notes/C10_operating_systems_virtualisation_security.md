# C10: Operating Systems & Virtualisation Security

- **Source Document**: The Cyber Security Body of Knowledge (CyBOK) v1.2.0 (OGL-3.0)
- **Knowledge Area**: C10 — Operating Systems & Virtualisation Security (Systems Security)
- **Page Reference**: pp. 401–436
- **Verification**: Core content `SOURCE_SUPPORTED`; supplementary defensive context `GENERAL_MODEL_KNOWLEDGE`

## Definition (Source-Supported)
Operating Systems & Virtualisation Security (C10) is a core Knowledge Area in The Cyber Security Body of Knowledge (CyBOK) v1.2.0 within the 'Systems Security' category. INTRODUCTION In this Knowledge Area, we introduce the principles, primitives and practices for ensuring security at the operating system and hypervisor levels. We shall see that the challenges related to operating system security have evolved over the past few decades, even if the principles have stayed mostly the same. For instance, when few people had their own computers and most computing was done on multi-user (often mainframe-based) computer systems with limited connectivity, security was mostly focused on isolating users or classes of users from each other 1.

## Explanation (Source-Supported)
In CyBOK v1.2.0, this Knowledge Area spans pages 401–436 across 23 indexed sections. a few other security domains in recent years, we still have the kernel, user processes and virtual machines as the main security domains today. However, the threats have evolved tremendously, and in response, so have the security mechanisms. As we shall see, some operating systems (e.g., in embedded devices) do not have any notion of security domains whatsoever, but most distinguish between multiple security domains such as the kernel, user processes and trusted execution environments.

## Important Terminology
- Attacker model
- The role of operating systems and their design in security
- Operating System Security Principles and Models
- Security principles in operating systems
- Security models in operating systems
- Primitives for Isolation and Mediation

## Technical Concepts & Sections
- 11.1 Attacker model (pp. 403–406)
- 11.2 The role of operating systems and their design in security (pp. 407–409)
- 11.3 Operating System Security Principles and Models (pp. 410–412)
- 11.3.1 Security principles in operating systems (pp. 411–411)
- 11.3.2 Security models in operating systems (pp. 412–412)
- 11.4 Primitives for Isolation and Mediation (pp. 413–425)
- 11.4.1 Authentication and identification (pp. 414–414)
- 11.4.2 Access control lists (pp. 414–415)

## Defensive Applications (General Model Knowledge)
- Kernel hardening & ASLR/DEP
- Least-privilege containers & hypervisors
- Mandatory Access Control (SELinux/AppArmor)

## Practical Examples
- Referenced in CyBOK C10 section '11.1 Attacker model' (p.403)
- Referenced in CyBOK C10 section '11.2 The role of operating systems and their design in security' (p.407)
- Referenced in CyBOK C10 section '11.3 Operating System Security Principles and Models' (p.410)

## Common Misconceptions (General Model Knowledge)
- Containers do not provide the same isolation boundary as hardware-virtualized VMs by default.

## Related Cybersecurity Topics
- Software Security (D14)
- Hardware Security (E19)

> Attribution: CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence: http://www.nationalarchives.gov.uk/doc/open-government-licence/.
