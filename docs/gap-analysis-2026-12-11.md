# Board Portal: gap analysis against documents 01–06 (V001)

11 December 2026. Compares the code in this repository with the requirements in `docs/md/` (the sources of `docs/pdf/V001/`). This file only describes the gaps; no code has been changed yet. Sizes: S = hours, M = 1–3 days, L = a week or more.

## 1. Differences that need a decision

| # | Topic | Documents say | Code does | Decision owner |
|---|---|---|---|---|
| Q1 | Insurer-only features | Five companies: insurance broking, reinsurance broking, actuarial, investments, technology. Not an insurer (01) | Entity types General/Life insurer and Reinsurer; Underwriting and Claims committees; ORSA document type; Underwriting and Risk appetite/ORSA resolution categories; `CapitalAdequacy` with GWP, NEP and combined ratio; 200% global minimum; `ReinsuranceTreaty` modelled as an insurer's own cession; seed builds a fictional insurer group | Product owner |
| Q2 | System administrator access to papers | No automatic access to papers (01 Stakeholders; 04 P2) | `SUPER_ADMIN` sees every board and paper (`documents/access.py:20`, `entities/access.py:12`) | Product owner / ISO |
| Q3 | Company secretary scope | "Manage all boards they serve" (01) | Every `COMPANY_SECRETARY` sees and manages every board | Group Company Secretary |
| Q4 | Auditor scope | All boards read-only, plus the audit trail; "Read all papers" (02, M04) | Matches: auditors read every board and paper. Decided 11 December 2026: keep as documented | Resolved |
| Q5 | Maker-checker | Required for MC1–MC14 (02, W8) | None exists; every action takes effect immediately | Product owner |
| Q6 | Checker designations | Group Company Secretary, Group CEO, Group Legal, Head of Risk & Compliance, CFO/CRO | Only 7 generic roles | Product owner |
| Q7 | Reinsurance placements | Placements arranged for clients, with client field (02 M07) | Insurer treaty register, no client | Head of Risk & Compliance |
| D1 | Capital measure, minimum and KRIs per entity | Open decision | One global 200% minimum | Head of Risk & Compliance |
| D2 | Retention per record type; what it is counted from | Open decision | Hard-coded proposed periods, counted from upload date | Group Legal |
| D3 | E-votes and circular resolutions per company's articles; thresholds | Open decision | Thresholds global | Group Legal |
| D4 | Checker escalation time | Proposed 5 working days | n/a (no maker-checker) | Group Company Secretary |
| WD1 | In-meeting resolution passes only with quorum? | Open decision | No quorum check | Group Legal |
| WD2 | Pack published under 7 days before the meeting: block or allow with reason? | Open decision | No check | Group Company Secretary |
| WD3 | Longest time a circular resolution stays open | Open decision | Never lapses; `closes_at` blocks votes but never closes it | Group Legal |
| Q8 | Lockout message | R2: tell the user; R6: never reveal whether an email exists | Says "Account temporarily locked" | Product owner |
| Q9 | Non-PDF papers | Every view watermarked | Only PDFs watermarked; Word/Excel/PowerPoint/images served unmarked | Product owner |
| Q10 | Session limit | 12-hour refresh; idle sign-out enforced on the server (04) | Refresh slides indefinitely; idle checked in the browser only | Information Security Officer |
| Q11 | Email subjects | No board content by email (S4) | Subject = notification title, e.g. "Resolution passed: REF", meeting and action titles | Product owner |
| Q12 | Object storage for dev/test | AGPL allowed for Redis only (05) | MinIO (AGPL), `latest` tag | Group Legal (TD2) |

## 2. Clear gaps (documents are explicit; no decision needed)

**Security and access**
- Draft and chair-review minutes are visible to all board members; directors should see circulated/approved only (M05). S
- Confidential agenda items and recused items are returned to everyone (M03 R6). M
- Anonymous evaluation answers are written to the audit trail with the respondent's email via the mutation-logging extension (M09 R1, S2). S
- Idle timeout and 12-hour absolute limit not enforced server-side; refresh tokens reusable (M01 R5, 04). M
- `mfa_secret` stored in plain text (M01 R8, 04). M
- `users` query exposes every user's email and phone to any signed-in user (DPA 2019). S
- Risk, capital, treaties and regulatory obligations are not scoped to the user's entities (S1). M
- Production starts with insecure default secret keys and `minioadmin` storage keys. S
- CSP allows `'unsafe-inline'` scripts. M

