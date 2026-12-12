# Board Portal — Implementation Plan

Acentria Group · Document 6 of 6 · 11 December 2026 · @Ken

## Document control

This is a controlled document under the group's document management procedure (ISO 9001:2015 clause 7.5, ISO/IEC 27001:2022 clause 7.5). Printed copies are uncontrolled.

| Field | Value |
| --- | --- |
| Title | Board Portal — Implementation Plan |
| Version | 0.1 |
| Classification | Internal |
| Document owner | Group Company Secretary |
| Prepared by | Kennedy Mwanzi Peter, Software Developer |
| Review cycle | Weekly during delivery, at each phase gate, and at the end of hypercare |
| Structure based on | ISO 21502:2020 (project management guidance), ISO/IEC/IEEE 15289:2019 (life-cycle information items), ISO 31000:2018 (risk management) |

**Approvals**

| Role | Responsibility |
| --- | --- |
| Project Sponsor (Group CEO) | Approves the plan, the budget and the go-live date |
| Group Company Secretary | Business owner, accepts the plan, prioritisation and readiness criteria |
| Chief Financial Officer | Budget and contingency |
| Head of ICT | Delivery resources, environments, cutover and operational handover |
| Head of Risk and Compliance | Risk log and regulatory checks at each gate |
| Data Protection Officer | DPIA, ODPC registration and hosting obligations before go-live |
| Information Security Officer | Penetration test, security acceptance and incident readiness |
| Group Legal | Articles of association review for e-voting and circular resolutions, and retention periods |

**Revision history**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 11 December 2026 | Board Portal project team | First draft for stakeholder review |

**Document set.** This is document 6 of 6: (1) Project Scope and Objectives, (2) Project Modules, (3) System Workflow, (4) System Architecture, (5) Technology Stack, (6) Implementation Plan.

**Distribution.** Project Steering Committee, Group Executive Committee, Group ICT, Risk and Compliance, Internal Audit.

## Executive summary

The Board Portal goes live at the end of week 8 after the Steering Committee approves the baseline, through three phases each closed by a gate, followed by 90 days of hypercare.

If the baseline is approved by 18 December 2026, the project mobilises on 4 January 2027, the portal goes live on 25 February 2027 and hypercare ends on 26 May 2027. If approval is later, every date moves by the same number of weeks.

| Phase | Weeks | Dates | Closed by |
| --- | --- | --- | --- |
| Phase 1: Mobilise and design | 1 to 2 | 4 to 15 January 2027 | G1 Design approved |
| Phase 2: Build, in two two-week sprints | 3 to 6 | 18 January to 12 February 2027 | G2 Feature complete |
| Phase 3: Test, migrate and go live | 7 to 8 | 15 to 26 February 2027 | G3 Go/no-go, then go-live on 25 February 2027 |
| Hypercare | 90 days | 25 February to 26 May 2027 | Handover to ICT operations |

This document also settles four items that document 1 left open:

- **Budget.** Cash costs with 15% contingency, plus internal team effort of 42 person-weeks to go-live; amounts are set from supplier quotes and confirmed at G1.
- **Legal review of the articles.** Group Legal reviews each company's articles of association in weeks 1 and 2. Where articles must be amended to allow electronic votes or circular resolutions, that needs a special resolution of the company's shareholders and may not fit the 8 weeks; the portal goes live with those features switched off for that company until the amendment is made.
- **Retention periods.** Group Legal confirms the retention period for each record type by G1. Until then the defaults in document 2 apply and no record can be disposed of.
- **Prioritisation.** Every requirement is ranked must, should or could; scope that does not fit the 8 weeks moves to a later release through change control, and the go-live date does not move.

**Decision requested:** the Steering Committee is asked to approve this plan, the indicative budget, the gate criteria and the prioritisation, and to note the risk log and the open decisions with their owners.

## Planning basis

The plan rests on a fixed timeline, a dedicated team and the assumptions below; the Project Manager reports any assumption that proves false to the Steering Committee within 5 working days (document 1).

**Calendar**

| Item | Planning assumption |
| --- | --- |
| Baseline approval | Documents 1 to 6 approved by the Steering Committee by 18 December 2026 |
| Mobilisation | Monday 4 January 2027, after the year-end break |
| Working week | Monday to Friday; no Kenyan public holiday falls in weeks 1 to 8 |
| Go-live | Thursday 25 February 2027, end of week 8; Friday 26 February is kept for stabilisation |
| Hypercare | 25 February to 26 May 2027 (90 days) |
| Benefits review | August 2027, 6 months after go-live (document 1) |

**Week calendar**

| Week | Dates | Phase |
| --- | --- | --- |
| 1 | 4 to 8 January 2027 | Phase 1 |
| 2 | 11 to 15 January 2027 | Phase 1, ends with G1 |
| 3 | 18 to 22 January 2027 | Phase 2, sprint 1 |
| 4 | 25 to 29 January 2027 | Phase 2, sprint 1 |
| 5 | 1 to 5 February 2027 | Phase 2, sprint 2 |
| 6 | 8 to 12 February 2027 | Phase 2, sprint 2, ends with G2 |
| 7 | 15 to 19 February 2027 | Phase 3 |
| 8 | 22 to 26 February 2027 | Phase 3, G3 and go-live |

