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
