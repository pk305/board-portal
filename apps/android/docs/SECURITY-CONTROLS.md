# Security and quality controls: Android app

This file maps the app's controls to ISO/IEC 27001:2022 Annex A (the references document 04
already uses), OWASP MASVS v2, the Data Protection Act 2019 (Kenya), and ISO/IEC 25010
quality characteristics. Server-side controls (access rules, audit trail, watermarking,
lockout) stay in the API and are listed in document 04. This file covers what the device
adds or must not break.

The status column describes this scaffold: **Done** (in the code), **Partly** (started),
**Open** (needs work or a decision).

## ISO/IEC 27001:2022 Annex A

| Control | What the app does | Where | Status |
| --- | --- | --- | --- |
| A.5.14 Information transfer | Papers open only in the in-app viewer. No share, print, copy or "open with". Screenshots and recordings blocked | `feature/papers`, `ScreenProtection` | Done |
| A.5.15, A.8.3 Access control, information access restriction | The app shows what the API returns. No client-side role logic decides access | All repositories | Done |
| A.5.17 Authentication information | Password never stored or saved to instance state. MFA challenge kept in the ViewModel only. Resets go through the company secretary | `feature/auth` | Done |
| A.5.34 Privacy and PII protection | Operations request only the fields shown. No analytics or third-party SDKs. Logs masked | `core/network/src/main/graphql`, `Log` | Done |
| A.8.1 User endpoint devices | Screen protection, no backup or transfer, tokens bound to the device. Rooted-device and MDM policy | Manifest, `data_extraction_rules.xml` | Partly (D10) |
| A.8.5 Secure authentication | Password plus TOTP. 15-minute access token in memory, single-use refresh token. Server idle and absolute limits respected. Sign-out revokes on the server | `core:security`, `SessionRefresher`, `AuthRepository` | Done |
| A.8.9 Configuration management | Per-environment flavours from one codebase. Release config can't be relaxed by a debug flag | `app/build.gradle.kts` | Done |
| A.8.10 Information deletion | Paper files deleted on close and at start. Tokens cleared on sign-out and on a refused refresh | `PaperFiles`, `TokenStore` | Done |
| A.8.11 Data masking | Tokens, emails, 6-digit codes and URL signatures masked in every log line | `core/common/Log.kt` | Done |
| A.8.12 Data leakage prevention | FLAG_SECURE, recent-apps preview disabled, no clipboard export of paper content | `ScreenProtection` | Done |
| A.8.15 Logging | The audit trail is server-side. The device keeps minimal local logs and no board content | `Log` | Done |
| A.8.20, A.8.21 Network security | HTTPS only, system trust anchors only, certificate pinning with a backup pin, TLS 1.2+ strong suites, no redirects | `network_security_config.xml`, `ApolloModule` | Done (pins to set) |
| A.8.24 Use of cryptography | AES-256-GCM, key in the Android Keystore (hardware-backed where available), random IV per value | `KeystoreCipher` | Done |
| A.8.25, A.8.28 Secure development, secure coding | Lint and compiler warnings fail the build, detekt rules, unit tests, code review via pull requests | `build-logic`, `config/detekt` | Done |
| A.8.8 Technical vulnerabilities | Dependency scan (Trivy) on release; Renovate upgrades; pinned versions | `.github/workflows/android.yml`, `renovate.json` | Done |
| A.8.30 Outsourced development, supply chain | Fixed repositories, dependency verification metadata, actions pinned to SHAs, SBOM per release | `settings.gradle.kts`, CI | Partly (metadata to generate, SHAs to fill) |
| A.8.31 Separation of environments | dev, staging and prod flavours with separate IDs, hosts and pins | `app/build.gradle.kts` | Done |
| A.8.32 Change management | Signed release bundles built only by CI from `main` and tags; signing keys in a protected environment; Play App Signing | CI `release` job | Partly (D8) |
| A.5.24-A.5.26 Incident management | Remote session revocation ("sign out everywhere" on the API) ends app sessions at the next call | API + `SessionRefresher` | Done |

## OWASP MASVS v2

| Group | Requirement in short | How |
| --- | --- | --- |
| MASVS-STORAGE-1 | Sensitive data stored securely | Only the refresh token is stored, sealed with a Keystore key |
| MASVS-STORAGE-2 | No sensitive data leaks | Backup and transfer off; logs masked; no board content cached |
| MASVS-CRYPTO-1/2 | Strong crypto, proper key management | Platform AES-GCM; non-exportable Keystore key; no custom crypto |
| MASVS-AUTH-1/2/3 | Secure auth and sessions | Server-side auth and MFA; short-lived access token; server-enforced limits; biometric re-unlock planned (D3) |
| MASVS-NETWORK-1/2 | Secure transport, pinning | TLS policy and pins as above |
| MASVS-PLATFORM-1/2/3 | Safe IPC, WebViews, UI | One exported launcher activity; no WebView; FLAG_SECURE |
| MASVS-CODE-1/2/3/4 | Up-to-date platform, dependencies, input validation | minSdk 29; pinned and scanned dependencies; server validates all input, client checks format only |
| MASVS-RESILIENCE-1/2/3 | Integrity, anti-tamper, obfuscation | R8 obfuscation; Play Integrity check open (D10) |
| MASVS-PRIVACY-1/2/3/4 | Data minimisation, transparency, user control | No trackers; privacy notice in More; DPIA covers the app (D11) |

## Data Protection Act 2019 (Kenya)

- **Data minimisation (s.25):** operations ask only for what a screen shows, and the device
  stores no personal data beyond the session token.
- **Location of processing:** the app is a client of the Kenyan-hosted API (document 04, P3).
  Push notifications through Firebase would send data outside Kenya, so they need a DPO
  assessment first (D12).
- **Security of processing (s.41):** the controls above.

## ISO/IEC 25010 quality characteristics

| Characteristic | Approach |
| --- | --- |
| Security | Above |
| Reliability | `Outcome` instead of exceptions; retry on screen; tokens recovered or cleared, never left half-written |
| Maintainability | Modules with one-way dependencies; convention plugins; generated GraphQL types; mappers in one place |
| Usability and accessibility | 48 dp targets; screen-reader labels; live-region errors; British English copy; WCAG 2.2 AA contrast from the brand palette |
| Performance efficiency | Lazy lists; one query per screen; PDF pages rendered on demand |
| Compatibility | Android 10 and later; the same API contract as the web app |
| Portability | iOS can follow the same layering. Kotlin Multiplatform could share `core:model`, `core:common` and the Apollo layer later |
