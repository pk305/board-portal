# Decisions and open items: Android app

Numbered so code comments can refer to them. **Open** items need an owner's answer before
release.

| # | Topic | Position in this scaffold | Owner | Status |
| --- | --- | --- | --- | --- |
| D0 | Native apps are out of scope in document 01 ("the responsive web app is used instead") | Built as a proposal. Needs a scope change, budget and an update to documents 01, 04, 05 and 06 | Product owner | Open |
| D1 | "Trust this device for 30 days" | Not shown. The API has no trusted-device support (same open question as the web sign-in) | Product owner / ISO | Open |
| D2 | Where the refresh token lives | Sealed with a Keystore AES-256-GCM key in app-private storage, excluded from backup. The web keeps it in an HTTP-only cookie; document 04 "Session" needs a mobile line | Information Security Officer | Open (document update) |
| D3 | Biometric re-unlock after the app has been in the background | Not built. Proposed: BiometricPrompt (class 3) after 5 minutes in the background; the server's 30-minute idle limit stays the real control | Information Security Officer | Open |
| D4 | Offline reading of board packs | Not supported: nothing is cached. If directors need offline packs, design encrypted, time-limited, remotely wipeable storage and get it approved first | Product owner / ISO | Open |
| D5 | Aptos in the app | Bundled from the same files as the web app. Confirm that the Microsoft licence allows embedding in an app (the same check is open for the web) | Group Legal | Open |
| D6 | Error codes from the API | The API reports errors by message only. Ask the API to add `extensions.code` (UNAUTHENTICATED, FORBIDDEN, BAD_USER_INPUT); `ErrorMapper` already prefers it | Backend lead | Open |
| D7 | Unverified versions in `libs.versions.toml` | Marked `verify`. Confirm on first sync and generate dependency verification metadata | Mobile lead | Open |
| D8 | Application ID, Play account, signing | `ke.co.acentria.boardportal` is a placeholder. Use Play App Signing with an upload key held only in CI | Group IT | Open |
| D9 | Persisted queries | Not used. Add when the API supports an allow-list of operations; it reduces the attack surface | Backend lead | Later |
| D10 | Rooted or tampered devices; MDM | Not checked. Proposed: Play Integrity verdict sent to the API at sign-in, with the API deciding; distribute through managed Google Play if the group uses an MDM | Information Security Officer | Open |
| D11 | DPIA | The app must be added to the portal's DPIA before release (Data Protection Act 2019) | Data Protection Officer | Open |
| D12 | Push notifications | Not built. FCM is a transfer outside Kenya: send content-free pushes only (the same rule as email, S4), after a DPO assessment. Alternatively, poll while the app is open | DPO / Product owner | Open |
| D13 | Non-PDF papers | Not shown in the app. They are not watermarked by the API (open decision Q9) | Product owner | Open |
| D14 | Illustrations and logo | The onboarding art and logo need converting from the official SVGs to vector drawables (Android Studio "Vector Asset"), never redrawn | Mobile lead | To do |
| D15 | Votes and Library tabs, risk, compliance, evaluations | Screens to build next. The API already supports them | Mobile lead | To do |