**Workflow rules**
- Meeting status accepts any transition; packs can be published from Draft or Cancelled (M03 R2, W2). S
- Minutes status accepts any transition (Draft → Approved); the drafter can approve (M05, W6, MC5). S
- Resolutions do not auto-close at `closes_at`; no outcome or notification (M06, W5). S
- Recurring filings do not create the next occurrence (M08 R2). S
- Conflict decisions: the declarer can decide their own; no route for a chair's declaration (M08 R7, MC4). S
- Gift acceptance set by the recipient and defaults to accepted (MC11). S
- Evaluation results visible while the cycle is still open; statuses move freely (M09). S
- Executives can upload to any board, not just items they present (M04). S
- Access log restricted to admins; documents give it to the board's chair and secretary (M04). S
- `delete_agenda_item` hard-deletes (S5). S
- Uploaded checksum and MIME type never verified on the server (M04 R1). S/M
- Meeting invitations use memberships with no end date instead of current memberships. S
- Annotations, profile updates, folder creation and agenda reorder not audit-logged (S2). S
- Audit chain: concurrent writes can fork; hash omits some fields; no DB-level protection (M10). S

**Accounts**
- New users cannot sign in: the temporary password is discarded; no admin password reset or forced change (M01 R7). M
- No change-role, unlock or MFA-reset actions in the UI; no sign-in history page; privacy notice not prompted. M

**Notifications**
- Users cannot switch email off (M11). S
- `sms_enabled` and `digest_daily` exist but SMS and digests are out of scope. S

**Missing screens (backend exists or is small)**
- Entities, boards and memberships; agenda builder; attendance and quorum; minutes actions; create/open/close resolutions; obligations, conflicts review, gifts, training, fit-and-proper; evaluation cycles and results; risk/KRI maintenance; read receipts; versions, archive and legal hold; disposal approval. L in total

**Platform and stack (05, 06)**
- Redis 7 used; document requires Redis 8 (7.4–7.8 excluded on licence grounds). S
- `latest` image tags; no digest pinning. S
- Storage region defaults to `af-south-1` (South Africa); README suggests AWS/Azure. Data must stay in Kenya (P3). S
- No `uv` and no Python lock file; installs from ranges. M
- SMTP host/port/TLS not configurable from the environment. S
- Health check does not check DB, Redis or storage. S
- Logs are not real JSON and do not redact tokens. S
- CI has no Postgres service, so tests and `check --deploy` likely fail; no SBOM or licence check; images not built or signed. M
- `lint` script uses `next lint` with no ESLint installed. S
- README out of date (versions, missing docs, hosting advice). S
- Web image bakes URLs at build time, breaking "one build, many environments". M
- No migration (import) tooling for current-year papers and registers (01, 06 DL9). L
- Very few automated tests; no accessibility, performance or restore tests (06). L

**Outside the repository**
Kenyan data centre and DR contract (AD1), WAF, database standby and PITR, KMS, VPN, offline backups, log platform (AD3), email relay location and SPF/DKIM/DMARC (AD4), DPIA and ODPC registration, penetration test, UAT, Docker Desktop seats (TD1), licence policy (TD2), Aptos web-embedding licence.

## 3. Already aligned (summary)
Roles; seat-based board access; classifications; soft delete; password, lockout, MFA and token lifetimes; meeting types and statuses; quorum; ICS export; reminders; pack publication rules; recusal hiding; watermark with fail-closed; two-minute links; legal hold; retention review job; resolution thresholds, eligibility, one vote, secret ballot and receipts; 5×5 risk scoring and KRI ratings; compliance reminders at 14/7/1 days; anonymous evaluations with a three-response minimum; hash-chained audit trail with nightly check; notification kinds and schedules; dashboard counts; installed library versions match document 05.

## 4. Progress

**Done on 11 December 2026**
- Access follows seats (documents 01 and 02 "User roles"). System administrators and company secretaries see and manage only boards where they hold a seat; "manage" means a chair or secretary seat. Auditors read every board and published paper but manage none. The access log goes to the board's chair and secretary, and to auditors. Tests: `apps/core/tests/test_access.py`.
- Insurer features removed (Q1):
  - Entity types and committee kinds are now administrator-maintained lists (M02-R5), defaulting to holding, insurance broker, reinsurance broker, actuarial, investment and technology. API: `listOptions`, `saveListOption`.
  - Removed: ORSA document type, Underwriting and Claims committees, Underwriting resolution category, insurer risk categories, combined ratio and premium fields, and the global 200% minimum.
  - `CapitalPosition` records a per-entity measure and minimum (D1 still open). `ReinsurancePlacement` records the client.
  - Demo data reseeded as a fictional group in Acentria's shape. Only "Acentria Investments Limited" is named in the documents, so the demo companies keep "Demo …" names.
- Risk, capital and placement data are scoped to the user's entities (S1); maintainers and auditors see all.

