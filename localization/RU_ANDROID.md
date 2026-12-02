# Russian Android localization (partial)

Manual contextual translation: 2487 of 3998 source keys. English fallback is intentional for the remaining keys, including unreviewed clinical reference text. The offline substance database, source articles, chemical names, other Apple catalogs and runtime hardcoded strings have not been comprehensively translated. No medical data, calculations, thresholds, or source citations are changed.

Terminology: dose = доза; strength in medication context = содержание действующего вещества; route = путь введения; half-life = период полувыведения; clearance = клиренс; model = расчётная модель, not a measurement; inventory = запасы; session = сессия; journal = журнал. Preserve format placeholders and English source keys. Android follows the system/app language. Russian translations are applied to the staged catalog before Skip transpilation.

CI uses the existing macOS Android workflow, triggered by push to localization/ru-android. Its APK uses a throwaway signing key and cannot upgrade the upstream APK in place.
