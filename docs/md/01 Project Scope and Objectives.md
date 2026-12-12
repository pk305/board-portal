# Board Portal — Project Scope and Objectives

Acentria Group · Document 1 of 6 · Dec 11, 2026 · @Ken

## Document control

This is a controlled document under the group's document management procedure (ISO 9001:2015 clause 7.5, ISO/IEC 27001:2022 clause 7.5). Printed copies are uncontrolled.

| Field | Value |
| --- | --- |
| Title | Board Portal — Project Scope and Objectives |
| Version | 0.1 |
| Classification | Internal |
| Document owner | Group Company Secretary |
| Prepared by | Kennedy Mwanzi Peter, Software Developer |
| Review cycle | At each phase gate, and at least annually after go-live |
| Structure based on | ISO 21502:2020 (project management guidance), ISO/IEC/IEEE 29148:2018 (requirements engineering), ISO/IEC/IEEE 15289:2019 (life-cycle information items) |

**Approvals**

| Role | Responsibility |
| --- | --- |
| Project Sponsor (Group CEO) | Approves scope and objectives |
| Group Company Secretary | Business owner, accepts requirements |
| Head of ICT | Technical feasibility and architecture fit |
| Head of Risk and Compliance | Regulatory and risk alignment |
| Data Protection Officer | Data Protection Act 2019 compliance |
| Information Security Officer | ISO/IEC 27001 control alignment |

**Revision history**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 11 December 2026 | Board Portal project team | First draft for stakeholder review |

**Document set.** This is document 1 of 6: (1) Project Scope and Objectives, (2) Project Modules, (3) System Workflow, (4) System Architecture, (5) Technology Stack, (6) Implementation Plan.

**Distribution.** Project Steering Committee, Group Executive Committee, Group ICT, Risk and Compliance, Internal Audit.

## Executive summary

Acentria Group will build a secure, web-based Board Portal that moves every board and committee of the group's five companies, in insurance broking, reinsurance broking, actuarial services, investments and technology, off email and printed packs onto one controlled platform.

The portal will let the company secretariat schedule meetings and publish board packs, let directors read and annotate papers, vote on resolutions and declare conflicts from any device, and give the board a live view of risk, capital adequacy, reinsurance and regulatory obligations. Every action is recorded in a tamper-evident audit trail.

The project is time-boxed to two months: go-live follows 8 weeks after the Steering Committee approves this baseline, and 90 days of hypercare follow go-live.

The solution is designed to meet the governance expectations of the Insurance Regulatory Authority (IRA) and the Capital Markets Authority (CMA), the Data Protection Act 2019 and the Companies Act 2015, and to align with ISO/IEC 27001 (information security), ISO 37000 (governance), ISO 31000 (risk), ISO 37301 (compliance) and ISO 15489 (records).

**Decision requested:** the Steering Committee is asked to approve the scope, objectives and success criteria in this document as the baseline for documents 2 to 6 and for the build.

## Background and business case

Board business across the group currently runs on email attachments, shared folders and printed packs, which cannot meet rising regulatory expectations on board oversight, information security and record keeping.

**Current situation**

- Board packs of 50 to 150 pages are compiled manually, emailed as attachments and often printed, with no control once they leave the secretariat.
- Each legal entity and committee keeps its own minutes, resolutions and registers, so a group-wide view of decisions and actions does not exist.
- Board papers, signed minutes and resolutions are kept in email inboxes, personal drives and paper files, and documents have been lost, leaving gaps in the board's records.
- Conflicts of interest, director training, fit-and-proper status and policy attestations are tracked in separate spreadsheets.
- Circular (written) resolutions are signed on paper or by scanned email, which is slow and hard to evidence.
- There is no single audit trail showing who received, opened or forwarded confidential papers.

**Regulatory drivers**

