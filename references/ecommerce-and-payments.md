# E-commerce and payments gaps

- Catalog, variants, inventory tracking and oversell prevention
- Cart persistence (guest and logged-in), price recalculation server-side
- Checkout: address validation, shipping options, taxes/VAT, discounts/coupons, guest checkout
- Payments through a PCI-compliant provider; never handling raw card data; 3-D Secure/SCA
- Webhooks from the provider verified and idempotent; reconciliation
- Order lifecycle: confirmation email, status tracking, cancel, refund, return, partial fulfillment
- Subscriptions: trials, upgrades/downgrades/proration, cancellation, failed-payment retries (dunning), invoices/receipts
- Currency and rounding handled with integers/decimals
- Fraud checks, rate limits on checkout/coupon endpoints
- Tax reporting, invoices, accounting export
- Admin: manage orders, refunds, inventory, customers
- Abandoned-cart handling (with consent); wishlists; reviews
- Terms, refund policy, contact info visible
