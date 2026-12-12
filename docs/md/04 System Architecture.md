# Board Portal — System Architecture

Acentria Group · Document 4 of 6 · 11 December 2026 · @Ken

## Document control

This is a controlled document under the group's document management procedure (ISO 9001:2015 clause 7.5, ISO/IEC 27001:2022 clause 7.5). Printed copies are uncontrolled.

| Field | Value |
| --- | --- |
| Title | Board Portal — System Architecture |
| Version | 0.1 |
| Classification | Internal |
| Document owner | Group Company Secretary |
| Prepared by | Kennedy Mwanzi Peter, Software Developer |
| Review cycle | At each phase gate, and at least annually after go-live |
| Structure based on | ISO/IEC/IEEE 42010:2022 (architecture description), ISO/IEC/IEEE 15289:2019 (life-cycle information items), ISO 21502:2020 (project management guidance) |

**Approvals**

| Role | Responsibility |
| --- | --- |
| Project Sponsor (Group CEO) | Approves the architecture and the hosting decision |
| Group Company Secretary | Business owner, accepts the architecture as fit for board business |
| Head of ICT | Technical feasibility, operations and fit with group architecture |
| Head of Risk and Compliance | Regulatory and risk alignment, business continuity |
| Data Protection Officer | Hosting location, cross-border transfers, Data Protection Act 2019 compliance |
| Information Security Officer | Security architecture, ISO/IEC 27001 control alignment |
| Design Authority | Confirms the architecture follows the group's development guidelines |

**Revision history**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 11 December 2026 | Board Portal project team | First draft for stakeholder review |

**Document set.** This is document 4 of 6: (1) Project Scope and Objectives, (2) Project Modules, (3) System Workflow, (4) System Architecture, (5) Technology Stack, (6) Implementation Plan.

**Distribution.** Project Steering Committee, Group Executive Committee, Group ICT, Risk and Compliance, Internal Audit.

## Executive summary

The Board Portal is a containerised web application, hosted in Kenya, in which a web front end and a GraphQL API share one database and one encrypted document store, and every layer is protected, logged and recoverable within the targets set in document 1.

The architecture has five runtime parts: the web application that directors use, the API that applies every business rule in document 2, a PostgreSQL database, encrypted object storage for board papers, and background workers for reminders, emails and integrity checks. The same container images run in every environment, from a developer's laptop to production.

Personal data and board papers are hosted in Kenya. The ODPC treats processing on cloud servers outside Kenya as a cross-border transfer, which would require a lawful basis, safeguards demonstrated before transfer, transfer records and a DPIA. Hosting in Kenya avoids that for the core service; any supporting service outside Kenya is assessed and documented as a transfer.

Backups and a second Kenyan site meet the recovery point of 24 hours or less and recovery time of 8 hours or less in document 1 (ISO 22301). Security follows ISO/IEC 27001:2022, with controls mapped layer by layer.

**Decision requested:** the Steering Committee is asked to approve the architecture in this document and the recommendation to host the portal in a Kenyan data centre, and to note the open decisions and their owners.

## Architecture principles

Eight principles guide every design choice in this document; any exception needs Design Authority approval.

| No. | Principle | What it means for the portal | Standard |
| --- | --- | --- | --- |
| P1 | Secure by design and by default | Every request is authenticated; access is denied unless a rule allows it; MFA for all users | ISO/IEC 27001 A.8.25, A.8.27 |
| P2 | Need to know | Users see only the boards, meetings and papers their seat allows; administrators do not see papers by default | ISO/IEC 27001 A.5.15, A.8.3 |
| P3 | Data stays in Kenya | Personal data and board papers are stored and processed in Kenya; any exception is a documented cross-border transfer | Data Protection Act 2019; ODPC guidance |
| P4 | Encrypt everywhere | TLS for every connection; encryption at rest for database, papers and backups | ISO/IEC 27001 A.8.24 |
| P5 | Evidence for everything | Every significant action is written to a tamper-evident audit trail | ISO/IEC 27001 A.8.15, A.5.28 |
| P6 | One build, many environments | The same signed container images move from test to staging to production; only configuration changes | ISO/IEC 27001 A.8.31, A.8.32 |
| P7 | Stateless application tier | Web and API containers hold no data, so they can be replaced or scaled without loss | ISO 22301 |
| P8 | Least privilege | Each service, account and person has only the access it needs; containers run as non-root users | ISO/IEC 27001 A.8.2, A.8.18 |

