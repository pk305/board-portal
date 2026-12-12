# Loading the legacy board records into the portal

This guide is for the company secretariat. It explains how to fill in the migration
templates, how the business analyst loads them, and how to read and sign the
reconciliation report. It supports deliverables **DL9** (migration templates and
rehearsal reconciliation) and **DL16** (final migration reconciliation report) in
document 06, and treats project risk **R4** (board, membership or legacy data
incomplete at migration).

## What is loaded, and what is not

Document 01 puts in scope the current year's board and committee papers, minutes and
resolutions, and the active registers (conflicts, policies, regulatory calendar).

| Loaded | Not loaded, and why |
| --- | --- |
| Users (name, email, role, phone) | **Passwords and MFA.** No password is ever loaded. Each person gets a one-time password from an administrator when accounts are activated, must change it at first sign-in, and enrols MFA then |
| Legal entities, boards and committees | System administrator accounts: created by hand, not from a file |
| Board and committee memberships with their terms | Records older than the cut-off date (see below): archived separately (document 01, out of scope) |
| Current-year meetings, with status | Individual votes. Resolutions are loaded with their outcome and the tally as written in the minutes (`outcome_note`), not as electronic votes |
| Papers, board packs, signed minutes, signed resolutions, charters and policies, with their files | Open or draft resolutions, and meetings whose pack is published or that are in progress: these are created in the portal so they follow its workflow |
| Decided resolutions (passed, failed, withdrawn) | Policy attestations, director training records, fit-and-proper records, risk and evaluation data |
| Regulatory obligations | The company secretary's confirmation of filing evidence (rule MC10): confirm submitted filings in the portal after go-live |
| Conflict-of-interest declarations | |
| Gifts and hospitality | |
| Policy register | |

When a meeting is loaded as `MINUTES_APPROVED` and its signed minutes are loaded in
`papers.csv` with document type `MINUTES`, the portal also records the minutes as
approved, pointing at the signed copy.

## The folder

Put everything for one load in a single folder:

```
migration-2027-02-22/
  users.csv
  entities.csv
  boards.csv
  board_memberships.csv
  meetings.csv
  papers.csv
  resolutions.csv
  regulatory_obligations.csv
  conflict_declarations.csv
  gifts.csv
  policies.csv
  files/
    BRD-2026-01/management-accounts-feb-2026.pdf
    BRD-2026-01/signed-minutes-brd-2026-01.pdf
    policies/information-security-policy.pdf
```

* Start from the empty templates in [`templates/`](templates/). Keep the file names
  and the header row exactly as they are. You may leave out a file you have nothing
  for, and you may leave optional columns empty, but do not rename, add or remove
  columns.
* [`example/`](example/) is a small, complete, made-up example of a filled-in folder.
* Paper files can be PDF, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), PNG or
  JPEG, up to 200 MB each. In `papers.csv` the `file` column is the path inside the
  folder, with forward slashes, e.g. `files/BRD-2026-01/finance.pdf`.

## Rules for every file

* **Save as "CSV UTF-8 (Comma delimited)"** in Excel. Other CSV types lose accented
  names or use semicolons, and the whole file is then refused.
* **Dates are `YYYY-MM-DD`**, e.g. `2026-03-12`. Meeting times are
  `YYYY-MM-DD HH:MM` on the 24-hour clock, Nairobi time, e.g. `2026-03-12 14:30`.
  Excel likes to turn dates into `12/03/2026`; format date columns as **Text** before
  typing, and check the saved file in Notepad if in doubt.
* **Codes** (roles, positions, statuses, types) must be one of the codes listed for
  the column. Upper or lower case both work.
* **Yes/no columns** take `Y` or `N`.
* **People are identified by email** everywhere. Each person must be in `users.csv`
  or already in the portal.
* **Entities** can be named by their registered name or their short name. **Boards**
  are named by their entity plus the board name, e.g. entity `Acentria Group`,
  board `Board Audit Committee`.