**Delivery team**

| Role | Allocation | Weeks | Person-weeks |
| --- | --- | --- | --- |
| Project Manager | Half time | 1 to 8 | 4 |
| Business analyst | Full time | 1 to 8 | 8 |
| UI designer (developer) | Full time | 1 to 4 | 4 |
| Developer | Full time | 1 to 8 | 8 |
| Tester (developer) | Full time | 3 to 8 | 6 |
| DevOps engineer (developer) | Half time | 1 to 8 | 4 |
| Information security analyst (developer) | Half time | 5 to 8 | 2 |
| Data migration support (company secretariat) | Full time | 3 to 8 | 6 |
| **Total** | | | **42** |

Hypercare is staffed separately: the developer full time and one support analyst half time for the 13 weeks of hypercare (19.5 person-weeks).

## Phases and gates

Each phase ends with a gate at which the Steering Committee, or the body named, decides from the evidence below whether the project moves on.

```mermaid
flowchart LR
  B(["Baseline approved"]) --> P1["Phase 1<br/>Mobilise and design<br/>weeks 1 to 2"]
  P1 --> G1(["G1 Design<br/>approved"])
  G1 --> P2["Phase 2<br/>Build, two sprints<br/>weeks 3 to 6"]
  P2 --> G2(["G2 Feature<br/>complete"])
  G2 --> P3["Phase 3<br/>Test, migrate, go live<br/>weeks 7 to 8"]
  P3 --> G3(["G3 Go/no-go"])
  G3 --> L["Go-live and<br/>90-day hypercare"]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class G1,G2,G3 control
```

**Phase 1: Mobilise and design (weeks 1 to 2)**

| Activity | Owner |
| --- | --- |
| Mobilise the team, confirm the plan, open the risk, issue and decision logs | Project Manager |
| Confirm requirements and rank each one must, should or could | Business analyst with the Group Company Secretary |
| Approve the architecture, hosting provider and data processing agreement (document 4) | Design Authority, Data Protection Officer |
| Review each company's articles of association for e-voting and circular resolutions | Group Legal |
| Confirm the retention period for each record type | Group Legal |
| Measure baselines: secretariat hours per pack, printing and courier spend | Group Company Secretary |
| Collect board, committee, membership and legacy record data in the agreed templates | Company secretaries |
| Book the independent penetration test for week 7 | Information Security Officer |
| Start the DPIA and confirm ODPC registration status | Data Protection Officer |

**Phase 2: Build (weeks 3 to 6)**

| Activity | Owner |
| --- | --- |
| Sprint 1 (weeks 3 to 4): accounts and security, group structure and boards, meetings, board packs and documents, audit trail, notifications | Developer |
| Sprint 2 (weeks 5 to 6): minutes and actions, resolutions and e-voting, risk and capital, compliance, board evaluation, dashboard | Developer |
| Provision staging and production in the Kenyan data centre, with backups and monitoring | DevOps engineer |
| System testing of each module and automated tests of business rules | Tester |
| Security review of each sprint and dependency audits on every build | Information security analyst |
| Build the migration templates and rehearse migration in staging | Business analyst, company secretariat |
| Draft the DPIA, record of processing and privacy notice | Data Protection Officer |
| Write user guides, administrator runbooks and training material | Business analyst |

**Phase 3: Test, migrate and go live (weeks 7 to 8)**

| Activity | Owner |
| --- | --- |
| Independent penetration test, fixes and retest | Information Security Officer |
| User acceptance testing | Group Company Secretary |
| Performance, accessibility and backup restore tests | Tester, DevOps engineer |
| Sign the DPIA | Data Protection Officer |
| Train users and enrol every user in MFA | Company secretaries, business analyst |
| Final data migration and reconciliation | Company secretariat |
| Go/no-go decision, production cutover and go-live | Steering Committee, Head of ICT |

**Gate criteria**

| Gate | When | Decided by | Criteria |
| --- | --- | --- | --- |
| G1 Design approved | End of week 2, 15 January 2027 | Design Authority, reported to the Steering Committee | Requirements ranked and signed off; architecture and hosting approved; provider contract and data processing agreement agreed or in signature; articles review and retention periods confirmed, or a dated plan for each; penetration test booked; budget confirmed from quotes |
| G2 Feature complete | End of week 6, 12 February 2027 | Steering Committee | All must and agreed should requirements built and system tested; no open critical defects; migration rehearsed with a reconciliation report; DPIA drafted; staging ready for UAT and penetration test; training material ready |
| G3 Go/no-go | Week 8, 23 February 2027 | Steering Committee | Every success criterion in document 1 met: UAT passed with no open critical or high defects; penetration test critical and high findings closed and retested; DPIA signed and ODPC registration confirmed; performance, accessibility and restore tests passed; migration reconciled; users trained and MFA enrolled; runbooks and support model accepted |

At each gate the Head of Risk and Compliance also rechecks the status of the draft IRA 2025 guidelines (document 1, risk R5). As at 11 December 2026 the draft Insurance (Corporate Governance) Guidelines, 2025 had completed public participation but no gazettement had been found.

**Change control.** A gate may pass with conditions only if each condition has an owner and a date before the next gate. Anything that would move the go-live date, the budget or a success criterion goes to the Steering Committee as a change request (document 1).

