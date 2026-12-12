# Board Portal — System Workflow

Acentria Group · Document 3 of 6 · 11 December 2026 · @Ken

## Document control

This is a controlled document under the group's document management procedure (ISO 9001:2015 clause 7.5, ISO/IEC 27001:2022 clause 7.5). Printed copies are uncontrolled.

| Field | Value |
| --- | --- |
| Title | Board Portal — System Workflow |
| Version | 0.1 |
| Classification | Internal |
| Document owner | Group Company Secretary |
| Prepared by | Kennedy Mwanzi Peter, Software Developer |
| Review cycle | At each phase gate, and at least annually after go-live |
| Structure based on | ISO/IEC/IEEE 29148:2018 (requirements engineering), ISO/IEC/IEEE 15289:2019 (life-cycle information items), ISO 21502:2020 (project management guidance) |

**Approvals**

| Role | Responsibility |
| --- | --- |
| Project Sponsor (Group CEO) | Approves the workflows as the operating model for board business |
| Group Company Secretary | Business owner, accepts each workflow and its controls |
| Head of ICT | Technical feasibility and architecture fit |
| Head of Risk and Compliance | Compliance and filing workflows |
| Data Protection Officer | Personal data in each workflow, Data Protection Act 2019 compliance |
| Information Security Officer | Sign-in, access and maker-checker controls, ISO/IEC 27001 alignment |
| Group Legal | Legal validity of e-voting, circular resolutions and minutes approval |

**Revision history**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 11 December 2026 | Board Portal project team | First draft for stakeholder review |

**Document set.** This is document 3 of 6: (1) Project Scope and Objectives, (2) Project Modules, (3) System Workflow, (4) System Architecture, (5) Technology Stack, (6) Implementation Plan.

**Distribution.** Project Steering Committee, Group Executive Committee, Group ICT, Risk and Compliance, Internal Audit.

## Executive summary

This document shows, step by step and in diagrams, how board business flows through the portal from sign-in to approved minutes, and where each control applies.

It covers eight end-to-end workflows: sign-in with MFA, the meeting lifecycle, board pack publication, conflict declaration and recusal, e-voting and circular resolutions, minutes approval and action follow-up, regulatory filing reminders, and maker-checker approval. A module interaction map shows how the twelve modules in document 2 depend on one another.

Each workflow lists its steps, the person responsible, and the business rules from document 2 that apply, so that every step can be traced to a requirement and tested in user acceptance testing. A final table sets out how the portal responds when something goes wrong.

**Decision requested:** the Steering Committee is asked to approve these workflows as the operating model for board business on the portal, and to note the open decisions and their owners.

## How to read this document

Every diagram uses the same notation, and every step refers back to a module or rule in document 2.

| Element | Meaning |
| --- | --- |
| Black box at the top of a sequence diagram | A person, a role or the portal, for example Director or Audit trail |
| White box | A step carried out by a person or by the portal |
| Diamond | A decision; each exit is labelled with its outcome |
| Rounded box with a red outline | A control point: an access check or a maker-checker approval |
| Grey note with a red edge | A rule or timing that applies to the steps beside it |
| Numbered arrows | The order of steps in a sequence diagram |
| M01 to M12 | Modules defined in document 2 |
| M04-R3, MC5 and similar | Business rules and maker-checker rules defined in document 2 |

Times are East Africa Time. "Notified" means an in-app notice plus an email that carries no confidential content (document 2, rule S4). Every step that creates, changes, approves or opens a record is written to the audit trail (M10); the diagrams show the audit trail only where it is central to the workflow.

## Module interactions

The twelve modules share one group structure, one audit trail and one notification service, and pass work to one another in the order of the board cycle.

```mermaid
flowchart TB
  M01["M01 Accounts and Security"] -->|"verified user and role"| M02["M02 Group Structure and Boards"]
  M02 -->|"seats and voting rights"| M03["M03 Meetings"]
  M02 -->|"board members"| M09["M09 Board Evaluation"]
  M03 -->|"agenda items"| M04["M04 Board Packs and Documents"]
  M03 -->|"meeting record"| M05["M05 Minutes and Actions"]
  M03 -->|"items for decision"| M06["M06 Resolutions and E-voting"]
  M08["M08 Compliance"] -->|"recusals"| M04
  M08 -->|"recusals"| M06
  M06 -->|"board approvals"| M07["M07 Risk and Capital"]
  M06 -->|"policy approvals"| M08
  subgraph SHR["Used by every module"]
    M10["M10 Audit Trail"]
    M11["M11 Notifications"]
    M12["M12 Dashboard"]
  end
```

