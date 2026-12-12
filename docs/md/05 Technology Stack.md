# Board Portal — Technology Stack

Acentria Group · Document 5 of 6 · 11 December 2026 · @Ken

## Document control

This is a controlled document under the group's document management procedure (ISO 9001:2015 clause 7.5, ISO/IEC 27001:2022 clause 7.5). Printed copies are uncontrolled.

| Field | Value |
| --- | --- |
| Title | Board Portal — Technology Stack |
| Version | 0.1 |
| Classification | Internal |
| Document owner | Group Company Secretary |
| Prepared by | Kennedy Mwanzi Peter, Software Developer |
| Review cycle | At each phase gate, and at least annually after go-live |
| Structure based on | ISO/IEC/IEEE 15289:2019 (life-cycle information items), ISO/IEC 5230:2020 (open source licence compliance), ISO 21502:2020 (project management guidance) |

**Approvals**

| Role | Responsibility |
| --- | --- |
| Project Sponsor (Group CEO) | Approves the technology stack and any licence spend |
| Group Company Secretary | Business owner, accepts the stack as fit for board business |
| Head of ICT | Technical fit, supportability and fit with group architecture |
| Information Security Officer | Security of components, vulnerability management, ISO/IEC 27001 control alignment |
| Data Protection Officer | Supporting services that process personal data, including any outside Kenya |
| Group Legal | Software licence terms and the group's open source licence policy |
| Design Authority | Confirms the stack follows the group's development guidelines |

**Revision history**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 11 December 2026 | Board Portal project team | First draft for stakeholder review |

**Document set.** This is document 5 of 6: (1) Project Scope and Objectives, (2) Project Modules, (3) System Workflow, (4) System Architecture, (5) Technology Stack, (6) Implementation Plan.

**Distribution.** Project Steering Committee, Group Executive Committee, Group ICT, Risk and Compliance, Internal Audit.

## Executive summary

The Board Portal is built on current releases of mature, widely supported open source technology: Python and Django for the API, Next.js and React for the web application, and PostgreSQL for records, with every component chosen for security, long support and licence terms the group can meet.

The stack has four layers: the web application that directors use, the API that applies the business rules, the data and runtime platform, and the delivery toolchain that builds, tests and checks every release. This document lists each component with the version set at baseline, why it was chosen and its licence, and explains why it is preferred to a React front end on a Laravel back end.

Almost every component uses a permissive licence (MIT, BSD, Apache 2.0 or similar), which allows the group to use, change and host the software without fees, provided copyright notices are kept. Two points need attention:

- **Job queue licence.** The portal uses Redis 8 under the open source AGPL 3.0, unchanged. Redis 7.4 to 7.8 are not open source and are not used.
- **Django long-term support.** The API runs on Django 6.1, the latest release, which receives security fixes until December 2027. It moves to Django 6.2, the next long-term support release (due April 2027, supported until April 2030), within six months of that release.

**Decision requested:** the Steering Committee is asked to approve the technology stack and the version and licence policies in this document, and to note the open decisions and their owners.

## Selection principles

Seven principles guide every technology choice; a component that fails one needs Design Authority approval.

| No. | Principle | What it means for the portal | Standard |
| --- | --- | --- | --- |
| T1 | Secure and actively maintained | Each component has a supported release line, published security fixes and a clear way to report vulnerabilities | ISO/IEC 27001 A.8.8, A.8.25 |
| T2 | Long support | Major versions with long-term support are preferred; every component is supported for at least 12 months after go-live, or has a planned upgrade | ISO/IEC 27001 A.8.32 |
| T3 | Acceptable licence | Open source licences on the group's allowed list; no fees per user or per server unless approved | ISO/IEC 5230; ISO/IEC 27001 A.5.32 |
| T4 | Widely used, skills available | Technologies with a large community and developers available in Kenya, so the portal does not depend on one person (document 1, risk R7) | ISO 21502 |
| T5 | One contract between web and API | A single typed GraphQL schema; web types are generated from it, so breaking changes fail the build | ISO/IEC 27001 A.8.28 |
| T6 | Runs anywhere, hosted in Kenya | Standard containers that run in any Kenyan data centre, without lock-in to one cloud provider | Data Protection Act 2019; document 4, P3 and P6 |
| T7 | Accessible and on brand | Components that support WCAG 2.2 level AA and the Acentria brand | WCAG 2.2 |

