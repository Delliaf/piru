# Experimental Linux localization rebuild

Branch: localization/linux-fast-build. The production localization/ru-android branch is not changed.

## Design

A full Android compile still needs macOS once for each executable/source revision, because Skip invokes the iOS SDK to generate the Kotlin bridge. The Linux workflow does not claim to compile the Swift program. It reuses an unsigned APK made by the experimental branch's full workflow. The new catalog SHA-256 marker is stored in the same asset directory as the database and read by the Android resource copier; old binaries without this marker are intentionally rejected. Non-database assets retain their existing resource stamp.

After a successful full baseline, pushes containing only the six explicitly allowed translation JSON files use Ubuntu for rebuilding the catalog, checking every original SQLite table, and replacing only the database and its marker. If the UI translation map changes, Russian Localizable.strings entries are replaced only when the old literal matches the baseline map and the strict UTF-8 OpenStep parser accepts the actual packaged resource; otherwise a full build is required. The source UI catalog is validated by the existing placeholder/coverage checker. All other ZIP entries (including native libraries, DEX, binary manifest and other languages) are compared byte-for-byte before zipalign and permanent signing. No automatic translation. No upstream APK or stale incompatible source can be used.

## Usage

1. Dispatch the existing Android APK workflow with branch localization/linux-fast-build. This one-time baseline requires macOS and uploads the unsigned artifact for 90 days. The branch does not publish to production Releases.
2. Push translation-only changes here (or rerun the Linux workflow after a baseline exists). The Linux workflow runs tests and prepares the real catalog even when there is no baseline. A missing baseline results in a notice, not an APK.
3. The Linux workflow finds a successful full run on this branch, verifies ancestry, and checks the exact git diff allowlist. It downloads the baseline, repackages resources, checks package/version, aligns for 16 KiB, signs with the existing repository secrets, compares any published certificate, and uploads Piru-arm64-linux-test. It does NOT publish or overwrite Releases.
4. Verify on a device: install the full baseline, open a reference article, install the signed Linux artifact over it without clearing data, reopen the same article, verify changed text/locale and preserved journal. Then review UI and confirm the copied catalog stamp changed. Same upstream versionCode permits manual sideload updates with the same key; it does not trigger an in-app newer-version notification.

## Limitations

This is a proof-of-concept, not a fully Linux-native Swift/Skip build. The new stamp reading code and real Skip resource layout require an actual compiled APK and on-device update test. Synthetic ZIP unit tests cover unchanged executable content, missing/wrong stamp, exact UI replacement, unknown syntax, signed baseline rejection, and bad database. Changes outside the allowlist require a new full baseline. Baseline retention is finite; if expired, create another full baseline. The production workflow has not been edited.

## Immutable database input

The upstream db release is mutable. Full builds now save the manifest-verified original database as an artifact and use the exact same input in the macOS compilation job. Both workflows cache the verified original with an exact manifest-derived key; every restored file is checked again. The initial Linux run on 2026-12-02 passed all eight synthetic APK tests, but upstream replaced the database asset with SHA-256 f33a953d… while this branch pins 8b9c8b60…. The real database check therefore stopped safely. No database or production APK was published. A matching original snapshot or explicitly reviewed upstream rebase is required if the original input cannot be recovered.