## Timeline

The Gantt chart shows the 8 weeks from mobilisation to go-live; critical-path tasks are outlined in red and gates are shown as diamonds.

```mermaid
%%{init: {"gantt": {"useWidth": 760, "barHeight": 18, "barGap": 5, "topPadding": 40, "leftPadding": 75, "rightPadding": 20, "fontSize": 12, "sectionFontSize": 12, "numberSectionStyles": 2}, "themeVariables": {"taskBkgColor": "#FFFFFF", "taskBorderColor": "#1A1A1A", "taskTextColor": "#1A1A1A", "taskTextDarkColor": "#1A1A1A", "taskTextOutsideColor": "#1A1A1A", "taskTextLightColor": "#1A1A1A", "critBkgColor": "#F6CDD4", "critBorderColor": "#D11F3E", "doneTaskBkgColor": "#E5E5E5", "sectionBkgColor": "#F6F6F6", "altSectionBkgColor": "#FFFFFF", "sectionBkgColor2": "#F6F6F6", "gridColor": "#E5E5E5", "todayLineColor": "transparent"}}}%%
gantt
  dateFormat YYYY-MM-DD
  axisFormat %d %b
  tickInterval 1week
  section Phase 1
  Mobilise team and plan                 :a1, 2027-01-04, 3d
  Requirements and prioritisation        :a2, 2027-01-04, 12d
  Architecture, hosting, agreement       :crit, a3, 2027-01-04, 12d
  Legal review of articles, retention    :crit, a4, 2027-01-04, 12d
  Board and legacy data collected        :a5, 2027-01-06, 17d
  Penetration test booked                :a6, 2027-01-11, 5d
  G1 Design approved                     :milestone, g1, 2027-01-15, 0d
  section Phase 2
  Sprint 1                               :crit, b1, 2027-01-18, 12d
  Sprint 2                               :crit, b2, 2027-02-01, 12d
  Environments, backups, monitoring      :b3, 2027-01-18, 19d
  System and security testing            :b4, 2027-01-25, 19d
  DPIA drafted                           :b5, 2027-01-25, 12d
  Migration rehearsal                    :b6, 2027-02-08, 5d
  G2 Feature complete                    :milestone, g2, 2027-02-12, 0d
  section Phase 3
  Penetration test and retest            :crit, c1, 2027-02-15, 5d
  User acceptance testing                :crit, c2, 2027-02-15, 8d
  DPIA signed                            :milestone, c3, 2027-02-19, 0d
  Training and MFA enrolment             :c4, 2027-02-15, 11d
  Final migration, reconciliation        :c5, 2027-02-22, 2d
  G3 Go/no-go                            :milestone, g3, 2027-02-23, 0d
  Production cutover                     :crit, c6, 2027-02-24, 1d
  Go-live                                :milestone, gl, 2027-02-25, 0d
```

**Milestones**

| Milestone | Date | Evidence |
| --- | --- | --- |
| Baseline approved | By 18 December 2026 | Steering Committee minute approving documents 1 to 6 |
| Project mobilised | 4 January 2027 | Kick-off held; logs opened |
| Articles review and retention periods confirmed | 15 January 2027 | Group Legal memo per company |
| G1 Design approved | 15 January 2027 | Design Authority record |
| Hosting ready for build | 22 January 2027 | Staging available in the Kenyan data centre |
| Sprint 1 review | 29 January 2027 | Demonstration to the business owner |
| G2 Feature complete | 12 February 2027 | Test summary and migration reconciliation |
| DPIA signed | 19 February 2027 | Signed DPIA |
| Penetration test retest passed | 19 February 2027 | Retest letter |
| UAT signed off | 22 February 2027 | UAT report |
| G3 Go/no-go | 23 February 2027 | Steering Committee decision |
| Go-live | 25 February 2027 | Production smoke test passed |
| End of hypercare | 26 May 2027 | Hypercare closure report and handover |
| Benefits review | August 2027 | Report against document 1 objectives |

## Deliverables

Each deliverable has an owner and an approver; a deliverable is complete only when the approver accepts it.

| No. | Deliverable | Phase | Owner | Approver |
| --- | --- | --- | --- | --- |
| DL1 | Project documents 1 to 6, approved | Before week 1 | Project Manager | Steering Committee |
| DL2 | Prioritised requirements (must, should, could) | 1 | Business analyst | Group Company Secretary |
| DL3 | Hosting contract and data processing agreement | 1 | Head of ICT | Data Protection Officer |
| DL4 | Legal memo on articles of association, per company | 1 | Group Legal | Group Company Secretary |
| DL5 | Confirmed retention schedule | 1 | Group Legal | Group Company Secretary |
| DL6 | Benefit baselines (hours per pack, printing spend) | 1 | Group Company Secretary | Project Sponsor |
| DL7 | Working portal in staging, all must requirements | 2 | Developer | Group Company Secretary |
| DL8 | Test environments, CI pipeline, backups and monitoring | 2 | DevOps engineer | Head of ICT |
| DL9 | Migration templates and rehearsal reconciliation | 2 | Business analyst | Group Company Secretary |
| DL10 | DPIA, record of processing and privacy notice | 2 to 3 | Data Protection Officer | Data Protection Officer |
| DL11 | Penetration test report and retest letter | 3 | Information Security Officer | Information Security Officer |
| DL12 | UAT report | 3 | Tester | Group Company Secretary |
| DL13 | Performance, accessibility and restore test reports | 3 | Tester, DevOps engineer | Head of ICT |
| DL14 | User guides, quick-start guide and training records | 2 to 3 | Business analyst | Group Company Secretary |
| DL15 | Administrator and support runbooks, support model | 2 to 3 | DevOps engineer | Head of ICT |
| DL16 | Final migration reconciliation report | 3 | Company secretariat | Group Company Secretary |
| DL17 | Production portal live | 3 | Head of ICT | Steering Committee |
| DL18 | Hypercare closure report | Hypercare | Project Manager | Steering Committee |

