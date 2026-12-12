# Board Portal — Project Modules

Acentria Group · Document 2 of 6 · 11 December 2026 · @Ken

## Document control

This is a controlled document under the group's document management procedure (ISO 9001:2015 clause 7.5, ISO/IEC 27001:2022 clause 7.5). Printed copies are uncontrolled.

| Field | Value |
| --- | --- |
| Title | Board Portal — Project Modules |
| Version | 0.1 |
| Classification | Internal |
| Document owner | Group Company Secretary |
| Prepared by | Kennedy Mwanzi Peter, Software Developer |
| Review cycle | At each phase gate, and at least annually after go-live |
| Structure based on | ISO/IEC/IEEE 29148:2018 (requirements engineering), ISO/IEC/IEEE 15289:2019 (life-cycle information items), ISO 21502:2020 (project management guidance) |

**Approvals**

| Role | Responsibility |
| --- | --- |
| Project Sponsor (Group CEO) | Approves the module scope |
| Group Company Secretary | Business owner, accepts module requirements and business rules |
| Head of ICT | Technical feasibility and architecture fit |
| Head of Risk and Compliance | Risk, capital and compliance module content |
| Data Protection Officer | Personal data in each module, Data Protection Act 2019 compliance |
| Information Security Officer | ISO/IEC 27001 control alignment |
| Group Legal | Legal validity of e-voting, circular resolutions, minutes and retention rules |

**Revision history**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 11 December 2026 | Board Portal project team | First draft for stakeholder review |

**Document set.** This is document 2 of 6: (1) Project Scope and Objectives, (2) Project Modules, (3) System Workflow, (4) System Architecture, (5) Technology Stack, (6) Implementation Plan.

**Distribution.** Project Steering Committee, Group Executive Committee, Group ICT, Risk and Compliance, Internal Audit.

## Executive summary

The Board Portal is made up of twelve modules that together deliver the ten capability areas approved in document 1, and this document defines what each module does, who may use it and the rules it enforces.

For each module the document sets out its purpose, features, user roles, main workflow, business rules, data entities and the ISO and Kenyan requirements it serves. Each rule carries an identifier so that requirements, design and tests trace to one another (ISO/IEC/IEEE 29148).

The Dashboard draws on all the other modules. Every module shares one access model, one audit trail and one notification service, described under Shared rules. Sensitive actions follow maker-checker (four-eyes) rules, so no single person can both make and approve them.

Four business decisions remain open. They are listed under Open decisions, each with an owner, and must be closed before the Phase 1 design gate.

**Decision requested:** the Steering Committee is asked to approve the module definitions and business rules in this document as the requirements baseline, and to note the open decisions and their owners.

## Module overview

The twelve modules below cover every capability area in document 1; each module is described in its own section.

| No. | Module | Capability area (document 1) | Main users |
| --- | --- | --- | --- |
| M01 | Accounts & Security | Secure access | All users, System administrator |
| M02 | Group Structure & Boards | Group structure and boards | Company secretary |
| M03 | Meetings | Meetings | Company secretary, Chair, Director |
| M04 | Board Packs & Documents | Board packs and documents | Company secretary, Executive, Director |
| M05 | Minutes & Actions | Minutes and actions | Company secretary, Chair, action owners |
| M06 | Resolutions & E-voting | Resolutions and e-voting | Chair, Company secretary, Director |
| M07 | Risk & Capital | Risk and capital oversight | Executive, Director, Chair |
| M08 | Compliance | Compliance | Company secretary, Director, Executive |
| M09 | Board Evaluation | Board evaluation | Chair, Company secretary, Director |
| M10 | Audit Trail | Audit and notifications | Auditor, System administrator |
| M11 | Notifications | Audit and notifications | All users |
| M12 | Dashboard | All areas (landing page) | All users |

**User roles**

Each user holds one of the seven portal roles from document 1. What a user can see in a board or committee also depends on their seat on it: chair, vice chair, member, secretary or standing invitee.

| Role | Board access |
| --- | --- |
| System administrator | Technical administration of the platform; no automatic access to papers of boards where they hold no seat |
| Company secretary | All boards they serve; manages those boards |
| Chair | Boards where they hold a current seat; manages boards they chair |
| Director | Boards where they hold a current seat |
| Executive | Agenda items they present; maintains risk and capital data |
| Auditor | All boards, read-only, plus the audit trail |
| Observer | Read-only access to the specific meetings and papers they are invited to |

"Manage a board" means the user is the company secretary serving that board, or holds the chair or secretary seat on it. Most write actions in modules M03 to M09 need this right.

## Shared rules

Five rules apply in every module, so they are stated once here rather than repeated in each module.

| No. | Rule | How the portal applies it | Requirement |
| --- | --- | --- | --- |
| S1 | Need-to-know access | A user sees only boards where they hold a current seat (start date reached, end date not passed), unless their role sees all boards | ISO/IEC 27001 A.5.15, A.8.3 |
| S2 | Every action is logged | Each create, change, approval, view of a paper and sign-in writes a record to the tamper-evident audit trail (M10) | ISO/IEC 27001 A.8.15, A.5.28 |
| S3 | Classification | Records carry a classification: Public, Internal, Confidential or Strictly confidential (board only). Meetings default to Strictly confidential, papers to Confidential, library folders to Internal | ISO/IEC 27001 A.5.12, A.5.13 |
| S4 | No confidential content by email | Emails only tell the user to sign in; paper content, votes and minutes never leave the portal by email | ISO/IEC 27001 A.5.14; document 1 constraint 3 |
| S5 | Records are not destroyed from the screen | Records carry their creation time and author, documents are archived rather than deleted, and audit records cannot be changed or deleted | ISO 15489-1:2016; ISO/IEC 27001 A.5.33 |
| S6 | Maker-checker | Sensitive actions need a second, different person to approve them before they take effect (see Maker-checker rules) | ISO/IEC 27001 A.5.3, A.8.2; ISO 37000 |

