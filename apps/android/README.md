# Board Portal: Android app

The native Android client for the Acentria Group Board Portal. It talks to the same Django
GraphQL API as the web app (`/graphql/`) and applies no business rule of its own: access,
voting, quorum, recusal and audit stay on the server (document 04, P1 and P5).

> **Scope.** Document 01 lists native mobile apps as **out of scope** for the first release
> ("the responsive web app is used instead") and as a backlog item. This project needs a
> scope change approved by the product owner before it is built and released. See
> [docs/DECISIONS.md](docs/DECISIONS.md), D0.

Put this folder in the repository at `mobile/android/`. The CI workflow and the schema
check assume that path.

## Stack

Versions are pinned in [`gradle/libs.versions.toml`](gradle/libs.versions.toml). Lines
marked `verify` there still need checking against the vendor's release page.

| Layer | Choice |
| --- | --- |
| Language and build | Kotlin 2.4, Android Gradle plugin 9.5, Gradle 9.6 (wrapper), JDK 17, version catalog, convention plugins in `build-logic/` |
| UI | Jetpack Compose (BOM 2026.09.00), Material 3, type-safe Navigation Compose |
| GraphQL | Apollo Kotlin 5: types generated from `backend/schema.graphql`, operations in `.graphql` files |
| Dependency injection | Hilt (KSP) |
| Storage | Keystore AES-256-GCM plus DataStore for the refresh token only. No board content stored |
| Network | OkHttp: TLS 1.2+ with strong suites, certificate pinning, no cache |
| Quality | Android Lint (warnings fail the build), detekt, unit tests (JUnit, coroutines-test, Turbine) |
| Android levels | minSdk 29 (Android 10), target and compile SDK 37 |

## Modules

```text
app/                   Application, MainActivity, navigation shell, per-environment config
core/common            Outcome, AppError, LoadState, redacting Log        (plain Kotlin)
core/model             Domain types the screens use                       (plain Kotlin)
core/security          Keystore cipher, token store, session state, screen protection
core/network           Apollo client, schema and operations, auth interceptor, refresh, error mapping
core/data              Repositories: GraphQL to domain mapping, Outcome results
core/designsystem      Brand theme (Aptos, colours), components, error messages
feature/onboarding     First-launch steps and notification permission
feature/auth           Sign-in, two-step verification, enrolment, forced password change
feature/home           Dashboard
feature/meetings       Meeting list, meeting detail, agenda, attendance
feature/papers         Watermarked paper viewer (view only)
feature/votes          Resolution and vote casting with receipt
feature/more           Secondary destinations, sign out
```

Dependencies go one way only: `app → feature → core:data → core:network, core:security → core:model, core:common`.
Features never depend on each other, and never see GraphQL or security internals.
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Getting started

Prerequisites: Android Studio (current stable), JDK 17, and the Android SDK for API 37.

```bash
cd mobile/android
./gradlew :app:assembleDevDebug      # dev build
./gradlew detekt lintDebug testDebugUnitTest
```

Before the first build:

1. Set `distributionSha256Sum` in `gradle/wrapper/gradle-wrapper.properties` from
   gradle.org/release-checksums.
2. Check the versions marked `verify` in `gradle/libs.versions.toml`.
3. Generate dependency verification metadata and commit it:
   `./gradlew --write-verification-metadata sha256 help`.
4. Replace the placeholder hosts and certificate pins in `app/build.gradle.kts` once the
   hosting provider (AD1) is chosen.

The dev build points at a dev API. To use a local API on an emulator, add a `local` flavour
with `https://10.0.2.2:8000/graphql/`, and a debug-only network security config that trusts
your development CA. Never relax the release configuration.

## GraphQL workflow

1. Change the API, then run `make schema` in `backend/`.
2. Copy `backend/schema.graphql` to `core/network/src/main/graphql/schema.graphqls`. CI
   fails if the two differ.
3. Edit operations in `core/network/src/main/graphql/*.graphql`. Ask only for the fields
   a screen shows.
4. Build. Apollo regenerates the Kotlin types, and the repository mappers in `core:data`
   are the only code that changes.

## Security

The full control map is in [docs/SECURITY-CONTROLS.md](docs/SECURITY-CONTROLS.md)
(ISO/IEC 27001:2022 Annex A, OWASP MASVS v2, Data Protection Act 2019). In short:

- **Sessions:** the refresh token is sealed in the Android Keystore and the access token is
  held in memory only. There is one refresh at a time, and the API's idle and 12-hour
  limits are enforced.
- **Transport:** HTTPS only, certificate pinning, system trust anchors only.
- **Board content:** never written to disk, except a PDF while it's open in the viewer,
  which is deleted on close. Screenshots and screen recordings are blocked. Nothing is
  backed up or transferred to another device.
- **Logging:** release builds log warnings and errors only, with tokens, emails and codes
  masked.
- **Supply chain:** pinned versions, dependency verification, SBOM and scan in CI,
  Renovate for upgrades, signing keys only in a protected CI environment.

## Status

This is a scaffold. It has not yet been compiled: the machine it was written on could not
reach Google's Maven repository. Expect a short round of fixes on the first sync.
Implemented end to end: onboarding, sign-in with MFA, home, meetings, the paper viewer and
voting. The Votes and Library tabs, risk, compliance, evaluations, push notifications and
biometric unlock are next (see docs/DECISIONS.md).