## Scope prioritisation

Every requirement is ranked must, should or could, so that if time runs short the lowest-ranked work moves to a later release and the go-live date holds.

| Rank | Meaning | If it does not fit |
| --- | --- | --- |
| Must | Needed to meet a document 1 objective or success criterion, or a legal or security requirement | Escalated to the Steering Committee at once; the go-live date holds and a must item can move only by change request |
| Should | Important and planned for this release, but go-live is possible without it | Moves to the first hypercare release by change request |
| Could | Valuable if capacity allows | Moves to the product backlog |
| Won't (this release) | Out of scope in document 1 | Product backlog |

**Ranking by module**

| Module | Must | Should | Could |
| --- | --- | --- | --- |
| M01 Accounts & Security | Sign-in, MFA for every user, lockout, idle sign-out, roles, sign out everywhere | Self-service profile changes | Sign-in history shown to the user |
| M02 Group Structure & Boards | Entities, licences, boards, committees, seats and terms | Independence criteria and term-expiry alerts | Organisation chart view |
| M03 Meetings | Schedule, agenda, invitations, attendance and quorum, calendar file | RSVP and apologies reminders | Meeting templates |
| M04 Board Packs & Documents | Upload, versions, publish pack, secure viewer with watermark, access log, retention date and legal hold | Private and shared annotations; pack approval by the chair (MC8) | Full-text search across packs |
| M05 Minutes & Actions | Draft, chair review, approve and lock minutes; action items with owner and due date | Overdue action reminders | Action progress reports |
| M06 Resolutions & E-voting | Votes in meetings; conflict declaration and recusal; vote receipts; electronic and circular resolutions, switched on per company once Group Legal confirms its articles allow them | Two-person opening and withdrawal of votes (MC9) | Resolution templates |
| M07 Risk & Capital | Risk register and heat map | Capital and KRI entry with second-person confirmation (MC13); client reinsurance placements register | Trend charts beyond four quarters |
| M08 Compliance | Regulatory filings and licence calendar with alerts; conflict declarations; policy attestations | Filing evidence check (MC10); training and fit-and-proper registers | Gifts and hospitality register (MC11) |
| M09 Board Evaluation | None for go-live | Annual board and committee evaluation | Peer and chair evaluations |
| M10 Audit Trail | Hash-chained audit trail, nightly check, auditor view | Audit trail export | Saved audit searches |
| M11 Notifications | In-portal and email notifications without confidential content | User notification preferences | Daily digest email |
| M12 Dashboard | Role-based landing page with meetings, actions and votes | Risk and compliance tiles | Personalised layout |

The business analyst confirms the detailed ranking of each requirement in document 2 during Phase 1, and the Group Company Secretary approves it at G1 (deliverable DL2).

## Legal prerequisites

Two legal confirmations from Group Legal are on the critical path: whether each company's articles allow electronic votes and circular resolutions, and the retention period for each record type.

**Articles of association and electronic decisions**

Under the Companies Act, 2015, how directors may take decisions, including by written or electronic means, is set by each company's articles of association. Articles based on the model articles in the Companies (General) Regulations, 2015 provide for directors' unanimous decisions in writing; articles adopted under the repealed Companies Act (Cap. 486), or bespoke articles, may not cover electronic voting or set different thresholds.

```mermaid
flowchart TD
  A["Group Legal reviews the articles<br/>of each company, weeks 1 to 2"] --> B{"Do the articles allow<br/>electronic votes and<br/>circular resolutions?"}
  B -- "Yes" --> C["Thresholds and rules configured;<br/>features switched on for that company"]
  B -- "No or unclear" --> D["Features stay switched off<br/>for that company at go-live"]
  D --> E["Board proposes amended articles"]
  E --> F(["Shareholders pass a special resolution"])
  F --> G["Amended articles filed with the Registrar"]
  G --> C
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class F control
```

| Item | Plan |
| --- | --- |
| Scope of the review | Articles of each of the five companies: whether directors may vote electronically and pass circular (written) resolutions, the thresholds, quorum for decisions outside meetings and how long a circular resolution may stay open (documents 2 and 3, decisions D3, WD1 and WD3) |
| Timing | Weeks 1 and 2; memo per company by G1 (deliverable DL4) |
| If amendment is needed | Amending articles needs a special resolution of the company's shareholders. Notice periods and shareholder availability mean this may not be completed within the 8 weeks |
| Effect on go-live | None on the date. Votes in meetings go live for every company. Electronic and circular resolutions are switched on only for companies whose articles allow them, and for the others once the amendment is in force |
| Effect on objective O4 | O4 is measured on the resolution types each company's articles allow at go-live; the remainder is tracked as a condition with a date |