**Conventions.** All times are stored in UTC and shown in East Africa Time (Africa/Nairobi) unless the user chooses another zone (ISO 8601). Amounts carry an ISO 4217 currency code and default to KES; countries use ISO 3166-1 codes. The interface is written in British English and must meet WCAG 2.2 level AA on core journeys.

## Maker-checker rules

No single person may both make and approve a sensitive action: one person (the maker) prepares it and a different person (the checker) approves it before it takes effect.

These rules apply segregation of duties (ISO/IEC 27001:2022 A.5.3) to the actions that change who can see papers, how the board decides, and what the group's records say. They apply in every module.

**General rules**

| No. | Rule |
| --- | --- |
| MC-R1 | The maker and the checker must be different people. The server enforces this; hiding a button in the browser is not enough. A person holding two roles still cannot check their own work. |
| MC-R2 | The change takes effect only when the checker approves it. Until then the record shows "Awaiting approval" and keeps its previous values. |
| MC-R3 | The checker sees exactly what will change, old and new values side by side, and the supporting papers. |
| MC-R4 | The checker approves or rejects. A rejection needs a reason and returns the item to the maker. |
| MC-R5 | If the maker edits an item after submitting it, the approval starts again. |
| MC-R6 | The maker, the checker, both times, the decision and any reason are written to the audit trail (M10). |
| MC-R7 | There is no self-approval fallback. If no eligible checker exists, the item goes to the Group Company Secretary, or to the Group CEO when the Group Company Secretary is the maker. |
| MC-R8 | Items awaiting approval for more than 5 working days are flagged to the Group Company Secretary (proposed value, decision D4). |

**Controlled actions**

| No. | Action | Maker | Checker | Priority |
| --- | --- | --- | --- | --- |
| MC1 | Create a user or change a user's role | Company secretary or system administrator | A second administrator. Granting the System administrator or Company secretary role always needs a check | Must |
| MC2 | Reset another user's password or MFA, unlock or reactivate an account | Administrator | A second administrator, or the company secretary. No one may do this for their own account | Must |
| MC3 | Appoint or retire a board member, or change their voting right | Company secretary | Chair of that board, or the Group Company Secretary | Must |
| MC4 | Decide a conflict declaration (note or recuse) | The declaring director makes the declaration | Chair or secretary of the board, but never the declarer. If the chair declares, the vice chair or the Group Company Secretary decides | Must |
| MC5 | Approve minutes | Secretary who drafted them | Chair of the meeting, recording the board's adoption | Must |
| MC6 | Approve disposal of a record past its retention date | Company secretary | Group Legal | Must |
| MC7 | Remove a legal hold | Company secretary | Group Legal | Must |
| MC8 | Publish a board pack | Secretary | Chair approves the agenda and pack | Should |
| MC9 | Open voting on a resolution, or withdraw it | Secretary who drafted it | Chair, or another person who manages the board | Should |
| MC10 | Mark a regulatory filing submitted | Obligation owner, with evidence | Company secretary or Head of Risk and Compliance confirms the evidence | Should |
| MC11 | Accept a gift or hospitality entry | The person who received or gave it | Company secretary. Never the recipient | Should |
| MC12 | Verify a training record | The director who completed the training | Company secretary | Should |
| MC13 | Record a capital position or KRI reading | Finance or Risk executive | A second executive (CFO or Chief Risk Officer) confirms. Unconfirmed figures are marked draft on board screens | Should |
| MC14 | Mark a policy approved or a reinsurance arrangement board-approved | Policy or arrangement owner | Allowed only when linked to a passed resolution (M06), set by the company secretary | Should |

"Must" actions are required for go-live because they protect access, conflicts and the integrity of board records. "Should" actions are planned for this release and may move to a later release through change control.

**Data entity**

| Entity | Key information | Notes |
| --- | --- | --- |
| ApprovalRequest (new) | Action, record type and ID, proposed change (old and new values), maker, time submitted, checker, decision, reason, time decided, status | Statuses: awaiting approval, approved, rejected, withdrawn. One shared service used by every module |

## M01 Accounts & Security

Accounts & Security makes sure that only known, verified people reach the portal, using a password and an authenticator code, and that every sign-in is recorded.

**Features**

- Sign-in with work email and password, then a six-digit code from an authenticator app (time-based one-time password).
- First-time MFA enrolment by QR code; MFA is required for every user.
- Account lockout after repeated failed passwords; automatic sign-out after 30 idle minutes.
- Sign out on all devices, change password, update profile, accept the privacy notice.
- User administration: create users, set their role, activate or deactivate them, reset a user's password or MFA.
- Sign-in history (successes and each type of failure) for auditors and administrators.

**User roles**

| Role | Can do |
| --- | --- |
| All users | Sign in, enrol MFA, change password, update profile, accept the privacy notice, sign out everywhere |
| System administrator, Company secretary | Create users and assign roles; activate and deactivate accounts; reset passwords and MFA |
| System administrator, Company secretary, Auditor | View sign-in history |

**Main workflow**

1. The administrator creates the account with the user's role and director type.
2. The user signs in with email and password and receives a short-lived MFA challenge.
3. A user without MFA scans a QR code with an authenticator app and confirms a first code; a user with MFA enters the current code.
4. The portal issues an access token and a refresh token and records the sign-in.
5. On first use the user accepts the privacy notice.

**Business rules**