## Stack overview

The stack has four layers, each with one main technology and a small set of supporting libraries.

```mermaid
flowchart TB
  subgraph L1["Web application"]
    W["Next.js 16 and React 19<br/>TypeScript, Tailwind CSS, Apollo Client 4"]
  end
  subgraph L2["API"]
    A["Django 6.1 on Python 3.15<br/>Strawberry GraphQL, PyJWT, pyotp"]
    C["Celery workers and scheduler"]
  end
  subgraph L3["Data and runtime platform"]
    P[("PostgreSQL 16")]
    Q[("Redis job queue")]
    S[("S3-compatible<br/>object storage")]
    D["Containers on Docker Engine"]
  end
  subgraph L4["Delivery toolchain"]
    T["CI pipeline, GraphQL Code Generator,<br/>dependency audits, uv and pnpm"]
  end
  W -->|"GraphQL over HTTPS"| A
  A --> P
  A --> S
  A --> Q
  Q --> C
  T -.->|"builds and checks"| W
  T -.->|"builds and checks"| A
```

| Layer | Main technology | Role |
| --- | --- | --- |
| Web application | Next.js 16 with React 19, written in TypeScript | Screens for every module, on desktop, tablet and mobile browsers |
| API | Django 6.1 with Strawberry GraphQL, on Python 3.15 | Sign-in and MFA, access rules, business rules, audit trail, watermarking |
| Background work | Celery 5 | Emails, reminders, overdue and licence checks, nightly audit chain check, retention review |
| Database | PostgreSQL 16 | All structured records |
| Job queue | Redis 8 | Queue of background jobs |
| Object storage | S3-compatible storage in a Kenyan data centre | Board papers and their versions, encrypted at rest |
| Runtime | Docker containers | Same images in every environment (document 4) |
| Delivery | CI pipeline, code generation, dependency audits | Builds, tests and checks every change before release |

**Versions.** The version columns in this document show the range allowed by the project's dependency manifests and the exact version resolved at baseline on 11 December 2026. The version policy section sets how they are locked and upgraded.

## Comparison with React and Laravel

A React front end on a Laravel back end is not recommended for the Board Portal: it would mean a major framework upgrade every year, weaker protection of sign-in sessions, a poorer fit with the group's Python-based actuarial and document work, and a managed hosting offer with no region in Africa.

The alternative compared here is a React single-page application served as static files (for example built with Vite), calling a Laravel 13 API on PHP 8.5. Both stacks use mature open source frameworks under permissive licences, and either could deliver the scope in document 2. The difference lies in how well each meets the selection principles.