**Retention periods**

| Item | Plan |
| --- | --- |
| What Legal confirms | The retention period for each record type: minutes, resolutions, board packs, financial statements, regulatory returns, actuarial reports, reinsurance contracts and other records (document 2, rule M04-R8 and decision D2) |
| Basis | Companies Act, 2015; Insurance Act (Cap. 487); Capital Markets Act (Cap. 485A); tax law; Data Protection Act, 2019, for personal data; ISO 15489-1:2016 |
| Timing | By G1, 15 January 2027 (deliverable DL5) |
| Until confirmed | The defaults in document 2 apply, and disposal is disabled: no record can be destroyed until Legal's schedule is configured and approved |

## Budget

The budget covers cash costs for the first 12 months with 15% contingency, plus 42 person-weeks of internal effort to go-live and 19.5 person-weeks in hypercare; amounts are set from supplier quotes and confirmed at G1.

**Cash costs (excluding VAT)**

| Item | Basis |
| --- | --- |
| Independent penetration test | Web application, API and external infrastructure, including one retest |
| External legal support | Specialist advice to Group Legal on articles and electronic decisions, if needed |
| Email relay, log platform and monitoring | Supporting services, 12 months (document 4, decisions AD3 and AD4) |
| Training | Materials, sessions and director onboarding |
| Docker Desktop subscription | Only if required by the group's size (document 5, decision TD1) |
| Contingency | 15% of the items above |

**Internal effort**

| Period | Person-weeks | Basis |
| --- | --- | --- |
| Delivery, weeks 1 to 8 | 42 | Delivery team table under Planning basis |
| Hypercare, 13 weeks | 19.5 | The developer full time, one support analyst half time |
| **Total** | **61.5** | Costed by Finance at internal rates |

**Budget rules**

| Rule | Requirement |
| --- | --- |
| Approval | The Steering Committee approves the budget at G1 from supplier quotes; the CFO confirms funding |
| Tracking | The Project Manager reports actual against budget fortnightly to the Steering Committee |
| Contingency | Released only by the Project Sponsor, with the reason recorded |
| Change | Any forecast overrun beyond contingency is a change request (document 1) |
| Running costs | From month 13, hosting, supporting services and support effort move to the ICT operating budget |

## Roles and responsibilities

The RACI matrix shows who is Responsible, Accountable, Consulted and Informed for each main activity; each activity has exactly one accountable role.

| Activity | Sponsor | SteerCo | Company Secretary | PM | Head of ICT | Delivery team | InfoSec | DPO | Legal | Risk and Compliance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Approve baseline and plan | A | R | C | R | C | I | C | C | C | C |
| Budget and contingency | A | R | I | R | C | I | I | I | I | I |
| Requirements and prioritisation | I | I | A | C | C | R | C | C | C | C |
| Architecture and hosting | I | I | C | I | A | R | C | C | I | I |
| Articles review for electronic decisions | I | I | C | I | I | I | I | I | A | C |
| Retention periods | I | I | C | I | I | I | I | C | A | C |
| Build and system testing | I | I | C | C | A | R | C | I | I | I |
| Penetration test | I | I | I | C | C | R | A | I | I | I |
| DPIA and ODPC registration | I | I | C | C | C | C | C | A | C | C |
| Data migration | I | I | A | C | C | R | I | C | I | I |
| User acceptance testing | I | I | A | C | C | R | I | I | I | C |
| Training and MFA enrolment | I | I | A | C | C | R | I | I | I | I |
| Go/no-go decision | A | R | C | R | C | I | C | C | C | C |
| Production cutover | I | I | C | C | A | R | C | I | I | I |
| Hypercare and handover | I | I | C | R | A | R | C | I | I | I |
| Risk log and gate regulatory check | I | I | C | R | C | I | C | C | C | A |

SteerCo is the Steering Committee, PM the Project Manager, InfoSec the Information Security Officer and DPO the Data Protection Officer.

**Reporting.** The Project Manager issues a weekly status report (progress, risks, issues, decisions) to the business owner and a fortnightly report to the Steering Committee, which also meets at each gate.

## Testing and assurance

Testing builds evidence from the first sprint to go-live, so that the UAT, penetration test and DPIA at the end confirm readiness instead of finding problems for the first time.

| Test or assessment | Purpose | When | Owner | Exit criterion |
| --- | --- | --- | --- | --- |
| Automated tests and checks in CI | Business rules, access rules, schema and type checks on every change | Every change, weeks 3 to 8 | Developer | All pass before merge |
| Dependency and code security checks | Known vulnerabilities in components; secure coding review | Every build; review each sprint | Information security analyst | No open critical or high findings |
| System test | Each module against document 2 | Each sprint | Tester | No open critical defects at G2 |
| Migration rehearsal | Templates, loading and reconciliation | Week 6 | Business analyst | Reconciliation within agreed tolerance, all differences explained |
| Performance test | Document 1 targets: pages under 3 seconds, papers under 5 seconds for 95% of requests on a 10 Mbps link | Week 7 | Tester | Targets met |
| Accessibility test | WCAG 2.2 level AA on core journeys | Week 7 | Tester | No open level A or AA failure on core journeys |
| Backup restore test | Recovery point 24 hours or less, recovery time 8 hours or less | Week 7 | DevOps engineer | Restore within targets; audit chain verified |
| Penetration test | Independent test of application, API and external infrastructure | Week 7, with retest | Information Security Officer | Critical and high findings closed and retested |
| User acceptance testing | Business users confirm the portal supports their work | Weeks 7 to 8 | Group Company Secretary | No open critical or high defects |
| DPIA | Data protection risks assessed and treated | Started week 1, drafted by week 6, signed week 7 | Data Protection Officer | Signed, with residual risks accepted |

