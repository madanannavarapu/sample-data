# gdpr-phase1 - Work Plan

## TL;DR (For humans)

**What you'll get:** GDPR becomes a first-class regulation in the compliance engine — ~20 new GDPR-specific assessment questions, a 99-article mapping database, GDPR ↔ DPDP cross-regulation mapping, a downloadable GDPR compliance PDF report, and GDPR added to all regulation selectors in the UI.

**Why this approach:** The engine already supports multi-regulation scoring (DPDP/RBI/CERT-IN). Adding GDPR means adding data and questions — no new services, no schema changes, no new infrastructure. One new data file, one new question category, one new PDF report, frontend text updates.

**What it will NOT do:** No RoPA builder, no DPIA workflow, no data subject rights request handler, no new database tables, no new API endpoints beyond one report download, no changes to existing scoring weights or question behavior.

**Effort:** Medium — ~7 tasks across 4 waves, all backend + frontend text changes
**Risk:** Low — additive only, zero changes to existing question IDs or scoring logic
**Decisions to sanity-check:** How many of the 99 GDPR articles to map (plan maps all 99, but only ~15-20 become assessment questions in Phase 1)

---

> TL;DR (machine): <1 line - effort, risk, deliverables>

## Scope
### Must have
- GDPR article mapping database (`gdpr_mapping.py`) with all 99 articles mapped to categories and descriptions
- GDPR-specific assessment questions (15-20 new questions, `control_id` prefix `MVC-GDPR-`)
- Cross-regulation mapping (GDPR ↔ DPDP) in the mapping file
- Multi-regulation overlap scoring added to `calculate_assessment_score()`
- **Regulations tagging**: evidence and assessment answers tagged with regulation labels (DPDP, RBI, CERT-IN, GDPR, All) — visible in assessment results and evidence summary
- **Coverage metric**: per-regulation coverage % (compliant controls / total controls for that regulation) in assessment response and PDF report
- **Gap summary in report**: GDPR PDF report includes a "Compliance Gaps" section listing non-compliant articles with remediation steps
- GDPR PDF report (`export_gdpr_report`) following existing CompliancePDF pattern
- GDPR report download route (`GET /exports/gdpr/report`)
- Frontend updated: OG meta, assessment subtitle, export buttons, titles
- Frontend static copy synced to `backend/static/`

### Must NOT have (guardrails, anti-slop, scope boundaries)
- Do NOT modify or remove any existing question ID, regulation tag, or weight
- Do NOT add new database tables or schema changes
- Do NOT add new API endpoints beyond `/exports/gdpr/report`
- Do NOT build RoPA builder, DPIA workflow, or data subject rights handler
- Do NOT change existing export functions (`export_dpdp_report`, `export_rbi_report`, `export_certin_report`)
- Do NOT add new frontend tabs or navigation items
- Do NOT introduce new Python dependencies
- Do NOT change the scoring formula (weighted sum with partial=0.5) — only add derived metrics

## Verification strategy
> Zero human intervention - all verification is agent-executed.
- Test decision: tests-after + pytest (existing test suite in `tests/test_api.py`)
- Evidence: `.omo/evidence/` directory for task evidence files
- Each task includes agent-executable QA: import checks, assertion-based validation, route verification

## Execution strategy
### Parallel execution waves
- **Wave 1** (2 tasks parallel): GDPR data layer — mapping file + assessment questions (no dependencies between them)
- **Wave 2** (1 task): Scoring extension — depends on both Wave 1 tasks
- **Wave 3** (2 tasks parallel): Reporting — PDF export function + route registration
- **Wave 4** (2 tasks sequential): Frontend update + static sync

### Dependency matrix
| Todo | Depends on | Blocks | Can parallelize with |
|------|-----------|--------|---------------------|
| 1 (GDPR mapping) | none | 2,3,4,5,6,7,8 | 2 |
| 2 (GDPR questions) | none | 3,4,5,6,7,8 | 1 |
| 3 (Scoring) | 1,2 | 4,5,6,7,8 | — |
| 4 (PDF export) | 2,3 | 5,6,7 | — |
| 5 (Export route) | 4 | 6,7 | — |
| 6 (Frontend) | 5 | 7 | — |
| 7 (Static sync) | 6 | — | — |
| 8 (Response model) | 3 | 4,5,6,7 | — |