- The IRA [Corporate Governance Guidelines for Insurance and Reinsurance Companies (2011)](https://policyvault.africa/wp-content/uploads/policy/KEN708.pdf) set the board's responsibilities and committee structure. The IRA has published draft [Insurance (Corporate Governance) Guidelines, 2025](https://bowmanslaw.com/insights/kenya-proposed-regulatory-changes-to-insurance-sector/) to replace them, with a six-month transition after gazettement.
- Draft [Insurance (Risk Management and Control Functions) Guidelines 2025](https://globaltaxnews.ey.com/news/2026-0409) would require four independent control functions (risk, compliance, actuarial, internal audit) that report to the board.
- An IRA [cybersecurity directive of July 2024](https://www.standardmedia.co.ke/business/article/2001535319/insurers-caught-flat-footed-as-cyber-breach-clock-ticks) requires insurers and reinsurers to adopt board-approved cybersecurity policies.
- The [Data Protection Act 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf) and its 2021 regulations govern directors' and staff personal data held in the portal, including transfers outside Kenya.

**Business case**

| Benefit area | Today | With the Board Portal |
| --- | --- | --- |
| Pack preparation | Manual compilation, printing and courier | Upload once, publish to all members in one step |
| Confidentiality | Attachments can be forwarded freely | Per-user watermark, view-only papers, links expire in 2 minutes |
| Decisions | Paper or scanned signatures | E-voting and circular resolutions with verifiable receipts |
| Oversight | Separate reports per entity | One dashboard for risk, capital, reinsurance and compliance |
| Evidence | Scattered emails and files | Hash-chained audit trail and controlled records retention |

## Purpose

The Board Portal exists to give Acentria Group's directors and company secretariat one secure, auditable place to prepare, conduct, decide on and evidence board and committee business.

It serves three purposes:

1. **Effective governance.** Directors receive complete, timely information and can deliberate and decide efficiently, in line with ISO 37000 and the IRA governance guidelines.
2. **Protection of board information.** Strictly confidential papers and decisions are protected end to end, in line with ISO/IEC 27001 and the Data Protection Act 2019.
3. **Demonstrable compliance.** Every meeting, paper, vote, declaration and attestation leaves a reliable record that the board, auditors and regulators can rely on.

## Objectives

The project has eight objectives, each specific, measurable and due within the two months of the project. Months are counted from the Steering Committee's approval of this baseline: Month 1 is weeks 1 to 4 and Month 2 is weeks 5 to 8, ending with go-live (G) at the end of week 8. The dated plan is in document 6, Implementation Plan.

| No. | Objective | Measure | Target | By |
| --- | --- | --- | --- | --- |
| O1 | Move all board and committee meetings of the group onto the portal | Boards and committees set up with their members, and their next meeting scheduled on the portal | 100% | Month 2 |
| O2 | Issue board packs on time | Boards whose next pack is published on the portal at least 7 days before the meeting | 100% of boards meeting after go-live | Month 2 |
| O3 | Eliminate uncontrolled distribution of papers | Board papers emailed as attachments or printed by the secretariat from go-live | 0 | Month 2 |
| O4 | Digitise decision making | Resolution types (in meeting, electronic and circular) passed end to end in user acceptance testing, with Legal's review of the articles complete | 100% | Month 2 |
| O5 | Secure every account | Active users with multi-factor authentication | 100% | Month 2, at go-live |
| O6 | Track actions and obligations | Open board action items and regulatory filings loaded into the portal with owner and due date | 100% | Month 2 |
| O7 | Evidence compliance | Current conflict declarations and policy attestations captured in the portal | 100% of directors | Month 2 |
| O8 | Meet security and privacy obligations | Critical or high findings open from the pre-go-live penetration test and Data Protection Impact Assessment | 0 | Month 2, before go-live |

## Expected outcomes and benefits

When the objectives are met, the group expects better-informed and faster board decisions, lower governance risk and cost, and evidence of compliance that is available on demand.

| Outcome | Benefit to | How it will be measured |
| --- | --- | --- |
| Directors prepare from complete, current papers on any device | Board, committees | Director survey score on pack quality and access at least 4 of 5 |
| Secretariat effort per meeting falls | Company secretariat | Hours to prepare and issue a pack, measured before and 6 months after go-live |
| Printing and courier of board packs stops | Finance | Printing and courier spend on board business, KES per year |
| Confidential papers stay under control | Board, Risk | Number of leakage incidents involving board papers; full access log for every paper |
| Decisions and actions are traceable across the group | Board, Internal Audit | Every resolution and action linked to a meeting, owner and outcome |
| Regulatory deadlines are not missed | Compliance, Board | Overdue IRA and other regulatory filings per quarter |
| Audits and regulator inspections are faster | Compliance, Internal Audit | Time to produce governance evidence on request, target under 1 working day |
| Board effectiveness is reviewed every year | Board, Nominations Committee | Annual evaluation completed with at least 80% response rate |

Baselines for secretariat hours and printing spend will be measured during Phase 1 so that benefits can be verified after go-live.

## Overall functionality

The portal delivers ten capability areas, detailed module by module in document 2, Project Modules.

| Capability area | What users can do |
| --- | --- |
| Secure access | Sign in with email, password and an authenticator code; account lockout; automatic sign-out after 30 idle minutes; role-based access |
| Group structure and boards | Maintain legal entities, licences, boards and committees, memberships, terms and director independence |
| Meetings | Schedule meetings, build agendas, invite members, collect RSVPs and apologies, record attendance and quorum, export to calendar |
| Board packs and documents | Upload papers, publish the pack, read in a secure viewer with personal watermark, annotate privately or share, keep versions and retention dates |
| Minutes and actions | Draft minutes, route to the chair, circulate, approve and lock; assign and track action items to completion |
| Resolutions and e-voting | Propose resolutions, vote in meeting, electronically or by circular resolution, with thresholds, recusal and vote receipts |
| Risk and capital oversight | View the risk register and heat map, key risk indicators, capital adequacy trend and the reinsurance programme |
| Compliance | Track regulatory filings, policies and attestations, conflicts of interest, gifts and hospitality, director training and fit-and-proper status |
| Board evaluation | Run annual board, committee, chair and peer evaluations, anonymously where required |
| Audit and notifications | Record every action in a tamper-evident audit trail; notify users in the portal and by email without confidential content |

The sign-in screen and visual identity follow the Acentria Group brand: black brand panel, red-and-white logo and Aptos typeface.

## Scope

The project covers the design, build, testing, deployment and handover of the Board Portal for every board and committee of Acentria Group and its subsidiaries; anything not listed as in scope needs a change request approved by the Steering Committee.

**In scope**

- All ten capability areas listed under Overall functionality.
- Web application usable on desktop, tablet and mobile browsers.
- Backend API (Django with GraphQL), web front end (Next.js), database, encrypted document storage and background jobs.
- Integration with corporate email (SMTP) for notifications and with calendar clients through iCalendar files.
- Migration of the current year's board and committee papers, minutes and resolutions, and the active registers (conflicts, policies, regulatory calendar).
- Security controls: multi-factor authentication, encryption, audit trail, penetration test, Data Protection Impact Assessment.
- Test, staging and production environments, CI/CD pipeline, monitoring and backups.
- User training for directors, secretariat and administrators; user guides; administrator and support runbooks.
- 90 days of post-go-live hypercare.

**Delivery timeline**

The build runs for 8 weeks in three phases, each closed by a gate decision.

| Phase | Weeks | Main outputs | Gate |
| --- | --- | --- | --- |
| Phase 1: Mobilise and design | 1 to 2 | Requirements, architecture and hosting decision approved; baselines measured; board data and legacy records collected; penetration test booked | Design approved by the Design Authority |
| Phase 2: Build | 3 to 6 | All ten capability areas built in two two-week sprints; migration rehearsed; DPIA drafted; system tested | Feature complete |
| Phase 3: Test, migrate and go live | 7 to 8 | Penetration test and retest, user acceptance testing, data migration, training and MFA enrolment, production cutover | Go/no-go by the Steering Committee, then go-live (G) |

**Out of scope (this release)**

- Native iOS and Android apps (the responsive web app is used instead).
- Integration with core insurance, claims, finance or HR systems; risk and capital figures are entered or uploaded by Risk and Finance.
- Shareholder and AGM voting by members of the public.
- Qualified electronic signatures from a licensed certification service provider; e-voting receipts and approvals are recorded in the portal, and any document that legally needs a wet-ink or certified signature continues to follow the current process.
- Migration of records older than the current financial year (archived separately).
- Video conferencing; meetings link to the group's existing Microsoft Teams or Zoom service.

Candidate items for a later release are tracked in the product backlog: native mobile apps, single sign-on with Microsoft Entra ID, certified digital signatures, and data feeds from the finance and actuarial systems.

## Stakeholders and users

Seven user roles will use the portal, and each is granted only the access its duties need (ISO/IEC 27001 control A.5.15, access control).

| Role | Who | Main use of the portal | Access level |
| --- | --- | --- | --- |
| System administrator | Group ICT | Configure the platform, manage accounts and security settings | Full technical administration, no automatic access to papers outside their boards |
| Company secretary | Group and subsidiary company secretaries | Schedule meetings, publish packs, write minutes, run votes, keep registers | Manage all boards they serve |
| Chair | Chairs of boards and committees | Approve agendas and minutes, oversee votes and evaluations | Manage their own board or committee |
| Director | Executive and non-executive directors, committee members | Read and annotate papers, vote, declare conflicts, attest policies | Read and act on boards where they hold a current seat |
| Executive | Group CEO, CFO, Chief Risk Officer, presenters | Upload papers and reports; maintain risk, capital and reinsurance data | Contribute to assigned items |
| Auditor | Internal audit; external auditors on request | Review audit trail, minutes, resolutions and registers | Read-only, plus audit trail |
| Observer | Invitees or regulator observers when approved | View specific meetings and papers | Read-only, per meeting |

**Other stakeholders**

| Stakeholder | Interest |
| --- | --- |
| Project Sponsor (Group CEO) | Benefits realisation, budget, strategic fit |
| Steering Committee | Scope, timeline, risk and phase-gate decisions |
| Risk and Compliance | Regulatory alignment, risk data, compliance registers |
| Data Protection Officer | Lawful processing of personal data, DPIA, ODPC registration |
| Information Security | Security architecture, testing, incident response |
| Insurance Regulatory Authority (Kenya) | Licenses and supervises the insurance and reinsurance brokers; board governance and records available for inspection (indirect stakeholder) |
| Capital Markets Authority (Kenya) | Licenses investment advisers and fund managers; relevant to Acentria Investments Limited (indirect stakeholder) |
| Office of the Data Protection Commissioner | Registration of group companies as data controllers and processors; breach notification (indirect stakeholder) |
| Insurance Regulatory Authority of Uganda | Annual accreditation of the reinsurance broker as a foreign reinsurance broker (indirect stakeholder) |

## Regulatory, legal and standards alignment

The portal must satisfy Kenyan law and the requirements of the group's regulators (IRA, CMA and ODPC) first, and is designed against the ISO standards below so that controls can be audited and, where the group chooses, certified.

**Law and regulation**

| Instrument | What it requires of the portal |
| --- | --- |
| [Insurance Act (Cap. 487)](https://ira.go.ke/assets/file/insurance-act-updated-2023.pdf) | Supports board oversight of the group's IRA-licensed insurance and reinsurance brokers, including annual licence renewal and regulatory return tracking |
| [IRA Corporate Governance Guidelines for Insurance and Reinsurance Companies (2011)](https://policyvault.africa/wp-content/uploads/policy/KEN708.pdf) | Board and committee structures, charters, minutes, conflicts of interest, board evaluation and director development; written for insurers and reinsurers and used as the governance benchmark for the broking companies |
| Draft [Insurance (Corporate Governance) Guidelines, 2025](https://bowmanslaw.com/insights/kenya-proposed-regulatory-changes-to-insurance-sector/) and [Insurance (Risk Management and Control Functions) Guidelines 2025](https://globaltaxnews.ey.com/news/2026-0409) | Configurable director independence criteria and reporting lines for risk, compliance, actuarial and internal audit; adopt when gazetted |
| [IRA cybersecurity directive, July 2024](https://www.standardmedia.co.ke/business/article/2001535319/insurers-caught-flat-footed-as-cyber-breach-clock-ticks) | Board approval of cybersecurity policy recorded through the policy register and resolutions |
| [Data Protection Act, 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf) and [Data Protection (General) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf) | Lawful basis, minimal personal data, data subject rights, security safeguards, breach notification, DPIA for high-risk processing |
| [Data Protection (Registration of Data Controllers and Data Processors) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf) | Group entities and any hosting provider registered with the ODPC as controller or processor |
| [ODPC Guidance Note on Cross-border Data Transfers (2026)](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Cross-border-Data-Transfers.pdf) | Processing in a cloud with servers outside Kenya counts as a cross-border transfer, so hosting location and safeguards are decided in document 4 |
| [Capital Markets Act (Cap. 485A)](https://new.kenyalaw.org/akn/ke/act/1989/17/eng@2025-12-11) | Licence and regulatory return tracking for Acentria Investments Limited where it acts as investment adviser or fund manager |
| [IRA Uganda list of accredited foreign reinsurance brokers](https://ira.go.ug/wp-content/uploads/2026/07/LIST-OF-ACCREDITED-COMPANIES-2026-As-at-23RD-JUNE-2026-1.pdf) | Annual accreditation of the reinsurance broker tracked in the licence register |
| Companies Act, 2015 | Records of directors' meetings and resolutions kept and retrievable; retention periods confirmed with Legal |
| Computer Misuse and Cybercrimes Act, 2018 | Unauthorised access is prevented, detected and logged for evidence |
| Kenya Information and Communications Act and Evidence Act | Electronic records and audit logs kept in a form that can be relied on as evidence |

**International standards**

| Standard | Applied to |
| --- | --- |
| ISO/IEC 27001:2022 and ISO/IEC 27002:2022 | Information security controls: access, authentication, cryptography, logging, secure development |
| ISO/IEC 27701:2019 | Privacy information management, aligned to the Data Protection Act |
| ISO 37000:2021 | Governance of organisations: board roles, decision making, accountability |
| ISO 31000:2018 | Risk register, risk appetite and treatment |
| ISO 37301:2021 | Compliance obligations, policies and attestations |
| ISO 15489-1:2016 | Records management: versions, retention, legal hold, disposal |
| ISO 22301:2019 | Business continuity: backups, recovery objectives, disaster recovery |
| ISO 9001:2015 (clause 7.5) | Control of documented information, including this document set |
| ISO 21502:2020 and ISO/IEC/IEEE 29148:2018 | Project management and requirements practice for this project |
| ISO 8601, ISO 4217, ISO 3166-1 | Dates and times, currency (KES), country codes |
| ISO/IEC 40500 (WCAG) | Accessibility of the web interface |

The draft IRA 2025 guidelines were not yet in force at the time of writing; their status must be rechecked at each phase gate.

## Assumptions, constraints and dependencies

The plan rests on the assumptions below; if any proves false, the Project Manager raises it with the Steering Committee within 5 working days.

**Assumptions**

1. Each director has a smartphone for authenticator codes and a supported browser (current Chrome, Edge, Safari or Firefox).
2. The company secretariat nominates one administrator per legal entity and supplies board, committee and membership data before Phase 2 testing.
3. Risk, Finance and Actuarial provide risk register, capital adequacy and reinsurance data in an agreed template each quarter.
4. Legal confirms retention periods for each record type before the records module is configured.
5. Directors accept electronic voting and circular resolutions under each company's articles of association; Legal confirms or recommends amendments.

**Constraints**

1. The solution follows the group's established development guidelines and architecture (document 4) and the technology stack in document 5.
2. Personal data hosting must satisfy the Data Protection Act and the ODPC cross-border guidance; preference is hosting in Kenya or in a region with adequate safeguards.
3. Board papers must never be sent by email from the portal; notifications carry no confidential content.
4. The timeline is fixed at 8 weeks to go-live and the budget at the level approved by the Steering Committee in document 6; scope that cannot be delivered within the timeline moves to a later release through change control instead of extending the date.

**Dependencies**

| Dependency | Owner | Needed by |
| --- | --- | --- |
| Hosting environment and network approvals | Group ICT | Start of Phase 2 (week 3) |
| Corporate SMTP relay and sender domain | Group ICT | Start of Phase 2 (week 3) |
| ODPC registration status and DPIA sign-off | Data Protection Officer | Week 7, before the go/no-go decision |
| Penetration test by an independent firm | Information Security | Booked by week 2; run and retested in week 7 |
| Director availability for training | Company Secretary | Weeks 7 and 8 |

## High-level risks

The top project risks are rated on the ISO 31000 five-point scale used in the group risk register (likelihood × impact, 25 maximum); the full risk log is kept in document 6.

| No. | Risk | L | I | Score | Treatment | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | Confidential board papers are exposed through a security weakness | 2 | 5 | 10 | MFA, encryption, watermarking, independent penetration test before go-live | Information Security |
| R2 | Hosting or data transfer does not meet Data Protection Act requirements | 2 | 5 | 10 | Decide hosting in document 4, complete DPIA, transfer safeguards, ODPC registration | Data Protection Officer |
| R3 | Directors do not adopt the portal and keep asking for printed packs | 3 | 4 | 12 | Simple design, one-to-one onboarding, chair sponsorship, printing withdrawn after a set date | Company Secretary |
| R4 | Board, membership or legacy data is incomplete at migration | 3 | 3 | 9 | Data templates, early data collection, migration rehearsal | Company Secretary |
| R5 | New IRA guidelines change governance requirements during the build | 3 | 3 | 9 | Configurable rules, regulatory check at each phase gate, change control | Head of Risk and Compliance |
| R6 | Electronic votes or circular resolutions are challenged as invalid | 2 | 4 | 8 | Legal review of articles and procedures before use, vote receipts and audit trail | Group Legal |
| R7 | The single developer leaves or is unavailable | 2 | 5 | 10 | Documented code in the group's repository, handover runbooks, a named standby developer | Head of ICT |
| R8 | The full scope does not fit the two-month timeline | 3 | 4 | 12 | Requirements prioritised in Phase 1, dependencies secured by week 3, weekly progress against plan, lower-priority items moved to a later release through change control | Project Manager |

## Success criteria and acceptance

The project is accepted for go-live only when every criterion below is met and signed off by its approver; benefits are then reviewed against the objectives 6 months after go-live.

| Criterion | Evidence | Approver |
| --- | --- | --- |
| All in-scope functions pass user acceptance testing | UAT report with no open critical or high defects | Company Secretary |
| Security testing passed | Independent penetration test report, critical and high findings closed and retested | Information Security Officer |
| Data protection obligations met | Signed DPIA, records of processing, ODPC registration confirmed, privacy notice published | Data Protection Officer |
| Performance | Pages load in under 3 seconds and board papers open in under 5 seconds for 95% of requests on a 10 Mbps link | Head of ICT |
| Availability and recovery | 99.5% monthly availability target; backup restore tested with recovery point of 24 hours or less and recovery time of 8 hours or less | Head of ICT |
| Accessibility | Core journeys meet WCAG 2.2 level AA | Head of ICT |
| Data migrated | Reconciliation report for papers, minutes, resolutions and registers signed off | Company Secretary |
| Users ready | All directors and secretaries trained; MFA enrolled for 100% of active users | Company Secretary |
| Operational handover | Runbooks, support model and service levels accepted by ICT operations | Head of ICT |

## Project governance and approval

The Project Sponsor owns the business case, the Steering Committee takes phase-gate decisions, and the Project Manager runs day-to-day delivery, following ISO 21502:2020.

| Body or role | Members | Responsibilities | Meets |
| --- | --- | --- | --- |
| Project Sponsor | Group CEO | Owns the business case and budget; final escalation point | Fortnightly, and at phase gates |
| Steering Committee | Sponsor (chair), Group Company Secretary, Head of ICT, Head of Risk and Compliance, CFO, Data Protection Officer | Approves scope, baselines and changes; decides at phase gates; reviews top risks | Fortnightly, and at phase gates |
| Business Owner | Group Company Secretary | Defines and prioritises requirements; accepts deliverables | Weekly with the project team |
| Project Manager | Appointed by Head of ICT | Plan, budget tracking, risk and issue log, status reporting | Weekly status, fortnightly report to Steering Committee |
| Design Authority | Head of ICT, Lead Architect, Information Security Officer | Confirms architecture, security and technology decisions comply with group guidelines | At each design milestone |
| Delivery team | Developer, tester, UI designer, business analyst | Build, test and document the solution in two-week sprints | Daily |

**Change control.** Any change to scope, timeline, budget or a success criterion is raised as a change request with its impact assessed by the Project Manager. The Steering Committee approves or rejects it, and approved changes update this document's version.

**Approval of this document.** Sign-off by the roles in the Approvals table under Document control sets this document as the scope baseline.

## Glossary and sources

| Term | Meaning |
| --- | --- |
| Board pack | The full set of agenda and papers issued to members before a meeting |
| Circular resolution | A written resolution passed by directors without a meeting |
| CAR | Capital adequacy ratio: available capital divided by risk-based required capital |
| CMA | Capital Markets Authority, Kenya |
| DPIA | Data Protection Impact Assessment under the Data Protection Act 2019 |
| E-voting | Electronic casting and recording of directors' votes in the portal |
| IRA | Insurance Regulatory Authority, Kenya |
| KRI | Key risk indicator |
| MFA | Multi-factor authentication: password plus a time-based code from an authenticator app |
| ODPC | Office of the Data Protection Commissioner, Kenya |
| ORSA | Own Risk and Solvency Assessment |
| Recusal | A conflicted director withdrawing from an item; the portal hides its papers and removes their vote |
| UAT | User acceptance testing |

**Sources consulted**

- Insurance Regulatory Authority, [Licensed insurance brokers 2025, as at 31 October 2025](https://ira.go.ke/lib.html?f=2025-licensed-brokers-as-at-31st-october-2025)
- Insurance Regulatory Authority, [Licensed reinsurance brokers 2025, as at 31 October 2025](https://ira.go.ke/lib.html?f=2025-licensed-re-insurance-brokers-as-at-31st-october-2025)
- Insurance Regulatory Authority of Uganda, [Accredited foreign reinsurance companies and brokers 2026](https://ira.go.ug/wp-content/uploads/2026/07/LIST-OF-ACCREDITED-COMPANIES-2026-As-at-23RD-JUNE-2026-1.pdf)
- ODPC, [Registered data handlers](https://www.odpc.go.ke/registered-data-handlers/index.html)
- Kenya Law, [Capital Markets Act (Cap. 485A)](https://new.kenyalaw.org/akn/ke/act/1989/17/eng@2025-12-11)
- Insurance Regulatory Authority, [Corporate Governance Guidelines for Insurance and Reinsurance Companies, June 2011](https://policyvault.africa/wp-content/uploads/policy/KEN708.pdf)
- Bowmans, [Kenya: proposed regulatory changes to the insurance sector](https://bowmanslaw.com/insights/kenya-proposed-regulatory-changes-to-insurance-sector/)
- EY Global Tax News, [Kenya's IRA issues draft regulations](https://globaltaxnews.ey.com/news/2026-0409), 11 February 2026
- The Standard, [Insurers caught flat-footed as cyber breach clock ticks](https://www.standardmedia.co.ke/business/article/2001535319/insurers-caught-flat-footed-as-cyber-breach-clock-ticks)
- Insurance Regulatory Authority, [Insurance Act (Cap. 487), updated 2023](https://ira.go.ke/assets/file/insurance-act-updated-2023.pdf)
- Republic of Kenya, [Data Protection Act, No. 24 of 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf)
- ODPC, [Data Protection (General) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf)
- ODPC, [Data Protection (Registration of Data Controllers and Data Processors) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf)
- ODPC, [Guidance Note on Cross-border Data Transfers](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Cross-border-Data-Transfers.pdf)

ISO standards are cited by number and year; the group's licensed copies are the reference text.
