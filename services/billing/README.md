# Billing Service

Owns the Free -> Premium subscription flow via Stripe.

## Responsibilities

- Create a Stripe customer and subscription for a user upgrading to Premium
- Emit a `SubscriptionActivated` event on success, for Identity and Data Lifecycle to react to

## Layout

- `domain/` — `Subscription` entity, `SubscriptionRepository` port
- `application/` — `CreateSubscription` use case, outbound ports
- `infrastructure/` — Stripe-backed payment provider
- `presentation/api/` — the subscribe/upgrade route

## Collaborates with

- **Identity** — `SubscriptionActivated` triggers a role upgrade
- **Data Lifecycle** — `SubscriptionActivated` triggers a thaw of the user's archived results
