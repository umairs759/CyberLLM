# E17: Applied Cryptography

- **Source Document**: The Cyber Security Body of Knowledge (CyBOK) v1.2.0 (OGL-3.0)
- **Knowledge Area**: E17 — Applied Cryptography (Infrastructure Security)
- **Page Reference**: pp. 665–716
- **Verification**: Core content `SOURCE_SUPPORTED`; supplementary defensive context `GENERAL_MODEL_KNOWLEDGE`

## Definition (Source-Supported)
Applied Cryptography (E17) is a core Knowledge Area in The Cyber Security Body of Knowledge (CyBOK) v1.2.0 within the 'Infrastructure Security' category. INTRODUCTION This document provides a broad introduction to the ﬁeld of cryptography, focusing on ap- plied aspects of the subject. It complements the Cryptography Knowledge Area (Chapter 10) which focuses on formal aspects of cryptography (including deﬁnitions and proofs) and on describing the core cryptographic primitives. That said, formal aspects are highly relevant when considering applied cryptography.

## Explanation (Source-Supported)
In CyBOK v1.2.0, this Knowledge Area spans pages 665–716 across 67 indexed sections. Cryptography is a Mongrel Cryptography draws from a number of ﬁelds including mathematics, theoretical computer science and software and hardware engineering. For example, the security of many public key algorithms depends on the hardness of mathematical problems which come from number theory, a venerable branch of mathematics. At the same time, to securely and efﬁciently implement such algorithms across a variety of computing platforms requires a solid under- standing of the engineering aspects.

## Important Terminology
- Algorithms, Schemes and Protocols
- Basic Concepts
- Hash functions
- Block ciphers
- Stream ciphers
- Message Authentication Code (MAC) schemes

## Technical Concepts & Sections
- 18.1 Algorithms, Schemes and Protocols (pp. 669–689)
- 18.1.1 Basic Concepts (pp. 670–670)
- 18.1.2 Hash functions (pp. 670–670)
- 18.1.3 Block ciphers (pp. 671–671)
- 18.1.4 Stream ciphers (pp. 672–672)
- 18.1.5 Message Authentication Code (MAC) schemes (pp. 672–672)
- 18.1.6 Authenticated Encryption (AE) schemes (pp. 673–675)
- 18.1.6.1 AE Security (pp. 674–674)

## Defensive Applications (General Model Knowledge)
- TLS 1.3 deployment
- HSM-backed key management
- Automated certificate rotation

## Practical Examples
- Referenced in CyBOK E17 section '18.1 Algorithms, Schemes and Protocols' (p.669)
- Referenced in CyBOK E17 section '18.1.1 Basic Concepts' (p.670)
- Referenced in CyBOK E17 section '18.1.2 Hash functions' (p.670)

## Common Misconceptions (General Model Knowledge)
- Using strong algorithms with weak random number generators or hardcoded keys breaks the entire system.

## Related Cybersecurity Topics
- Cryptography (C9)
- Network Security (E18)

> Attribution: CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence: http://www.nationalarchives.gov.uk/doc/open-government-licence/.
