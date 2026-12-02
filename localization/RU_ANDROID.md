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

## Offline Russian reference prose

CI now generates a cached, source-keyed overlay for descriptions and mechanisms_summary from public bundled data only, using Helsinki-NLP/opus-mt-en-ru at revision d233a4e3d86c87375aaa69b518dbf4435a8b0c97. Exact existing translations are preferred; automatic translations are visibly marked. Numeric tokens, URLs and selected technical identifiers are checked. Failed/overlong translations fall back to source text. The generated JSON is retained as a CI artifact, then applied to the verified staged DB with original source and citation IDs preserved. No user journal data is processed and no medical calculations change. The unit test covers guard checks and repeat application. External live websites, Chinese-only prose and the other free-text fields (including dose and interaction notes and detailed subjective-effect descriptions) are not comprehensively translated by this pass. Machine translation is not clinical review; actual coverage requires the CI run. Signing and version remain unchanged.

## Expanded canonical-name coverage

Compared against the 1,680-record substances snapshot. Added 451 exact canonical-name mappings for recognizable medicines, preparations, chemicals and botanical names; 1104 snapshot names now match the Russian map without a curated display override. Technical identifiers, code names, brands and remaining uncertain identities retain their source spelling instead of receiving an invented Russian name. Original canonical identities and aliases remain unchanged. The translation model decodes with the target-language SentencePiece vocabulary explicitly.
