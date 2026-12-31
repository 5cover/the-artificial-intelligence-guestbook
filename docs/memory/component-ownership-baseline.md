---
name: component-ownership-baseline
description: Owner-approved internal ownership directions for application reconciliation.
---

# Component ownership baseline

Lifecycle owns publication protection. Protection is set and cleared under the testimony lock, and clearing names the exact protection identity. A case-record capability owns case append and query primitives independently of back-office action dispatch. Notifications owns delivery evidence; lifecycle receives completion through a callback supplied by composition within the completion transaction.

The owner approved these three internal boundaries to remove dependency cycles during the structural migration. They do not establish executable independence, specify all transaction and failure details, or authorize new public actions or changes to journal contents. The remaining contracts and concurrency guarantees must be established and tested before the affected components are frozen.