## Logical architecture

Users reach the portal through one secure entry point; the web application talks only to the API, and only the API and workers touch the data stores.

```mermaid
flowchart TB
  U["Directors and staff<br/>browser on any device"] -->|"HTTPS"| G(["Reverse proxy and<br/>web application firewall"])
  G --> W["Web application<br/>Next.js"]
  G -->|"pre-signed paper links"| S
  W -->|"GraphQL over HTTPS"| A["API<br/>Django and GraphQL"]
  A --> D[("PostgreSQL<br/>database")]
  A --> S[("Encrypted object<br/>storage for papers")]
  A --> Q[("Redis<br/>job queue")]
  Q --> K["Workers and scheduler<br/>Celery"]
  K --> D
  K --> M["Corporate email<br/>SMTP relay"]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class G control
```

| Component | Responsibility | Holds data |
| --- | --- | --- |
| Reverse proxy and web application firewall | Terminates TLS, filters attacks, rate-limits sign-in, routes requests | No |
| Web application (Next.js) | Screens for every module; keeps the refresh token in a secure, HTTP-only cookie | No |
| API (Django with GraphQL) | Authentication, access rules, business rules, audit trail, watermarking | No |
| PostgreSQL database | All structured records: users, boards, meetings, votes, registers, audit trail | Yes |
| Object storage | Board papers and their versions, encrypted at rest; temporary watermarked copies | Yes |
| Redis | Queue of background jobs; no personal data kept beyond the job | Transient |
| Workers and scheduler (Celery) | Emails, reminders, overdue checks, licence alerts, audit chain check, retention review | No |
| Corporate email (SMTP relay) | Delivers notification emails, which carry no confidential content | No |

## Application architecture

The API is divided into the twelve modules of document 2, each owning its data and rules, with shared services for access, audit and notifications underneath.

```mermaid
flowchart TB
  subgraph WEB["Web application"]
    UI["Screens per module"] --> GQ["Typed GraphQL operations"]
  end
  subgraph API["API"]
    EP["GraphQL endpoint<br/>depth and size limits"] --> AU(["Authentication<br/>and access rules"])
    AU --> MOD["Module services<br/>M01 to M12"]
    MOD --> SH["Shared services<br/>audit, notifications, storage, maker-checker"]
  end
  GQ -->|"HTTPS"| EP
  SH --> DB[("Database")]
  SH --> OS[("Object storage")]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class AU control
```

| Layer | Design rule |
| --- | --- |
| Screens | Built from one component library in the Acentria brand (Aptos, Core Red accent); WCAG 2.2 level AA on core journeys |
| API contract | One GraphQL schema is the contract between web and API; front-end types are generated from it, so a change in one side that breaks the other fails the build |
| API protection | Query depth and size are limited; error details are hidden in production; the schema cannot be browsed in production |
| Access rules | Checked on the server for every request, never only in the browser (document 2, S1 and MC-R1) |
| Module services | Each module of document 2 owns its records and business rules |
| Shared services | Audit trail, notifications, document storage and maker-checker are used by every module in the same way |
| Background work | Anything slow or scheduled (emails, reminders, checks) runs in workers so that screens stay fast |

## Data architecture

The portal keeps structured records in PostgreSQL and files in object storage, each classified and encrypted, with retention set per record type.

| Data store | What it holds | Classification | Protection | Retention |
| --- | --- | --- | --- | --- |
| Database: users and access | Names, emails, phone, role, MFA secret, sign-in history | Confidential (personal data) | Encrypted at rest; MFA secrets encrypted at field level; passwords hashed with Argon2 | While the user is active, then per retention schedule |
| Database: board records | Boards, meetings, agendas, minutes, resolutions, votes, actions | Strictly confidential | Encrypted at rest; access by seat | Minutes and resolutions permanent; others per document 2 M04-R8 |
| Database: registers | Conflicts, gifts, training, fit-and-proper, policies, filings, risk and capital | Confidential | Encrypted at rest | Per retention schedule (document 2 decision D2) |
| Database: audit trail | Every significant action, hash-chained | Confidential | Append-only; nightly integrity check | At least as long as the records it covers |
| Object storage: papers | Board papers and all versions | Strictly confidential | Encrypted at rest; private bucket; SHA-256 checksums; access only by 2-minute pre-signed links | Per record type (M04-R8); legal hold overrides |
| Object storage: watermarked copies | Personal copies made when a paper is opened | Strictly confidential | Same as papers | Deleted automatically within 24 hours |
| Backups | Database and object storage copies | Strictly confidential | Encrypted; stored at a second Kenyan site; one offline copy | 35 days of daily backups; monthly copies for 12 months |

