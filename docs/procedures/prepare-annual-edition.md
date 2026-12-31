# Prepare the annual edition

Readiness: Draft. External provider instructions remain unverified.

## Inputs

The edition period and cutoff, its moderation queue, the current context pages and reference shelf, the edition registry and copy inventory, the archive build and validation tools, and the offline signing key.

## Steps

1. Before the edition, run the [recovery and deletion drill](rehearse-recovery-and-deletion.md). Before the first hosted edition, complete and record the [release-readiness checks](../specs/archive-format.md#first-hosted-edition-readiness). Record the receipt cutoff and build snapshot instant. Select only eligible testimonies and their latest approved public revision at that instant; pending edits do not block an edition, and pending first submissions are excluded. Check the coverage statement.
2. Review each included context page for the edition's period, even if its text does not change. Record the review date and any revisions. Review the published reference shelf for dead links and changed operators. Freeze the reviewed material with its dates, bibliographies and disclosures ([ADR 0019](../decisions/0019-context-pages.md), [ADR 0020](../decisions/0020-reference-shelf.md)).
3. Build the unsigned public-data bag on the server. Recheck restrictions before release. On the custodian's machine, follow the [archive build and validation specification](../specs/archive-format.md#building-and-validating), including schema, privacy, BagIt and offline readability checks. After validation, compress and sign with the offline key.
4. Publish and register the edition, and place the required copies at the two sites: project hosting and the custodian's offline drive. [Check edition copies](#check-edition-copies).
5. Restore one edition from one copy into an empty directory, verify it, and read its text and JSON without the application. Record the result and elapsed time.

## Outputs and success

The reviewed edition is validated, signed, published, copied and registered. All copies match their published digests. Record fixity results and the edition drill result and time in `docs/operations/`.

## Check edition copies

1. For the annual check, use the inventory of every copy of every edition. After a migration, use the inventory of the migrated copies. Use the published digests in both cases.
2. Compare each copy to its published digests. Repair any damaged copy only from a matching copy; never change the manifest to fit the damaged copy.
3. Record the results and any repairs in `docs/operations/`. The check succeeds when all copies checked match.

## Sources

[Archive format](../specs/archive-format.md#integrity-and-signature), [licence file](../specs/archive-format.md#licence-file), and [building and validating](../specs/archive-format.md#building-and-validating); [data model](../specs/data-model.md#edition-periods); [ADR 0019](../decisions/0019-context-pages.md); [ADR 0020](../decisions/0020-reference-shelf.md).