| No. | Rule |
| --- | --- |
| M01-R1 | Passwords are at least 12 characters, not common, not all numbers and not similar to the user's details; they are stored with Argon2 hashing. |
| M01-R2 | Five failed passwords lock the account for 30 minutes; the lock is logged and the user is told to contact the company secretary. |
| M01-R3 | The MFA challenge is valid for 5 minutes; a code is accepted within one 30-second step either side of the server time. |
| M01-R4 | Access tokens last 15 minutes and refresh tokens 12 hours; "sign out everywhere", a password change or deactivation invalidates every token issued to the user. |
| M01-R5 | The session ends after 30 minutes without activity; the server enforces this as well as the browser. |
| M01-R6 | Sign-in errors do not reveal whether an email address exists ("Invalid email or password"). |
| M01-R7 | Forgotten passwords are reset by the company secretary or system administrator, who issues a one-time password that must be changed at the next sign-in; there is no self-service reset by email. |
| M01-R8 | Authenticator secrets are encrypted at rest. |
| M01-R9 | Creating users, changing roles, resetting passwords or MFA and reactivating accounts follow maker-checker rules MC1 and MC2. |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| User | Email, name, role, director type, title, phone, nationality, time zone, MFA status, lockout state, token version, privacy notice acceptance | Personal data under the Data Protection Act 2019 |
| LoginEvent | Email attempted, outcome, IP address, browser, time | Outcomes: success, bad password, bad MFA code, locked, inactive |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Secure authentication, MFA, lockout | ISO/IEC 27001:2022 A.8.5, A.5.17 |
| Access rights granted and removed by role | ISO/IEC 27001:2022 A.5.15, A.5.18, A.8.2 |
| Logging and monitoring of sign-in | ISO/IEC 27001:2022 A.8.15, A.8.16 |
| Unauthorised access prevented and evidenced | Computer Misuse and Cybercrimes Act, 2018 |
| Lawful, minimal processing of users' personal data; privacy notice | Data Protection Act, 2019; ISO/IEC 27701:2019 |
| Objective O5: 100% of active users on MFA at go-live | Document 1 |

## M02 Group Structure & Boards

Group Structure & Boards holds the single, authoritative record of the group's legal entities, their boards and committees, and who sits on each, which every other module uses to decide access and voting rights.

**Features**

- Register of legal entities: type, registration number, KRA PIN, country, reporting currency, regulator, licence number and expiry, financial year end, parent and shareholding.
- Boards and committees per entity, with mandate, quorum percentage and minimum meetings per year; committees sit under a parent board.
- Memberships with seat (chair, vice chair, member, secretary, standing invitee), voting right, term dates, appointment reference and regulator approval date.
- Licence expiry alerts 90 days ahead (M11).

**User roles**

| Role | Can do |
| --- | --- |
| System administrator, Company secretary | Create entities and boards; appoint and retire members |
| All users | View entities; view the boards they sit on |

**Main workflow**

1. The company secretary records each legal entity and its licence details.
2. They create the main board and its committees, setting the quorum and meeting frequency from each charter.
3. They appoint members with their seat, voting right, start date and appointment or regulator approval reference.
4. When a term ends they set the end date; access to that board's papers stops the next day.

**Business rules**

| No. | Rule |
| --- | --- |
| M02-R1 | A membership is current from its start date to its end date inclusive; only current memberships give access (shared rule S1). |
| M02-R2 | Voting members are current members with a voting right, excluding the secretary and standing invitees; quorum and vote counts use this set. |
| M02-R3 | A person can hold only one term on a board starting on a given date; an end date cannot be earlier than the start date. |
| M02-R4 | Entities and boards that have meetings or records cannot be deleted; they are made inactive instead. |
| M02-R5 | Entity types and committee kinds are configurable lists; the group uses the broking, actuarial, investment, technology and holding types. |
| M02-R6 | Appointments, retirements and changes to voting rights follow maker-checker rule MC3. |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Entity | Name, type, registration number, KRA PIN, country, currency, regulator, licence number and expiry, parent, ownership % | Group companies; ISO 3166-1 and ISO 4217 codes |
| Board | Entity, name, kind, parent board, mandate, quorum %, minimum meetings per year | Main boards and committees |
| BoardMembership | Board, user, seat, voting right, start and end date, appointment reference, regulator approval date | Drives access and voting in every module |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Board and committee structures, charters and composition | ISO 37000:2021; IRA Corporate Governance Guidelines (2011) as benchmark |
| Configurable director independence and committee rules for the draft 2025 guidelines | Draft Insurance (Corporate Governance) Guidelines, 2025 (not yet gazetted; recheck at each phase gate) |
| Licence renewal tracking for IRA-licensed brokers and CMA-licensed Acentria Investments Limited | Insurance Act (Cap. 487); Capital Markets Act (Cap. 485A) |
| Annual accreditation of the reinsurance broker | IRA Uganda accreditation list |
| Register of directors kept current | Companies Act, 2015 |
| Objective O1: all boards and committees set up with their members | Document 1 |

## M03 Meetings

Meetings takes a board or committee meeting from first draft to close: schedule, agenda, invitations and replies, attendance and quorum.

**Features**

- Meetings of seven types: ordinary, special, committee, AGM, EGM, strategy retreat and in-camera session.
- Agenda builder with numbered and nested items, item type (procedural, decision, discussion, noting, information), presenter, time allowed and a confidential flag.
- RSVP with attendance mode (in person or virtual) and apologies.
- Attendance register and automatic quorum check.
- Link to the meeting on the group's Microsoft Teams or Zoom service; calendar file (iCalendar) download.
- Reminders 7 days and 24 hours before the meeting (M11).