* **Meetings** are referred to by their `reference`, resolutions by theirs. References
  must be unique.
* Amounts are digits with up to two decimals (`15000.00`); thousands commas are
  accepted.

### The cut-off date

Meetings and resolutions dated before the cut-off are refused as out of scope. By
default the cut-off is 1 January of the year that began at most twelve months ago
(for a load on 22 February 2027 that is 1 January 2026). The business analyst can set
another date with `--since`; record the date used in the sign-off.

## The templates, column by column

Files are loaded in this order. A row may refer only to rows in earlier files, or to
records already in the portal.

### 1. users.csv - Users

Everyone who will sign in: directors, company secretaries, executives, auditors, observers.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `email` | Yes | Work email; it is the sign-in name and the key used by every other file | jane.wanjiku@acentria.example |
| `first_name` | Yes | Given name | Jane |
| `last_name` | Yes | Family name | Wanjiku |
| `role` | Yes | Portal role: COMPANY_SECRETARY, CHAIR, DIRECTOR, EXECUTIVE, AUDITOR, OBSERVER. System administrators are not loaded from a file | DIRECTOR |
| `director_type` |  | INED (independent non-executive), NED (non-executive), ED (executive) or NA (not a director). Blank = NA | INED |
| `title` |  | Job title or honorific | Group CEO |
| `phone` |  | Mobile in international format | +254700000001 |
| `nationality` |  | Two-letter country code | KE |
| `active` |  | N for former directors kept only for history. Blank = Y | Y |

### 2. entities.csv - Legal entities

The holding company and each subsidiary.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `name` | Yes | Registered name; the key for this entity | Acentria Insurance Brokers Limited |
| `short_name` |  | Short name; other files may use either name | Acentria Brokers |
| `entity_type` | Yes | Code from the Entity type list (Administration > Lists) | INSURANCE_BROKER |
| `parent` |  | Name or short name of the parent entity. Blank for the holding company | Acentria Group |
| `ownership_percent` |  | Parent's shareholding, 0 to 100 | 100 |
| `registration_number` |  | Company registration number | PVT-ABC123 |
| `tax_pin` |  | KRA PIN or local tax id | P051234567X |
| `country` |  | Two-letter country code. Blank = KE | KE |
| `reporting_currency` |  | Three-letter currency code. Blank = KES | KES |
| `regulator` |  | Main regulator | IRA Kenya |
| `licence_number` |  | Regulator licence number | IRA/BRK/001 |
| `licence_expiry` |  | Licence expiry date | 2026-12-31 |
| `financial_year_end` |  | MM-DD. Blank = 12-31 | 12-31 |

### 3. boards.csv - Boards and committees

Each entity's main board and its committees.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `entity` | Yes | Name or short name of the entity (entities.csv or already in the portal) | Acentria Group |
| `name` | Yes | Board or committee name; unique within the entity | Board Audit Committee |
| `kind` | Yes | Code from the Board or committee kind list | AUDIT |
| `parent_board` |  | For a committee: the name of the board it reports to, in the same entity | Group Board |
| `mandate` |  | Summary of the terms of reference | Oversees financial reporting and audit. |
| `quorum_percent` |  | 1 to 100. Blank = 50 | 50 |
| `min_meetings_per_year` |  | Blank = 4 | 4 |

### 4. board_memberships.csv - Board memberships

Who sits on which board or committee, in what position, and for which term.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `entity` | Yes | Entity of the board | Acentria Group |
| `board` | Yes | Board or committee name | Group Board |
| `email` | Yes | Member's email (users.csv or already in the portal) | jane.wanjiku@acentria.example |
| `position` | Yes | CHAIR, VICE_CHAIR, MEMBER, SECRETARY or INVITEE | MEMBER |
| `voting` |  | Y or N. Blank = Y for chair, vice chair and members; N for secretary and invitees | Y |
| `start_date` | Yes | First day of the term | 2024-07-01 |
| `end_date` |  | Last day of the term. Blank = still serving |  |
| `appointment_reference` |  | Resolution or regulator approval reference | RES/BRD/2024/011 |
| `regulator_approved_on` |  | Date the regulator approved the appointment | 2024-08-15 |