| Criterion | Next.js and Django (chosen) | React and Laravel | Advantage |
| --- | --- | --- | --- |
| Security support (T2) | Django long-term support releases receive three years of security fixes; Django 6.2 is supported until April 2030 | Each Laravel major version receives security fixes for two years and there is no long-term support release; Laravel 13 is supported until early 2028, so a major upgrade is needed every year | Chosen stack |
| Upgrades over three years | One major upgrade, from Django 6.1 to Django 6.2 LTS, covers the portal until April 2030 | Three major upgrades (Laravel 13 to 14, 15 and 16) are needed to stay supported until April 2030, each with its own testing and change approval | Chosen stack |
| Security by default (T1) | Protection against injection, cross-site scripting, request forgery and clickjacking by default; a built-in production security check runs in CI | Equivalent protections by default (parameter binding, output escaping, request forgery tokens) | Even |
| Session security | The Next.js server keeps the refresh token in a secure, HTTP-only cookie on the portal's own address, so browser scripts never see it, and sets the security headers for every page in one place | A static React application needs Laravel Sanctum cookie sessions to keep tokens out of scripts, and a separate web server configuration for security headers | Chosen stack |
| Multi-factor authentication | TOTP with any authenticator app through pyotp | TOTP built into Laravel Fortify | Even |
| Papers and data work | Python has mature libraries for PDF watermarking and generation (pypdf, ReportLab) and for data analysis; the actuarial company already works in Python, which suits the later finance and actuarial data feeds in document 1 | PHP has fewer and less widely used libraries for PDF processing and data analysis | Chosen stack |
| Back-office administration | Django's administration site is built in and free | Laravel Nova needs a paid licence; Filament is a free alternative that adds a dependency | Chosen stack |
| Typed contract between web and API (T5) | The GraphQL schema is generated from typed Python code; web types are generated from the schema | GraphQL through Lighthouse is written schema first, separately from the PHP code that serves it, so the two can drift apart | Chosen stack |
| Static checking of server code | Python type hints are checked by standard tools | Laravel's facades and model properties are resolved at run time, so static analysis needs an extra plugin (Larastan) and still misses some errors | Chosen stack |
| First page load on slower connections | Pages can be rendered on the server, so directors see content sooner on mobile networks | The browser downloads and runs the whole application before the first screen shows | Chosen stack |
| Background jobs and schedules | Celery workers and scheduler | Laravel queues, scheduler and Horizon dashboard, simpler to set up | React and Laravel |
| Hosting | Two application runtimes (Node.js and Python) in containers | Static files and one PHP runtime; PHP hosting is widely available and inexpensive | React and Laravel |
| Managed hosting and data in Kenya | Standard containers run in any Kenyan data centre | Laravel Cloud has no region in Africa (nearest are London, Ireland and Frankfurt), so using it would be a cross-border transfer under the ODPC guidance; Laravel Vapor no longer accepts new customers | Chosen stack |
| Paid add-ons | Administration, background jobs and deployment use free tools | Nova (administration), Forge and Envoyer (deployment) and Laravel Cloud (hosting) are paid services | Chosen stack |
| Languages for the team | TypeScript and Python | TypeScript and PHP; the React build still needs Node.js, so the team still works in two languages | Even |
| Skills in Kenya (T4) | Large Python, Django and React communities; Python is widely taught at Kenyan universities | Large PHP, Laravel and React communities | Even |
| Licences (T3) | MIT, BSD and Apache-2.0 | MIT for Laravel, React and most packages | Even |
| Fit with this project | Documents 2 to 4 and the 8-week plan in document 6 are designed around this stack | Changing stack would rework documents 2 to 4, re-plan the build and threaten the fixed 8-week timeline (document 1, risk R8) | Chosen stack |

**Why Laravel is not recommended for the portal**

- **Constant upgrades.** Laravel releases a new major version every year with breaking changes, and each version receives security fixes for only two years. A board portal that must stay supported for years would carry a major upgrade, regression test and change approval every year, against one planned upgrade for Django to April 2030.
- **Weaker session protection by design.** A static React application runs entirely in the browser. Keeping sign-in tokens out of browser scripts then depends on careful cookie and cross-site configuration between two separate addresses; mistakes in that set-up expose sessions to theft through cross-site scripting. The Next.js server keeps the refresh token in an HTTP-only cookie on the portal's own address by design.
- **Poorer fit with the group's work.** Board papers need watermarking, print restrictions and generated PDFs, and the risk and capital module will draw on finance and actuarial data. Python leads in both areas and is already used by the actuarial company; PHP has fewer, less mature libraries for this work.
- **Hosting pulls data out of Kenya.** Laravel's own managed hosting runs only in regions outside Africa. Using it would make every board paper a cross-border transfer, needing safeguards, transfer records and a DPIA (document 4). Self-hosting in Kenya removes the main convenience that Laravel's ecosystem offers.
- **Paid tooling.** The administration panel, deployment and hosting tools that make Laravel productive are largely paid subscriptions; the chosen stack's equivalents are free.
- **Looser checking.** Laravel relies on run-time resolution (facades, dynamic model properties and a separately written GraphQL schema), so more errors surface in testing or production instead of at build time. For a system that records votes and resolutions, errors caught at build time are safer.
- **Cost of changing now.** The modules, workflows and architecture in documents 2 to 4 and the 8-week plan are designed around the chosen stack. Switching would restart design work and put go-live at risk (document 1, risk R8).

