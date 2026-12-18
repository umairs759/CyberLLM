# Embedded Ontology vs. Indexed CyBOK v1.2.0

Comparison run: 2026-12-01. The existing database was opened read-only.

## Verified source

The indexed PDF is `knowledge_sources/licensed/CyBOK_v1.2.0.pdf`. Its database metadata and sidecar agree on version **1.2.0**, SHA-256 `4fac5cd0ada7e9b17c23b1db20d5ba7776defc1eb1453f8160804607d5e97b94`, OGL-3.0 license, 1,115 pages, and non-restricted status. SQLite integrity is `ok`.

## Embedded ontology comparison

- The embedded engine declares `cybok-engine-v1.1.0` and has 32 concept nodes mapped across all 21 KA identifiers.
- Node count by area ranges from 1 to 4; this is a small concept set, not complete area coverage.
- Node identifiers are unique and all KA identifiers map to a current indexed area.
- The legacy KA-name index has one name mismatch: E20 is “Cyber-Physical Systems (CPS) / ICS-SCADA”; the v1.2.0 official name is “Cyber-Physical Systems Security”. The category is the same.
- All other KA titles and categories match the v1.2.0 taxonomy.
- The original v1.1.0 source artifact and per-node references are unavailable. Thus the nodes' terminology, definitions, technical claims, and standards mappings cannot be certified node-by-node against v1.1.0 or v1.2.0.

## Index integrity and citations

- Database: 3,990 chunks; 21 KAs.
- Duplicate content-hash rows: 0.
- Chunk-to-source-reference page mismatches: 0.
- Existing records were not changed.

## Decision

The verified v1.2.0 full-text index remains distinct from the legacy v1.1.0 embedded concept engine; no legacy node content, version label, or existing database record was relabeled.

One verifiable terminology correction supported by the indexed CyBOK v1.2.0 taxonomy was applied: E20 title corrected from "Cyber-Physical Systems (CPS) / ICS-SCADA" to "Cyber-Physical Systems Security" (v1.2.0 official title; category unchanged), in `services/knowledge_engine.py` and `data/knowledge/cybok/cybok_index.json`.

A `taxonomy_version` field (1.2.0) was added to `knowledge_engine.stats()` so the KA index alignment is documented separately from the engine version (`cybok_version` remains 1.1.0 because the original v1.1.0 source artifact is unavailable and node content cannot be certified node-by-node).

Machine-assisted provenance is recorded in `data/knowledge/cybok/provenance.json`; computed details are in `ontology_provenance_comparison.json`.
