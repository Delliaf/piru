# Russian Android localization

The complete main UI string catalog is covered: 3998 of 3998 keys, including 171 intentionally unchanged entries (format-only strings, proper names, service names, source titles, identifiers and technical notation). Russian text is applied at Android staging time; other languages and upstream source keys are preserved.

Coverage includes navigation, journal, settings, reminders, inventory, pharmacology explanations, interaction and safety warnings, backup, import/export, error messages, accessibility labels and dynamic format strings. The validator rejects missing or unexpected keys, empty translations and altered printf/shortcut placeholders.

The offline substance database is separate from the UI catalog: external source articles, localized substance-name rows and other database prose are not comprehensively translated. No medical data, calculations, thresholds, or source citations are changed. This is a translation, not a medical review.

Terminology: dose = доза; strength in medication context = содержание действующего вещества; route = путь введения; half-life = период полувыведения; clearance = клиренс; model = расчётная модель, not a measurement; inventory = запасы; session = сессия; journal = журнал. Preserve format placeholders and English source keys. Android follows the system/app language. Russian translations are applied to the staged catalog before Skip transpilation.

CI uses the existing macOS Android workflow, triggered by push to localization/ru-android when Actions are enabled. Its APK uses a throwaway signing key and cannot upgrade the upstream APK in place. UI rendering and Android compilation still need an actual successful CI run/device test.