Laravel suits simple websites or teams that work only in PHP; neither describes the Board Portal.

**Recommendation.** Keep Next.js with Django and do not adopt Laravel for the portal. The chosen stack has the advantage on eleven of the eighteen criteria and Laravel on two. The deciding factors are three-year security support with one upgrade instead of three, the HTTP-only session design, Python's fit for papers and actuarial data, hosting in Kenya, and the fixed 8-week timeline. Laravel's two advantages, simpler background jobs and cheaper hosting, matter little for a confidential, low-volume system hosted in containers in a Kenyan data centre.

## API layer

The API runs on Django, a long-established Python framework with long-term support releases and strong built-in security, with GraphQL added through Strawberry.

| Component | Allowed range | Baseline | Licence | Purpose and reason chosen |
| --- | --- | --- | --- | --- |
| Python | 3.15 | 3.15.1 | PSF-2.0 | Language runtime; mature, widely taught, supported until October 2031 |
| Django | 6.1.4 to below 6.2 | 6.1.4 | BSD-3-Clause | Web framework; built-in protection against common web attacks, admin and migrations |
| strawberry-graphql | 0.345.3 to below 0.400 | 0.345.3 | MIT | GraphQL server; schema defined in typed Python, with query depth and size limits |
| strawberry-graphql-django | 0.99.2 to below 1.0 | 0.99.2 | MIT | Connects Django records to the GraphQL schema, with permission checks per field |
| psycopg (binary) | 3.3.10 or later | 3.3.10 | LGPL-3.0 | PostgreSQL driver; the current, supported driver for Django |
| PyJWT | 2.15.1 or later | 2.15.1 | MIT | Signs and checks short-lived access tokens and refresh tokens |
| pyotp | 2.12.5 or later | 2.12.5 | MIT | Time-based one-time passwords (TOTP) for MFA with any authenticator app |
| qrcode (with Pillow) | 8.2 or later | 8.2 (Pillow 13.0.0) | BSD; Pillow MIT-CMU | QR code for linking an authenticator app during MFA enrolment |
| argon2-cffi | 25.1.0 or later | 25.1.0 | MIT | Argon2 password hashing, the method recommended by Django and OWASP |
| django-environ | 0.14.0 or later | 0.14.0 | MIT | Reads settings and secrets from the environment, so none are kept in source control |
| django-cors-headers | 4.9.0 or later | 4.9.0 | MIT | Allows only the portal's own web address to call the API from a browser |
| Celery | 5.7.0 or later | 5.7.0 | BSD-3-Clause | Background jobs and the scheduler for reminders and nightly checks |
| redis (Python client) | 8.2.0 or later | 8.2.0 | MIT | Connects Celery to the Redis job queue |
| django-storages | 1.14.6 or later | 1.14.6 | BSD-3-Clause | Stores papers in S3-compatible object storage |
| boto3 | 1.44.23 or later | 1.44.23 | Apache-2.0 | S3 client for encrypted uploads and 2-minute pre-signed links |
| pypdf | 7.3.1 or later | 7.3.1 | BSD-3-Clause | Applies the personal watermark and print restrictions to each copy of a paper |
| ReportLab | 5.1.3 or later | 5.1.3 | BSD | Draws the watermark text and generates PDF outputs such as minutes and registers |
| Gunicorn | 27.0.1 or later | 27.0.1 | MIT | Production application server for the API |
| Uvicorn | 0.56.0 or later | 0.56.0 | BSD-3-Clause | Asynchronous server, available for features that need long-lived connections |

