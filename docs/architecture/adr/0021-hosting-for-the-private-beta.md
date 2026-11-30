# ADR-0021: Hosting for the private beta

- Status: Proposed, deferred: on 2026-11-30 the Project Owner decided to deploy only once the
  application is complete, after its design (D-0071)
- Date: 2026-11-30

## Context

Passenger reports (ADR-0018) and any feedback need RailSpot reachable. The hosting choice costs
money and places data with a third party, so the Project Owner decides it (AGENTS.md §12). The
options, their official prices on 2026-11-30 and their trade-offs are in the
[hosting study](../../research/HOSTING_OPTIONS.md).

## Options

1. **A virtual server running the tested Compose stack**: Aruba Cloud in Bergamo (€ 5.49 + VAT a
   month) or Hetzner in Finland or Germany (€ 16.99 to € 19.99). The cheapest, every log under
   RailSpot's control; updates, TLS, backups and monitoring are RailSpot's work.
2. **A platform with a managed database**: Render in Frankfurt ($16 to $23 a month), Clever Cloud
   or Scalingo in Paris. Less work; some keep client connection data in their own logs; none is in
   Italy.
3. **A large cloud in Milan** (AWS, Azure or Google): Italy and managed services, at $33 to $66 a
   month before a load balancer, with much more configuration.

## Proposal

Option 1 with Aruba Cloud VPS H.2-4 in Bergamo (IT3) for staging and the private beta, with the
TLS proxy, off-server database dumps, automatic security updates and a deployment workflow started
by hand, all in the repository. Hetzner is the alternative if its backups and tooling matter more
than the Italian location.

## Consequences

- None yet: nothing is deployed and no provider is chosen until the Project Owner decides.
- Prices change: the study is read again from the official pages before the decision.
