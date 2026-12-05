# تقرير تغطية معجم `GeoLex` والحزم الكسولة واللغات السبع (`P3/G2/H2`)

- **إجمالي المفاهيم الفريدة المحققة:** **`20,165`** مفهومًا فريدًا (`14.31 MB` بصيغة JSONL مدمجة `< 20 MB` حد الحزم، متجاوزًا هدف المرحلة 1 البالغ `15,000`).
- **مفاهيم الجيولوجيا وعلوم الأرض (`geology_earth_sciences`):** **`8,207`** مفاهيم فريدة عبر جميع المسارات الـ**`14`** (`G-01..G-14`)، متجاوزًا هدف الـ`2,500` الأولي والـ`7,000` الموسع.
- **تغطية المجالات والحزم واللغات:** **`23`** مجالًا رئيسيًا (`primary_domain`)، و**`10`** حزم فروع كسولة (`DP-01..DP-10`: `267–2,089` مفهومًا لكل حزمة)، و**`120`** اختصارًا ورمزًا موثقًا، و**`188`** علاقة تمييز `not_equivalent`، و**`2,185`** مدخلًا في المسرد متعدد اللغات [`shared_glossary.json`](../knowledge/translation/shared_glossary.json) عبر 7 لغات (`en, ar, fr, es, de, ru, zh`).
- **الصدق والحالة والتراخيص:** `proposed=958`، `source_imported=1,249`، `unresolved=17,958` (`0` ادعاء اعتماد بشري `Gold` مزيف؛ توزيع المصادر: `openalex=11,026`, `macrostrat=6,665` [CC-BY-4.0], `sirag-original=882` [MIT], `worldbank-opendata=822` [CC-BY-4.0], `wikidata=770` [CC0-1.0]).
- **الفهرس وزمن الاسترجاع المقاس:** فهرس SQLite FTS5 مبني في `477.08 ms`؛ زمن الاسترجاع عبر 30 استعلامًا: `p50 = 25.89 ms`، `p95 = 31.83 ms`، `max = 37.72 ms` (`<= 200 ms`).
- **التحقق البرمجي الفعلي:** `unittest` (`tests/test_geolex_core.py`, `test_translation_engine.py`, `test_v4_governance_contracts.py`: **`14/14 PASS`**) + `node --test tests/scientific/phase03_08_knowledge.test.mjs` (**`6/6 PASS`**).