**Why Django.** Django protects against SQL injection, cross-site scripting, cross-site request forgery and clickjacking by default, publishes a security release schedule, and has a large pool of developers in Kenya. Django 6.1 is supported until December 2027; Django 6.2, the next long-term support release, is due in April 2027 and supported until April 2030.

**Why GraphQL.** One typed schema describes every screen's data. The web application asks for exactly the fields a screen needs in one request, which keeps pages fast on slower connections (document 1 quality targets), and the schema is the single contract between web and API (principle T5).

## Web application layer

The web application is built with Next.js and React in TypeScript, the most widely used combination for modern web applications, styled with Tailwind CSS in the Acentria brand.

**Runtime libraries**

| Component | Allowed range | Baseline | Licence | Purpose and reason chosen |
| --- | --- | --- | --- | --- |
| Next.js | 16.5.1 exactly | 16.5.1 | MIT | Web framework; server rendering, routing and production server; long-term support policy |
| React and React DOM | 19.3.1 to below 20 | 19.3.1 | MIT | User interface library; the most widely used, with a large skills base |
| Apollo Client | 4.3.9 to below 5 | 4.3.9 | MIT | GraphQL client with caching, so screens reuse data already loaded |
| RxJS | 7.8.2 to below 8 | 7.8.2 | Apache-2.0 | Event streams used by Apollo Client, for example to retry a request after a token refresh |
| Apollo Client integration for Next.js | 0.14.5 to below 0.15 | 0.14.5 | MIT | Connects Apollo Client to Next.js server rendering |
| graphql | 17.1.0 to below 18 | 17.1.0 | MIT | Reference GraphQL library used by the client and code generator |
| Radix UI | 1.8.4 to below 2 | 1.8.4 | MIT | Accessible building blocks (dialogs, menus, tabs) with keyboard and screen reader support for WCAG 2.2 AA |
| Tailwind CSS | 4.3.5 to below 5 | 4.3.5 | MIT | Styling with brand colours and spacing set once and used everywhere |
| class-variance-authority, clsx, tailwind-merge, tw-animate-css | Current major versions | 0.7.1, 2.1.1, 3.7.3, 1.4.0 | Apache-2.0, MIT, MIT, MIT | Small helpers for consistent component styles and animation |
| Material Symbols (Google), from @material-symbols/svg-400 | 0.50.0 to below 1 | 0.50.0 | Apache-2.0 | Icon set (Outlined, weight 400). Only the icons the portal uses are copied into the code by a script, so no icon font or Google service is loaded at run time |
| sonner | 2.0.8 to below 3 | 2.0.8 | MIT | Short on-screen confirmations and alerts |
| date-fns | 4.4.0 to below 5 | 4.4.0 | MIT | Date formatting in the form "11 December 2026" and East Africa Time |
| zod | 4.6.7 to below 5 | 4.6.7 | MIT | Checks form input in the browser before it is sent (the API checks it again) |
| qrcode.react | 4.2.0 to below 5 | 4.2.0 | ISC | Shows the MFA enrolment QR code |

**Build and development tools**

| Component | Allowed range | Baseline | Licence | Purpose and reason chosen |
| --- | --- | --- | --- | --- |
| TypeScript | 7.0.2 to below 8 | 7.0.2 | Apache-2.0 | Typed JavaScript; errors are found at build time, not by users; version 7 is the faster native compiler |
| GraphQL Code Generator (CLI, TypeScript, operations, typed document node, near-operation-file preset) | Current major versions | CLI 8.0.0 | MIT | Generates typed hooks for every query and change from the API schema |
| Tailwind CSS PostCSS plugin | 4.3.5 to below 5 | 4.3.5 | MIT | Builds the stylesheet |
| Type definitions for Node.js and React | Match the runtime | 26.6.11; 19.3 | MIT | Type information for the build |

**Why Next.js and React.** They give fast first page loads through server rendering, work on desktop, tablet and mobile browsers (document 1), and have the largest pool of front-end developers. Next.js publishes a support policy: each major version receives security fixes for two years.

