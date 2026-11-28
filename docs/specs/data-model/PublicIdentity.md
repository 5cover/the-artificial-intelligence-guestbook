# PublicIdentity

Status: Accepted (2026-11-20; amended 2026-11-28)

`PublicIdentity` is a structured value on a testimony revision, not a public account profile. `identity_mode` is required while the value is present; other fields are optional subject to the constraints below. Identity changes follow the same review and publication flow as text changes. The site uses the identity on the public revision, and editions use the identity on the archived revision.

| Field | Type | Class | Notes |
| --- | --- | --- | --- |
| `identity_mode` | `enum(IdentityMode)` | public | |
| `display_name` | `line(100)?` | public | For `named` and `pseudonymous` only |
| `age_range` | `enum(AgeRange)?` | public, with rules | Section 2.4.1 |
| `country` | `country?` | public | |
| `region` | `line(100)?` | public | Shown on the testimony page as given; not a filter ([browsing and filters](../browsing-and-filters.md), section 3.1) |
| `languages` | `list(lang)?` | public | The languages the contributor lives in, distinct from the testimony's language. No duplicates. |
| `profession` | `line(100)?` | public | |
| `activity_domain` | `enum(ActivityDomain)?` | public | Optional single choice for browsing, independent of the free-text `profession` |
| `activity_domain_note` | `line(200)?` | public | Section 1.5 |
| `organization` | `line(200)?` | public | |
| `organization_type` | `enum(OrganizationType)?` | public | |
| `organization_type_note` | `line(200)?` | public | Section 1.5 |
| `link` | `url?` | public | Rendered `rel="ugc nofollow noopener"` (ADR 0003) |

Constraints:

1. `(identity_mode = 'anonymous') = (display_name IS NULL)`.
2. Domain layer, because it joins the consent record: a testimony whose consent record has `declared_age_band = 'under-16'` has `identity_mode` `anonymous` or `pseudonymous`, and no `age_range`, `link`, `organization`, `organization_type`, `organization_type_note` or `region` (ADR 0013, D5). A display name that looks like a real name is a moderator check, not a constraint.

A minor's testimony shows no age and no age range at all. An "under-18" label would itself mark the contributor as a minor, which makes them a target ([privacy research](../../research/privacy-failures.md), R17.2; legal research, section 4). A minor who wants to say they are young can say so in the text.

The contribution form shows this guidance beside the activity domain selector: "Choose the category that most specifically describes your principal activity. For example, if you are a software engineer, choose Computing and technology rather than Engineering and manufacturing." A blank selection means the contributor has not provided a category; it is distinct from Other.