**User roles**

| Role | Can do |
| --- | --- |
| Company secretary; chair or secretary of the board | Create and update meetings; build and reorder the agenda; record attendance; publish the pack (M04) |
| Director with a seat; Executive presenting; Observer invited to the meeting | View the meeting; reply to the invitation; download the calendar file |

**Main workflow**

1. The secretary creates the meeting as a draft, with date, time, place or link and classification.
2. They build the agenda, assign presenters and attach papers (M04).
3. The chair agrees the agenda; the secretary publishes the pack and the meeting becomes "Board pack published".
4. Members reply; reminders go to anyone who has not declined.
5. At the meeting the secretary records who attended and the portal confirms quorum.
6. After the meeting, minutes (M05) and resolutions (M06) follow; the meeting closes when its minutes are approved.

**Business rules**

| No. | Rule |
| --- | --- |
| M03-R1 | A meeting must end after it starts. |
| M03-R2 | Meeting status runs Draft → Scheduled → Board pack published → In progress → Concluded → Minutes approved, or Cancelled. |
| M03-R3 | Quorum is met when voting members present, as a share of all voting members, reach the board's quorum percentage. |
| M03-R4 | Changing a meeting's date, time or status notifies every voting member and the secretary. |
| M03-R5 | Each person has one attendance record per meeting; attendance is recorded by the secretary, not by the member. |
| M03-R6 | Confidential agenda items are limited to voting members; items with a recused member are hidden from that member (M08). |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Meeting | Board, reference, title, type, status, start and end, location, virtual link, classification, pack published time, quorum confirmed | Default classification Strictly confidential |
| AgendaItem | Meeting, parent item, order, number, title, type, presenter, minutes allowed, confidential flag, recused members | Recused members come from M08 |
| Attendance | Meeting, user, reply, mode, attended, apology note, guest flag | One per person per meeting |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Regular, properly convened board and committee meetings | ISO 37000:2021; IRA Corporate Governance Guidelines (2011) as benchmark |
| Records of directors' meetings, including attendance | Companies Act, 2015 |
| Accessible scheduling and agenda screens | WCAG 2.2 level AA |
| Objective O1: next meeting of every board scheduled on the portal | Document 1 |

## M04 Board Packs & Documents

Board Packs & Documents gets papers to members securely and keeps them under control: each paper is viewed in the portal, watermarked with the reader's name, and every opening is recorded.

**Features**

- Upload of board papers and library documents with version history and a change note per version.
- Board pack publication in one step, with notification to all members.
- Secure viewer: papers open from a link that expires after 2 minutes, with a per-user watermark (name, date and time, classification).
- View-only by default; download only where the secretary allows it.
- Private annotations, optionally shared with the board.
- Read receipts and access log per paper for the secretary.
- Resource library folders (charters, policies, induction pack, regulatory material) per board or group-wide.
- Records controls: classification, retention date, legal hold, archive and disposal review.

**User roles**

| Role | Can do |
| --- | --- |
| Company secretary; chair or secretary of the board | Upload papers and versions; publish the pack; see read receipts and the access log; set legal hold; archive; create folders |
| Executive | Upload papers to agenda items they present |
| Director with a seat; Observer invited to the meeting | Read published papers in the secure viewer; annotate |
| Auditor | Read all papers |

**Main workflow**

1. The presenter or secretary uploads a paper against an agenda item; the browser sends its SHA-256 checksum with the file.
2. The paper stays hidden from members while the secretary and chair assemble the pack.
3. The secretary publishes the pack; members are notified that papers are ready, without any paper content in the email.
4. A member opens a paper; the portal watermarks a personal copy and returns a 2-minute link to the viewer.
5. The open is recorded in the access log and the audit trail; the secretary sees who has read each paper.

**Business rules**

| No. | Rule |
| --- | --- |
| M04-R1 | Accepted files are PDF, Word, Excel, PowerPoint, PNG and JPEG up to 200 MB; each upload must carry a SHA-256 checksum. |
| M04-R2 | A pack can be published only when the meeting has at least one agenda item. |
| M04-R3 | Meeting papers are hidden until the pack is published, except from the chair and secretary of that board. |
| M04-R4 | Papers on an agenda item are hidden from members recused from that item (M08). |
| M04-R5 | If a PDF cannot be watermarked, the portal refuses to show it rather than show an unmarked copy. |
| M04-R6 | Download is refused unless the paper allows it; the company secretary can always download. |
| M04-R7 | Documents are archived, never deleted from the screen; a document under legal hold cannot be archived. |
| M04-R8 | Default retention: minutes and resolutions permanent; board packs, financial statements, regulatory returns and actuarial reports 7 years; reinsurance contracts 10 years; other records 7 years. Legal confirms these before go-live (document 1 assumption 4). |
| M04-R9 | Each month the portal lists records past their retention date for the company secretary; nothing is destroyed without recorded approval. |
| M04-R10 | Annotations are private to their author unless shared with the board. |
| M04-R11 | Publishing a pack, approving disposal and removing a legal hold follow maker-checker rules MC8, MC6 and MC7. |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Folder | Board (empty for group-wide), parent, name, classification | Resource library |
| Document | Board, folder, meeting, agenda item, title, type, classification, author, current version, download allowed, watermark, retention date, legal hold, disposal approval | Archived, never deleted |
| DocumentVersion | Document, version number, storage key, file name, type, size, SHA-256, change note, pages | File held in encrypted object storage |
| Annotation | Version, user, page, position, highlighted text, note, shared flag | Private by default |
| DocumentAccessLog | Document, version, user, action (view, download, print), time | Read receipts |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Information transfer and leakage controls | ISO/IEC 27001:2022 A.5.14, A.8.12 |
| Integrity checks and encryption of stored papers | ISO/IEC 27001:2022 A.8.24 |
| Protection of records; retention, legal hold and disposal | ISO/IEC 27001:2022 A.5.33; ISO 15489-1:2016 |
| Electronic records that can be relied on as evidence | Evidence Act; Kenya Information and Communications Act |
| Objectives O2 (packs 7 days ahead) and O3 (no emailed or printed papers) | Document 1 |