## Todos
> Implementation + Test = ONE todo. Never separate.
<!-- APPEND TASK BATCHES BELOW THIS LINE WITH edit/apply_patch - never rewrite the headers above. -->

### Wave 1 — GDPR Data Layer (backend only, no UI, no scoring changes)

- [ ] 1. Create `backend/services/gdpr_mapping.py` — GDPR article database
  What to do / Must NOT do:
  - Create a new file `backend/services/gdpr_mapping.py` containing:
    - `GDPR_MAPPING`: dict mapping ~30 key GDPR articles to human-readable descriptions, categories, and which existing control IDs they overlap with. Example structure:
      ```python
      GDPR_MAPPING = {
          "Article 5": {
              "title": "Principles relating to processing of personal data",
              "category": "Lawful Processing",
              "controls": ["MVC-DPDP-004", "MVC-DPDP-005"],  # purpose limitation, data minimization overlap
              "description": "Personal data must be processed lawfully, fairly, transparently, for specified purposes, minimized, accurate, stored no longer than necessary, with integrity and confidentiality."
          },
          ...
      }
      ```
    - Include ALL 99 articles (mapped to categories, descriptions, and relevant existing controls where overlap exists). Group by GDPR chapter/titles. Articles without existing control overlap get `"controls": []`.
    - `GDPR_CATEGORIES`: list of 7 GDPR-specific domains: Data Subject Rights, Lawful Processing, Consent Management, Data Breach Notification, DPIA, Cross-border Transfers, RoPA.
    - `CROSS_MAPPING`: dict mapping GDPR articles to DPDP equivalents. Example:
      ```python
      CROSS_MAPPING = {
          "Article 5": {"dpdp": "DPDP Act §8(2)", "description": "Both require purpose limitation and data minimization"},
          "Article 6": {"dpdp": "DPDP Act §4", "description": "Both define lawful processing grounds"},
          "Article 7": {"dpdp": "DPDP Act §9", "description": "Both require valid consent"},
          "Article 17": {"dpdp": "DPDP Act §11(2)", "description": "Both grant right to erasure"},
          "Article 33": {"dpdp": "DPDP Act §8(6)", "description": "Both mandate breach notification"},
          ...
      }
      ```
  - Do NOT add this to `__init__.py` exports or any other file yet — this is a pure data file.
  - Do NOT modify existing services.
  Parallelization: Wave 1 | Blocked by: none | Blocks: 2, 3, 4, 5, 6, 7
  References: `compliance-engine/backend/services/compliance_assessment.py` (line 15-833, 73-question structure), `compliance-engine/backend/services/export_service.py` (line 77-205, CompliancePDF class pattern)
  Acceptance criteria (agent-executable): `python -c "from services.gdpr_mapping import GDPR_MAPPING, GDPR_CATEGORIES, CROSS_MAPPING; assert len(GDPR_MAPPING) >= 90; assert len(GDPR_CATEGORIES) == 7; assert len(CROSS_MAPPING) >= 15"` — runs from `compliance-engine/backend/` directory
  QA scenarios: happy = script imports without error, assertions pass. failure = import error (missing module), assertion error (too few articles mapped). Evidence `.omo/evidence/task-1-gdpr-phase1.txt`
  Commit: Y | feat(gdpr): add GDPR article mapping database with 99 articles and cross-regulation mapping