## Data and runtime platform

Records are kept in PostgreSQL, background jobs pass through Redis, papers sit in S3 object storage, and everything runs in containers that are the same from a developer's laptop to production.

| Component | Version | Licence | Purpose and reason chosen |
| --- | --- | --- | --- |
| PostgreSQL | 16 | PostgreSQL Licence (permissive) | Relational database; reliable, strong integrity rules, encryption support, replication and point-in-time recovery; supported until November 2028 |
| Redis | 8 or later | AGPL-3.0 (chosen from the three licences Redis offers) | Job queue for Celery; fast, widely used and supported directly by Celery |
| S3-compatible object storage | Provider's current release | Provider's terms | Encrypted, versioned storage for papers in a Kenyan data centre (document 4, decision AD1) |
| S3 for development and test | Provider's current release | Provider's terms | Object storage for development and test environments, holding synthetic data only |
| Node.js | 26 LTS | MIT | Runs the Next.js production server and the build; long-term support until April 2029 |
| Docker Engine and Docker Compose | Current stable | Apache-2.0 | Builds and runs the containers in every environment |
| Base images | Python 3.15 slim (Debian), Node.js 26 Alpine, PostgreSQL 16 Alpine | Licences of each image's contents | Small official images, rebuilt when security fixes are released |

**Job queue licence.** Redis was open source under the BSD licence until version 7.2. Versions 7.4 to 7.8 are released only under the Redis Source Available Licence 2.0 or the Server Side Public Licence 1.0, neither of which is an approved open source licence, so they are not used. Redis 8 adds the AGPL 3.0, an approved open source licence, as a third option. The portal uses Redis 8 or later under the AGPL 3.0. The group runs Redis unchanged, as a separate internal service that users never reach directly, so the AGPL's duty to share changed source code does not arise; any change to Redis itself would need Group Legal approval first.

**Object storage for development and test.** Development and test environments use S3 object storage, so papers are stored, encrypted and served through the same S3 interface as in production. These environments hold synthetic data only; no personal data or board papers are stored in them.

**Docker Desktop.** Docker Engine on Linux is free to use. Docker Desktop on Windows or macOS needs a paid subscription for organisations with 250 or more employees or USD 10 million or more in annual revenue. The developer uses Docker Engine on Linux, or the group buys a Desktop seat if its size requires them (decision TD1).

## Delivery toolchain

Every change passes the same automated checks before it can be released, so the stack stays consistent, typed and free of known vulnerabilities.

| Tool | Licence | Purpose |
| --- | --- | --- |
| Git with a hosted repository and CI service | Service terms | Version control and the automated pipeline on every change |
| uv | MIT or Apache-2.0 | Creates the Python environment and installs locked dependencies quickly and repeatably |
| pnpm | MIT | Installs web dependencies from a lock file |
| Django system checks, migration check and tests | BSD-3-Clause | Confirms production security settings, that database changes are complete and that the API behaves as specified |
| GraphQL schema export and code generation check | MIT | Fails the build if the API schema and the web types disagree |
| TypeScript check and production build | Apache-2.0, MIT | Fails the build on type errors or a broken web build |
| pip-audit | Apache-2.0 | Checks Python dependencies against published vulnerabilities |
| pnpm audit | MIT | Checks web dependencies against published vulnerabilities; high and critical findings fail the build |
| Software bill of materials | SPDX format (ISO/IEC 5962:2021) | Lists every component and licence in each release, for audit and vulnerability response |

```mermaid
flowchart TB
  A["Change pushed"] --> B["Install from lock files"]
  B --> C["API checks and tests"]
  B --> D["Code generation, type check, web build"]
  C --> E["Dependency audits and licence check"]
  D --> E
  E --> F(["All checks pass"])
  F --> G["Images built once, signed,<br/>with bill of materials"]
  classDef control fill:#FFFFFF,stroke:#D11F3E,stroke-width:2px
  class F control
```

