# Privacy Review

The implementation review is summarized in `docs/deployment/PRIVACY_AND_DATA_RETENTION.md`. This review distinguishes app behavior from hosting/provider retention.

| Data | Observed handling | Limit |
|---|---|---|
| Chat | Browser submits to same-origin app; NVIDIA receives prompt/context when model inference is used. Production history is Redis with two-hour TTL and ten-message cap. | Clearing local history cannot delete data already sent to NVIDIA or infrastructure logs/backups. |
| BYOK key | Optional NVIDIA key held in page memory and sent in chat request; fixed provider endpoint. | Browser DOM/request and server process handle it while active. Do not use shared/untrusted devices. |
| Password audit | Candidate is submitted to local endpoint for requested audit; response omits the candidate. Code does not send it to NVIDIA or intentionally log/retain it. | Use test values; server/operator telemetry is outside the feature's privacy promise. |
| Planner | Browser localStorage. | Persists until removed or browser site data is cleared. |
| Retrieved document text | Selected citation-verified passages can be sent to NVIDIA as untrusted evidence. | Provider retention follows applicable account terms, not app-controlled deletion. |

No user accounts or cross-device identity are provided. Anonymous session separation is not identity verification. A full privacy impact assessment, jurisdictional legal review, provider-term review, and production log/backup retention verification remain outstanding.