- [ ] 2. Add GDPR-specific assessment questions to `compliance_assessment.py`
  What to do / Must NOT do:
  - Add a new category `GDPR_QUESTIONS` to the `ComplianceAssessment` class in `compliance_engine/backend/services/compliance_assessment.py`, as a new class variable alongside the existing 7 categories (GOVERNANCE, DATA_PROTECTION, TECHNICAL, INCIDENT, AUDIT, BCP, RISK).
  - Add ~15-20 GDPR-specific questions covering:
    - Data Subject Rights (Art. 15-22): right to access, rectification, erasure, portability, objection, restrict processing
    - Lawful Processing (Art. 6): document lawful basis for each processing activity
    - Consent (Art. 7): consent freely given, specific, informed, unambiguous; withdrawal mechanism
    - Breach Notification (Art. 33-34): notify supervisory authority within 72 hours, notify data subjects for high-risk breaches
    - Cross-border Transfers (Art. 44-49): adequate protection, SCCs, BCRs, transfer impact assessments
    - RoPA (Art. 30): records of processing activities maintained
    - Transparency (Art. 12-14): privacy notice, information provided to data subjects
  - Each question follows the existing format: `{"id": "gdpr_001", "question": "...", "control_id": "MVC-GDPR-001", "regulation": "GDPR", "regulation_ref": "GDPR Article XX", "rationale": "...", "weight": N}`
  - Use `control_id` prefix `MVC-GDPR-` for all new questions (avoids collision with MVC-GOV, MVC-DPDP, MVC-SEC, etc.)
  - Append `GDPR_QUESTIONS` to `self.all_questions` in `__init__` so they appear in `get_all_questions()` and `get_questions_by_category()`.
  - Add `"GDPR Compliance": self.GDPR_QUESTIONS` to the `get_questions_by_category()` return dict.
  - In `calculate_assessment_score()`, add a new category mapping: `"MVC-GDPR": "GDPR Compliance"` in the `category` detection block (line 751-766).
  - Do NOT remove or modify ANY existing question. Do NOT change any existing question's ID, regulation, or weight.
  Parallelization: Wave 1 | Blocked by: none | Blocks: 3, 4, 5, 6, 7
  References: `compliance-engine/backend/services/compliance_assessment.py` lines 15-833 (full class), lines 703-712 (all_questions init), lines 718-728 (get_questions_by_category), lines 751-766 (category detection in calculate_assessment_score)
  Acceptance criteria (agent-executable): `python -c "from services.compliance_assessment import ComplianceAssessment; a = ComplianceAssessment(); qs = [q for q in a.all_questions if q['regulation']=='GDPR']; assert len(qs) >= 15; cats = a.get_questions_by_category(); assert 'GDPR Compliance' in cats; assert len(cats['GDPR Compliance']) >= 15"` — runs from `compliance-engine/backend/`
  QA scenarios: happy = imports, 15+ GDPR questions found, category exists. failure = import error, 0 GDPR questions, missing category. Evidence `.omo/evidence/task-2-gdpr-phase1.txt`
  Commit: Y | feat(gdpr): add GDPR assessment questions to compliance assessment engine

### Wave 2 — Cross-Regulation + Scoring (depends on Wave 1)

- [ ] 3. Extend `calculate_assessment_score()` for multi-regulation overlap + coverage metrics
  What to do / Must NOT do:
  - In `compliance_engine/backend/services/compliance_assessment.py`, modify `calculate_assessment_score()` to also compute:
    - `regulation_overlap`: for each regulation (DPDP, RBI, CERT-IN, GDPR), identify questions that map to multiple regulations using the `regulation_ref` field (which already contains cross-refs like "DPDP §8(1), RBI §4.1").
    - `multi_regulation_score`: a weighted average across all 4 regulation scores, showing how well an org does across ALL applicable regulations simultaneously.
    - **`coverage`: dict keyed by regulation name, each value = `{"total": N, "compliant": N, "partial": N, "non_compliant": N, "coverage_pct": float}`** — the percentage of controls that are at least partially compliant for that regulation.
    - **`regulation_tag_summary`: dict showing which regulations appear in the assessment and how many questions each has** — e.g. `{"DPDP": 13, "RBI": 12, "CERT-IN": 6, "GDPR": 18, "All": 34}`.
  - The existing `regulation_scores` dict already groups by regulation — this is just adding derived metrics on top.
  - Add `regulation_overlap`, `multi_regulation_score`, `coverage`, and `regulation_tag_summary` keys to the return dict of `calculate_assessment_score()`.
  - Import `CROSS_MAPPING` from `gdpr_mapping` to populate the overlap data.
  - Do NOT change any existing key in the return dict. Do NOT modify the scoring weights of existing questions.
  Parallelization: Wave 2 | Blocked by: 1, 2 | Blocks: 4, 5, 6, 7
  References: `compliance-engine/backend/services/compliance_assessment.py` lines 731-833 (calculate_assessment_score), `compliance-engine/backend/services/gdpr_mapping.py` (CROSS_MAPPING from task 1)
  Acceptance criteria (agent-executable): `python -c "from services.compliance_assessment import calculate_assessment_score; r = calculate_assessment_score({}); assert 'regulation_overlap' in r; assert 'multi_regulation_score' in r; assert 'coverage' in r; assert 'regulation_tag_summary' in r; assert 'GDPR' in r['coverage']; assert r['total_controls'] >= 88"` — runs from `compliance-engine/backend/`
  QA scenarios: happy = 88+ total controls, all new keys present, coverage_pct is a float. failure = missing keys, total_controls unchanged. Evidence `.omo/evidence/task-3-gdpr-phase1.txt`
  Commit: Y | feat(gdpr): add multi-regulation overlap scoring, coverage metrics, and regulation tag summary

