# TechPath AI — Authentication & Authorization Flow
**Owner:** Kirolos Emad — Backend Dev 1  
**Architecture baseline:** `ARCHITECTURE.md` v2 — 21 Dec 2026  
**Contract:** BF-2 — Auth and session  
**Status:** Backend design draft for team review  
**Repository destination:** `docs/design/backend/auth-authorization-flow.md`

---

## 1. Purpose

This document defines how TechPath AI identifies users, issues and refreshes tokens, ends sessions, and protects role-restricted endpoints.

It follows the Architecture v2 decisions:
- The Backend owns authentication and authorization.
- There are two roles: `user` and `admin`.
- The admin dashboard is restricted to `admin`.
- Passwords are hashed with bcrypt or Argon2.
- The proposed session design uses a short-lived JWT access token and a refresh token with rotation.
- Logout revokes the refresh token.
- Backend-to-AI-Service requests use an internal service key; the AI Service is not public.

**Important:** Token lifetimes and several token/session details are marked Proposed in Architecture v2. This document recommends defaults but does not silently turn them into team-approved decisions.

---

## 2. Actors and responsibilities

| Actor / component | Responsibility |
|---|---|
| Flutter app | Sends credentials, stores tokens in secure device storage, attaches access token to Backend requests, requests refresh when needed |
| Web dashboard | Admin-only client; sends access token to Backend |
| Backend Auth module | Validates credentials, hashes passwords, issues/verifies tokens, rotates/revokes refresh tokens |
| Authorization middleware | Checks access-token validity and role before a protected handler runs |
| PostgreSQL | Stores users and hashed refresh-token records |
| AI Service | Receives internal Backend requests; does not authenticate end users directly |

Clients must communicate with the Backend only. They must not call the AI Service or database directly.

---

## 3. Token model

### 3.1 Access token

**Recommended format:** signed JWT.

Recommended claims (Proposed):
- `sub`: user UUID.
- `role`: `user` or `admin`.
- `iat`: issued-at timestamp.
- `exp`: expiry timestamp.
- `jti`: unique token ID.

The Backend verifies the signature, expiry and expected issuer/audience before trusting claims. The access token is sent in:

```http
Authorization: Bearer <access_token>
```

**Suggested lifetime:** 15 minutes. This is an example in Architecture v2, not a locked value.

### 3.2 Refresh token

**Recommended implementation:** cryptographically random opaque token (not a JWT), returned only to the authenticated client.

- Store only a secure hash of the refresh token in `refresh_tokens.token_hash`.
- Associate it with `user_id`, `token_family_id`, `expires_at`, and optional revocation metadata.
- Never log or store the raw refresh token in the database.
- The client stores it in platform secure storage (for Flutter, secure storage rather than ordinary preferences).

**Suggested lifetime:** 7 days for the MVP, configurable. Architecture v2 gives 7–30 days as an example range; the final value must be agreed in BF-2.

### 3.3 Refresh rotation

Every successful refresh:
1. Hash the submitted refresh token and find its record.
2. Reject it if it does not exist, is expired or is revoked.
3. Issue a new access token.
4. Generate a new refresh token.
5. Revoke the old refresh token.
6. Store the hash of the new refresh token in the same token family.
7. Set the old record's `replaced_by_token_id` to the new record.

**Reuse detection (Proposed):** if an already-revoked refresh token is presented again, revoke all active tokens in that token family and require the user to log in again. Confirm this behavior in BF-2 before implementation.

---

## 4. Main authentication flows

### 4.1 Register

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant App as Flutter App
    participant API as Backend API
    participant DB as PostgreSQL

    User->>App: Enter email and password
    App->>API: POST /auth/register
    API->>API: Validate request and normalize email
    API->>DB: Check whether email already exists
    alt Email is available
        API->>API: Hash password with bcrypt or Argon2
        API->>DB: Insert user with role = user
        API-->>App: 201 Created
    else Email already exists
        API-->>App: 409 EMAIL_ALREADY_EXISTS
    end
```

Rules:
- Public registration always creates a `user` role.
- A client must never be allowed to submit `role = admin`.
- Passwords are hashed before persistence.
- Email uniqueness must be enforced by the database as well as request validation.

### 4.2 Login

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant App as Flutter App
    participant API as Backend API
    participant DB as PostgreSQL

    User->>App: Enter email and password
    App->>API: POST /auth/login
    API->>DB: Find user by normalized email
    API->>API: Verify password against password_hash
    alt Credentials are valid
        API->>API: Create short-lived JWT access token
        API->>API: Generate opaque refresh token
        API->>DB: Store hash + expiry + token family
        API-->>App: 200 access_token + refresh_token + expires_in
        App->>App: Store tokens in secure storage
    else Credentials are invalid
        API-->>App: 401 INVALID_CREDENTIALS
    end
```

