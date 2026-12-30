# 0044. No shared cache, and per-request edition downloads

Status: Accepted (2026-12-30)

Issue: none

## Context

The [threat model](../specs/threat-model.md#availability-and-abuse-at-scale) said that public pages are cacheable and served by the reverse proxy. The [deletion lifecycle](../specs/deletion-lifecycle.md#testimony-withdrawal-procedure) requires that a withdrawn or hidden testimony stops being exposed at once, and that invalidation which fails blocks the affected output. No purge mechanism for a reverse-proxy cache is specified or tested, so a cached copy could outlive a withdrawal. [ADR 0032](0032-simplify-first-release-and-defer-translations.md) already does not require reverse-proxy content caches at launch. The [identifiers](../specs/identifiers.md#data-urls) forbid a stale cached package response from bypassing a block.

The traffic of a single VPS does not yet show that caching is needed. Caching would add a second place where withdrawal has to reach, which the [deletion lifecycle](../specs/deletion-lifecycle.md#inventory-of-places) would then have to enumerate and verify.

## Decision

1. No shared cache serves testimony pages, data responses or edition packages. This covers reverse-proxy content caches and CDNs. Each request is answered from the current state of the testimony or edition.
2. An edition package is served only after the application checks, on that request, that the edition is current and safe. Its response is marked `Cache-Control: no-store`. A disabled or superseded package is therefore refused on the next request, without waiting for a purge.
3. Rate limiting per hashed IP continues to apply to dynamic endpoints.
4. A cache may be introduced only by a later ADR. That ADR must specify a purge that is verified and fails closed, and it must name the places in the deletion inventory that it adds.

## Consequences

- Every public page and every download reads the database. That is more load than a cached design, and it is accepted while traffic is small.
- A withdrawal or hiding takes effect at the next request, which keeps the immediate-effect rules of the [testimony lifecycle](../specs/data-model/Testimony.md#state-transitions) simple to verify.
- Package downloads cannot be served as static files by the proxy alone. The application must authorize each one.
- [ADR 0006](0006-archive-first-replaceable-application.md) describes public pages as designed to be cacheable. Live caching is removed by this ADR; the reproducible static renderings in editions are unaffected.
- Revisit when measured traffic shows that the application cannot serve the load within the accepted limits, or when a CDN is proposed. Then the cache design and its purge check go in a new ADR.
