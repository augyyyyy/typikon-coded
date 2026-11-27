# Typikon Coded — Chronicle & Reports Index

**Spoke**: `Typikon Coded` (`44e7dbeb`, Stage 4 Central Liturgical Logic Hub)
**Root Chronicle**: `CHRONICLE.md` (milestone & architectural ledger)
**Repository Map**: `_brain/REPO_MAP.md`

## Active Manifest-Pinned Reports (`_brain/deliverables_manifest.json`)
| ID | Path | Purpose |
| :--- | :--- | :--- |
| `HUB-REPORT-ARTIFACT-REGISTRY` | `reports/ARTIFACT_REGISTRY.md` | Brain harvest & historical artifact registry |
| `HUB-FORENSIC-AUDIT-REPORT` | `reports/audits/FORENSIC_AUDIT_REPORT.md` | Canonical forensic audit & compliance report |
| `HUB-HANDOFF-20261124-WAVE1-SHARD06-40` | `reports/handoffs/HANDOFF_20261124_WAVE1_SHARD06_40_INGEST_SYNC.md` | Wave-1 40-corpus Shard 06 ingest & Tryzub sidecar handoff |
| `HUB-REPORT-CHAT-RETIREMENT-69B392CE` | `reports/CHAT_RETIREMENT_HANDOFF_69b392ce.md` | Archival chat retirement handoff (`69b392ce`) |
| `HUB-REPORT-CHAT-RETIREMENT-A7287EB8` | `reports/CHAT_RETIREMENT_HANDOFF_a7287eb8.md` | Archival chat retirement handoff (`a7287eb8`) |
| `HUB-REPORT-CHAT-RETIREMENT-86CB6360` | `reports/CHAT_RETIREMENT_HANDOFF_86cb6360.md` | Archival chat retirement handoff (`86cb6360`) |

## Cold Archive Split (`reports/archive_cold/`)
511 unpinned historical reports, audit dumps, generated digests, traces, and legacy archives were relocated from active `reports/` into `reports/archive_cold/` to keep Tier 4 lean:
- `reports/archive_cold/_archive/` — legacy archived reports & `legacy_audit_results/`
- `reports/archive_cold/audit_results/` — historical lint, correctness, and `forensic_ledger/` bundles
- `reports/archive_cold/audits/` — unpinned historical audit reports
- `reports/archive_cold/digests/` — generated sample, random-test, and Stamford `.md` digest outputs
- `reports/archive_cold/final_results/` — 5 historical stress-test `.txt` outputs
- `reports/archive_cold/traces/` — historical logic traces & verification examples