Do not reveal whether the email or password was incorrect; return a generic invalid-credentials response.

### 4.3 Refresh access token

```mermaid
sequenceDiagram
    autonumber
    participant App as Flutter App
    participant API as Backend API
    participant DB as PostgreSQL

    App->>API: POST /auth/refresh with refresh_token
    API->>API: Hash submitted refresh token
    API->>DB: Find matching refresh-token record
    alt Token is active and not expired
        API->>API: Create new access token and refresh token
        API->>DB: Revoke old token and insert new token hash
        API-->>App: 200 new access_token + new refresh_token
        App->>App: Replace stored tokens securely
    else Token is invalid, expired or revoked
        API-->>App: 401 INVALID_REFRESH_TOKEN
        App->>App: Clear local tokens and require login
    end
```

The client must replace both stored tokens after a successful refresh. It must not keep using the previous refresh token.

### 4.4 Logout

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant App as Flutter App
    participant API as Backend API
    participant DB as PostgreSQL

    User->>App: Select Logout
    App->>API: POST /auth/logout with access token and refresh token
    API->>API: Authenticate request and identify token owner
    API->>DB: Revoke the submitted refresh token
    API-->>App: 204 No Content
    App->>App: Delete access and refresh tokens from secure storage
```

**Important behavior:** Architecture v2 explicitly requires logout to revoke the refresh token. A stateless access JWT may remain valid until its short expiry unless the team adds an access-token denylist/session-version check. For the MVP, the proposed simpler behavior is: revoke refresh token immediately, delete tokens on the client, and keep the access-token lifetime short. Confirm whether immediate access-token invalidation is required.

---

## 5. Authorization and roles

### 5.1 Role definitions

| Role | Allowed access |
|---|---|
| `user` | Own profile, CV, skills, target, assessment attempts, gap reports, roadmap, progress and chat |
| `admin` | Admin dashboard and admin-only analytics/operations endpoints |

The dashboard is admin-only. Public registration can create only `user` accounts.

### 5.2 Authorization flow

```mermaid
flowchart TD
    A[Incoming API Request] --> B{Public endpoint?}
    B -->|Yes| C[Run public handler]
    B -->|No| D[Read Bearer access token]
    D --> E{Token valid and not expired?}
    E -->|No| F[401 Unauthorized]
    E -->|Yes| G[Load subject and role claims]
    G --> H{Required role allowed?}
    H -->|No| I[403 Forbidden]
    H -->|Yes| J[Run handler]
    J --> K[Apply ownership check to requested user data]