### 5. meetings.csv - Meetings

Meetings of the current financial year: held, cancelled and scheduled.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `reference` | Yes | Unique meeting reference; papers and resolutions refer to it | BRD/2026/01 |
| `entity` | Yes | Entity of the board | Acentria Group |
| `board` | Yes | Board or committee name | Group Board |
| `title` | Yes | Meeting title | Group Board - Q1 2026 |
| `meeting_type` | Yes | ORDINARY, SPECIAL, COMMITTEE, AGM, EGM, STRATEGY, IN_CAMERA | ORDINARY |
| `status` | Yes | DRAFT, SCHEDULED, CONCLUDED, MINUTES_APPROVED, CANCELLED. Past meetings: CONCLUDED, MINUTES_APPROVED or CANCELLED | MINUTES_APPROVED |
| `starts_at` | Yes | Start, YYYY-MM-DD HH:MM, Nairobi time | 2026-03-12 09:00 |
| `ends_at` | Yes | End, YYYY-MM-DD HH:MM | 2026-03-12 13:00 |
| `location` |  | Venue | Board Room, Acentria House |
| `virtual_link` |  | Video meeting link |  |
| `classification` |  | PUBLIC, INTERNAL, CONFIDENTIAL, RESTRICTED. Blank = RESTRICTED | RESTRICTED |
| `notes` |  | Secretariat notes |  |

### 6. papers.csv - Papers and signed records

Board papers, packs, signed minutes and resolutions, charters and policies. Each row points at a file in the import folder.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `file` | Yes | Path of the file inside the import folder, with forward slashes | files/BRD-2026-01/finance-report.pdf |
| `title` | Yes | Title shown in the portal | Management accounts to 28 February 2026 |
| `doc_type` | Yes | BOARD_PAPER, BOARD_PACK, MINUTES, RESOLUTION, CHARTER, POLICY, FINANCIAL_STATEMENT, ACTUARIAL_REPORT, REGULATORY_RETURN, REINSURANCE_TREATY, AUDIT_REPORT, RISK_REPORT, INDUCTION, OTHER | BOARD_PAPER |
| `classification` | Yes | PUBLIC, INTERNAL, CONFIDENTIAL, RESTRICTED | CONFIDENTIAL |
| `meeting_reference` |  | Meeting the paper belongs to (meetings.csv or already in the portal) | BRD/2026/01 |
| `agenda_item` |  | Agenda item title within that meeting; created if it does not exist | Financial performance |
| `agenda_number` |  | Agenda item number, used only when the item is created | 4.1 |
| `entity` |  | Entity, for papers not tied to a meeting (e.g. charters) |  |
| `board` |  | Board, for papers not tied to a meeting. With a meeting it must match the meeting's board |  |
| `folder` |  | Library folder name, for papers not tied to a meeting; created if needed |  |
| `description` |  | Short description |  |
| `author_email` |  | Author (a user) | cfo@acentria.example |
| `allow_download` |  | Y lets readers download; N = view only. Blank = N | N |
| `retention_until` |  | Keep until this date. Blank = the portal's retention rule for the document type |  |

### 7. resolutions.csv - Resolutions