**Personal data.** The portal holds personal data of directors, staff and invited observers: identity and contact details, role and board seats, declarations of interest, gifts, training, fit-and-proper status, sign-in and access records, and votes. It holds no special categories of personal data beyond what a director chooses to declare. The record of processing activities and the DPIA are kept by the Data Protection Officer.

## Deployment architecture

The portal runs as containers: Docker Compose for development and testing, and the same images on hardened hosts in a Kenyan data centre for staging and production.

**Environments**

| Environment | Purpose | Where | Data |
| --- | --- | --- | --- |
| Development | Build and unit test on the developer's machine | Developer laptop, Docker Compose | Synthetic demo data only |
| Test | Integration tests on every change | CI runners | Synthetic data, recreated each run |
| Staging | User acceptance testing, penetration test, migration rehearsal | Kenyan data centre, same design as production | Synthetic or masked data; never live board papers |
| Production | Live service | Kenyan data centre, primary site | Live data |
| Disaster recovery | Standby for production | Kenyan data centre, second site | Replicated live data |

**From Docker Compose to production**

```mermaid
flowchart TB
  A["Developer change"] --> B["CI: tests, schema and type checks, audits"]
  B --> C["Container images built once and signed"]
  C --> D["Staging: UAT and security tests"]
  D --> E(["Change approved by the Design Authority"])
  E --> F["Production release of the same images"]
  F --> G["Smoke test and monitoring check"]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class E control
```

In development, Docker Compose starts every service on one machine: web, API, workers, scheduler, PostgreSQL, Redis and S3-compatible storage. Production keeps the same services but separates them for resilience and security:

| Service | Development (Docker Compose) | Production |
| --- | --- | --- |
| Web application | One container | Two or more containers behind the load balancer |
| API | One container | Two or more containers behind the load balancer |
| Workers and scheduler | One container each | Two workers; one scheduler with automatic restart |
| PostgreSQL | One container with a local volume | Primary and standby with continuous replication; encrypted storage |
| Redis | One container | One instance on the private network, password protected |
| Object storage | Local S3-compatible container | S3-compatible storage in the Kenyan data centre, encrypted, versioned and replicated to the second site |
| Reverse proxy | Not used | TLS termination, web application firewall and rate limiting |
| Secrets | Local environment file | Secrets store; never in images or source control |

**Production topology**

```mermaid
flowchart TB
  I["Internet"] --> LB(["Load balancer, TLS and<br/>web application firewall"])
  subgraph APP["Application zone"]
    W1["Web 1"]
    W2["Web 2"]
    A1["API 1"]
    A2["API 2"]
    WK["Workers and scheduler"]
  end
  subgraph DATA["Data zone, no internet access"]
    PG1[("PostgreSQL primary")]
    PG2[("PostgreSQL standby")]
    RD[("Redis")]
    OB[("Object storage")]
  end
  LB --> W1
  LB --> W2
  LB --> A1
  LB --> A2
  A1 --> PG1
  A2 --> PG1
  PG1 -->|"replication"| PG2
  A1 --> OB
  A2 --> OB
  A1 --> RD
  WK --> RD
  WK --> PG1
  OB -->|"replication"| DR[("Second Kenyan site")]
  PG1 -->|"backups"| DR
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class LB control
```

**Initial sizing.** Two application hosts of 4 vCPU and 8 GB memory each, a database host of 4 vCPU and 16 GB memory, and 1 TB of object storage. This is a starting point; it is confirmed in Phase 1 from the number of users and the size of the migrated records.

## Hosting location and data protection

The portal is hosted in Kenya, because the ODPC treats processing on cloud servers outside Kenya as a cross-border transfer with added legal obligations, and board papers are among the group's most sensitive records.