```

### 5.3 Endpoint access matrix

| Endpoint / area | `user` | `admin` | Access rule |
|---|---:|---:|---|
| `POST /auth/register` | Public | Public | Creates `user` only |
| `POST /auth/login` | Public | Public | Authenticates account |
| `POST /auth/refresh` | Refresh token | Refresh token | Requires valid refresh token |
| `POST /auth/logout` | Authenticated | Authenticated | Revokes caller's refresh token |
| `/me/*` profile, CV, target, gap, roadmap, progress | Yes | Not automatically | Must access the current user's records |
| `/assessments/*` | Yes | As explicitly needed | User can take assessments; admin generation/review is separate |
| `/chat/*` | Yes | As explicitly needed | User's own sessions only |
| `/market/*` read endpoints | Yes | Yes | Public-to-authenticated users unless product chooses otherwise |
| `/admin/*` | No | Yes | Admin role required |
| Internal `/v1/*` AI Service | No direct client access | No direct client access | Backend service-to-service only |

The admin role does not automatically grant permission to read or modify every user's private data. Any support/admin access to personal data must be explicitly designed and approved.

### 5.4 Resource ownership checks

For all user-scoped routes:
- Derive `user_id` from the verified access token (`sub`).
- Do not trust a `user_id` supplied by the client to decide whose data is read or changed.
- For resources addressed by ID (CV upload, assessment attempt, gap report, roadmap, chat session), verify that the resource belongs to the authenticated user.
- Return `404` for a resource that does not exist or does not belong to the caller, to avoid exposing another user's resource IDs.

---

## 6. Backend-to-AI Service authentication

The AI Service is an internal service, not a client-facing API.

Proposed flow:
1. Flutter or Dashboard sends its request to Backend with the user's access token.
2. Backend authenticates the user and checks the requested operation.
3. Backend calls the AI Service over the private service network.
4. Backend includes a service credential (for example `X-Service-Key`) from an environment variable.
5. AI Service validates the service credential and accepts only internal requests.
6. Backend returns the AI result to the client and persists user-domain results where required.

Rules:
- Do not send the user's access token as the AI Service's service credential.
- Do not expose the AI Service publicly.
- Store keys in environment variables/secrets manager, never in Git.
- Use HTTPS/TLS between services where the deployment environment requires it.
- Agree service-key rotation and failure behavior with the AI team under BD-1.

---

## 7. Error responses

Use the common Backend error shape proposed by Architecture v2:

```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Email or password is incorrect.",
    "details": {},
    "request_id": "req_example"
  }
}
```

Suggested auth error codes (Proposed):

| HTTP | Code | Meaning |
|---|---|---|
| `400` | `VALIDATION_ERROR` | Invalid or missing request fields |
| `401` | `INVALID_CREDENTIALS` | Login failed |
| `401` | `INVALID_ACCESS_TOKEN` | Missing, invalid or expired access token |
| `401` | `INVALID_REFRESH_TOKEN` | Refresh token is invalid, expired or revoked |
| `403` | `FORBIDDEN` | Valid identity but role is not allowed |
| `409` | `EMAIL_ALREADY_EXISTS` | Registration email already exists |
| `429` | `RATE_LIMITED` | Too many auth attempts (rate-limiting policy to be agreed) |

Messages must not expose password hashes, token contents, signing secrets, or whether a particular account exists during login.

---

## 8. Security checklist

- [ ] Hash passwords with bcrypt or Argon2.
- [ ] Never return or log password hashes.
- [ ] Normalize email consistently and enforce uniqueness in PostgreSQL.
- [ ] Public registration cannot assign `admin`.
- [ ] Sign access JWTs with a secret/private key stored outside the repository.
- [ ] Verify token signature, expiry, issuer and audience.
- [ ] Use HTTPS for client-to-Backend traffic.
- [ ] Store refresh-token hashes only in PostgreSQL.
- [ ] Rotate refresh tokens on every successful refresh.
- [ ] Revoke refresh token on logout.
- [ ] Store tokens in Flutter secure storage, not ordinary preferences.
- [ ] Protect `/admin/*` with Admin role checks.
- [ ] Check ownership for every user-scoped resource.
- [ ] Keep AI Service private and authenticate Backend-to-AI calls with a service credential.
- [ ] Keep `.env` and real credentials out of Git; commit only `.env.example`.
- [ ] Add rate limiting for login/register/refresh (exact limits Proposed).

---

## 9. BF-2 decisions to close with Flutter and the team

The Architecture leaves exact token/session values open. Agree on these before implementation:

1. Access-token lifetime. **Recommendation:** 15 minutes.
2. Refresh-token lifetime. **Recommendation:** 7 days for MVP; configurable.
3. Refresh-token format. **Recommendation:** opaque random token stored as a hash.
4. Refresh-token reuse detection. **Recommendation:** revoke the token family and require login again.
5. Logout semantics. Confirm whether revoking refresh token + clearing local storage is sufficient, or whether access JWTs need immediate revocation.
6. Admin account provisioning. **Recommendation:** no public Admin registration; seed the first Admin through a controlled deployment/seed process.
7. Flutter token storage. Confirm secure-storage package and behavior on refresh failure.
8. Backend-to-AI service key name, storage, rotation and internal network policy with Data & AI (BD-1).
9. Rate limits and login lockout policy.

Once agreed, record final values in the BF-2 contract and update this document from Proposed to Decided.

---

## 10. Acceptance checklist

- [ ] Register, login, refresh and logout flows are documented.
- [ ] Password hashing approach is specified.
- [ ] Access-token and refresh-token responsibilities are clearly separated.
- [ ] Rotation and revocation behavior is documented.
- [ ] `user` and `admin` roles are documented.
- [ ] Admin-only route protection is documented.
- [ ] User resource ownership checks are documented.
- [ ] Backend-to-AI Service authentication is separated from end-user auth.
- [ ] Error codes and failure behavior are listed.
- [ ] Proposed decisions are clearly identified and sent for BF-2 approval.
- [ ] The document is reviewed by Backend and Flutter; AI reviews the internal service-auth part if needed.

---

## 11. Architecture references

- `ARCHITECTURE.md` §4.3 — Backend ownership and `auth` module.
- `ARCHITECTURE.md` §8.1 — public authentication endpoints and Bearer token convention.
- `ARCHITECTURE.md` §8.2 — internal AI Service endpoints.
- `ARCHITECTURE.md` §9.1–§9.2 — authentication, roles, privacy and secrets.
- `ARCHITECTURE.md` §12.2, BF-2 — auth and session contract.