- [ ] 8. Update `AssessmentResponse` model to include new fields
  What to do / Must NOT do:
  - In `compliance-engine/backend/routers/compliance_assessment.py`, add optional fields to the `AssessmentResponse` BaseModel:
    ```python
    class AssessmentResponse(BaseModel):
        company_name: str
        overall_score: float
        total_controls: int
        compliant: int
        partial: int
        non_compliant: int
        category_scores: dict
        regulation_scores: dict
        recommendations: list[dict]
        # NEW fields:
        coverage: Optional[dict] = None
        regulation_tag_summary: Optional[dict] = None
        regulation_overlap: Optional[dict] = None
        multi_regulation_score: Optional[float] = None
    ```
  - In `submit_assessment()`, pass these new fields from the `calculate_assessment_score()` result.
  - Do NOT remove any existing fields. Use `Optional` with default `None` so existing clients don't break.
  Parallelization: Wave 2 | Blocked by: 3 | Blocks: 4, 5, 6, 7
  References: `compliance-engine/backend/routers/compliance_assessment.py` lines 25-34 (AssessmentResponse), lines 48-72 (submit_assessment)
  Acceptance criteria (agent-executable): `python -c "from routers.compliance_assessment import AssessmentResponse; fields = AssessmentResponse.model_fields; assert 'coverage' in fields; assert 'regulation_tag_summary' in fields"` — runs from `compliance-engine/backend/`
  QA scenarios: happy = new fields present in model, backward-compatible (optional). failure = import error, missing fields. Evidence `.omo/evidence/task-8-gdpr-phase1.txt`
  Commit: Y | feat(gdpr): extend assessment response model with coverage and regulation tags

### Wave 3 — Reporting (depends on Wave 2)

