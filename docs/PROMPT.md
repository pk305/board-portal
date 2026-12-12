You are continuing work on the Acentria Group Board Portal. Acentria Group is a Kenyan group of five companies: insurance broking, reinsurance broking, actuarial services, investments and technology. The broking companies are licensed by the Insurance Regulatory Authority (IRA); Acentria Investments Limited falls under the Capital Markets Authority (CMA); the reinsurance broker is also accredited by IRA Uganda. The group is NOT an insurer: treat insurer-only rules (IRA 2011 governance guidelines, the draft 2025 guidelines, the July 2024 cyber directive) as benchmarks unless you confirm they apply to intermediaries. Read everything below before changing anything.

## Where things are (already unpacked)
- Project: /var/www/board-portal
  - backend/: Django 5.2, strawberry-graphql 0.34x + strawberry-graphql-django 0.99, JWT (PyJWT) with TOTP MFA (pyotp), Celery/Redis, django-storages + boto3 (S3/MinIO). Settings in config/settings/{base,dev,prod}.py.
    Apps (backend/apps/): core, accounts, entities, meetings, documents, resolutions, compliance, risk, evaluations, audit, notifications (+ dashboard.py).
  - frontend/: Next.js 15 App Router, React 19, Apollo Client 3.13, Tailwind v4.1, GraphQL Code Generator with the near-operation-file preset (operations in src/features/**/*.graphql, hooks in __generated__). Package manager: pnpm.
  - docker-compose.yml, backend/Makefile (run make from backend/), .github/workflows/ci.yml. There is no docs/ISO-CONTROLS.md; if a document needs a control map, build it from the code (e.g. the A.8.x comments in settings) and say so.
  - Types: `make schema` (python manage.py write_graphql_schema schema.graphql), then `pnpm codegen` in frontend/.
  - Demo data: `make seed` (python manage.py seed_demo). Sign in as cosec@demo.local / Demo-Board-2026! (one demo user per role).
- Docs: /var/www/board-portal/docs
  - md/: the Markdown source of each document (md/01 Project Scope and Objectives.md, md/02 Project Modules.md, ...).
  - pdf/: only the built PDFs (pdf/Board Portal - 01 Project Scope and Objectives.pdf, ...). Document 1 is approved.
  - pdf-build/make.py and render.py: branded PDF build (HTML -> Playwright -> pypdf). make.py already uses Aptos, and ROOT, K and FONTS point at this machine. make.py reads docs/md/NN Title.md and render.py writes docs/pdf/Board Portal - NN Title.pdf. The *.manrope.* files have been deleted.
  - design/: empty. The APPROVED sign-in design is design/sign-in.html inside ~/Downloads/Board Portal handoff.zip (a copy is at ~/Pictures/sign-in.html). Unzip it into docs/design/.
- Brand kit: ~/Downloads/Acentria Group Branding 1/Acentria Group Branding/. Use only the official files, never redraw them:
  - Logos: "RGB - online usage/SVG/Logo 1 Acentria Group red and white.svg" (dark backgrounds) and "... red and black.svg" (light backgrounds).
  - Graphics in "Acentria Brand Pictures/": "Graphics 2.png" (outline A on black), "A graphic red.svg" (the cover art make.py uses now), "Fluid dots red.svg", "Fluid dots grey.svg".
  - Favicon: SVG/Symbol 3.svg (PNG/Symbol 3.png as a fallback).
- Aptos fonts: ~/.local/share/fonts/Aptos*.ttf (Regular, Italic, SemiBold, Bold and italics, Display, Display Bold).

## Brand rules
- Colours: Core Red #D11F3E (accent only), Dynamic Red #FF1A1A (sparing), Absolute Black #1A1A1A / #141414, Charcoal #999999, Light Grey #E5E5E5, White.
- Currency "KES 1,250,000". Dates "11 December 2026" everywhere, including document bylines. British spelling. Default classification "Internal".
- FONT: Aptos everywhere. Manrope has been removed (web app, PDFs, build scripts); never reintroduce it.
  - PDFs: embed it with @font-face from the folder above (already done in make.py).
  - Web app: DONE. Aptos is self-hosted with next/font/local from frontend/src/app/fonts/ (400, 600, 700 and italics) in layout.tsx; globals.css uses var(--font-aptos).
  - Before shipping Aptos in the web app, confirm with me that our Microsoft licence allows web embedding.
  - If any font file is missing, stop and ask. Never substitute another font silently.
  - Document 1 now says "Aptos typeface" (done, no version bump).

