# D14: Software Security

- **Source Document**: The Cyber Security Body of Knowledge (CyBOK) v1.2.0 (OGL-3.0)
- **Knowledge Area**: D14 — Software Security (Software & Platform Security)
- **Page Reference**: pp. 541–568
- **Verification**: Core content `SOURCE_SUPPORTED`; supplementary defensive context `GENERAL_MODEL_KNOWLEDGE`

## Definition (Source-Supported)
Software Security (D14) is a core Knowledge Area in The Cyber Security Body of Knowledge (CyBOK) v1.2.0 within the 'Software & Platform Security' category. INTRODUCTION The purpose of this Software Security chapter is to provide a structured overview of known categories of software implementation vulnerabilities, and of techniques that can be used to prevent or detect such vulnerabilities, or to mitigate their exploitation. This overview is intended to be useful to academic staff for course and curricula design in the area of software security, as well as to industry professionals for the veriﬁcation of skills and the design of job descriptions in this area. Let us begin by deﬁning key terms and concepts and by specifying the scope of this chapter.

## Explanation (Source-Supported)
In CyBOK v1.2.0, this Knowledge Area spans pages 541–568 across 31 indexed sections. This deﬁnition is intuitive and simple, but it does not capture the full range of security concerns. For example, a system always leaks some information through the time it takes to process a request (a timing side channel). Functional requirements typically do not account for this aspect of software behavior, and thus do not specify what information is allowed to leak and what is not.

## Important Terminology
- Categories of Vulnerabilities
- Memory Management Vulnerabilities
- Structured Output Generation Vulnerabilities
- Race Condition Vulnerabilities
- API Vulnerabilities
- Side-channel Vulnerabilities

## Technical Concepts & Sections
- 15.1 Categories of Vulnerabilities (pp. 543–551)
- 15.1.1 Memory Management Vulnerabilities (pp. 544–544)
- 15.1.2 Structured Output Generation Vulnerabilities (pp. 545–546)
- 15.1.3 Race Condition Vulnerabilities (pp. 547–547)
- 15.1.4 API Vulnerabilities (pp. 548–548)
- 15.1.5 Side-channel Vulnerabilities (pp. 549–549)
- 15.1.6 Discussion (pp. 550–551)
- 15.1.6.1 Better connection with overall security objectives needs more complex specifications (pp. 550–550)

## Defensive Applications (General Model Knowledge)
- Memory-safe languages
- Compiler mitigations (CFI, stack canaries)
- Fuzzing & SAST

## Practical Examples
- Referenced in CyBOK D14 section '15.1 Categories of Vulnerabilities' (p.543)
- Referenced in CyBOK D14 section '15.1.1 Memory Management Vulnerabilities' (p.544)
- Referenced in CyBOK D14 section '15.1.2 Structured Output Generation Vulnerabilities' (p.545)

## Common Misconceptions (General Model Knowledge)
- Input sanitization at the UI alone cannot prevent memory corruption or backend logic flaws.

## Related Cybersecurity Topics
- Secure Software Lifecycle (D16)
- Operating Systems & Virtualisation Security (C10)

> Attribution: CyBOK Version 1.2.0 © Crown Copyright, The National Cyber Security Centre 2026, licensed under the Open Government Licence: http://www.nationalarchives.gov.uk/doc/open-government-licence/.