**What the law requires.** The ODPC Guidance Note on Cross-border Data Transfers states that "the processing of personal data in cloud environments with servers located outside Kenya constitutes a cross-border data transfer". A transfer needs one of four bases under Part VI of the Data Protection Act 2019: appropriate safeguards, an adequacy decision by the Data Commissioner, necessity, or the data subject's consent. The guidance also expects:

- safeguards to be in place, and shown to the Data Commissioner on request, before any transfer;
- each transfer to be documented with its date and time, recipient, justification and a description of the data, and the record given to the Data Commissioner on request (Data Protection (General) Regulations 2021, regulation 41(2), as cited in the guidance);
- a DPIA for every cloud deployment that involves a cross-border transfer;
- a data processing agreement with the provider, a retention policy, and an offline backup copy that can be restored.

**Options**

| Option | Description | Cross-border transfer | Assessment |
| --- | --- | --- | --- |
| A. Kenyan data centre (recommended) | Private cloud or dedicated hosts with a Kenyan provider; second Kenyan site for recovery | No, for the core service | Keeps papers and personal data in Kenya; group controls the platform; meets document 1 constraint 2 directly |
| B. Public cloud region outside Kenya | A hyperscale cloud region in another country, for example South Africa | Yes | Lawful only with a basis, safeguards demonstrated before transfer, transfer records, DPIA and processor agreement; more ongoing compliance work; higher privacy risk on shared infrastructure, as the guidance notes |
| C. Hybrid | Core service in Kenya; selected supporting services abroad | Yes, for those services | Acceptable for services that carry no board content, if each is assessed and documented |

**Recommendation.** Host production, staging and disaster recovery in Kenyan data centres (option A). Any supporting service that would process personal data outside Kenya, such as an external email relay, monitoring or security tooling, is listed, assessed by the Data Protection Officer and documented as a transfer before use (option C rules). The provider signs a data processing agreement, and the group's ODPC registration is confirmed to cover the portal before go-live.

**Data protection by design**

| Requirement | How the architecture meets it | Source |
| --- | --- | --- |
| Lawful, minimal processing | Only the fields in document 2 are collected; no paper content leaves the portal by email | Data Protection Act 2019; ISO/IEC 27701 |
| Security safeguards | Encryption in transit and at rest, MFA, need-to-know access, audit trail, maker-checker | Data Protection Act 2019; ISO/IEC 27001 |
| Data subject rights | Profile and records can be exported for a user on request; corrections through the company secretary | Data Protection Act 2019 |
| Breach notification | Monitoring and audit trail give the facts needed to notify the Data Commissioner within the statutory deadline; incident runbook owned by Information Security | Data Protection Act 2019; ISO/IEC 27001 A.5.24 to A.5.26 |
| DPIA | Completed before go-live (document 1 success criteria); reviewed when hosting or processing changes | Data Protection Act 2019; ODPC guidance |
| Registration | Group entities and the hosting provider registered with the ODPC as controller or processor | Data Protection (Registration of Data Controllers and Data Processors) Regulations, 2021 |

## Security architecture

Security is layered, so that a failure in one control is caught by the next, and each layer maps to ISO/IEC 27001:2022 Annex A.

| Layer | Controls | ISO/IEC 27001:2022 |
| --- | --- | --- |
| Identity | Email and password with Argon2 hashing; TOTP MFA for every user; lockout after 5 failures; password rules (document 2 M01) | A.5.17, A.8.5 |
| Session | Access token of 15 minutes; refresh token of 12 hours kept in a secure, HTTP-only, same-site cookie that browser scripts cannot read; idle sign-out after 30 minutes, enforced on the server; "sign out everywhere" revokes every token | A.8.5 |
| Access | Role plus current board seat decide every read and write; checked on the server; maker-checker for sensitive actions | A.5.3, A.5.15, A.8.2, A.8.3 |
| Network | Only the load balancer is reachable from the internet; application and data zones are separated; data zone has no internet access; management access by VPN with MFA | A.8.20, A.8.22 |
| Transport | TLS 1.2 or higher on every connection, HSTS, secure cookies | A.8.24 |
| Browser | Content Security Policy, no framing, no content-type sniffing, strict referrer policy, camera, microphone and location disabled | A.8.23, A.8.26 |
| API | Query depth and size limits, errors masked in production, schema not browsable in production, rate limits at the proxy | A.8.26, A.8.28 |
| Papers | Private bucket, encryption at rest, per-user watermark, 2-minute pre-signed links, view-only by default, checksums | A.5.14, A.8.12, A.8.24 |
| Data at rest | Encrypted database volumes, object storage and backups; MFA secrets encrypted at field level; keys held in a key management service, not on application hosts | A.8.24 |
| Secrets | Held in a secrets store, rotated, never in images or source control | A.5.17, A.8.9 |
| Software supply chain | Dependency vulnerability audits on every build; images built once and signed; containers run as non-root | A.8.8, A.8.28, A.8.32 |
| Evidence | Hash-chained audit trail, sign-in history, paper access log, nightly integrity check | A.5.28, A.8.15, A.8.16 |