## Task 1: implement the approved sign-in page
Rebuild frontend/src/app/(auth)/login/page.tsx to match docs/design/sign-in.html exactly:
- Two equal columns.
- LEFT: black #141414 panel, with:
  - the red-and-white logo centred at the top
  - a soft red radial glow, a faint outline "A" bleeding off the right edge, and grey fluid dots at the bottom
  - the boardroom vector illustration (chair in red at the head of a red-outlined table, two grey and two light directors, no floating cards)
  - the "BOARD PORTAL" eyebrow, the headline "Secure governance for the group's boards and committees." and a red bar
  - "Restricted system. Access is logged and monitored." at the bottom
- RIGHT: white, with a compact centred form:
  - "Sign in" heading and "Use your work email and password."
  - Email; Password with show/hide and "Forgot password?" (a message saying resets go through the company secretary, not a reset flow)
  - "Trust this device for 30 days", a black "Continue" button, and "Protected by two-step verification"
- Trusted devices: the backend has no "trust this device" support today. Show the checkbox as in the design, but ask me whether to build the backend part (a device cookie that skips TOTP for 30 days, with an audit entry) or hide the checkbox for now.
- No preview buttons, no demo values.
- Keep the existing login and MFA logic: the Login, VerifyMfa and BeginMfaEnrolment operations in src/features/auth/data/mutations.graphql and their generated hooks, plus the MFA enrolment QR code (qrcode.react). MFA screens use the same layout.
- Replace the raw "Failed to fetch" with: "We can't reach the portal right now. Check your connection and try again, or contact the company secretary."
- Put the illustration in a reusable component under src/components/, next to Logo.tsx. Update Logo.tsx to use the official SVGs.
- Create frontend/public/brand/ and copy both logo SVGs into it. Set Symbol 3 as the favicon (src/app/icon.svg or metadata in layout.tsx).
- CORS: base.py defaults CORS_ALLOWED_ORIGINS to localhost only, and CSRF_TRUSTED_ORIGINS copies it. In dev.py (or the default), allow both http://localhost:3000 and http://127.0.0.1:3000; backend/.env.example already lists both. "Failed to fetch" came from this origin mismatch, or from the backend not running.
- Verify:
  - Run the backend (`make dev`) and frontend (`pnpm dev`), and sign in with the demo user, including MFA.
  - Check a phone width: the form comes first, the brand panel stacks below.
  - Run `pnpm typecheck` and `pnpm build`.
  - Take screenshots and compare them with sign-in.html.

## Task 2: project documentation set (ISO-aligned, Kenyan professional standard)
Six documents, each as Markdown in docs/md/ plus a branded PDF in docs/pdf/ built with `python docs/pdf-build/make.py N && python docs/pdf-build/render.py N`.
1. Project Scope and Objectives: DONE, PDF built in Aptos.
2. Project Modules: one section per module, each with:
   - purpose, features and user roles
   - main workflows and business rules
   - data entities, taken from the actual Django models
   - the related ISO and Kenyan requirements

   Modules: Accounts & Security, Group Structure & Boards, Meetings, Board Packs & Documents, Minutes & Actions, Resolutions & E-voting, Risk & Capital, Compliance, Board Evaluation, Audit Trail, Notifications, Dashboard.
   - Use the seven roles in document 1: System administrator, Company secretary, Chair, Director, Executive, Auditor, Observer.
   - Risk & Capital must fit a broking, actuarial and investment group: regulatory minimum capital and solvency for intermediaries, client reinsurance placements and treaties, KRIs. Do not use insurer concepts (risk-based capital adequacy ratio, ORSA, own reinsurance programme) unless the risk app models them. Check backend/apps/risk and ask me if it conflicts.