| From | To | What passes | Why |
| --- | --- | --- | --- |
| M01 Accounts and Security | M02 Group Structure and Boards | A verified user and their role | Only signed-in, MFA-verified users reach any board |
| M02 Group Structure and Boards | M03 to M06 | Current seats and voting rights | Decide who sees papers, counts for quorum and may vote (M02-R1, M02-R2) |
| M03 Meetings | M04, M05, M06 | Agenda items | Papers, minutes, actions and resolutions attach to agenda items |
| M08 Compliance | M04 and M06 | Recusals from conflict decisions | Hide papers and remove votes for conflicted members (M08-R4) |
| M06 Resolutions and E-voting | M07 and M08 | Passed resolutions | Board approval of policies and reinsurance placements (MC14) |
| All modules | M10 Audit Trail | Every action | Tamper-evident evidence (S2) |
| All modules | M11 Notifications | Events and deadlines | Tell users what needs their attention (S4) |
| M03 to M11 | M12 Dashboard | Counts of items for the user | One landing page per user |

## W1 Sign-in with MFA

Every user proves who they are with a password and a code from an authenticator app before they see anything, and every attempt is recorded.

```mermaid
sequenceDiagram
  autonumber
  participant U as User
  participant P as Portal
  participant A as Audit trail
  U->>P: Work email and password
  alt Password wrong
    P->>A: Record failed sign-in
    P-->>U: Invalid email or password
    Note over P: Fifth failure locks the account for 30 minutes
  else Password correct
    P-->>U: MFA challenge, valid for 5 minutes
    opt No authenticator enrolled yet
      U->>P: Scan QR code and confirm first code
    end
    U->>P: Six-digit authenticator code
    P->>A: Record sign-in
    P-->>U: Session starts and the dashboard opens
  end
  Note over U,P: Session ends after 30 minutes without activity
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Enter work email and password | User | M01-R1, M01-R6 |
| 2 | On a wrong password, record the failure and lock the account after the fifth | Portal | M01-R2 |
| 3 | Issue an MFA challenge valid for 5 minutes | Portal | M01-R3 |
| 4 | On first sign-in, enrol the authenticator app by QR code | User | M01 features |
| 5 | Enter the current six-digit code | User | M01-R3 |
| 6 | Start the session and record the sign-in | Portal | M01-R4, M10 |
| 7 | End the session after 30 idle minutes, or on "sign out everywhere" | Portal | M01-R4, M01-R5 |

**Forgotten password or lost phone.** The user contacts the company secretary. A maker resets the password or MFA, a second person approves (MC2), and the user signs in with a one-time password that must be changed at once (M01-R7).

## W2 Meeting lifecycle

A meeting moves through seven states, from draft to approved minutes, and each change of state is made by the secretary or chair and notified to members.

```mermaid
stateDiagram-v2
  state "Draft" as Draft
  state "Scheduled" as Scheduled
  state "Board pack published" as Pack
  state "In progress" as Live
  state "Concluded" as Done
  state "Minutes approved" as Approved
  state "Cancelled" as Cancelled
  [*] --> Draft
  Draft --> Scheduled: date confirmed
  Scheduled --> Pack: pack approved and published
  Pack --> Live: meeting opens
  Live --> Done: meeting closes
  Done --> Approved: minutes approved
  Approved --> [*]
  Draft --> Cancelled
  Scheduled --> Cancelled
  Pack --> Cancelled
  Cancelled --> [*]
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Create the meeting with date, time, place or video link and classification | Secretary | M03-R1 |
| 2 | Build the agenda and assign presenters | Secretary | M03 features |
| 3 | Invite members; members reply with attendance mode or apologies | Secretary, members | M03-R5 |
| 4 | Send reminders 7 days and 24 hours before the meeting | Portal | M11 |
| 5 | Publish the board pack (workflow W3) | Secretary, Chair | M04-R2, MC8 |
| 6 | Record who attended; the portal confirms whether quorum is met | Secretary | M03-R3 |
| 7 | Hold discussions and votes (workflow W5) | Chair, members | M06 |
| 8 | Close the meeting; draft and approve minutes (workflow W6) | Secretary, Chair | M05 |

Changing the date, time or status of a scheduled meeting notifies every voting member and the secretary (M03-R4). A cancelled meeting keeps its record and papers; nothing is deleted (S5).

## W3 Board pack publication

Papers stay hidden while the pack is assembled, are released to all members in one step once the chair approves, and are then read only in the secure viewer with a personal watermark.