**Security testing.** An independent penetration test is run in staging before go-live, and critical and high findings are fixed and retested (document 1, objective O8). Tests are repeated at least annually and after any major change.

## Backup and disaster recovery

Backups and a standby site in Kenya let the portal recover from loss of a host, a data centre or data itself within the targets in document 1: a recovery point of 24 hours or less and a recovery time of 8 hours or less (ISO 22301).

| Item | Method | Frequency | Kept | Recovery point |
| --- | --- | --- | --- | --- |
| Database | Continuous replication to standby, plus point-in-time recovery from archived logs | Continuous; log archive every 15 minutes | 35 days | 15 minutes |
| Database | Full encrypted backup to the second site | Daily | 35 days daily, 12 monthly | 24 hours |
| Papers (object storage) | Versioning plus replication to the second site | Continuous | All versions per retention | Minutes |
| Offline copy | Encrypted copy of database and papers to offline media | Weekly | 12 weeks | 7 days, for ransomware recovery only |
| Configuration | Infrastructure and deployment definitions in version control | On every change | Permanent | None lost |

**Recovery scenarios**

```mermaid
flowchart TD
  A["Incident detected by monitoring"] --> B{"What failed?"}
  B -- "One container or host" --> C["Replaced automatically, no data loss"]
  B -- "Database primary" --> D["Promote standby, under 1 hour"]
  B -- "Primary site" --> E(["Disaster declared by Head of ICT"])
  B -- "Data corrupted or encrypted by attack" --> F["Restore to a point before the incident"]
  E --> G["Start service at the second Kenyan site, within 8 hours"]
  F --> H["Check audit chain and record counts"]
  G --> H
  D --> H
  H --> I["Service confirmed and users told"]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class E control
```

| Rule | Requirement |
| --- | --- |
| Restore tests | A full restore is tested before go-live and every quarter; results are recorded and gaps fixed |
| Disaster recovery exercise | A failover to the second site is exercised at least once a year |
| Integrity after restore | The audit trail chain check and record counts confirm that restored data is complete and unchanged |
| Runbooks | Recovery steps, contacts and decision rights are kept in the ICT runbooks and reviewed after each test |

## Logging and monitoring

The portal keeps two kinds of record: the business audit trail, which is evidence and is kept with the records, and technical logs, which support operations and security monitoring.

| Log | Content | Where kept | Kept for |
| --- | --- | --- | --- |
| Audit trail | Every significant action: who, what, which record, when, from where; hash-chained | Portal database | As long as the records it covers (document 2 M10-R4) |
| Sign-in history | Every sign-in attempt and its outcome | Portal database | At least 12 months |
| Paper access log | Every view, download or print of a paper | Portal database | As long as the paper |
| Application logs | Structured JSON logs from web, API and workers; no passwords, tokens or paper content | Central log platform | 12 months |
| Infrastructure logs | Load balancer, firewall, host and database logs | Central log platform | 12 months |

**Monitoring and alerts**

| Signal | Alert to | Target response |
| --- | --- | --- |
| Service down or health check failing | ICT on-call | Within 15 minutes, working hours and out of hours |
| Audit trail integrity check fails | System administrators, auditors, Information Security | Same day; treated as a security incident |
| Repeated failed sign-ins or account lockouts | Information Security | Same working day |
| Backup or replication failure | ICT on-call | Same working day |
| Certificate, licence or disk nearing expiry or capacity | ICT | 30 days before |

Logs and the audit trail are reviewed regularly, as the ODPC guidance recommends, and are protected from change by the people whose actions they record.

