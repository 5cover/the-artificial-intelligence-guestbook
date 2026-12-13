# Archive format artefacts

Machine-readable parts of the archive format, kept apart from any application code because the format must outlive the application ([ADR 0006](../docs/decisions/0006-archive-first-replaceable-application.md)).

- [schema/](schema/): JSON Schemas (draft 2020-12) for edition records and for the editions registry. They are normative for [the archive format](../docs/specs/archive-format.md). Every edition carries a copy of the record schemas; `registry.schema.json` describes the registry kept outside the editions.

Format version 0 is unstable until the rehearsal edition (#38).