```mermaid
sequenceDiagram
  autonumber
  participant E as Presenter
  participant S as Secretary
  participant C as Chair
  participant P as Portal
  participant D as Members
  E->>P: Upload paper to agenda item, with checksum
  S->>P: Assemble agenda and papers
  Note over P: Papers hidden from members until publication
  S->>C: Submit pack for approval
  C->>P: Approve agenda and pack
  S->>P: Publish pack, at least 7 days before the meeting
  P->>D: Notice that papers are ready, no content in email
  D->>P: Open a paper
  P->>P: Check seat, recusal and classification
  P-->>D: Personal watermarked copy, link valid 2 minutes
  P->>S: Read receipts and access log
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Upload each paper against its agenda item; file type, size and checksum are checked | Presenter or secretary | M04-R1 |
| 2 | Keep papers hidden from members while the pack is assembled | Portal | M04-R3 |
| 3 | Approve the agenda and pack | Chair | MC8 |
| 4 | Publish the pack; it needs at least one agenda item | Secretary | M04-R2 |
| 5 | Notify members without any paper content | Portal | S4, M11-R1 |
| 6 | On opening, check the member's seat and any recusal | Portal | S1, M04-R4 |
| 7 | Watermark a personal copy with name, date, time and classification | Portal | M04-R5 |
| 8 | Show it in the viewer from a link valid for 2 minutes; download only if allowed | Portal | M04-R6 |
| 9 | Record the opening; show read receipts to the secretary | Portal | M10 |

Objective O2 in document 1 requires every pack to be published at least 7 days before its meeting. Whether a later publication is blocked or allowed with a recorded reason is decision WD2.

## W4 Conflict declaration and recusal

A director who has an interest in an agenda item declares it in the portal, someone other than the director decides whether they may take part, and a recusal immediately hides the item's papers and removes the director's vote.

```mermaid
flowchart TD
  A["Director declares a conflict on an agenda item"] --> B{"Is the declarer the chair?"}
  B -- "No" --> C(["Chair or secretary decides"])
  B -- "Yes" --> D(["Vice chair or Group Company Secretary decides"])
  C --> E{"Decision"}
  D --> E
  E -- "Noted" --> F["Director may take part"]
  E -- "Recused" --> G["Papers hidden, vote removed, recusal minuted"]
  F --> H["Decision logged; cleared when the conflict ends"]
  G --> H
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class C,D control
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Declare the conflict: nature, other party, description | Director | M08 features |
| 2 | Route it to a reviewer who is not the declarer | Portal | MC4 |
| 3 | Decide: noted (may take part) or recused | Chair, secretary, or alternate | M08-R4 |
| 4 | On recusal, hide the item's papers and remove the director's vote | Portal | M04-R4, M06-R1 |
| 5 | Record the recusal in the minutes | Secretary | M05 |
| 6 | Clear the conflict when it ends; access returns | Reviewer | M08-R4 |

**Annual declarations.** At the start of each year every director makes a general declaration of interests. The compliance summary shows which directors have not yet declared (M08-R5, objective O7).

## W5 E-voting and circular resolutions

A resolution is drafted by the secretary, opened for voting by someone else, voted on once by each eligible member with a receipt, and passed or failed by the portal against the threshold for its type.