Decided resolutions of the current financial year with their outcome. Individual votes are not loaded.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `reference` | Yes | Unique resolution reference | RES/BRD/2026/004 |
| `entity` | Yes | Entity of the board | Acentria Group |
| `board` | Yes | Board or committee that decided | Group Board |
| `title` | Yes | Short title | Approval of the 2025 audited financial statements |
| `body` | Yes | Resolution wording, 'THAT the Board ...' | THAT the Board approves the audited financial statements for 2025. |
| `outcome` | Yes | PASSED, FAILED or WITHDRAWN | PASSED |
| `decided_on` | Yes | Date of the decision | 2026-03-12 |
| `method` | Yes | IN_MEETING, ELECTRONIC, CIRCULAR | IN_MEETING |
| `resolution_type` |  | ORDINARY, SPECIAL, UNANIMOUS. Blank = ORDINARY | ORDINARY |
| `category` |  | GENERAL, FINANCIAL, REINSURANCE, INVESTMENT, RISK, APPOINTMENT, POLICY, REGULATORY. Blank = GENERAL | FINANCIAL |
| `meeting_reference` |  | Meeting where it was decided; required for IN_MEETING | BRD/2026/01 |
| `agenda_item` |  | Agenda item title within that meeting | Financial performance |
| `outcome_note` |  | Vote tally or note as recorded in the minutes | Carried unanimously |
| `supporting_paper` |  | file of a paper listed in papers.csv, e.g. the signed resolution |  |

### 8. regulatory_obligations.csv - Regulatory calendar

Open and current-year regulatory filings and obligations.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `entity` | Yes | Entity that must comply | Acentria Insurance Brokers Limited |
| `regulator` | Yes | IRA, CMA, CBK, RBA, ODPC, KRA ... | IRA |
| `title` | Yes | What must be filed or done | Quarterly return Q1 2026 |
| `due_date` | Yes | Due date | 2026-04-30 |
| `frequency` |  | ONE_OFF, MONTHLY, QUARTERLY, SEMI_ANNUAL, ANNUAL. Blank = QUARTERLY | QUARTERLY |
| `status` |  | UPCOMING, IN_PROGRESS, SUBMITTED, OVERDUE, WAIVED. Blank = UPCOMING | SUBMITTED |
| `submitted_on` |  | Required when status is SUBMITTED | 2026-04-28 |
| `legal_reference` |  | Act, regulation or guideline section | Insurance Act s.55 |
| `owner_email` |  | Responsible person (a user) | compliance@acentria.example |
| `oversight_board` |  | Board or committee of the same entity that oversees it | Board Audit Committee |
| `evidence_note` |  | e.g. regulator portal acknowledgement number | IRA-ACK-2026-0412 |
| `penalty_note` |  | Penalty for late filing |  |

### 9. conflict_declarations.csv - Conflicts of interest

Current declarations of interest: annual declarations and item-specific ones.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `email` | Yes | Person declaring (a user) | jane.wanjiku@acentria.example |
| `kind` | Yes | ANNUAL, AGENDA_ITEM, AD_HOC | ANNUAL |
| `nature` | Yes | FINANCIAL, DIRECTORSHIP, RELATED_PARTY, CLIENT_OR_INTERMEDIARY, OTHER | DIRECTORSHIP |
| `description` | Yes | What the interest is | Non-executive director of Example Re Ltd |
| `counterparty` |  | Company or person concerned | Example Re Ltd |
| `declared_on` | Yes | Date declared | 2026-01-15 |
| `period_year` |  | Year an ANNUAL declaration covers | 2026 |
| `status` |  | DECLARED, NOTED, RECUSED, CLEARED. Blank = DECLARED | NOTED |
| `entity` |  | Entity of the board it was declared to | Acentria Group |
| `board` |  | Board it was declared to | Group Board |
| `meeting_reference` |  | For AGENDA_ITEM declarations: the meeting |  |
| `agenda_item` |  | For AGENDA_ITEM declarations: the agenda item title |  |

### 10. gifts.csv - Gifts and hospitality

