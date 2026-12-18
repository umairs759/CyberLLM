# Knowledge Retrieval in Chat

For cyber-mode questions, CyberGPT classifies the intent and likely CyBOK areas, searches the local FTS5 index, checks citations against indexed page references, and passes verified source evidence to the reasoning layer. Retrieved text is treated as untrusted evidence, and known prompt-injection patterns are neutralized. Restricted documents yield citation pointers only.

The existing deterministic CyBOK concept engine remains available for fast offline answers. Chat responses can include exact local references when the indexed database supports them. If no sufficiently relevant source is found, the response metadata records that limitation and the system does not invent a page citation.