3. System Workflow: end-to-end flows and module interactions, as Mermaid diagrams rendered to SVG in the PDF (add the Mermaid step to make.py). Cover:
   - meeting lifecycle
   - board pack publication
   - conflict declaration and recusal
   - e-voting and circular resolutions
   - minutes approval
   - regulatory filing reminders and licence expiry (the Celery beat jobs in base.py)
   - sign-in with MFA
4. System Architecture: align with our development guidelines. They are NOT in this folder: ask me for them before writing this document. Cover:
   - components, and deployment from docker-compose to production
   - security architecture and data protection
   - hosting location: under the Data Protection Act 2019 and the ODPC Guidance Note on Cross-border Data Transfers (2026), cloud servers outside Kenya count as a cross-border transfer
   - backups and DR (ISO 22301): recovery point 24 hours or less, recovery time 8 hours or less, 99.5% availability target, as in document 1
   - logging, including the hash-chained audit trail and its nightly verification
5. Technology Stack: each layer with the versions actually pinned in requirements.txt and package.json, the reason it was chosen and its licence. Include Aptos and its licence terms.
6. Implementation Plan:
   - phases, deliverables and phase gates
   - timeline as a drawn Gantt chart
   - RACI and a full risk log (extending R1–R8 from document 1)
   - testing: UAT, penetration test, DPIA
   - training, cutover and 90-day hypercare

   It must match document 1: go-live at the end of week 8 after baseline approval, and three phases (weeks 1–2 Mobilise and design, 3–6 Build in two two-week sprints, 7–8 Test, migrate and go live), each closed by a gate. Add the items document 1 leaves open:
   - budget
   - Group Legal's review of the articles of association for e-voting and circular resolutions (if the articles need amending, that is a shareholder special resolution and may not fit the 8 weeks)
   - Legal's confirmation of retention periods
   - a must/should/could prioritisation for scope that does not fit

Every document follows document 1's structure:
- Document control, Approvals and Revision history tables with exactly the same fields and columns as document 1 (version 0.1, Internal, owner Group Company Secretary, prepared by Kennedy Mwanzi Peter, Software Developer). Add Group Legal to Approvals where the document touches legal validity.
- A lead sentence that states the point; short sections; tables for compared items; diagrams for flows, architecture and timelines.
- Kenyan law, cited where relevant:
  - Insurance Act Cap 487
  - IRA Corporate Governance Guidelines 2011 and the draft 2025 guidelines (recheck their status online; as of document 1 they were not gazetted)
  - IRA July 2024 cybersecurity directive
  - Data Protection Act 2019 and its 2021 regulations (General; Registration of Data Controllers and Processors)
  - ODPC cross-border transfer guidance
  - Capital Markets Act Cap 485A
  - Companies Act 2015
  - Computer Misuse and Cybercrimes Act 2018
  - Evidence Act and Kenya Information and Communications Act (electronic records)
- Standards: ISO/IEC 27001/27002/27701, ISO 37000, 31000, 37301, 15489, 22301, 9001 clause 7.5, ISO 21502, ISO/IEC/IEEE 29148 and 15289, WCAG 2.2 AA.
- State requirements and design only. Never say what the project code has or has not built (no "as built", gap tables against the code, code identifiers or source code as a source). Business choices still open go in an "Open decisions" table with an owner; report code gaps to me in chat.
- Check on the web any regulation you are unsure of, and cite primary sources (IRA, ODPC, Kenya Law), not news articles, where they exist. Never invent section numbers.

PDF layout: follow "Board Portal - 01 Project Scope and Objectives.pdf" exactly. Do not change its colours or backgrounds, and do not change make.py's styling:
- White cover with the faint red "A" art, red-and-black logo, red eyebrow "Project documentation · N of 6", title, subtitle, red bar and metadata strip.
- Contents page with red numbers and the fluid-dots band.
- Each section on a new page with a red two-digit kicker. Header: the red-and-black logo and the short title. Footer: "Acentria Group · Internal" and page/total.
- Tables with black header rows and zebra stripes; grey callout boxes with a red left rule.
- After each build, render the pages to PNG and check them (fonts are Aptos, nothing overflows, diagrams are legible) before calling it done.

Work order: Task 1 first, then rebuild PDF 1 in Aptos, then documents 2 to 6 in order. Show me each document before starting the next.