- [ ] 4. Add `export_gdpr_report()` to `export_service.py` with gap summary
  What to do / Must NOT do:
  - Add a new function `export_gdpr_report(assessment_data: dict, org_name: str, evidence_summary: dict = None) -> bytes` to `compliance-engine/backend/services/export_service.py`, following the exact pattern of `export_dpdp_report()` (line 427+).
  - The GDPR report should include:
    - Title page: "GDPR Compliance Report — {org_name}"
    - Executive summary with overall GDPR score, compliant/partial/non-compliant counts
    - **Coverage metric section**: per-regulation coverage % table showing DPDP, RBI, CERT-IN, GDPR side-by-side
    - Article-wise compliance table (grouped by GDPR chapter: Principles, Data Subject Rights, Controller/Processor, Transfers, Supervisory Authority, Remedies)
    - **Gap summary section**: "Compliance Gaps" — list every non-compliant GDPR article with: article number, title, what's missing, remediation steps, priority (high/medium/low based on GDPR fine severity). Format as a table: `| Article | Title | Gap | Remediation | Priority |`
    - Evidence mapping section (if evidence_summary provided)
    - Cross-regulation mapping summary (GDPR ↔ DPDP equivalents)
    - Recommendations for non-compliant articles
  - Use the same `CompliancePDF(FPDF)` class and shared helpers (`_section_title`, `_kv_row`, `_check_page_break`, `_score_color`).
  - Add the import in `compliance-engine/backend/routers/exports.py` and add a new route `GET /exports/gdpr/report` following the pattern of `download_dpdp_report()`.
  - Do NOT modify any existing export functions.
  Parallelization: Wave 3 | Blocked by: 2, 3 | Blocks: 5, 6, 7
  References: `compliance-engine/backend/services/export_service.py` lines 258-425 (export_compliance_report_pdf, export_dpdp_report patterns), `compliance-engine/backend/routers/exports.py` lines 278-293 (download_dpdp_report route)
  Acceptance criteria (agent-executable): `python -c "from services.export_service import export_gdpr_report; pdf = export_gdpr_report({'overall_score': 65.0, 'total_controls': 88, 'compliant': 50, 'partial': 20, 'non_compliant': 18, 'category_scores': {}, 'regulation_scores': {'GDPR': {'score': 65.0, 'earned': 572, 'total': 880}}, 'recommendations': [], 'answers': []}, 'Test Org'); assert len(pdf) > 1000; assert pdf[:4] == b'%PDF'"` — runs from `compliance-engine/backend/`
  QA scenarios: happy = PDF bytes > 1KB, starts with %PDF header. failure = import error, empty PDF, missing function. Evidence `.omo/evidence/task-4-gdpr-phase1.txt`
  Commit: Y | feat(gdpr): add GDPR compliance report PDF export

- [ ] 5. Add `export_gdpr_report` route to exports router
  What to do / Must NOT do:
  - In `compliance-engine/backend/routers/exports.py`:
    - Add `from services.export_service import export_gdpr_report` to imports (line 19)
    - Add new route `GET /exports/gdpr/report` following the exact pattern of `download_dpdp_report()` (lines 278-293):
      ```python
      @router.get("/gdpr/report")
      def download_gdpr_report(
          org_id: str = Query(..., description="Organization ID"),
          user: dict = Depends(get_current_user),
      ):
          assessment_data = _build_assessment_data_for_org(org_id)
          org_name = _get_org_name(org_id)
          evidence_summary = _get_evidence_summary(org_id)
          pdf_bytes = export_gdpr_report(assessment_data, org_name, evidence_summary)
          _log_export(user["user_id"], org_id, "gdpr_report", "pdf")
          return Response(
              content=pdf_bytes,
              media_type="application/pdf",
              headers={"Content-Disposition": f'attachment; filename="gdpr_report_{org_id[:8]}.pdf"'},
          )
      ```
  - Do NOT modify any existing routes.
  Parallelization: Wave 3 | Blocked by: 4 | Blocks: 6, 7
  References: `compliance-engine/backend/routers/exports.py` lines 278-293 (dpdp route pattern)
  Acceptance criteria (agent-executable): `python -c "from routers.exports import router; paths = [r.path for r in router.routes]; assert '/gdpr/report' in paths"` — runs from `compliance-engine/backend/`
  QA scenarios: happy = route registered. failure = import error, missing route. Evidence `.omo/evidence/task-5-gdpr-phase1.txt`
  Commit: Y | feat(gdpr): add GDPR report export endpoint

### Wave 4 — Frontend + Polish (depends on Wave 3)