## M05 Minutes & Actions

Minutes & Actions turns each meeting into an approved, locked record and a list of actions that are followed to completion.

**Features**

- Minutes editor per meeting, with a version number on every save.
- Approval route: draft, chair review, circulated to members, approved and signed.
- Approved minutes locked with a SHA-256 fingerprint.
- Action items with owner, due date, link to the agenda item, status and progress notes.
- "My actions" list for each owner and a board-wide action tracker.
- Overdue actions flagged automatically every morning, with a notice to the owner.

**User roles**

| Role | Can do |
| --- | --- |
| Company secretary; chair or secretary of the board | Write and route minutes; approve minutes; create and update any action of the board |
| Action owner | Update the status and progress note of their own actions |
| Director with a seat | Read circulated and approved minutes of their boards |

**Main workflow**

1. The secretary drafts the minutes after the meeting and sends them to the chair for review.
2. After the chair's comments the secretary circulates them; members are notified.
3. At the next meeting the board adopts them and the secretary marks them approved; the portal locks them and the meeting status becomes "Minutes approved".
4. Actions agreed at the meeting are assigned to owners with due dates; owners update progress until done.

**Business rules**

| No. | Rule |
| --- | --- |
| M05-R1 | Minutes status runs Draft → With chair for review → Circulated to members → Approved and signed. |
| M05-R2 | Approved minutes cannot be edited or have their status changed; corrections are recorded in the next meeting's minutes. |
| M05-R3 | On approval the portal stores the approver, the time and a SHA-256 fingerprint of the text. |
| M05-R4 | An action is flagged overdue when its due date has passed and it is still open or in progress. |
| M05-R5 | Only the action owner or someone who manages the board can update an action. |
| M05-R6 | The person who drafted the minutes cannot approve them (maker-checker rule MC5). |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Minutes | Meeting, content, status, version, approved by, approved time, SHA-256 | One set of minutes per meeting |
| ActionItem | Meeting, agenda item, title, description, owner, due date, status, completed time, progress note | Statuses: open, in progress, done, overdue, cancelled |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Minutes of directors' meetings kept and retrievable | Companies Act, 2015 |
| Accountability for decisions and follow-up | ISO 37000:2021 |
| Integrity of approved records | ISO 15489-1:2016; ISO/IEC 27001:2022 A.5.33 |
| Objective O6: open actions loaded with owner and due date | Document 1 |

## M06 Resolutions & E-voting

Resolutions & E-voting lets the board decide in a meeting, by electronic vote or by circular resolution, and gives each director a receipt that proves how their vote was recorded.

**Features**

- Resolutions with reference, wording ("THAT the Board…"), category, type and voting method.
- Three types: ordinary (simple majority), special (75%) and unanimous.
- Three methods: voted in meeting, electronic vote and circular (written) resolution.
- Voting window with closing time; optional secret ballot.
- Vote receipt (SHA-256) for each director.
- Live tally for the chair and secretary while voting is open; results for all members once it closes.
- Supporting papers linked from M04; withdrawal with a recorded reason.

**User roles**

| Role | Can do |
| --- | --- |
| Company secretary; chair or secretary of the board | Draft resolutions; open and close voting; withdraw; see the live tally |
| Voting member not recused | Cast one vote (for, against or abstain) with an optional comment |
| Director, Observer, Auditor with access | See the result and the votes after closing |

**Main workflow**

1. The secretary drafts the resolution and links the supporting papers.
2. The chair or secretary opens voting; eligible members are notified.
3. Each eligible member votes once and receives a receipt.
4. The chair or secretary closes voting; the portal applies the threshold, records "Passed" or "Failed" and notifies members.
5. Passed resolutions are recorded in the minutes and, where relevant, linked to the treaty, policy or filing they approve.

**Business rules**

| No. | Rule |
| --- | --- |
| M06-R1 | Eligible voters are the board's current voting members (M02-R2) minus anyone recused from the linked agenda item (M08). |
| M06-R2 | Thresholds: ordinary more than 50%, special at least 75%, unanimous 100% of the count base. |
| M06-R3 | In-meeting and electronic votes count for and against only; abstentions are not in the base. |
| M06-R4 | A circular resolution counts against all eligible members, so non-voters count against it. |
| M06-R5 | A member votes once; a vote cannot be changed. Votes are refused before opening, after closing or from ineligible members. |
| M06-R6 | Only draft resolutions can be opened; closed resolutions cannot be withdrawn. |
| M06-R7 | While voting is open, only the chair and secretary see the tally and individual votes. |
| M06-R8 | In a secret ballot, the result and the vote counts are shown but no one can see how an individual member voted. |
| M06-R9 | The thresholds and the use of electronic and circular resolutions must match each company's articles of association, as confirmed by Legal (document 1 assumption 5, risk R6). |
| M06-R10 | The person who drafted a resolution cannot also open voting on it or withdraw it (maker-checker rule MC9). |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Resolution | Board, meeting, agenda item, reference, title, wording, category, type, method, status, secret ballot, opening and closing times, supporting papers, outcome note | Statuses: draft, open, passed, failed, withdrawn |
| Vote | Resolution, voter, choice, comment, time cast, receipt | One per voter per resolution |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Directors' resolutions recorded and retrievable | Companies Act, 2015 |
| Transparent, accountable board decision making | ISO 37000:2021 |
| Evidence that votes were not altered | ISO/IEC 27001:2022 A.5.28, A.8.15 |
| Electronic records admissible as evidence | Evidence Act; Kenya Information and Communications Act |
| Objective O4: all three resolution types passed end to end in UAT | Document 1 |