```mermaid
flowchart TD
  A["Secretary drafts the resolution"] --> B(["Chair approves opening"])
  B --> C["Eligible members notified; each votes once with a receipt"]
  C --> E["Chair or secretary closes voting"]
  E --> F{"Voting method"}
  F -- "In meeting or electronic" --> G["Base: votes for plus against"]
  F -- "Circular" --> H["Base: all eligible members"]
  G --> I{"Threshold met?"}
  H --> I
  I -- "Yes" --> J["Passed, members notified"]
  I -- "No" --> K["Failed, members notified"]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class B control
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Draft the resolution with reference, wording, category, type and method | Secretary | M06 features |
| 2 | Approve opening; the drafter cannot open their own resolution | Chair | MC9, M06-R10 |
| 3 | Open voting and notify eligible members | Portal | M06-R6 |
| 4 | Work out who may vote: current voting members, less anyone recused | Portal | M06-R1 |
| 5 | Each eligible member votes once; the vote cannot be changed; a receipt is issued | Members | M06-R5 |
| 6 | Show the live tally to the chair and secretary only | Portal | M06-R7 |
| 7 | Close voting; apply the threshold; record passed or failed | Chair or secretary, portal | M06-R2 to M06-R4 |
| 8 | Notify members and record the result in the minutes | Portal, secretary | M05 |

**Thresholds and count base**

| Type | Threshold | In meeting or electronic | Circular |
| --- | --- | --- | --- |
| Ordinary | More than 50% | Of votes for and against; abstentions excluded | Of all eligible members |
| Special | At least 75% | Of votes for and against; abstentions excluded | Of all eligible members |
| Unanimous | 100% | Of votes for and against; abstentions excluded | Of all eligible members |

The thresholds and the use of electronic and circular resolutions must match each company's articles of association (document 2 decision D3). Whether an in-meeting vote may pass only when quorum is confirmed, and how long a circular resolution may stay open, are decisions WD1 and WD3.

## W6 Minutes approval and action follow-up

Minutes are drafted by the secretary, reviewed by the chair, circulated to members and approved once the board adopts them, after which they are locked; actions agreed at the meeting are followed until done.

```mermaid
stateDiagram-v2
  state "Draft" as Draft
  state "With chair for review" as Review
  state "Circulated to members" as Circ
  state "Approved and signed" as Approved
  [*] --> Draft: secretary drafts
  Draft --> Review: sent to chair
  Review --> Draft: chair returns comments
  Review --> Circ: chair agrees draft
  Circ --> Draft: corrections from members
  Circ --> Approved: board adopts, chair approves
  Approved --> [*]: locked with fingerprint
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Draft the minutes after the meeting; each save is a new version | Secretary | M05 features |
| 2 | Send to the chair for review; return to draft if changes are needed | Secretary, Chair | M05-R1 |
| 3 | Circulate to members, who are notified | Secretary | M05-R1, M11 |
| 4 | At the next meeting the board adopts the minutes | Board | M05 |
| 5 | Approve; the approver cannot be the drafter | Chair | MC5, M05-R6 |
| 6 | Lock the minutes with a SHA-256 fingerprint; the meeting becomes "Minutes approved" | Portal | M05-R2, M05-R3 |

**Action follow-up**

```mermaid
flowchart TD
  A["Action agreed: owner and due date set"] --> C["Owner updates progress"]
  C --> D{"Done by the due date?"}
  D -- "Yes" --> E["Done"]
  D -- "No" --> F["Flagged overdue at 06:00, owner notified"]
  F --> C
```

Approved minutes are never edited; a correction is recorded in the next meeting's minutes (M05-R2). Overdue actions appear on the owner's dashboard and on the board's action tracker (M05-R4, M12).

## W7 Regulatory filing reminders

Each regulatory filing in the calendar has an owner and a due date; the portal reminds the owner before it is due, flags it when it is late, and creates the next one when a recurring filing is submitted.

```mermaid
flowchart TD
  A["Filing in the calendar: regulator, due date, owner"] --> B["Reminders 14, 7 and 1 days before due"]
  B --> C{"Submitted by the due date?"}
  C -- "No" --> D["Marked overdue on the compliance summary"]
  C -- "Yes" --> E["Owner marks it submitted with evidence"]
  D --> E
  E --> F(["Company secretary confirms the evidence"])
  F --> G{"Recurring?"}
  G -- "Yes" --> H["Next filing created"]
  G -- "No" --> I["Closed"]
  H -.-> A
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class F control
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Record the filing: entity, regulator, legal reference, frequency, due date, owner, oversight board | Company secretary | M08 features |
| 2 | Remind the owner 14, 7 and 1 days before it is due | Portal | M11 |
| 3 | Mark it overdue if not submitted by the due date | Portal | M08-R1 |
| 4 | Mark it submitted and attach the evidence | Owner | M08-R2 |
| 5 | Confirm the evidence | Company secretary or Head of Risk and Compliance | MC10 |
| 6 | Create the next filing for recurring obligations | Portal | M08-R2 |

**Scheduled checks**

| Check | When | Who is told |
| --- | --- | --- |
| Filing reminders and overdue status | Daily at 07:00 | Filing owner |
| Licence expiry within 90 days (IRA, CMA, IRA Uganda) | Mondays at 07:15 | Company secretaries and system administrators |
| Overdue actions | Daily at 06:00 | Action owner |
| Meeting reminders | Hourly, for meetings 7 days and 24 hours away | Invitees who have not declined |
| Audit trail integrity | Daily at 02:00 | System administrators and auditors, if broken |
| Records past their retention date | First day of each month at 03:00 | Company secretaries |

## W8 Maker-checker approval

Every sensitive change in document 2's maker-checker list follows one path: the maker submits, a different person checks, and the change takes effect only on approval.

```mermaid
sequenceDiagram
  autonumber
  participant M as Maker
  participant P as Portal
  participant K as Checker
  participant A as Audit trail
  M->>P: Submit change with reason
  P->>P: Hold as awaiting approval, keep old values
  P->>K: Notify a checker who is not the maker
  K->>P: Review old and new values and papers
  alt Approved
    K->>P: Approve
    P->>P: Apply the change
    P->>M: Notify approval
  else Rejected
    K->>P: Reject with reason
    P->>M: Return to maker
  end
  P->>A: Maker, checker, decision, reason and times
  Note over P,K: No eligible checker, or a long wait:<br/>escalated to the Group Company Secretary