**Done on 12 December 2026: security and workflow rules (section 2)**
- Open decisions are settings, not code (System settings page): pack notice days and late-pack policy (WD2), in-meeting quorum (WD1), circular lapse days (WD3), e-votes and circular resolutions on/off (D3), checker escalation days (D4, used once maker-checker exists).
- Meetings (M03, W2): status changes follow the W2 diagram; packs publish only from Scheduled and only with a reason when late (or not at all, by setting); invitations use current seats; attendance can record guests; confidential and recused agenda items are hidden (auditors and board managers see all); agenda items can't be deleted after publication or while anything is attached.
- Minutes (M05, W6): directors see circulated and approved minutes only; status follows W6; only the chair approves, never a drafter (MC5), after the meeting has concluded; every save is a version.
- Resolutions (M06): close automatically at the closing time with outcome and notices; quorum and lapse rules applied; drafter cannot open or withdraw (MC9); voters fixed when voting opens; secret ballots record no voter, time or comment, also in the audit trail.
- Evaluations (M09): Draft → Open → Closed only; results after closing, to the chair and secretary, with the three-response minimum; answers can't be linked to a respondent; reminders 3 days and 1 day before closing.
- Compliance (M08): recurring filings create the next one on submission; evidence is checked by a second company secretary (MC10); overdue filings notify the owner; conflicts and gifts are decided by someone other than the declarer or recipient (MC4, MC11); registers scoped to the user's boards.
- Documents (M04): executives upload only to items they present; server checks size, SHA-256 and file type after upload; access log and download override for chair and secretary only; annotation and folder actions audited; disposal needs approval and only archives.
- Accounts and sessions (M01, 04): server-side idle timeout and 12-hour absolute limit; single-use refresh tokens with reuse detection; sign-out revokes the session; MFA secrets encrypted (Fernet, `FIELD_ENCRYPTION_KEY`, required in production); one-time passwords with forced change; role change, unlock, password and MFA reset; generic sign-in failure message (Q8 resolved in favour of R6); `users` query limited to people on the user's boards; privacy notice acceptance.
- Audit (M10): sensitive values masked; chain writes serialised and protected by a database trigger against update and delete; nightly check result stored, re-check on demand; filters by object and date range.
- Notifications (M11): email can be switched off; email subjects and bodies carry no board content (S4); SMS and digest options removed.

**Still open from section 2:** watermarking of non-PDF papers (Q9); CSP `'unsafe-inline'`; production default secrets for object storage; disposal-list and evidence-picker screens; evaluation auto-close resolved in phase 6. (Minutes drafted by the chair: resolved in phase 5, routed to the Group Company Secretary.)

**Done on 12 December 2026: platform and stack (section 2, documents 04–06)**
- Python is installed with uv from `backend/uv.lock` (exact versions and checksums); `requirements.txt` removed. Web installs with pnpm from its lock file, pnpm itself pinned in `package.json`.
- Every container image is pinned to a version and digest; no `latest` tags. Redis 8 (AGPL-3.0, unchanged). API and web images run as non-root users; the web image reads its URLs at start-up, so one build serves every environment.
- Production refuses to start with default or missing secrets, minioadmin keys, missing storage settings, public-cloud storage outside Kenya (unless a transfer is recorded), or no SMTP relay. Storage has no default region.
- `/health/` (liveness) and `/ready/` (database, Redis, storage). JSON logs with request IDs; tokens, passwords and pre-signed URL signatures are masked.
- Scripts may only run with a per-request nonce (CSP without `'unsafe-inline'` for scripts). ESLint works (`pnpm lint`).
- CI: Postgres and Redis services, locked installs, tests, deploy checks, schema and type drift checks, pip-audit and pnpm audit, a licence check against document 05's allowed list, and on main: images built once, scanned, SBOM attached, signed with cosign. Actions pinned to commit SHAs.
- Go-live tooling: CSV migration templates, `import_portal_data` with dry run and reconciliation report (DL9, DL16); backup and restore scripts with audit-chain check and runbook (DL13).
- README rewritten; hosting is in Kenya only.

**Waiting on decisions from phase 4**
- Group Legal (TD2): 11 licence exceptions recorded in `ops/licence-exceptions.toml` (MIT-0, 0BSD, CC-BY-4.0, CC0, BlueOak, MPL-2.0); none are AGPL or source-available.
- Group Legal (Q12): official MinIO images are no longer published; development uses a community build of a dated MinIO release.
- Not yet verified: Docker image builds and storage bucket sync (no Docker daemon on the development machine).

