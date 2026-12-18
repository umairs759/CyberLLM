# E19: Hardware Security

- **Source Document**: The Cyber Security Body of Knowledge (CyBOK) v1.2.0 (OGL-3.0)
- **Knowledge Area**: E19 — Hardware Security (Infrastructure Security)
- **Page Reference**: pp. 753–778
- **Verification**: Core content `SOURCE_SUPPORTED`; supplementary defensive context `GENERAL_MODEL_KNOWLEDGE`

## Definition (Source-Supported)
Hardware Security (E19) is a core Knowledge Area in The Cyber Security Body of Knowledge (CyBOK) v1.2.0 within the 'Infrastructure Security' category. INTRODUCTION Hardware security covers a broad range of topics from trusted computing to Trojan circuits. To classify these topics we follow the different hardware abstraction layers as introduced by the Y- chart of Gajski & Kuhn. The different layers of the hardware design process will be introduced in section 20.1.

## Explanation (Source-Supported)
In CyBOK v1.2.0, this Knowledge Area spans pages 753–778 across 35 indexed sections. ransfer level is the next abstraction level down, covered in section 20.5. Focus at this level is typically the efﬁcient and secure implementation of cryptographic algorithms so that they can be mapped on ASIC or FPGA. This section is closely related to the Cryptography Knowledge Area (Chapter 10).

## Important Terminology
- Hardware design cycle and its link to hardware security
- Short background on the hardware design process
- Root of trust
- Threat model
- Measuring hardware security
- FIPS140-2

## Technical Concepts & Sections
- 20.1 Hardware design cycle and its link to hardware security (pp. 754–757)
- 20.1.1 Short background on the hardware design process (pp. 754–754)
- 20.1.2 Root of trust (pp. 755–755)
- 20.1.3 Threat model (pp. 756–756)
- 20.1.4 Root of trust, threat model and hardware design abstraction layers (pp. 757–757)
- 20.2 Measuring hardware security (pp. 758–759)
- 20.2.1 FIPS140-2 (pp. 759–759)
- 20.2.2 Common criteria and EMVCo (pp. 759–759)

## Defensive Applications (General Model Knowledge)
- TPM measured boot
- Hardware Security Modules (HSMs)
- Side-channel & fault-injection countermeasures

## Practical Examples
- Referenced in CyBOK E19 section '20.1 Hardware design cycle and its link to hardware security' (p.754)
- Referenced in CyBOK E19 section '20.1.1 Short background on the hardware design process' (p.754)
- Referenced in CyBOK E19 section '20.1.2 Root of trust' (p.755)

## Common Misconceptions (General Model Knowledge)
- Software security controls can be undermined if firmware or physical hardware trust anchors are compromised.

## Related Cybersecurity Topics
- Operating Systems & Virtualisation Security (C10)
- Applied Cryptography (E17)

> Attribution: CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence: http://www.nationalarchives.gov.uk/doc/open-government-licence/.
