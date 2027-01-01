# Upload inventory and recovery

Run `python -m app.services.reconcile` from the API directory or inside the API container with its existing environment. Use the same database, approved root and quarantine mount as the API. Prefer a read-only database role and read-only mounts. Run against an existing initialized database. Use a consistent snapshot or pause writes and the scan worker first.

The command compares project and model references with both storage roots. It reads metadata only and never removes or publishes a file. Exit 0 means no discrepancies. Exit 1 reports findings in aggregate JSON. Exit 2 means the filesystem check was incomplete. Treat any execution error as an incomplete inventory. No scheduler is installed.

- Alert on nonzero findings and track orphan count, bytes and oldest age in seconds. Rerun after outstanding transfers finish. Temporary upload files, links and unrecognized names count as unexpected entries.
- For missing or incorrectly located objects, restrict affected content, take a coordinated backup and compare the database snapshot with the approved and quarantine snapshots. Check both file tables before deciding that any key is unreferenced. Null legacy keys require manual mapping.
- For duplicates or size discrepancies, keep both copies isolated. Restore known-good bytes from backup into quarantine, require a new scan and verify both public metadata and delivery before reopening access. Never mark an object clean manually.
- Preserve suspected orphans pending review. Require an agreed retention period, a second consistent inventory, explicit approval and a recovery copy before any manual disposal. This command has no deletion mode.

This is an on-demand consistency check. It cannot certify file integrity, undo a failed transaction, or replace a restore drill.