**Done by 14 December 2026: maker-checker with designations (phase 5, Q5, Q6)**
- Checkers are designations held by users (Group Company Secretary, Group CEO, Group Legal, Head of Risk and Compliance, CFO, CRO), granted and ended through MC1 with history kept.
- One approvals service (`apps/approvals`) applies MC-R1 to MC-R8: maker never checks, nothing changes until approval, old and new values side by side with supporting papers, rejection needs a reason, editing restarts approval, both people and times audited, fallback to the Group Company Secretary or Group CEO, escalation after D4 working days (nightly job).
- Held for approval through that service: MC1, MC2, MC3, MC5 (including routing to the Group Company Secretary when the chair drafted the minutes), MC6, MC7, MC8, MC9. Checked in place by their own modules: MC4, MC10, MC11, MC12 (compliance), MC13, MC14 (risk); these appear in the same approvals inbox and escalate the same way.
- Screens: approvals inbox and request page; user administration submits MC1 and MC2; meetings, documents, resolutions, compliance and risk pages carry the maker and checker buttons, including sending minutes for escalated approval, recording gifts (MC11), and recording KRI readings and capital positions as drafts (MC13).


**Phase 6 (missing screens), started 14 December 2026**
- Security fix found on the way: the `entities` query listed every board, committee and member (with email) to any signed-in user. Boards, committees and seats are now shown only to people with a seat, auditors and the Group Company Secretary (S1). Test: `apps/core/tests/test_access.py`.
- Boards & committees page (`/admin/boards`): entities, boards and committees, current seats; create entity and board; appoint, change seat and retire as MC3 requests. This completes phase 5.
- Meeting page: agenda builder (add, edit, sub-items, reorder, remove) while the agenda is a draft; attendance recording with guests and a live quorum count (M03-R3, R5).
- Rules tightened with it: the agenda is fixed once the pack is published, as the chair approved it with the pack (MC8); attendance is recorded only while the meeting is in progress or concluded (W2 step 6); a sub-item must sit under an item of the same meeting.
- Repaired: commit 8be28ee (comment removal) also deleted the `def checkers_for(req):` line in `apps/approvals/services.py`, which broke every maker-checker submission and decision.

- Resolutions: "New resolution" form (board, reference, text, category, type, method, meeting and agenda item, secret ballot, supporting papers). Fixed: a drafter pressing "Open voting" got an error because no reason was sent for the MC9 request; the page now asks for a reason and shows requests awaiting approval. Duplicate references get a clear message.
- Meeting actions: raise actions from the meeting page. The owner must hold a seat or be on the attendance list, the agenda item must belong to the meeting, and cancelled meetings take no actions.

- Compliance: "Add obligation" form (administrators; entity and owner checked on the server); evidence picker when marking a filing submitted; fit-and-proper register with record and update (new mutations, administrators only, audited; notes shown only to administrators and the person). Training already had its screen.

- Evaluations: chairs and secretaries create and edit draft cycles (board, kind, anonymity, closing date, questions), open and close them, and read results once closed (refused below three responses when anonymous). Closed open item from phase 3: an open cycle now closes itself at its closing date (job every 15 minutes, audited, chair and secretary told results are ready).

- Risk (M07): create and edit risks (with status, so risks can be closed), KRI definitions (new `upsertKri`; thresholds must follow the direction, M07-R3) and reinsurance placements; entity, owner, ranges and currency checked on the server; placements reach BOARD_APPROVED only through MC14. Register now shows risks under monitoring; closed ones behind a toggle.
- Papers and records (M04, M10): document details panel with retention, legal hold, archive, versions (new version needs a change note) and read receipts with the access log; new folders; viewer opens the chosen version; authors delete their own notes. Read receipts now open to auditors and cover every current seat minus recused members. Sidebar link to the disposal list.
- Accessibility and performance (06): Playwright with axe-core over the core journeys (WCAG 2.2 A/AA, skip link, dialog focus) and a 10 Mbps page-load test (every screen under 3 s); API budgets per screen query in `apps/core/tests/test_performance.py` (no N+1, SQL count, time, payload). Fixed on the way: many N+1 queries (per-request permission memo; MeetingDetail 96 to 29 queries, board directory 265 to 13, documents 872 to 253), badge colour contrast, skip link, focus return from dialogs, tab panel wiring. New CI job `e2e`. New dev dependencies: `@playwright/test` (Apache-2.0) and `@axe-core/playwright` (MPL-2.0, exception pending Group Legal TD2).

**Phase 6 complete.** Remaining:
- Known-issue lists are empty: the remaining N+1 queries were fixed (risk overview 177 to 13 SQL statements, documents 253 to 6, meeting detail 29 to 22) and the risk page indicator buttons meet the 24 px target size (WCAG 2.5.8).
- Not measurable here: papers opening in under 5 s (needs object storage, measure in staging); concurrent-user load test (no target in the documents).
- Decisions taken 14 Dec 2026: system administrators keep group library management alongside the company secretary; records under legal hold take no new versions until Group Legal lifts the hold (MC7); auditors cannot own risks; each KRI reading is rated against the thresholds in force when recorded and keeps that rating when thresholds change (existing readings rated once at migration 0004).
