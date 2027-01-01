# Project releases and forks

Migration 0012 preserves all IDs, assignments and existing files. Existing projects begin recording history on their next public publication or public metadata save. There is no synthetic history.

## Publication

Publishing with public visibility records the title, summary, description, creator identity, terms and an ordered manifest of approved filenames, lengths and SHA-256 values. A public metadata save takes another snapshot when these values differ from the latest one. Publishing unchanged content twice leaves the number unchanged. Asset-only changes are captured at the next publication or metadata save. Each project numbers its own releases from 1. A database trigger rejects changes to stored snapshots.

The API returns releases only on public, published projects. Existing scan and visibility checks still apply. Hiding the source hides the history and disables new forks. A later public publication restores access to earlier public snapshots. Deleting a project with derivatives is blocked to preserve links. Deleting an eligible project deletes its associated history. Historical file manifests do not provide a download bypass or promise historical binary retention.

## Derivation

Open a public project, expand the desired release and use the fork button. The account needs a creator profile. The browser sends a CSRF-protected POST to `/api/projects/{slug}/releases/{number}/fork`. Server-side ownership comes from the session. A successful request creates a private draft with new identity, copied text, locked license and ordered ancestor credits. The original creator and version remain visible even if the original project later goes private. A source link may then return 404.

The catalog must still match the snapshot and explicitly permit modification under recognized terms. Missing, custom and ambiguous terms disable the action. The platform conservatively keeps the same license for every derivative, including ShareAlike and noncommercial restrictions. Ancestry is limited to 32 sources. A fork begins without files. The new owner can explicitly import eligible files while the new project is a private draft. The creator must review rights before adding any files or publishing. This policy concerns content only.

## File history from migration 0017

New public snapshots bind each approved file to its original asset ID, name, length and SHA-256. Older snapshots remain unchanged and display metadata only. Compare any two listed releases in either direction. Exact duplicate names and hashes are paired first. Renaming a file appears as a removal and an addition.

In the asset manager, **Keep in history** removes an attachment from active public listings and regular download routes while retaining its single approved blob under the owner's existing quota. Restoring the asset makes it current again. Publication records the updated manifest. Permanent deletion revokes all source downloads and releases storage. A source file is never reattached by matching a later filename.

A historical download requires the original public project, clean siblings, the correct release and index, an approved asset and a matching digest checked against the actual file. Hiding the source disables further imports. The fork import endpoint also requires current matching terms, correct ancestry, an owner session and CSRF. Each approved selection goes through the normal upload pipeline with independent storage, scan, quota and deletion. Revoking the original cannot recall an existing copy.

## Release management

Migration 0018 stores public owner notes and deprecation flags outside the immutable manifest. Deprecating a release prevents new forks, imports and restores from it. Previously authorized downloads remain available under the usual visibility rules. Editing a note changes its current text without rewriting the snapshot.

An owner can restore the title, summary, description and selection of files from a prior public release. This immediately publishes a new numbered release with the source version marked. It keeps the current identity, license, category and file display metadata. Files removed from the current selection remain in the archive and count against quota. This action requires confirmation. It fails closed on a stale latest version, unrecorded changes to current file membership, missing or altered source bytes, changed terms or a pending scan. A historical manifest without a stable file reference cannot restore those files.

## Acceptance

The isolated browser seed publishes two versions. Chromium visits the guest detail, switches to an independent account, uses the Czech mobile layout to derive version 1 and checks privacy, attribution and the locked field. The API tests cover visibility, missing and custom terms, stale licenses, owner isolation, CSRF and duplicate publication.