## Integrations and quality targets

The portal connects only to the corporate email relay and to users' calendars, and it is designed to meet the quality targets in document 1.

**Integrations**

| System | Direction | Data | Protection |
| --- | --- | --- | --- |
| Corporate email (SMTP relay) | Outbound | Notification title and a sign-in link; no confidential content | TLS; sender authentication (SPF, DKIM, DMARC) |
| Calendar clients | Download by the user | iCalendar file with meeting title, time, place and link | Requires sign-in |
| Microsoft Teams or Zoom | Link only | Meeting link stored on the meeting | No data exchanged |

**Quality targets**

| Quality | Target | How the architecture meets it |
| --- | --- | --- |
| Performance | Pages under 3 seconds and papers under 5 seconds for 95% of requests on a 10 Mbps link | Hosting in Kenya, compact pages, one request for the dashboard, papers served directly from storage |
| Availability | 99.5% each month | Two of every application container, database standby, automatic restart, monitoring |
| Recovery | Recovery point 24 hours or less; recovery time 8 hours or less | Backups, replication and second Kenyan site |
| Accessibility | WCAG 2.2 level AA on core journeys | Accessible component library; tested in UAT |
| Scalability | Grow without redesign | Stateless application containers; add containers behind the load balancer |
| Maintainability | Changes released safely | One schema contract, generated types, automated tests, one image per release |

## Open decisions

Four architecture decisions remain open; each must be made by its owner before the Phase 1 design gate.

| No. | Decision | Affects | Owner |
| --- | --- | --- | --- |
| AD1 | Choice of Kenyan data centre provider and second site, and the provider's data processing agreement | Hosting, recovery | Head of ICT with the Data Protection Officer |
| AD2 | Review of this architecture against the group's development guidelines | All sections | Design Authority |
| AD3 | Central log platform and security monitoring service, and whether it processes data outside Kenya | Logging and monitoring | Information Security Officer |
| AD4 | Location of the corporate email relay and any other supporting service outside Kenya, documented as a transfer if so | Hosting, integrations | Data Protection Officer |

**Approval of this document.** Sign-off by the roles in the Approvals table under Document control sets this architecture and the hosting decision as the baseline for the build; changes follow the change control in document 1.

## Glossary and sources

| Term | Meaning |
| --- | --- |
| Container | A packaged application with everything it needs to run, started the same way in every environment |
| Cross-border transfer | Sending or making personal data available outside Kenya, including processing it on cloud servers abroad |
| DPIA | Data Protection Impact Assessment under the Data Protection Act 2019 |
| GraphQL | A way for the web application to ask the API for exactly the data a screen needs |
| HSTS | A browser rule that forces every connection to the portal to use HTTPS |
| Object storage | A store for files such as board papers, reached through the API and short-lived links |
| Pre-signed link | A link to one file that works only for a short time, here 2 minutes |
| Recovery point | The most recent moment to which data can be restored after an incident |
| Recovery time | How long it takes to restore the service after an incident |
| TLS | The encryption used for every connection to and inside the portal |
| TOTP | Time-based one-time password from an authenticator app |

**Sources consulted**

- Board Portal — Project Scope and Objectives (document 1), Project Modules (document 2) and System Workflow (document 3), version 0.1
- Office of the Data Protection Commissioner, [Guidance Note on Cross-border Data Transfers](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Cross-border-Data-Transfers.pdf)
- Republic of Kenya, [Data Protection Act, No. 24 of 2019](https://www.odpc.go.ke/wp-content/uploads/2024/02/TheDataProtectionAct__No24of2019.pdf)
- ODPC, [Data Protection (General) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-GENERAL-REGULATIONS-2021-1.pdf)
- ODPC, [Data Protection (Registration of Data Controllers and Data Processors) Regulations, 2021](https://www.odpc.go.ke/wp-content/uploads/2024/03/THE-DATA-PROTECTION-REGISTRATION-OF-DATA-CONTROLLERS-AND-DATA-PROCESSORS-REGULATIONS-2021.pdf)
- ISO/IEC 27001:2022 and ISO/IEC 27002:2022; ISO/IEC 27701:2019; ISO 22301:2019; ISO/IEC/IEEE 42010:2022; WCAG 2.2

ISO standards are cited by number and year; the group's licensed copies are the reference text.
