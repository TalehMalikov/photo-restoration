# Identity Service

Owns authentication and the user's profile/role.

## Responsibilities

- Authenticate users via Globus Auth and establish a session
- Store and expose user profile attributes (name, email, institution, role)
- Upgrade a user's role from free to premium when billing confirms an active subscription

## Layout

- `domain/` — `UserProfile` entity, `UserRepository` port
- `application/` — `AuthenticateUser`, `GetUserProfile`, `UpgradeUserRole` use cases
- `infrastructure/` — Globus Auth client, Postgres/RDS-backed repository
- `presentation/api/` — login/callback/profile routes, including `GET /identity/profile/{id}`
  which other services call instead of reading the accounts table directly
- `presentation/webhook/` — consumes Billing's `SubscriptionActivated` notification and calls `UpgradeUserRole`

## Collaborates with

- **Billing** — reacts to `SubscriptionActivated` events to upgrade a user's role
- Every other service — depends on Identity for authentication/authorization
