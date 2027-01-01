# Project releases and forks

Migration 0012 preserves all IDs, assignments and existing files. Existing projects begin recording history on their next public publication or public metadata save. There is no synthetic history.

## Publication

Publishing with public visibility records the title, summary, description, creator identity, terms and an ordered manifest of approved filenames, lengths and SHA-256 values. A public metadata save takes another snapshot when these values differ from the latest one. Publishing unchanged content twice leaves the number unchanged. Asset-only changes are captured at the next publication or metadata save. Each project numbers its own releases from 1. A database trigger rejects changes to stored snapshots.

The API returns releases only on public, published projects. Existing scan and visibility checks still apply. Hiding the source hides the history and disables new forks. A later public publication restores access to earlier public snapshots. Deleting a project with derivatives is blocked to preserve links. Deleting an eligible project deletes its associated history. Historical file manifests do not provide a download bypass or promise historical binary retention.

## Derivation

Open a public project, expand the desired release and use the fork button. The account needs a creator profile. The browser sends a CSRF-protected POST to `/api/projects/{slug}/releases/{number}/fork`. Server-side ownership comes from the session. A successful request creates a private draft with new identity, copied text, locked license and ordered ancestor credits. The original creator and version remain visible even if the original project later goes private. A source link may then return 404.

The catalog must still match the snapshot and explicitly permit modification under recognized terms. Missing, custom and ambiguous terms disable the action. The platform conservatively keeps the same license for every derivative, including ShareAlike and noncommercial restrictions. Ancestry is limited to 32 sources. Physical files are not copied. The creator must review rights before adding any files or publishing. This policy concerns content only.

## Acceptance

The isolated browser seed publishes two versions. Chromium visits the guest detail, switches to an independent account, uses the Czech mobile layout to derive version 1 and checks privacy, attribution and the locked field. The API tests cover visibility, missing and custom terms, stale licenses, owner isolation, CSRF and duplicate publication.