**Hosted CI service.** CI runners may be hosted outside Kenya. They process source code and synthetic test data only; no personal data, board papers or production secrets are sent to them (document 4, hosting rules).

**Documentation toolchain.** The project documents are written in Markdown and built into branded PDFs with Python-Markdown 3.11 (BSD-3-Clause), Playwright 1.66 with Chrome (Apache-2.0), pypdf 7.3 (BSD-3-Clause) and Mermaid 11.17 for diagrams (MIT).

## Licence compliance

The portal's components use licences that permit internal use and hosting free of charge, and the group's obligations are met by keeping notices, managing a small number of copyleft components and checking every release.

| Licence type | Licences in the stack | What the group must do | Allowed for the portal |
| --- | --- | --- | --- |
| Permissive | MIT, BSD-3-Clause, BSD, ISC, Apache-2.0, PSF-2.0, MIT-CMU, PostgreSQL Licence | Keep copyright and licence notices; for Apache-2.0, keep any NOTICE file and note changes | Yes |
| Weak copyleft | LGPL-3.0 (psycopg) | Use the library unchanged, as a separate replaceable component; if the group changes it and distributes the portal, share those changes | Yes, unchanged |
| Network copyleft | AGPL-3.0 (Redis 8) | If the group changes the software and users reach it over a network, the changed source must be offered to them | Yes for Redis, used unchanged; other components only with Group Legal approval |
| Source-available | Redis Source Available Licence 2.0, Server Side Public Licence 1.0 | Restrictive terms that are not open source | No |
| Proprietary | Hosting, storage and CI services | Comply with each licence or service agreement, including any data processing agreement | Yes, when licensed and recorded |

**Licence rules**

| Rule | Requirement | Standard |
| --- | --- | --- |
| Allowed list | New components use a licence on the allowed list; any other licence needs Group Legal approval before use | ISO/IEC 5230:2020 |
| Bill of materials | Each release has a software bill of materials in SPDX format listing every component, version and licence | ISO/IEC 5962:2021 |
| Licence check in CI | The pipeline flags any component whose licence is not on the allowed list | ISO/IEC 5230:2020 |
| Notices | Third-party licence notices are kept with each release | ISO/IEC 5230:2020 |
| Asset register | Paid licences (hosting, Docker Desktop if needed) are recorded with owner, scope and renewal date | ISO/IEC 27001 A.5.9, A.5.32 |
| Supplier services | Hosting, storage, email and CI providers are assessed for security and data protection before use; personal data outside Kenya is documented as a transfer | ISO/IEC 27001 A.5.19 to A.5.23; Data Protection Act 2019; ODPC guidance |

Software is protected in Kenya as a literary work under the Copyright Act, 2001, so licence terms are enforceable; using components outside their terms is a legal risk as well as an audit finding (ISO/IEC 27001 A.5.32).

## Version and support policy

Versions are locked for every build, patched quickly when security fixes are released, and moved to a new major version before support ends.

**Support dates for the main components**

| Component | Version at go-live | Security support until | Action |
| --- | --- | --- | --- |
| Python | 3.15 | October 2031 | Follow patch releases every two months |
| Django | 6.1 | December 2027 | Move to Django 6.2 LTS (supported until April 2030) within six months of its April 2027 release |
| PostgreSQL | 16 | 9 November 2028 | Plan major upgrade in 2028 |
| Next.js | 16.5 | October 2027, two years from the release of Next.js 16 under the Next.js support policy | Follow minor releases; plan the next major version before October 2027 |
| Node.js | 26 LTS | April 2029 | Follow LTS patch releases |
| React | 19 | Current major version | Follow minor releases |
| Apollo Client | 4.3 | Current major version | Follow minor releases |
| TypeScript | 7.0 | Current major version | Follow minor releases |
| Redis | 8 or later | Supported release line at go-live | Follow minor releases |

**Version rules**