```

| No. | Step | Actor | Rules |
| --- | --- | --- | --- |
| 1 | Submit the change with a reason | Maker | MC-R2 |
| 2 | Hold it as awaiting approval; the record keeps its old values | Portal | MC-R2 |
| 3 | Route it to an eligible checker who is not the maker | Portal | MC-R1 |
| 4 | Review old and new values side by side, with supporting papers | Checker | MC-R3 |
| 5 | Approve, or reject with a reason | Checker | MC-R4 |
| 6 | Apply the change on approval; any later edit by the maker restarts the check | Portal | MC-R2, MC-R5 |
| 7 | Record both people, the decision and the times | Portal | MC-R6 |
| 8 | Escalate if no checker is available or the item waits too long | Portal | MC-R7, MC-R8 |

## Exceptions and error handling

When a step cannot be completed, the portal stops safely, tells the user what to do in plain language, and records the event.

| Situation | Portal response | Rule |
| --- | --- | --- |
| Five wrong passwords | Account locked for 30 minutes; user told to contact the company secretary | M01-R2 |
| MFA code wrong or challenge expired | Code refused; after 5 minutes the user starts sign-in again | M01-R3 |
| Portal cannot be reached | Message: "We can't reach the portal right now. Check your connection and try again, or contact the company secretary." | M01 |
| Paper cannot be watermarked | Paper not shown; user asked to try again; event logged | M04-R5 |
| Viewer link has expired | Reopening the paper issues a new 2-minute link and a new access record | M04 |
| Pack published with no agenda items | Publication refused | M04-R2 |
| Archive requested for a paper under legal hold | Refused | M04-R7 |
| Record past its retention date | Listed for review; never destroyed without approval | M04-R9, MC6 |
| Quorum not met at the meeting | Meeting shows quorum not confirmed; decisions follow WD1 | M03-R3 |
| Vote before opening, after closing or by an ineligible member | Vote refused with the reason | M06-R5 |
| Member tries to change a vote | Refused; votes are final | M06-R5 |
| Edit to approved minutes | Refused; correction goes in the next minutes | M05-R2 |
| Anonymous evaluation with fewer than 3 responses | Results withheld | M09-R2 |
| Email service unavailable | In-app notice still created; email retried up to 5 times | M11-R4 |
| Audit trail integrity check fails | System administrators and auditors alerted with the first broken record | M10-R3 |
| No eligible checker for an approval | Escalated to the Group Company Secretary, or the Group CEO | MC-R7 |

## Open decisions

Three workflow decisions remain open, in addition to decisions D1 to D4 in document 2; each must be made by its owner before the Phase 1 design gate.

| No. | Decision | Affects | Owner |
| --- | --- | --- | --- |
| WD1 | Whether a resolution voted in a meeting can pass only when quorum is confirmed | W5 | Group Legal |
| WD2 | Whether publishing a pack less than 7 days before the meeting is blocked, or allowed with a recorded reason | W3 | Group Company Secretary |
| WD3 | The longest time a circular resolution may stay open before it lapses | W5 | Group Legal |

**Approval of this document.** Sign-off by the roles in the Approvals table under Document control sets these workflows as the operating model for board business on the portal; changes follow the change control in document 1.

## Glossary and sources

| Term | Meaning |
| --- | --- |
| Board pack | The full set of agenda and papers issued to members before a meeting |
| Checker | The person who approves a change prepared by someone else |
| Circular resolution | A written resolution passed by directors without a meeting |
| Count base | The number of votes a threshold is measured against |
| Maker | The person who prepares a change that needs approval |
| MFA | Multi-factor authentication: password plus a time-based code from an authenticator app |
| Quorum | The minimum share of voting members who must be present for a meeting to make decisions |
| Recusal | A conflicted director withdrawing from an item; the portal hides its papers and removes their vote |
| Sequence diagram | A diagram showing messages between people and the portal in time order |
| State diagram | A diagram showing the states a record passes through and what moves it between them |
| Watermark | The reader's name, date, time and classification printed across every page they open |

**Sources consulted**

- Board Portal — Project Scope and Objectives (document 1, version 0.1)
- Board Portal — Project Modules (document 2, version 0.1)
- Laws, regulations and standards as listed in document 1, Regulatory, legal and standards alignment

ISO standards are cited by number and year; the group's licensed copies are the reference text.