**User acceptance testing**

| Item | Plan |
| --- | --- |
| Participants | Group and subsidiary company secretaries, at least two chairs, four directors including non-executives, an executive presenter and an internal auditor |
| Scripts | End-to-end scenarios from document 3: meeting lifecycle, pack publication, conflict declaration and recusal, e-voting and circular resolutions, minutes approval, filing reminders and licence expiry, sign-in with MFA |
| Data | Synthetic data and masked copies in staging; never live board papers |
| Devices | Desktop, tablet and mobile browsers from document 1 (Chrome, Edge, Safari, Firefox) |
| Defect handling | Logged with severity, fixed and retested within the UAT window |
| Sign-off | UAT report signed by the Group Company Secretary (deliverable DL12) |

**Defect severity**

| Severity | Definition | Allowed open at go-live |
| --- | --- | --- |
| Critical | Security or data exposure, wrong vote or quorum result, data loss, or a core journey blocked | None |
| High | A core function fails with no reasonable workaround | None |
| Medium | A function fails with a workaround | Allowed with an owner and fix date in hypercare |
| Low | Cosmetic or minor | Allowed; fixed in hypercare or backlog |

**Penetration test**

| Item | Plan |
| --- | --- |
| Tester | An independent firm with recognised accreditation, booked by week 2 |
| Scope | Web application, GraphQL API, sign-in and MFA, session handling, access to papers and pre-signed links, external infrastructure |
| Environment | Staging, configured as production |
| Rules | Written authorisation and rules of engagement signed before testing (Computer Misuse and Cybercrimes Act, 2018) |
| Outcome | Report in week 7; critical and high findings fixed and retested before G3; medium findings planned in hypercare |

**DPIA**

The Data Protection Officer leads the DPIA required by the Data Protection Act, 2019 for high-risk processing, covering personal data of directors and staff, declarations of interest, sign-in and access records, hosting in Kenya and any supporting service outside Kenya (document 4). If the DPIA finds a high residual risk that cannot be reduced, the Data Protection Officer consults the Data Commissioner before processing starts. Go-live also needs the privacy notice published and ODPC registration of the group companies and the hosting provider confirmed.

## Training

Every user is trained for their role and enrolled in MFA before go-live, so that no director meets the portal for the first time at a board meeting.

| Audience | Format | Length | When | Content |
| --- | --- | --- | --- | --- |
| Company secretaries | Workshop, hands-on in staging | Half day, plus a follow-up clinic | Week 7 | Full secretariat workflow, registers, migration checks; they then support directors |
| System administrators | Workshop with runbooks | Half day | Week 7 | Accounts, MFA resets, backups, monitoring, incident response |
| Chairs | One-to-one | 45 minutes | Weeks 7 to 8 | Agendas, pack approval, minutes, votes and evaluations |
| Directors | One-to-one or small group, in person or online | 45 minutes | Weeks 7 to 8 | Sign-in and MFA enrolment, reading and annotating papers, voting, declarations |
| Executives and presenters | Small group | 1 hour | Week 8 | Uploading papers, risk and capital data entry |
| Auditors | Briefing | 1 hour | Week 8 | Audit trail, reports and evidence |

| Rule | Requirement |
| --- | --- |
| MFA enrolment | Done during training, so that 100% of active users are enrolled at go-live (objective O5) |
| Materials | Quick-start guide per role, user guide, short how-to videos, administrator runbooks (deliverable DL14) |
| Records | Attendance and enrolment recorded for each user |
| Late joiners | Directors not trained by go-live are trained before their first meeting on the portal |
| Accessibility | Materials meet the same WCAG 2.2 level AA standard as the portal |

## Cutover

Cutover moves the boards onto the portal in a controlled window, with a fall-back to the current process if the go-live checks fail.

| When | Step | Owner |
| --- | --- | --- |
| G2, 12 February 2027 | Check the board calendar; no board pack issue or meeting planned for 24 to 26 February 2027 | Group Company Secretary |
| 15 February 2027 | Freeze changes to legacy registers except urgent items, which are logged for re-entry | Company secretaries |
| 22 to 23 February 2027 | Final data extract, load to production, reconciliation report | Company secretariat, business analyst |
| 23 February 2027 | G3 go/no-go by the Steering Committee | Project Sponsor |
| 24 February 2027 | Production release, configuration, user accounts activated, smoke test | Head of ICT |
| 24 February 2027 | Backup taken and restore point recorded | DevOps engineer |
| 25 February 2027 | Go-live: users notified; first packs published on the portal | Group Company Secretary |
| 26 February 2027 | Stabilisation; floor support for the secretariat | Delivery team |
| 1 March 2027 | Printing and emailing of board papers withdrawn, as set by the Steering Committee (risk R3) | Group Company Secretary |