Current gifts and hospitality register.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `email` | Yes | Person who received or gave the gift (a user) | jane.wanjiku@acentria.example |
| `direction` |  | RECEIVED or GIVEN. Blank = RECEIVED | RECEIVED |
| `counterparty` | Yes | Giver or recipient | Example Re Ltd |
| `description` | Yes | What it was | Dinner at reinsurance renewal meeting |
| `value` | Yes | Estimated value, digits only, up to 2 decimals | 15000.00 |
| `currency` |  | Three-letter code. Blank = KES | KES |
| `date` | Yes | Date given or received | 2026-02-10 |
| `decision` |  | ACCEPTED, DECLINED or PENDING. Blank = PENDING | ACCEPTED |
| `decided_by_email` |  | Company secretary who decided; required unless PENDING; never the recipient | cosec@acentria.example |
| `decided_on` |  | Date of the decision; required unless PENDING | 2026-02-12 |

### 11. policies.csv - Policy register

Board-approved policies with their review dates.

| Column | Required | What to put in it | Example |
| --- | --- | --- | --- |
| `entity` | Yes | Entity the policy belongs to | Acentria Group |
| `title` | Yes | Policy title | Information Security Policy |
| `code` |  | Policy code; the key when given (otherwise the title is) | POL-ICT-001 |
| `status` | Yes | DRAFT, APPROVED, UNDER_REVIEW, RETIRED | APPROVED |
| `version` |  | Blank = 1.0 | 2.1 |
| `approved_on` |  | Required when status is APPROVED | 2026-03-12 |
| `next_review_on` |  | Next review date | 2027-03-12 |
| `approving_board` |  | Board or committee of the same entity that approved it | Group Board |
| `owner_email` |  | Policy owner (a user) | cio@acentria.example |
| `requires_attestation` |  | Y if directors and staff must attest to it. Blank = N | Y |
| `file` |  | file of the policy document as listed in papers.csv | files/policies/information-security-policy.pdf |

## Running the load (business analyst)

From the `backend` folder on the server:

```
# 1. Check only. Changes nothing; writes the reconciliation report.
.venv/bin/python manage.py import_portal_data /path/to/migration-2027-02-22 --dry-run \
    --report /path/to/reports/rehearsal-dry-run.csv --operator "Business analyst name"

# 2. Load. Runs the same checks again, then loads everything in one go.
.venv/bin/python manage.py import_portal_data /path/to/migration-2027-02-22 \
    --report /path/to/reports/final-load.csv --operator "Business analyst name"
```

Options:

| Option | Meaning |
| --- | --- |
| `--dry-run` | Check and report only. Nothing in the portal changes and no file is uploaded |
| `--report FILE` | Where to write the reconciliation report. Without it the report is written into the import folder as `reconciliation-<date-time>.csv` |
| `--since YYYY-MM-DD` | The cut-off date (see above) |
| `--operator NAME` | Who ran the load; recorded in the report and the audit trail |
| `--accept-rejections` | Load the valid rows even though some rows were rejected. Without it, **one rejected row stops the whole load** and nothing is saved. Use it only when the secretariat has agreed in writing to leave the rejected rows out |

How the load behaves:

* **All or nothing.** Every row of every file is checked first. The load only starts
  when nothing was rejected (or `--accept-rejections` is given), and it is saved in a
  single step: if anything fails part-way, nothing is saved.
* **Safe to run again.** A record that is already in the portal is matched on its key
  (email; entity name; entity and board name; board, email and start date; meeting or
  resolution reference; and so on) and left unchanged, shown as `ALREADY_PRESENT`.
  Running the same folder twice does not create duplicates. Corrections to records
  that are already loaded are made in the portal, not by reloading.
* **Papers** are uploaded to the portal's encrypted storage exactly as an upload in
  the portal would be, with a SHA-256 checksum stored for each file. If a paper's file
  has changed since it was loaded, the new file is added as a new version
  (`VERSION_ADDED`); the earlier version is kept.
* **Audit trail.** Every record is created by the system account
  `data-migration@system.invalid` (which cannot sign in), and the audit trail gets one
  entry per file loaded, with the file's checksum and its counts.
* **User accounts** are created without a usable password and marked to change their
  password at first sign-in. When accounts are activated (24 February 2027 in
  document 06), an administrator issues each person a one-time password with the
  *Reset password* button on the Users administration page (`/admin/users`), and gives it
  to them by a separate secure channel; the person signs in with it, chooses their
  own password and enrols MFA.

