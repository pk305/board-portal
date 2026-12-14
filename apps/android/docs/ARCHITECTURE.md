# Architecture

Android client for the Board Portal. Follows Google's recommended app architecture
(UI layer, data layer, optional domain layer) and the modularisation guide, with one
addition: a `core:security` module that holds every device-side control.

## Layers

```mermaid
flowchart TD
  UI["feature:* Compose screens<br/>stateless content + stateful wrapper"] --> VM["ViewModels<br/>StateFlow&lt;UiState&gt;"]
  VM --> REPO["core:data repositories<br/>Outcome&lt;T&gt;, domain types"]
  REPO --> NET["core:network<br/>Apollo client, AuthInterceptor, SessionRefresher"]
  REPO --> SEC["core:security<br/>TokenStore, KeystoreCipher, SessionState"]
  NET --> API[("Board Portal API<br/>/graphql/")]
  NET --> SEC
```

| Layer | Holds | Rules |
| --- | --- | --- |
| UI (`feature:*`) | Composables, ViewModels, navigation routes | Screens get state, send events. No GraphQL types, no tokens. Copy lives with the screen. |
| Data (`core:data`) | Repository interfaces and GraphQL implementations | The only code that sees generated Apollo models. Returns `Outcome<T>` and never throws. |
| Network (`core:network`) | Schema, operations, Apollo client, interceptors | Bearer token per request, single-flight refresh, error mapping. |
| Security (`core:security`) | Token storage, screen protection, session state | No UI, no network. |
| Model (`core:model`) | Plain Kotlin domain types | No Android. |

## State and events

- Each screen has one `UiState` (a data class or `LoadState<T>`) exposed as a `StateFlow`
  and collected with `collectAsStateWithLifecycle`.
- Events go up as plain function calls (`vm.cast(comment)`). Navigation is a callback
  passed down from `app/navigation/AppShell.kt`, so features don't know about each other.
- Passwords are kept in composable `remember` state, not `rememberSaveable`, so they are
  never written to the saved-instance bundle. The MFA challenge token stays in the ViewModel.

## Session lifecycle

```mermaid
sequenceDiagram
  participant App
  participant Store as TokenStore (Keystore)
  participant API
  App->>API: login(email, password)
  API-->>App: mfaRequired, mfaToken
  App->>API: verifyMfa(mfaToken, code)
  API-->>App: accessToken (15 min), refreshToken (single use)
  App->>Store: seal refresh token, keep access token in memory
  Note over App,API: Every operation carries Authorization: Bearer access
  App->>API: query ...
  API-->>App: error "Session expired"
  App->>Store: read refresh token (one refresh at a time)
  App->>API: refreshToken(refreshToken)
  API-->>App: new pair (old refresh token now spent)
  App->>API: retry the operation once
  Note over App,API: Idle 30 min, 12 h absolute, revoked or reused token: API refuses, app clears tokens, shows sign-in
```

## GraphQL practice

- **Contract:** one schema file, `backend/schema.graphql`, exported by Django. The app keeps
  a byte-for-byte copy and CI fails if it drifts.
- **Operations:** named and checked against the schema at build time. Fragments are shared
  per entity (`MeetingRow`, `ResolutionRow`, `SessionUser`).
- **Data minimisation:** each operation asks only for the fields its screen shows.
- **No normalised cache:** board content stays in memory for the session only (D4). A
  memory-only cache can be added later without changing the screens.
- **Errors:** mapped once in `ErrorMapper` to `AppError`, and from there to a fixed message.
  Server text is shown only for business-rule refusals, which the API already writes for
  users.
- **Retries:** after a refresh, an operation is retried once. A vote is never cast twice,
  because the API authenticates before it resolves anything.
- **Limits:** the API applies query depth and token limits and masks errors in production.
  Persisted queries are a candidate once the API supports them (D9).

## Testing

| Level | Tool | Where |
| --- | --- | --- |
| Unit | JUnit 4, kotlinx-coroutines-test, Turbine | ViewModels with fake repositories; `SessionRefresher`; `Log.redact` |
| GraphQL | Apollo test support, MockWebServer | Repository mapping and error paths (add per repository) |
| UI | Compose UI test | One happy path per feature (add with each screen) |
| Accessibility | Compose semantics, Accessibility Scanner, TalkBack pass | WCAG 2.2 AA targets from document 06 |
| Security | MobSF static scan, manual MASVS checklist, penetration test | Before go-live (document 06) |
