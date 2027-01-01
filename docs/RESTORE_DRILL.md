# PostgreSQL 17 offline restore drill

From the repository root, with PostgreSQL 17 binaries in PATH and API development dependencies installed, run `apps/api/.venv/bin/python infrastructure/checks/restore_drill.py`. Add `--suite` to test the restored disposable cluster. Run as an unprivileged user.

The script creates a fresh cluster on a random loopback port and two test uploads. After a clean shutdown it copies the database, approved files and quarantine together, starts a separate restored copy, runs the read-only inventory and checks byte equality and public access. Only temporary test data is used. The scanner is simulated. This is an offline same-version exercise.

For operational recovery, stop writes and the scanner, take a coordinated encrypted backup of the entire stopped cluster and both file volumes, preserve the matching application version and keep keys in separate protected storage. Never copy a running PostgreSQL data directory. Restore into empty isolated volumes first, verify database version and permissions, run inventory, confirm pending bytes remain private, then check scanner health before re-enabling writes. Keep the original volumes intact. Agree retention, offsite storage, restore objectives and operator approval before production use.
