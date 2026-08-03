# Reproducibility Audit

## Audit Summary

- Round: `<1-3>`
- PASS: `<count>`
- PARTIAL: `<count>`
- FAIL: `<count>`

## Audit Matrix

| Check | Status | Missing information | Supplement target | Evidence |
|---|---|---|---|---|
| Determine complete technical stack | `<PASS/PARTIAL/FAIL>` | `<gap>` | `02-TECH-STACK.md` | `<evidence>` |
| Create directory structure | `<status>` | `<gap>` | `03-REPOSITORY-STRUCTURE.md` | `<evidence>` |
| Create database/schema | `<status>` | `<gap>` | `09-DATA-MODEL.md` | `<evidence>` |
| Define all interfaces | `<status>` | `<gap>` | `08-API-CONTRACTS.md` | `<evidence>` |
| Implement core business flows | `<status>` | `<gap>` | `06`, `07` | `<evidence>` |
| Reproduce key page behavior | `<status>` | `<gap>` | `10-FRONTEND-SPEC.md` | `<evidence>` |
| Configure and run project | `<status>` | `<gap>` | `14`, `15` | `<evidence>` |
| Write acceptance tests | `<status>` | `<gap>` | `16`, `18` | `<evidence>` |
| Identify source-code-only knowledge | `<status>` | `<gap>` | `19-KNOWN-GAPS.md` | `<evidence>` |

## Source-code-only Knowledge Risks

<Anything a rebuilding Agent still cannot know from documents alone.>

## Required Remediation

<Return to owning documents for every FAIL, max three rounds.>

Evidence:
- `docs/reconstruction/evidence/reproducibility-audit.json`
- Confidence: High