**Fall-back.** If the go-live smoke test or reconciliation fails and cannot be fixed by noon on 25 February 2027, the Head of ICT, with the Project Sponsor, stops the go-live. Boards keep using the current process, and a new date is set by change request. No legacy record is deleted until 90 days after go-live.

## Hypercare

For 90 days after go-live the delivery team supports users directly, fixes defects quickly and hands the portal over to ICT operations in a stable state.

| Stage | Days | Support |
| --- | --- | --- |
| Intensive | 1 to 14 | Daily stand-up; support on hand for every board meeting held on the portal; same-day fixes for high defects |
| Stabilise | 15 to 60 | Weekly review; fortnightly releases of fixes and should items moved from the build |
| Transition | 61 to 90 | ICT operations runs first-line support with the delivery team as second line; handover of runbooks and knowledge |

**Service levels during hypercare**

| Priority | Example | Response | Resolution or workaround |
| --- | --- | --- | --- |
| P1 | Portal unavailable, suspected data exposure, wrong vote result | 30 minutes, 24 hours a day | 4 hours |
| P2 | Core function failing for a board or meeting | 2 working hours | 1 working day |
| P3 | Function failing with a workaround | 1 working day | 5 working days |
| P4 | Question or minor issue | 2 working days | Next planned release |

**Exit criteria (26 May 2027)**

- No open P1 or P2 incidents, and all medium defects from go-live fixed or accepted into the backlog.
- Availability of at least 99.5% in each full month since go-live.
- A quarterly backup restore test completed within the recovery targets.
- Every board and committee has held at least one meeting on the portal.
- ICT operations has accepted the runbooks, monitoring and support model.
- The upgrade to Django 6.2 is planned (document 5).
- The hypercare closure report is accepted by the Steering Committee (deliverable DL18).

## Risk log

The full risk log extends the eight high-level risks in document 1 with eleven delivery risks; each is scored on the group's five-point scale (likelihood × impact) and reviewed weekly.

| No. | Risk | L | I | Score | Treatment | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | Confidential board papers are exposed through a security weakness | 2 | 5 | 10 | MFA, encryption, watermarking, security review each sprint, independent penetration test before go-live | Information Security Officer |
| R2 | Hosting or data transfer does not meet Data Protection Act requirements | 2 | 5 | 10 | Kenyan hosting (document 4), DPIA, transfer assessment of supporting services, ODPC registration | Data Protection Officer |
| R3 | Directors do not adopt the portal and keep asking for printed packs | 3 | 4 | 12 | One-to-one onboarding, chair sponsorship, support at first meetings, printing withdrawn from 1 March 2027 | Group Company Secretary |
| R4 | Board, membership or legacy data is incomplete at migration | 3 | 3 | 9 | Templates in week 1, collection by week 3, rehearsal in week 6, reconciliation sign-off | Group Company Secretary |
| R5 | New IRA guidelines change governance requirements during the build | 3 | 3 | 9 | Configurable rules, status recheck at each gate, change control | Head of Risk and Compliance |
| R6 | Electronic votes or circular resolutions are challenged as invalid | 2 | 4 | 8 | Articles reviewed before use, features enabled per company, vote receipts and audit trail | Group Legal |
| R7 | The single developer leaves or is unavailable | 2 | 5 | 10 | Documented code in the group's repository, runbooks, standby developer named by the Head of ICT at G1 | Head of ICT |
| R8 | The full scope does not fit the two-month timeline | 3 | 4 | 12 | Must, should, could ranking at G1; weekly burn-down; should and could items moved by change request | Project Manager |
| R9 | A company's articles need amending, and the special resolution cannot be passed within 8 weeks | 3 | 3 | 9 | Review in weeks 1 to 2; go live with electronic and circular resolutions off for that company; amendment tracked as a dated condition | Group Legal |
| R10 | Retention periods are not confirmed by G1 | 3 | 2 | 6 | Default periods from document 2; disposal disabled until Legal's schedule is approved | Group Legal |
| R11 | Kenyan hosting contract or data processing agreement is not in place by week 3 | 3 | 4 | 12 | Provider selection in week 1; legal and DPO review in parallel; staging on an interim Kenyan environment if needed | Head of ICT |
| R12 | The penetration test finds critical or high issues late in week 7 | 3 | 4 | 12 | Security review each sprint; retest slot booked; G3 blocked until closed | Information Security Officer |
| R13 | Directors are not available for training and MFA enrolment in weeks 7 and 8 | 3 | 3 | 9 | Slots booked at G2; online sessions; training before each director's first meeting | Group Company Secretary |
| R14 | Defects in vote counting, quorum or recusal rules reach production | 2 | 5 | 10 | Automated tests of every rule in documents 2 and 3; UAT scenarios with expected results; critical defects block G3 | Developer |
| R15 | Costs exceed the approved budget | 2 | 3 | 6 | Quotes before G1; fortnightly tracking; 15% contingency released only by the Sponsor | Project Manager |
| R16 | Risk, capital and reinsurance data is not provided in the agreed template | 3 | 2 | 6 | Template agreed at G1; second-person confirmation of figures; draft marking on board screens | Head of Risk and Compliance |
| R17 | A board meeting or pack issue clashes with the cutover window | 2 | 4 | 8 | Board calendar checked at G2; cutover window kept free; fall-back to current process | Group Company Secretary |
| R18 | A supporting service processes personal data outside Kenya without assessment | 2 | 4 | 8 | List of supporting services in Phase 1; transfer assessment before use (document 4, decision AD4) | Data Protection Officer |
| R19 | A component reaches end of support or changes licence after go-live | 2 | 3 | 6 | Version and licence policy in document 5; Django 6.2 upgrade planned; licence check in CI | Head of ICT |