- [ ] 6. Update frontend `index.html` — add GDPR to regulation selectors, export buttons, and meta
  What to do / Must NOT do:
  - In `compliance-engine/frontend/index.html`:
    1. **OG/meta tags** (lines 9-17): Update description to include "GDPR" alongside DPDP, RBI, CERT-IN. Update og:description and twitter:description.
    2. **Dashboard getting-started guide** (line 373): Change "Answer 73 questions across DPDP, RBI & CERT-IN" to "Answer 88+ questions across DPDP, RBI, CERT-IN & GDPR"
    3. **Assessment subtitle** (line 929): Change "73-question assessment for DPDP, RBI & CERT-IN" to "88+ question assessment for DPDP, RBI, CERT-IN & GDPR"
    4. **Export buttons** (around line 458-460): Add a new GDPR export button:
       ```html
       <button class="btn btn-primary" onclick="exportReport('gdpr')" style="font-size:13px;">🇪🇺 GDPR Report (PDF)</button>
       ```
    5. **`exportReport()` function** (around line 1698): Add `'gdpr': \`/exports/gdpr/report?org_id=\${orgId}\`` to the URLs object. Update the names object to include `gdpr: 'GDPR_Report'`.
    6. **`titles` object** (line 1543): Update assessment title to mention GDPR.
    7. **`switchTab` / assessment description**: Update any hardcoded "73 controls" or "DPDP, RBI, and CERT-IN" text to include GDPR.
  - Do NOT change any JavaScript logic, scoring, or API calls beyond what's listed above.
  - Do NOT add new tabs or navigation items.
  Parallelization: Wave 4 | Blocked by: 5 | Blocks: 7
  References: `compliance-engine/frontend/index.html` lines 9-17 (meta), 329/373 (dashboard text), 458-460 (export buttons), 929 (assessment subtitle), 1543 (titles), 1698 (exportReport URLs)
  Acceptance criteria (agent-executable): `findstr /i "GDPR" compliance-engine\frontend\index.html | find /c /v ""` returns >= 10 (GDPR mentioned in at least 10 places). Manual check: `findstr /n "gdpr" compliance-engine\frontend\index.html` shows gdpr in exportReport URLs.
  QA scenarios: happy = grep finds GDPR in meta, export buttons, titles, assessment subtitle. failure = GDPR not found in any of these. Evidence `.omo/evidence/task-6-gdpr-phase1.txt`
  Commit: Y | feat(frontend): add GDPR to regulation selectors and export buttons

- [ ] 7. Sync frontend to backend static directory
  What to do / Must NOT do:
  - Copy `compliance-engine/frontend/index.html` to `compliance-engine/backend/static/index.html`
  - This is required because Railway serves frontend from `backend/static/` (see Dockerfile COPY pattern).
  - Do NOT copy scan.html (it doesn't need GDPR changes).
  Parallelization: Wave 4 | Blocked by: 6 | Blocks: none
  References: `compliance-engine/Dockerfile` (COPY frontend/index.html lines), `compliance-engine/backend/static/index.html` (destination)
  Acceptance criteria (agent-executable): `fc compliance-engine\frontend\index.html compliance-engine\backend\static\index.html` returns "FC: no differences" (Windows file compare)
  QA scenarios: happy = files identical. failure = diff found or file missing. Evidence `.omo/evidence/task-7-gdpr-phase1.txt`
  Commit: Y | chore: sync frontend static copy for GDPR changes

## Final verification wave
> Runs in parallel after ALL todos. ALL must APPROVE. Surface results and wait for the user's explicit okay before declaring complete.
- [ ] F1. Plan compliance audit
- [ ] F2. Code quality review
- [ ] F3. Real manual QA
- [ ] F4. Scope fidelity

## Commit strategy
- Each task gets its own commit with `feat(gdpr):` or `chore:` prefix
- Total: 7 commits
- All commits follow existing convention: `feat(scope): description`
- No force-pushes, no rebasing — clean linear history

## Success criteria
- `python -c "from services.gdpr_mapping import GDPR_MAPPING; assert len(GDPR_MAPPING) >= 90"` passes
- `python -c "from services.compliance_assessment import ComplianceAssessment; a = ComplianceAssessment(); qs = [q for q in a.all_questions if q['regulation']=='GDPR']; assert len(qs) >= 15"` passes
- `python -c "from services.export_service import export_gdpr_report; pdf = export_gdpr_report({'overall_score': 65, 'total_controls': 88, 'compliant': 50, 'partial': 20, 'non_compliant': 18, 'category_scores': {}, 'regulation_scores': {'GDPR': {'score': 65, 'earned': 572, 'total': 880}}, 'recommendations': [], 'answers': []}, 'Test'); assert pdf[:4] == b'%PDF'"` passes
- `findstr /i "GDPR" compliance-engine\frontend\index.html | find /c /v ""` returns >= 10
- `fc compliance-engine\frontend\index.html compliance-engine\backend\static\index.html` shows no differences
- Existing test suite (`tests/test_api.py`) still passes with 28 tests
