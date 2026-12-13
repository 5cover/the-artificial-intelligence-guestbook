# Processing register

Status: Draft (identification-data retention entry only)

## Statutory identification-data retention

| Item | Record |
| --- | --- |
| Controller | Raphaël Bardini |
| Purpose and basis | Retain contributor identification data as required by LCEN Article 6(V)(A) and Decree 2021-1362; GDPR Article 6(1)(c). |
| Data subjects | Users whose covered identification or connection data the service collects. |
| Data and expiry | Account email with the account's creation and closure instants: five years from contract end at closure. No other Article 3 account data is collected. For each creation, edit or deletion of content by the contributor, the account email and the operation's date and time: one year from the operation ([ADR 0037](../decisions/0037-first-release-identification-records.md)). See [retention schedule](../specs/retention.md), rows 5, 32 and 33. |
| Access and recipients | Restricted custodian access for statutory retention only; disclosure to competent authorities on a valid legal basis. Confirm processor access and transfers from the deployment inventory. |
| Safeguards | Separate from account and content processing. Scheduled expiry; restoration must not reset expiry or reactivate closed accounts. |

Complete the field and processor inventory before launch under [ADR 0021](../decisions/0021-hosting-identification-data-retention.md).
