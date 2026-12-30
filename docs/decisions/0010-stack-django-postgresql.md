# 0010. Application stack: Django 5.2 LTS on PostgreSQL 18

Issue: #7

## Context

The [stack RFP](../proposals/stack-rfp.md) applied pass/fail gates, then 15 weighted criteria derived from the plan and the ADRs, to thirteen candidates and a reference anti-stack.

Django scored highest under the criteria in force (86.4), well ahead of Symfony (77.4). Its lead comes from the first-party admin for one-person moderation, gettext-based i18n, PostgreSQL full-text search with French and English configurations, foundation governance and a published security policy.

The owner values TypeScript for modelling complex data, but minimal TypeScript (68.8) and the other TypeScript options were considered and not adopted.

## Decision

1. The application framework is **Django**, on its **5.2 LTS** series, tracking the latest 5.2 patch release. Per the RFP sources, 5.2 is supported until April 2028, and the next LTS, 6.2, is planned for April 2027.
2. The database is **PostgreSQL 18**.
3. The architecture follows section 8 of the RFP: reverse proxy, the Django application, PostgreSQL, systemd timers for jobs, encrypted off-site backups, and an archive exporter that reads through the domain layer and writes the canonical format, which is specified independently of the application ([ADR 0006](0006-archive-first-replaceable-application.md)).
4. The archive specification (#13) is written before the application is scaffolded (#21).
5. The RFP is concluded and kept in `docs/proposals/` as the record of how this decision was reached.

## Consequences

- The application language is Python, on the version fixed in [ADR 0017](0017-development-environment-and-unstyled-mvp.md).
- The typing gap measured by criterion 15 is narrowed deliberately: strict static type checking with Django type stubs, and types generated from the archive JSON Schema where the domain model meets the export.
- Upgrade calendar: Django 5.2 support ends in April 2028. The move to the next LTS must be planned well before then, and goes on the operations calendar (#33).
- Implementation choices the RFP left open (its questions 4 to 11), to be decided in implementation work (#21, #22):
  - job runner: systemd timers and management commands only, or a database-backed task package;
  - magic-link library, with a maintenance threshold, or a thin in-project flow on Django's signing tools;
  - admin: Django's admin on a restricted path, with a phishing-resistant second factor;
  - context pages: Markdown in the repository (the default) or a CMS such as Wagtail;
  - reverse proxy: Caddy or nginx;
  - additional abuse challenge only if observed abuse warrants it ([ADR 0032](0032-simplify-first-release-and-defer-translations.md));
  - search for languages without a PostgreSQL stemmer: the "simple" configuration.
- Revisit if Django's governance or security policy changes materially, or if the archive specification reveals a requirement the stack serves poorly.