## M07 Risk & Capital

Risk & Capital gives the board one view of the group's risks, key risk indicators, capital position and reinsurance arrangements, from data entered each quarter by Risk, Finance and Actuarial.

**Features**

- Risk register per entity with category, owner, inherent and residual scores (5 × 5), appetite, treatment, controls and review dates.
- Heat map of inherent or residual risk.
- Key risk indicators with amber and red thresholds and a quarterly reading history.
- Capital position per entity per period: available capital against the entity's regulatory minimum capital or solvency requirement, with a compliance flag.
- Register of reinsurance placements arranged for clients, with type, line of business, dates, retention, limit, share placed, reinsurer security rating, approving resolution and contract.

**User roles**

| Role | Can do |
| --- | --- |
| Executive, Company secretary, System administrator | Maintain risks; record KRI readings and capital positions; maintain reinsurance records |
| Chair, Director, Auditor | View the register, heat map, KRIs, capital trend and reinsurance records |
| Observer | No access |

**Main workflow**

1. Each quarter Risk updates the register and records KRI readings in the agreed template (document 1 assumption 3).
2. Finance records each entity's capital position for the quarter.
3. Reinsurance placements are recorded as they are proposed, approved where board approval is needed (M06) and bound.
4. The Risk committee reviews the heat map, red KRIs and capital flags before its meeting.

**Business rules**

| No. | Rule |
| --- | --- |
| M07-R1 | Likelihood and impact are scored 1 to 5; the score is likelihood × impact, as in the group risk register. |
| M07-R2 | Residual rating: Critical at 15 or more, High 10 to 14, Medium 5 to 9, Low below 5. |
| M07-R3 | A KRI reading is red or amber when it crosses the threshold in the indicator's direction (higher is worse or lower is worse); one reading per indicator per period. |
| M07-R4 | Capital ratio is available capital ÷ required capital × 100; the position is compliant when the ratio is at or above the configured minimum. |
| M07-R5 | Risk codes are unique within an entity; one capital position per entity per period. |
| M07-R6 | Capital positions, KRI readings and board approval of reinsurance arrangements follow maker-checker rules MC13 and MC14. |

**Fit to the group.** Capital and solvency measures follow each entity's regulator: the IRA for the insurance and reinsurance brokers and the CMA for Acentria Investments Limited. The measure, minimum and KRIs for each entity are confirmed by the Head of Risk and Compliance before the module is configured (decision D1).

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Risk | Entity, code, title, category, owner, inherent and residual likelihood and impact, appetite, treatment, controls, status, review dates | ISO 31000 register |
| KeyRiskIndicator | Risk, name, unit, amber and red thresholds, direction | Linked to a risk |
| KriReading | Indicator, period end, value, commentary | Quarterly history |
| CapitalPosition | Entity, period end, currency, available capital, regulatory requirement, minimum ratio, commentary | Measures per entity set under decision D1 |
| ReinsurancePlacement | Entity, client, name, type, line of business, dates, currency, retention, limit, premium, lead reinsurer and rating, share placed, status, approving resolution, contract | Placements arranged by the reinsurance broker |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Risk identification, assessment, appetite and treatment | ISO 31000:2018 |
| Board oversight of risk, compliance, actuarial and internal audit functions | Draft Insurance (Risk Management and Control Functions) Guidelines, 2025 (not yet gazetted) |
| Capital and licence conditions of IRA- and CMA-licensed companies | Insurance Act (Cap. 487); Capital Markets Act (Cap. 485A) |
| Board approval of cybersecurity policy, tracked as a cyber risk | IRA cybersecurity directive, July 2024 |

## M08 Compliance

Compliance holds the group's regulatory calendar and the registers directors must keep current: conflicts of interest, policy attestations, gifts and hospitality, training and fit-and-proper status.

**Features**

- Regulatory obligation calendar per entity: regulator, legal reference, frequency, due date, owner, oversight board, status and evidence.
- Reminders 14, 7 and 1 days before a filing is due; automatic "overdue" status.
- Policy register with version, approving board, review date and attestation requirement.
- Policy attestation by each user for the current version.
- Conflict of interest declarations: annual, per agenda item or ad hoc, with review by the chair or secretary.
- Gifts and hospitality register (received and given), with value and currency.
- Director training and CPD hours, with certificates.
- Fit-and-proper assessments per director and entity, with the next due date.
- Compliance summary for the board.

**User roles**

| Role | Can do |
| --- | --- |
| Company secretary, System administrator | Create obligations; mark any obligation submitted; see every register |
| Chair, Auditor | See every register |
| Obligation owner | Mark their filing submitted with evidence |
| Chair or secretary of the board | Review conflict declarations: note them or recuse the member |
| All users | Declare conflicts; attest policies; record gifts and training; see their own records |

**Main workflow: conflict and recusal**

1. A director declares a conflict against an agenda item, giving its nature and the other party.
2. The chair or secretary reviews it and either notes it (the director may take part) or recuses the director.
3. When recused, the director stops seeing that item's papers (M04) and is excluded from votes on it (M06).
4. If the conflict ends, the reviewer clears it and access returns.

**Business rules**

