# PublicIdentity

`PublicIdentity` is a structured value on a testimony revision, not a public account profile. `identity_mode` is required while the value is present; other fields are optional subject to the constraints below. Identity changes follow the same review and publication flow as text changes. The site uses the identity on the public revision, and editions use the identity on the archived revision.

Personal data: A name, pseudonym or combination of identity fields may identify or relate to a person; publication does not make it non-personal.

Field|Type|Policy|Notes
-|-|-|-
`identity_mode`|`enum(IdentityMode)`|`publishable`
`display_name`|`line(100)?`|`publishable`|For `named` and `pseudonymous` only
`country`|`country?`|`publishable`
`region`|`line(100)?`|`publishable`|Shown on the testimony page as given; not a filter ([browsing and filters](../browsing-and-filters.md#filters-offered))
`profession`|`line(100)?`|`publishable`
`activity_domain`|`enum(ActivityDomain)?`|`publishable`|Optional single choice for browsing, independent of the free-text `profession`
`organization`|`line(200)?`|`publishable`
`organization_type`|`enum(OrganizationType)?`|`publishable`
`link`|`url?`|`publishable`|Rendered `rel="ugc nofollow noopener"` (ADR 0003)

Field policy: `publishable` fields are eligible for public representation only through the selected revision and its applicable access and age rules. Identity is retained and cleared with the revision body under [Revision body retention and access](Revision.md#body-retention-and-access); hosted editions follow their separate privacy-revision lifecycle.

Constraints:

1. `(identity_mode = 'anonymous') = (display_name IS NULL)`.
2. Domain layer, because it joins the consent record for the revision being approved: a revision whose `declared_age_band = 'under-16'` has `identity_mode` `anonymous` or `pseudonymous`, and no `link`, `organization`, `organization_type`, or `region` (ADR 0013, D5). A display name that looks like a real name is a moderator check, not a constraint. A later approved revision declared at 16 or over follows its own consent path; earlier editions keep the identity they captured.

The first release does not collect or publish an age range for anyone. This avoids implying that the 16-or-over gate establishes adulthood. A contributor who wants to mention their age can do so in the text.

The contribution form shows this guidance beside the activity domain selector: "Choose the category that most specifically describes your principal activity. For example, if you are a software engineer, choose Computing and technology rather than Engineering and manufacturing." A blank selection means the contributor has not provided a category; it is distinct from Other.
