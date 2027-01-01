# Content reports

A signed-in user with a verified email address can report a published model or project through its detail page. Use the rights category for content ownership issues, unsafe for harmful content, spam for unsolicited promotion and other for concerns outside those categories. Do not include personal information. Reports do not hide content automatically.

The API accepts ten submissions per account per hour in the current single-worker deployment. Only one open report per account and target is stored. A duplicate returns the same acknowledgment. Neither the author nor other users can list reports via HTTP.

## Operator procedure

Only authorized operators with access to the API environment and database should use this CLI. From the API directory run `python -m app.services.moderation list` to review the first 100 open items in order. Treat report details as untrusted text. Keep them out of shared logs. Review the current target and its license and preserve necessary evidence privately.

Use `python -m app.services.moderation dismissed --id NUMBER` to close a report without changing publication. Use `python -m app.services.moderation unpublished --id NUMBER` to return the matching item to a private draft. This is reversible through normal publishing. It does not impose a permanent ban. The decision, time and local operator name are recorded atomically. A stale or missing target requires manual review. A common container account is insufficient for individual reviewer attribution.

No automatic record purge runs. Restrict access to the operational team and include reports in protected backups. Before wider community launch establish named reviewer identities, retention and appeal rules, an abuse contact and a process for recurring violations. Migration 0010 creates the queue. Its downgrade drops reports and requires a separate reviewed backup.