| No. | Rule |
| --- | --- |
| M08-R1 | A filing still not submitted or waived after its due date becomes overdue. |
| M08-R2 | Only the obligation owner or the company secretary can mark a filing submitted. When a recurring filing is submitted, the next one is created with its next due date. |
| M08-R3 | Attestation is per policy version; a new version needs a new attestation. Only approved policies can be attested. |
| M08-R4 | A conflict on an agenda item is reviewed only by someone who manages that board. Recusal hides the item's papers and removes the member's vote; any other outcome restores them. |
| M08-R5 | Conflict declarations record the year they cover, so annual declarations can be checked for every director. |
| M08-R6 | Gift values carry an ISO 4217 currency code and default to KES. |
| M08-R7 | No one decides their own conflict declaration (MC4); filings, gifts, training and policy approval follow MC10, MC11, MC12 and MC14. |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| RegulatoryObligation | Entity, regulator, title, legal reference, frequency, due date, owner, oversight board, status, submission date, evidence, penalty note | IRA, CMA, ODPC, KRA and IRA Uganda filings |
| Policy | Entity, title, code, owner, approving board, version, status, approval date, next review, attestation required, document | Policy register |
| PolicyAttestation | Policy, user, policy version, time | One per user per version |
| ConflictDeclaration | User, board, agenda item, kind, nature, counterparty, description, status, reviewer, review time, year | Drives recusal |
| GiftRegisterEntry | User, direction, counterparty, description, value, currency, date, accepted, approver | Gifts and hospitality |
| TrainingRecord | User, title, provider, topic, hours, completion date, certificate, verified | Director development |
| FitAndProperAssessment | User, entity, regulator, status, submission and approval dates, next due date, notes | Regulator approval of directors |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Compliance obligations, policies and attestations | ISO 37301:2021 |
| Conflicts of interest, director development and fit-and-proper status | IRA Corporate Governance Guidelines (2011) as benchmark; draft 2025 guidelines |
| Board-approved cybersecurity policy | IRA cybersecurity directive, July 2024 |
| ODPC registration and other filings tracked | Data Protection (Registration of Data Controllers and Data Processors) Regulations, 2021 |
| Objectives O6 (filings loaded) and O7 (declarations and attestations for 100% of directors) | Document 1 |

## M09 Board Evaluation

Board Evaluation runs the annual review of the board, its committees, the chair and individual directors, and protects respondents' anonymity where required.

**Features**

- Evaluation cycles of five kinds: board, committee, chair, director peer review and skills self-assessment.
- Questionnaires by section (for example composition, strategy, risk oversight, dynamics) with 1-to-5 ratings and free text.
- Anonymous cycles by default.
- Completion tracking and reminders.
- Results with average scores and comments for the chair and secretary.

**User roles**

| Role | Can do |
| --- | --- |
| Chair or secretary of the board, Company secretary | Create cycles and questions; open and close them; see results |
| Members of the board | Complete the evaluation once |

**Main workflow**

1. The secretary sets up the cycle and questions with the Nominations Committee.
2. The chair or secretary opens it; members complete it once each.
3. After closing, the chair and secretary review the results and present them to the board.

**Business rules**

| No. | Rule |
| --- | --- |
| M09-R1 | In an anonymous cycle the portal records that a member responded but never links them to their answers. |
| M09-R2 | Results of an anonymous cycle are shown only when at least 3 members have responded. |
| M09-R3 | Results are visible only to the chair and secretary of the board. |
| M09-R4 | Each member submits once; ratings must be between 1 and 5. |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| EvaluationCycle | Board, title, kind, year, anonymous, status, opening and closing times | Draft, open, closed |
| EvaluationQuestion | Cycle, section, text, kind (rating or text), order | |
| EvaluationSubmission | Cycle, user, time | Completion only |
| EvaluationAnswer | Question, respondent (empty if anonymous), rating, text | |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Regular review of board effectiveness | ISO 37000:2021; IRA Corporate Governance Guidelines (2011) as benchmark |
| Minimal personal data in anonymous surveys | Data Protection Act, 2019; ISO/IEC 27701:2019 |
| Outcome: annual evaluation with at least 80% response | Document 1 |

## M10 Audit Trail

Audit Trail keeps a permanent, tamper-evident record of every significant action in the portal, so the group can show auditors and regulators exactly who did what and when.

**Features**

- One audit record per action: who, what, which record, details, IP address, browser and time.
- Each record carries the fingerprint of the one before it (hash chain), so any edit or deletion is detectable.
- Nightly check of the whole chain, with an alert if it is broken.
- Search and filter by user, action, record type and date; chain status shown on screen.

**User roles**

| Role | Can do |
| --- | --- |
| Auditor, System administrator, Company secretary | Search the audit trail; see chain status; see sign-in history (M01) |
| All other roles | No access |

**Business rules**

| No. | Rule |
| --- | --- |
| M10-R1 | Audit records cannot be changed or deleted through the application. |
| M10-R2 | Each record stores the SHA-256 fingerprint of the previous record and of its own content; records are written one at a time so the chain cannot fork. |
| M10-R3 | The chain is checked every night at 02:00 East Africa Time; if it is broken, system administrators and auditors are alerted with the first broken record. |
| M10-R4 | Audit records are kept for as long as the records they relate to, and at least as long as board records (retention confirmed by Legal). |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| AuditLog | Actor and email, action, record type, ID and name, details, IP address, browser, time, previous fingerprint, fingerprint | Append-only |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Logging, monitoring and collection of evidence | ISO/IEC 27001:2022 A.8.15, A.8.16, A.5.28 |
| Unauthorised access detected and logged for evidence | Computer Misuse and Cybercrimes Act, 2018 |
| Records that can be relied on as evidence | Evidence Act; Kenya Information and Communications Act; ISO 15489-1:2016 |
| Hash-chained audit trail and full access log for every paper | Document 1 |

