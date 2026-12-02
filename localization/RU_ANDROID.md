# Russian Android localization

The complete main UI string catalog is covered: 3998 of 3998 keys, including 171 intentionally unchanged entries (format-only strings, proper names, service names, source titles, identifiers and technical notation). Russian text is applied at Android staging time; other languages and upstream source keys are preserved.

Coverage includes navigation, journal, settings, reminders, inventory, pharmacology explanations, interaction and safety warnings, backup, import/export, error messages, accessibility labels and dynamic format strings. The validator rejects missing or unexpected keys, empty translations and altered printf/shortcut placeholders.

The offline substance database is separate from the UI catalog: external source articles, localized substance-name rows and other database prose are not comprehensively translated. No medical data, calculations, thresholds, or source citations are changed. This is a translation, not a medical review.

Terminology: dose = доза; strength in medication context = содержание действующего вещества; route = путь введения; half-life = период полувыведения; clearance = клиренс; model = расчётная модель, not a measurement; inventory = запасы; session = сессия; journal = журнал. Preserve format placeholders and English source keys. Android follows the system/app language. Russian translations are applied to the staged catalog before Skip transpilation.

CI uses the existing macOS Android workflow, triggered by push to localization/ru-android when Actions are enabled. Its APK uses a throwaway signing key and cannot upgrade the upstream APK in place. UI rendering and Android compilation still need an actual successful CI run/device test.

## Russian reference names

The Android staging step now applies 616 curated Russian name mappings to the already checksum-verified *copy* of the bundled database, without changing substance IDs, canonical identities, aliases, dose data, calculations, source priority or the upstream manifest. ContentLanguage recognizes ru (including ru-RU); missing titles remain canonical, and prose still falls back to English. The exact matched count is printed at staging; mappings are not a claim of full coverage of the 1,680-substance catalog. External articles and free-text pharmacology are still untranslated. No runtime network translation is used.

The APK workflow now coalesces new pushes on the same ref, so subsequent localization commits do not queue redundant macOS jobs indefinitely. A real device/emulator test is still required.

## Reference vocabulary

All 23 English category mechanism summaries and descriptions are translated with their exact source text pinned; staging fails if that text changes. All 263 IDs listed in upstream effect_vocab_zh.json now have Russian labels. The actual bundled vocabulary may contain additional IDs; staging reports those separately. Russian label resolution falls back to English, while numeric pharmacology and original source rows remain untouched. Untranslated per-substance prose remains in its source language, and external web pages are not yet translated. This is not a clinical review.

## Verification

CI now first checks the real manifest-pinned SQLite database on a Linux runner and compares every table before/after, allowing only ru rows in the three localization tables. The macOS APK build depends on that check. After a successful APK upload, CI attempts a Russian-locale Android emulator launch, records the accessibility tree, screenshot and logcat, and reports emulator failures separately; the APK is retained. A successful smoke test is not a full screen-by-screen visual review. Hosted Apple Silicon runners may lack the emulator hypervisor. The current base is upstream main, 16 commits after android-v1.15; the active older builds already reached the Android bridge, so a downgrade without an observed compiler error would risk discarding newer UI translations and database fixes.

## Permanent signing and updates

The macOS build uploads an unsigned intermediate APK. A separate Linux release job signs using the repository secrets PIRU_KEYSTORE_B64 and PIRU_KEYSTORE_PASSWORD; it fails closed if they are absent. The temporary smoke-test APK is never distributed. Configure the permanent fork key locally with localization/setup-android-signing.ps1 (JDK and GitHub CLI required). Store the PKCS12 file and its password securely outside git. Re-run only the failed release job if signing secrets were missing: it reuses the unsigned artifact for seven days. The release includes the public certificate fingerprint; future signing jobs refuse a mismatch. The package ID remains glass.kagerou.piru, and versionName/versionCode remain the upstream values. The Android update checker now reads Delliaf/piru releases. Same-version rebuilds are installable manually with matching signatures, but the upstream version comparison does not announce them as newer. Upgrading an upstream-signed installation to a fork-signed APK is not possible without a one-time migration using a backup.

## Class-mechanism localization

All 34 upstream class-mechanism templates now have source-exact Russian translations. 37 further names were added, for 653 curated name mappings. Source priority stays ahead of Russian language preference. The CI integrity check permits only added Russian mechanism rows; original scientific facts remain unchanged. Actual database match counts are printed during staging.

## Reference prose policy

Automatic translation has been removed at the owner's request. Only explicitly authored, source-matched Russian text is shipped; untranslated records retain the original. No translation model is invoked in CI.

## Expanded canonical-name coverage

Compared against the 1,680-record substances snapshot. Added 451 exact canonical-name mappings for recognizable medicines, preparations, chemicals and botanical names; 1104 snapshot names now match the Russian map without a curated display override. Technical identifiers, code names, brands and remaining uncertain identities retain their source spelling instead of receiving an invented Russian name. Original canonical identities and aliases remain unchanged. 

## Individual mechanisms

100 of 100 curated individual mechanism articles translated directly from their exact English source, preserving all source references. Other source articles and free-text fields are not yet comprehensively translated. This is linguistic translation, not independent clinical verification.

## Build recovery: 2026-12-02

Automatic cancellation/deletion of older run records was removed; standard concurrency remains. Pushes now run only Linux translation/integrity validation. A full macOS build requires explicit workflow dispatch. The original verified DB is cached by the exact manifest hash and saved as a 90-day artifact; the macOS job downloads that same input instead of re-fetching the mutable upstream release.

The earlier original DB asset 8b9c8b60… was replaced upstream. This branch explicitly updates the manifest to the published upstream content snapshot 2026-12-02.1 from d4efd947ea828ff377eb6fc0c6399cb36338d61b, schema 6, 1682 substances, SHA-256 f33a953dfc2c4f1294ae53488875f82ca50f4e4c23ad165a450b7321bd2abbb4. GitHub's release asset metadata matches the committed upstream manifest exactly. This is a data-only upstream revision, not a source-code rebase; CI must validate the exact translation overlays against it and an actual full APK/device test remains required. Existing Russian prose remains source-exact; changed source prose does not receive stale translations. Do not ignore a checksum mismatch or substitute an unverified asset.
