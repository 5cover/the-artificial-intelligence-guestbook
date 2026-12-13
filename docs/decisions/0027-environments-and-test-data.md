# 0027. Two environments, invented test data, and an empty production at launch

Status: Accepted (2026-12-01)

Issue: #47

## Context

Nothing specified how environments and test data are separated. The deletion drill ran "on the production system with a test testimony", and a published test testimony would leave a permanent tombstone, a used public ID and a withdrawal list entry. Rehearsals need data before any real testimony exists. The project has one custodian and one server.

## Decision

1. Two environments: local (including CI) and production. No staging: a third environment is another place to secure and keep data out of, for little gain with one custodian and one server.
2. Test data is invented, deterministic and kept in the repository. Production data is never copied out of production, even anonymised.
3. Production refuses the seed command, test settings and fake data generators. Each environment has its own secrets, database and backup storage. Email outside production never reaches real addresses.
4. Rehearsals run locally on seed data. Before a real edition, one may also run on production; its output is never published and is deleted once checked.
5. Automated tests cover the deletion behaviour of every place under project control. The production drill becomes a restore drill on the real infrastructure, onto a temporary machine, because only real backups, keys and journal show that recovery works.
6. Before launch, the drill uses a test account and an unpublished test testimony. At launch, the production database is emptied and test data is kept inaccessible. An immutable pre-launch backup is allowed to expire under its configured lock; it is not claimed to have been deleted early. The current recovery journal must continue to prevent a restore of that backup from exposing test data. Production opens to real submissions only after this reset is verified.

The binding rules are in [environments and test data](../specs/environments-and-test-data.md).

## Consequences

No test data reaches the archive, the public ID sequence or the withdrawal list. Deployments cannot be tried on a staging copy; a change is checked locally, then deployed. The launch reset becomes a pre-launch duty. Revisit item 1 if deployments to the VPS start failing in ways local checks do not catch.
