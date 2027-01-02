# Release extensions | Stages 5 and 6

**Design proposal only.** The current application contains no checkout, partner submission, financial record or machine connection for these extensions. The free catalog, accounts, community and existing downloads remain independent. An unavailable extension must leave all existing access rules unchanged. No prices, dates or partner commitments have been agreed.

## Shared evidence for a future review

Use a specific immutable release. A project slug or a pointer to the latest version can change meaning. Keep the following proposed review records separate from projects and from private Studio copies.

| Record | Information to review | Reject or pause when |
| --- | --- | --- |
| Release reference | Project identity, release number, author attribution and fork chain | The release has been withdrawn, deprecated, hidden or cannot be resolved |
| Selected files | Exact manifest entries, display names, byte lengths, digests and purpose | A selected file is missing, unapproved, inaccessible or differs from the manifest |
| Rights record | Terms at publication, current terms, per-file exceptions, source attribution and evidence of authority | Any terms are unknown, conflict, or omit a required permission |
| Review record | Reviewer role, verdict, time, reason and the precise revision reviewed | Any reviewed input changes or approval expires |

Recheck current access independently of historical evidence. A digest identifies bytes. It grants no access or distribution right. Use the existing authorized download path. Never include storage keys, private notes, account details, working copies or unrelated files. A newer release requires a new review, even if it keeps filenames.

## Stage 5 | Digital edition concept

A possible edition groups selected files from one release with a bilingual description of what is included, original author text, compatibility caveats and applicable terms. Keep derived editions distinct from upstream projects. A reviewer must be able to inspect attribution and rights for each included file. Missing or custom terms require explicit review. A fork permission or an affirmative metadata flag alone cannot establish authority to sell or sublicense.

A paper review can mark an edition **incomplete**, **ready for rights review**, **blocked** or **withdrawn**. None of these states creates a listing or grants a download. Existing open licenses must remain visible. Previously free downloads must never acquire a payment dependency through edition metadata.

Decisions for a later approval include jurisdiction, consumer rights, permitted license combinations, seller verification, tax treatment, currency handling, provider selection, refunds, fraud, disputes, retention and the treatment of legitimately acquired access after withdrawal. No provider or fee model is selected here.

## Stage 6 | Optional production specification

A potential specification refers to one reviewed release and selected files. Capture human-readable requirements for process, material, quantity, measurement units, critical dimensions, tolerances, finish, inspection, packaging and compliance. Record hardware revision, approved BOM version and explicitly excluded placements when relevant. Preserve the distinction between an author declaration and a verified property. Require explicit units for STL. A GLB preview or a clean antivirus result cannot establish manufacturability.

A specification can be **incomplete**, **ready for technical review**, **needs revision** or **superseded** on paper. No state issues a quote, order, payment, shipment, machine instruction or partner message. A partner must have no implicit access to the project. Any later sharing would require explicit owner authorization for the exact recipient, purpose, files and retention period, with independent review of licensing, safety, privacy and liability.

## Acceptance examples for a future design review

1. A creator releases a desk organizer twice. Version 2 changes the depth and reuses the STL filename. A version 1 review stays pinned to the original digest. No selection follows version 2 automatically.
2. An edition contains a third-party diagram with unclear terms. Flag the edition for review without changing the underlying project's visibility or granting additional rights.
3. A formerly public project becomes private. Public extension views must disclose neither metadata nor file names. Outstanding access questions go to a separate rights review.
4. A dimensional drawing says millimetres but the selected mesh has no declared units. Require an explicit scale and review before judging feasibility.
5. With both extensions absent, a visitor can still browse and download approved public files. A creator can still edit, publish and restore releases. Private Studio data stays private.

No runtime implementation follows from this document. Revisit the Stage 4 exit criteria and obtain separate decisions before any transactional implementation or external operation.