## M11 Notifications

Notifications tells users when something needs their attention, in the portal and by email, without ever putting confidential content in the email.

**Features**

- In-app notifications with unread count and "mark as read".
- Email copy of each notification, sent in the background with automatic retries.
- Email preferences per user.
- Scheduled jobs for reminders, overdue items, filings, licences and records review.

**Scheduled jobs**

| Job | When (East Africa Time) | Who is notified |
| --- | --- | --- |
| Meeting reminders | Every hour, for meetings 7 days and 24 hours away | Invitees who have not declined |
| Overdue actions | Daily at 06:00 | Action owner |
| Regulatory deadlines | Daily at 07:00, at 14, 7 and 1 days before due | Obligation owner |
| Licence expiry | Mondays at 07:15, for licences expiring within 90 days | Company secretaries and administrators |
| Audit chain check | Daily at 02:00 | System administrators and auditors, if the chain is broken (M10) |
| Records due for disposal | First day of each month at 03:00 | Company secretaries |

**Business rules**

| No. | Rule |
| --- | --- |
| M11-R1 | Emails contain only a short title and a link to sign in, never paper content, vote details or minutes (shared rule S4). |
| M11-R2 | Board-wide notices go to the board's voting members and its secretary, and only to active accounts. |
| M11-R3 | A user who turns off email still receives in-app notifications. |
| M11-R4 | A failed email is retried up to 5 times; a mail outage does not stop the action that caused it. |

**Data entities**

| Entity | Key information | Notes |
| --- | --- | --- |
| Notification | User, kind, title, body, link, time, read time, emailed | Kinds: meeting, board pack, minutes, vote, action, compliance, records, security, general |
| NotificationPreference | User, email on | SMS and daily digest are out of scope for this release |

**Requirements served**

| Requirement | Source |
| --- | --- |
| Information transfer without leakage | ISO/IEC 27001:2022 A.5.14 |
| Regulatory deadlines not missed | ISO 37301:2021; document 1 outcomes |
| Notifications carry no confidential content | Document 1 constraint 3 |

## M12 Dashboard

The Dashboard is each user's landing page: it shows in one place what needs their attention across all the boards they sit on.

**Features**

- Counts of upcoming meetings, votes awaiting the user, open and overdue actions, unread papers, policies awaiting attestation and unread notifications.
- Links from each count to the item in its module.
- Board-level summaries (compliance summary, risk heat map, capital trend) for users who may see them.

**User roles**

| Role | Can do |
| --- | --- |
| All users | See their own dashboard, limited to the boards they may access |

**Business rules**

| No. | Rule |
| --- | --- |
| M12-R1 | Every count applies the same access rules as its module, so the dashboard never reveals a record the user cannot open. |
| M12-R2 | Votes awaiting the user count only resolutions they are eligible for and have not yet voted on. |
| M12-R3 | Unread papers count published papers for meetings not yet ended that the user has not opened. |
| M12-R4 | The dashboard loads in one request and must meet the 3-second page load target in document 1. |

**Data entities.** The Dashboard stores no data of its own; it reads from modules M03 to M11.

**Requirements served**

| Requirement | Source |
| --- | --- |
| Directors receive timely information | ISO 37000:2021 |
| Performance: pages load in under 3 seconds for 95% of requests | Document 1 success criteria |
| Accessible landing page | WCAG 2.2 level AA |

## Open decisions

Four business decisions remain open; each must be made by its owner before the Phase 1 design gate so that the modules can be configured.

| No. | Decision | Affects | Owner |
| --- | --- | --- | --- |
| D1 | The capital or solvency measure, regulatory minimum and key risk indicators each entity reports to the IRA or CMA | M07 | Head of Risk and Compliance |
| D2 | Retention period for each record type (document 1 assumption 4) | M04, M10 | Group Legal |
| D3 | Whether each company's articles of association allow electronic votes and circular resolutions, and the thresholds that apply (document 1 assumption 5) | M06 | Group Legal |
| D4 | How long an item may wait for a checker before it is escalated (proposed 5 working days, rule MC-R8) | Maker-checker rules | Group Company Secretary |

**Approval of this document.** Sign-off by the roles in the Approvals table under Document control sets these module definitions and business rules as the requirements baseline; changes follow the change control in document 1.

## Glossary and sources

| Term | Meaning |
| --- | --- |
| Board pack | The full set of agenda and papers issued to members before a meeting |
| Circular resolution | A written resolution passed by directors without a meeting |
| CPD | Continuing professional development |
| Hash chain | A sequence of records in which each stores a fingerprint of the one before, so a change anywhere is detectable |
| KRI | Key risk indicator |
| Legal hold | A block on archiving or disposing of a record because it may be needed for a dispute or investigation |
| Maker-checker | A control in which one person prepares an action and a different person approves it before it takes effect; also called four-eyes |
| MFA | Multi-factor authentication: password plus a time-based code from an authenticator app |
| Quorum | The minimum share of voting members who must be present for a meeting to make decisions |
| RAG | Red, amber, green status |
| Recusal | A conflicted director withdrawing from an item; the portal hides its papers and removes their vote |
| SHA-256 | A cryptographic fingerprint used to show a file or record has not changed |
| Voting member | A current board member with a voting right, other than the secretary and standing invitees |

**Sources consulted**

- Board Portal — Project Scope and Objectives (document 1, version 0.1)
- Laws, regulations and standards as listed in document 1, Regulatory, legal and standards alignment

ISO standards are cited by number and year; the group's licensed copies are the reference text.
