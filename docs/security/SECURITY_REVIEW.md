# Application Security Review

Review date: 2026-12-01. Local source and regression tests reviewed; this is not an external penetration test or production certification.

## Controls present in source and tested locally

- Fail-closed production configuration with debug disabled, strong secret validation, explicit trusted hosts/origins, trusted proxy requirements, HSTS, and secure session-cookie settings.
- CSRF and origin checks on state-changing requests; CORS restricted to configured origins.
- Session IDs are generated and owned by signed browser sessions; production history and shared rate limits use Redis. Route-specific rate limits are configured.
- Security response headers and generic error responses; redaction tests cover key-shaped strings.
- Public knowledge status is coarse and omits paths/inventory. No public raw retrieval route was identified. Restricted document retrieval returns a reference pointer.
- Retrieved text is treated as untrusted evidence, prompt-like patterns are sanitized, citations are checked before selected passages are sent to the provider, and application rules remain in a system message.
- Local deterministic CyBOK answers are available for matched concepts when provider inference is unavailable; this is limited coverage, not a general offline assistant.

## Findings and limits

- No real credentials were identified in the current source/config scan; `.env.example` contains placeholders, and no local `.env` exists. A history scan did find a hard-coded dummy `SECRET_KEY` example in an older README revision. It has been removed from the current README, but remains in local Git history. Never reuse it; if it was used in any live environment, rotate that environment's key. History was not rewritten.
- A local rotated application log was previously scanned without matches for common secret patterns; this does not verify future infrastructure/provider logs.
- Prompt injection defenses reduce risk but cannot guarantee model compliance. User text, uploaded files, history, and retrieved passages remain untrusted.
- Dependency vulnerability status is unknown; README no longer claims zero known vulnerabilities.
- `.venv` is not isolated from system site packages. `pip check` reports many environment-wide conflicts; a clean release build and dependency audit are required before launch.
- External browser dependencies include third-party CDN assets; availability and supply-chain controls are not pinned/self-hosted as a launch artifact.
- No real TLS staging, production browser session, Docker build, live NVIDIA outage, or external penetration test was performed in this pass.
- Internal embedded ontology labels CyBOK v1.1.0 while the indexed source is v1.2.0. This is a provenance/metadata inconsistency.

## Conclusion

Local controls show useful defense-in-depth, but production security is **not verified**. Do not deploy until the checklist is closed and a reviewed release artifact passes staging.
