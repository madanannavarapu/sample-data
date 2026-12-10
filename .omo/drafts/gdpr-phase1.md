---
slug: gdpr-phase1
status: awaiting-approval
intent: clear
pending-action: write .omo/plans/gdpr-phase1.md
approach: Add GDPR as first-class regulation via data layer (mapping file + questions), scoring extension, PDF report, and frontend text updates. Zero changes to existing questions or scoring weights.
---

# Draft: gdpr-phase1

## Components (topology ledger)
| id | outcome | status | evidence path |
|----|---------|--------|---------------|
| C1: GDPR data layer | 99 articles mapped to categories, descriptions, and control overlaps | active | `compliance-engine/backend/services/gdpr_mapping.py` (new) |
| C2: GDPR questions | 15-20 new assessment questions with MVC-GDPR- prefix | active | `compliance-engine/backend/services/compliance_assessment.py` (extend) |
| C3: Scoring | Multi-regulation overlap metrics added to calculate_assessment_score | active | `compliance-engine/backend/services/compliance_assessment.py` (extend) |
| C4: GDPR PDF report | export_gdpr_report function using CompliancePDF | active | `compliance-engine/backend/services/export_service.py` (extend) |
| C5: Export route | GET /exports/gdpr/report endpoint | active | `compliance-engine/backend/routers/exports.py` (extend) |
| C6: Frontend | GDPR added to meta, titles, export buttons | active | `compliance-engine/frontend/index.html` (extend) |
| C7: Static sync | Frontend copy synced to backend/static/ | active | `compliance-engine/backend/static/index.html` (replace) |

## Open assumptions (announced defaults)
| assumption | adopted default | rationale | reversible? |
|-----------|----------------|-----------|-------------|
| Number of GDPR questions | 15-20 | Covers all 7 GDPR domains without bloating the 73-question assessment | Yes — can add more in Phase 2 |
| control_id prefix | MVC-GDPR- | Follows existing pattern (MVC-GOV, MVC-DPDP, MVC-SEC, etc.) | Yes — no downstream consumers of prefix |
| All 99 articles mapped | Yes, but only ~15-20 become assessment questions | Mapping is for reference/completeness; questions are the actionable subset | Yes — mapping is additive |

## Findings (cited - path:lines)
- `compliance-engine/backend/services/compliance_assessment.py` line 731-833: `calculate_assessment_score()` already tracks `regulation_scores` dict per regulation — adding `"regulation": "GDPR"` questions will automatically appear in GDPR regulation score
- `compliance-engine/backend/services/compliance_assessment.py` line 703-712: `all_questions` is a flat concatenation of 7 category lists — adding GDPR_QUESTIONS is a one-line append
- `compliance-engine/backend/services/export_service.py` line 258-425: `export_compliance_report_pdf()` accepts regulation param and generates regulator-specific PDFs — `export_gdpr_report` follows same pattern
- `compliance-engine/backend/routers/exports.py` line 278-293: DPDP report route is 15 lines — GDPR route is identical structure
- `compliance-engine/frontend/index.html` line 1698: `exportReport()` maps regulation keys to URL paths — adding `'gdpr'` key is one line
- `compliance-engine/frontend/index.html` line 9-17: OG meta tags reference "DPDP Act, RBI, and CERT-IN" — needs GDPR added

## Decisions (with rationale)
1. **All 99 articles mapped, 15-20 as questions**: Mapping all 99 is reference data (cheap); questions are the scoring mechanism (keep focused)
2. **No new database tables**: GDPR compliance is assessment-based like existing regulations — no RoPA/DPIA tables needed in Phase 1
3. **MVC-GDPR- prefix**: Follows established naming convention, avoids collision with existing MVC-GOV/DPDP/SEC/IR/AUD/BCP/RSK prefixes
4. **Separate export_gdpr_report function**: Keeps GDPR report logic isolated, follows the pattern of DPDP/RBI/CERT-IN having separate functions
5. **Frontend text-only changes**: No new tabs, no new JS logic — just meta tags, titles, export button, and subtitle updates

## Scope IN
- GDPR mapping file with 99 articles
- 15-20 GDPR assessment questions
- Cross-regulation mapping (GDPR ↔ DPDP)
- Multi-regulation overlap scoring
- GDPR PDF report export
- Frontend GDPR text updates

## Scope OUT (Must NOT have)
- RoPA builder
- DPIA workflow
- Data subject rights request handler
- New database tables
- New API endpoints beyond /exports/gdpr/report
- Changes to existing question IDs or weights
- New frontend tabs or navigation items
- New Python dependencies

## Open questions
None — all decisions made based on codebase exploration and user's explicit Phase 1 scope.

## Approval gate
status: awaiting-approval