## Reading the reconciliation report

The report is a CSV file; open it in Excel and filter on the `section` column.

| Section | What it shows |
| --- | --- |
| `RUN` | When the run was, whether it was a dry run, the folder, the cut-off date, who ran it, the database and storage bucket |
| `WARNING` | Files in the folder that were ignored, e.g. a misspelt file name |
| `SUMMARY` | One line per file: `rows_in_source`, then `created`, `versions_added`, `already_present` and `rejected`. These four always add up to `rows_in_source`. `control_total` gives totals to compare with the legacy registers (e.g. users by role, meetings by status, gift values by currency, number and total size of paper files). `sha256` is the fingerprint of the CSV file that was loaded |
| `SUMMARY` "papers (file contents)" | One fingerprint over all paper files, so the same set of files can be recognised later |
| `DERIVED` | Records the load created on the way: agenda items named in the files, library folders, approved-minutes records |
| `TOTAL` | Totals across all files, and the outcome of the run: `DRY_RUN`, `IMPORTED` or `NOT_IMPORTED` |
| `ROW` | Every row of every file, with its row number as Excel shows it, its key, its outcome and, if rejected, every reason |
| `SIGN_OFF` | Lines for the business analyst, the company secretary and the Group Company Secretary |

Outcomes in `ROW` lines:

| Outcome | Meaning |
| --- | --- |
| `CREATED` / `WOULD_CREATE` | New record (in a dry run: would be created) |
| `VERSION_ADDED` / `WOULD_ADD_VERSION` | A changed file added as a new version of an existing paper |
| `ALREADY_PRESENT` | Already in the portal; left as it is |
| `REJECTED` | Not loaded; `reason` lists every problem in the row |

When a row is rejected, rows that depend on it are rejected too (a meeting whose board
was rejected, its papers, and so on); their reason names the missing record. Fix the
first problem and the others usually disappear.

### Signing off (DL9 rehearsal, DL16 final)

1. Compare each `SUMMARY` line with the legacy register it came from: the number of
   rows, and the `control_total`.
2. Every `REJECTED` row must be either fixed and reloaded, or listed with a reason
   and accepted. The exit criterion in document 06 is "reconciliation within agreed
   tolerance, all differences explained".
3. Spot-check a sample of records in the portal: open a few papers of each meeting
   and check minutes, resolutions and register entries against the source.
4. Keep the signed report, the CSV files and the folder's paper files together as the
   migration record. The `sha256` values in the report identify exactly which files
   were loaded.

## Common rejections and how to fix them

| Reason in the report | Fix |
| --- | --- |
| `... is not a date in YYYY-MM-DD format` | Excel reformatted the date; format the column as Text and retype it |
| `... is not an allowed code (...)` | Use one of the codes listed in brackets |
| `... is not in users.csv or in the portal` | Add the person to `users.csv`, or correct the email |
| `... is not a board of '...'` | Check the spelling of the board and entity against `boards.csv` |
| `file '...' was not found in the import folder` | Check the path and the file name, including the extension and capital letters |
| `file content does not match its extension` | The file is not what its name says (e.g. a scanned image named `.pdf`); export it again |
| `duplicate of row N` | The same record appears twice; remove one |
| `reference ... is already used by a meeting of ...` | Another board's meeting already has that reference; references must be unique |
| `the file is not UTF-8` / `separated by ';'` | Save again as "CSV UTF-8 (Comma delimited)" |
| `unknown column(s)` / `missing column(s)` | Start again from the template's header row |

## For the project team

* Command: `backend/apps/migration/management/commands/import_portal_data.py`; the
  column rules live in `backend/apps/migration/registers.py`.
* `manage.py migration_templates DIR` writes a fresh set of empty templates; a test
  checks that `templates/` matches the code.
* Tests: `backend/apps/migration/tests/`.