| Rule | Requirement | Standard |
| --- | --- | --- |
| Lock files | Python and web dependencies are installed only from lock files with exact versions and checksums; manifests may state ranges, builds may not | ISO/IEC 27001 A.8.32 |
| Container images | Base and service images are pinned to a version and digest; "latest" tags are never used | ISO/IEC 27001 A.8.9, A.8.32 |
| One package manager | Each part of the stack uses one package manager and one lock file in every environment, including CI and container builds | ISO/IEC 27001 A.8.9 |
| Security fixes | Critical fixes applied within 7 days and high within 30 days of release, through the normal change process | ISO/IEC 27001 A.8.8 |
| Routine updates | Minor and patch updates reviewed and applied monthly | ISO/IEC 27001 A.8.8 |
| Major upgrades | Planned at least 6 months before support ends; tested in staging with the full regression suite | ISO/IEC 27001 A.8.32 |
| End of support | No component runs in production after its security support ends | ISO/IEC 27001 A.8.8; IRA July 2024 cybersecurity directive (benchmark) |

## Open decisions

Two technology decisions remain open; each must be made by its owner before the Phase 1 design gate.

| No. | Decision | Affects | Owner |
| --- | --- | --- | --- |
| TD1 | Docker Desktop subscription for the developer on Windows or macOS, if the group's size requires them | Development environment, budget | Head of ICT |
| TD2 | Approve the open source licence policy: allowed list, approval route and bill of materials format | All components | Group Legal |

**Approval of this document.** Sign-off by the roles in the Approvals table under Document control sets this technology stack, with its version and licence policies, as the baseline for the build; changes follow the change control in document 1.

## Glossary and sources

| Term | Meaning |
| --- | --- |
| Allowed range | The versions of a component that the project's manifests accept |
| Baseline version | The exact version in use on 11 December 2026 |
| Copyleft | A licence that requires changed versions of the software to be shared under the same licence in some circumstances |
| LTS | Long-term support: a release that receives security fixes for a published period |
| Lock file | A file listing the exact version and checksum of every component, so each build installs the same software |
| Permissive licence | A licence that allows use, change and hosting with few conditions, usually keeping notices |
| SBOM | Software bill of materials: a list of every component and licence in a release |
| SPDX | The standard format for a software bill of materials (ISO/IEC 5962:2021) |

**Sources consulted**

- Board Portal — Project Scope and Objectives (document 1), Project Modules (document 2), System Workflow (document 3) and System Architecture (document 4), version 0.1
- Project dependency manifests and lock files, and the licence data published with each component, as at 11 December 2026
- Redis, [Redis adopts dual source-available licensing](https://redis.io/blog/redis-adopts-dual-source-available-licensing/) and [Redis licences](https://redis.io/legal/licenses/)
- Laravel, [release notes and support policy](https://laravel.com/docs/master/releases) and [Laravel Cloud regions](https://cloud.laravel.com/docs/applications); Lighthouse, [GraphQL server for Laravel](https://github.com/nuwave/lighthouse)
- Docker, [Docker Desktop licence agreement](https://docs.docker.com/subscription/desktop-license/)
- Next.js [support policy](https://nextjs.org/support-policy); Node.js [release schedule](https://nodejs.org/en/about/previous-releases); Django [supported versions](https://www.djangoproject.com/download/#supported-versions); PostgreSQL [versioning policy](https://www.postgresql.org/support/versioning/); Python [status of versions](https://devguide.python.org/versions/)
- Office of the Data Protection Commissioner, [Guidance Note on Cross-border Data Transfers](https://www.odpc.go.ke/wp-content/uploads/2026/04/Guidance-Note-on-Cross-border-Data-Transfers.pdf); Republic of Kenya, Data Protection Act, 2019 and Copyright Act, 2001
- ISO/IEC 27001:2022 and ISO/IEC 27002:2022; ISO/IEC 5230:2020; ISO/IEC 5962:2021; ISO/IEC/IEEE 15289:2019; ISO 21502:2020; WCAG 2.2

ISO standards are cited by number and year; the group's licensed copies are the reference text.