**Risk matrix (scores)**

| Likelihood / impact | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- |
| 3 | R10, R16 | R4, R5, R9, R13 | R3, R8, R11, R12 | — |
| 2 | — | R15, R19 | R6, R17, R18 | R1, R2, R7, R14 |

Risks scoring 12 or more are reported to the Steering Committee every fortnight with their treatment status.

## Open decisions

The open decisions from documents 2 to 5 and this plan are listed here with the date each is needed, so that none delays the build.

| No. | Decision | Source | Owner | Needed by |
| --- | --- | --- | --- | --- |
| D1 | Capital or solvency measure, regulatory minimum and KRIs each entity reports | Document 2 | Head of Risk and Compliance | G1, 15 January 2027 |
| D2 | Retention period for each record type | Document 2 | Group Legal | G1, 15 January 2027 |
| D3 | Whether each company's articles allow electronic votes and circular resolutions, and thresholds | Document 2 | Group Legal | G1, 15 January 2027 |
| D4 | Escalation time for items waiting for a checker | Document 2 | Group Company Secretary | Week 4, 29 January 2027 |
| WD1 | Whether a resolution voted in a meeting can pass only when quorum is confirmed | Document 3 | Group Legal | G1, 15 January 2027 |
| WD2 | Whether late pack publication is blocked or allowed with a reason | Document 3 | Group Company Secretary | Week 3, 22 January 2027 |
| WD3 | Longest time a circular resolution may stay open | Document 3 | Group Legal | G1, 15 January 2027 |
| AD1 | Kenyan data centre provider, second site and data processing agreement | Document 4 | Head of ICT with the Data Protection Officer | G1, 15 January 2027 |
| AD2 | Review of the architecture against the group's development guidelines | Document 4 | Design Authority | G1, 15 January 2027 |
| AD3 | Central log platform and security monitoring service | Document 4 | Information Security Officer | Week 4, 29 January 2027 |
| AD4 | Location of the email relay and other supporting services | Document 4 | Data Protection Officer | Week 3, 22 January 2027 |
| TD1 | Docker Desktop subscriptions, if required | Document 5 | Head of ICT | Week 1, 8 January 2027 |
| TD2 | Open source licence policy | Document 5 | Group Legal | G2, 12 February 2027 |
| PD1 | Approval of the budget from supplier quotes | This document | Project Sponsor with the CFO | G1, 15 January 2027 |
| PD2 | Date from which printing and emailing of board papers stops | This document | Steering Committee | G2, 12 February 2027 |
| PD3 | Out-of-hours cover for P1 incidents during and after hypercare | This document | Head of ICT | G2, 12 February 2027 |

**Approval of this document.** Sign-off by the roles in the Approvals table under Document control sets this plan, budget and prioritisation as the baseline for delivery; changes follow the change control in document 1.

## Glossary and sources

| Term | Meaning |
| --- | --- |
| Cutover | The controlled move from the current process to the portal in production |
| Fall-back | Returning to the current process if go-live checks fail |
| Gate | A decision point at the end of a phase, based on agreed evidence |
| Gantt chart | A timeline showing tasks as bars against dates |
| Hypercare | The period after go-live in which the delivery team gives direct, priority support |
| Must, should, could | The ranking used to decide what is delivered first and what moves if time runs short |
| Person-week | One person working full time for one week |
| RACI | Responsible (does the work), Accountable (owns the outcome), Consulted, Informed |
| Special resolution | A shareholders' resolution needing at least 75% of votes, used for example to amend articles of association |
| Smoke test | A short check that the main functions work after a release |
| UAT | User acceptance testing |

**Sources consulted**

- Board Portal — Project Scope and Objectives (document 1), Project Modules (document 2), System Workflow (document 3), System Architecture (document 4) and Technology Stack (document 5), version 0.1
- Republic of Kenya, Companies Act, 2015, and Companies (General) Regulations, 2015, model articles
- Insurance Regulatory Authority, [Public participation 2025: regulations and guidelines](https://ira.go.ke/public-participation-2025-regulations-and-guidelines/)
- Republic of Kenya, [Data Protection Act, No. 24 of 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf); ODPC, [Data Protection (General) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf) and [Guidance Note on Cross-border Data Transfers](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Cross-border-Data-Transfers.pdf)
- Republic of Kenya, Computer Misuse and Cybercrimes Act, 2018
- ISO 21502:2020; ISO 31000:2018; ISO 15489-1:2016; ISO 22301:2019; ISO/IEC 27001:2022; ISO/IEC/IEEE 15289:2019; ISO 9001:2015; WCAG 2.2

ISO standards are cited by number and year; the group's licensed copies are the reference text.
