# Water Billing System

<div align="center">

![WaterBillingSystem](https://github.projectnova.download/public/project/water-billing-system.svg)

</div>

A billing system for a small water utility, from the meter to the receipt.

A reader taps a phone against an NFC tag at the meter and the reading is recorded. From there the
system computes the bill, applies the tariff, tracks who has paid, and lets a customer check their
own account.

## What it does

Readings happen offline. The meter-reading app derives its password on the device, so a reading can
be taken where there is no signal and uploaded when a connection appears.

Billing is progressive: consumption is priced in tiers, and an unpaid bill accrues a penalty after
the grace period without anyone applying it by hand.

A payment goes to the oldest unpaid bill first, and the excess becomes credit on the account.
Partial payments land in the same place as one full payment.

Customers see their own account and nothing else, staff see the routes they are responsible for, and
the API enforces that rather than the pages.

Every edit to a reading or a payment is recorded with who made it and when. Reports and a dashboard
cover collections, arrears and consumption over a period.

## Frontend

Design language: `custom-wbs`, the app's own navy and rose palette (`#1a1a2e` chrome, `#e94560`
accent) as a project one-off kit on the CDN
(`https://cdn.projectnova.download/custom-wbs/theme.css`, plus `mobile.css` under
`media="(max-width: 768px)"`).

Tailwind is compiled per app into `shared/static/common/css/tailwind.css`, which re-supplies the
Bootstrap vocabulary the templates and page JS were written against. Bootstrap itself is gone;
modals, collapse and alert dismissal live in `shared/static/common/js/ui-modal.js`.

## Running it

```bash
# env comes from the shell, there is no .env file (see .env.example for the full list)
export DEPLOYMENT_TYPE=debug
docker compose up -d
```

The customer portal is at `/customer/`, the staff panel at `/staff/`, and the admin panel at
`/developer/`.

## Documentation

The stack serves the docs at `/documentation/`; the sources are in
[`documentation/docs`](documentation/docs). They cover the API contract, the tariff and penalty
rules, the payment waterfall, NFC provisioning, and the schema.

## License

All rights reserved. See [LICENSE](LICENSE).
