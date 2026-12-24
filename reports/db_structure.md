# Структура базы данных health.sqlite

SQLite, файл `data/db/health.sqlite` (~12 МБ). Собрана из сборников 2-С
МЗ УР за 2015–2024 гг. Схема — «звезда»: таблица фактов `fact` в центре,
справочники вокруг; версионность источников через `source_document.priority`.

## Объём

| Объект | Строк |
|---|---|
| source_document | 10 (выпусков 2015–2024) |
| territory | 36 (30 муниципалитетов + 6 агрегатов/ориентиров) |
| age_group | 9 |
| indicator | 118 |
| fact | 67 678 |
| raw_table | 1 297 (свой слой исходных таблиц в JSON) |
| import_batch | 8 |
| validation_issue | 2 |
| v_current_fact | 41 121 (актуальные значения) |
| threshold, indicator_mapping, user, audit_log | 0 (зарезервированы планом) |

## Схема и зависимости

```mermaid
erDiagram
    source_document ||--o{ fact : "id = source_id"
    source_document ||--o{ raw_table : ""
    source_document ||--o{ import_batch : ""
    source_document ||--o{ validation_issue : ""
    source_document ||--o{ indicator_mapping : ""
    indicator ||--o{ fact : ""
    indicator ||--o{ threshold : ""
    indicator ||--o{ indicator_mapping : ""
    territory ||--o{ fact : ""
    age_group ||--o{ fact : ""
    user ||--o{ audit_log : ""
```

- **fact** — центральная «длинная» таблица: показатель × территория × год ×
  возраст × пол. Уникальный ключ: (indicator_id, territory_id, year,
  age_group_id, sex, source_id) — один и тот же год может присутствовать в
  нескольких выпусках (пересчёты), все версии сохраняются.
- **source_document** — выпуск сборника. Поле `priority` (= год выпуска)
  определяет, какая редакция побеждает.
- **v_current_fact** — представление: из всех версий ключа выбирает факт
  источника с максимальным `priority`. Все запросы «что показываем
  пользователю» идут через него; сырые версии доступны в `fact`.
- **territory** — `kind`: city (5), district (25), aggregate (3: «Всего по
  городам/райнам», «Респ. учреждения»), region (Удмуртия), okrug (ПФО),
  country (РФ). Флаг `is_aggregate` отделяет агрегаты от территорий —
  в рейтингах их нужно исключать.
- **indicator** — реестр показателей: `code` (например `MORT.CVD`),
  `section` (demography 11 / mortality 64 / morbidity 42 / population 1),
  `unit`, `better_direction` (up/down/neutral — для «светофора»).
- **age_group** — all, adult, ch17, ch14, ch4, teen, wa, women1549, infant.
- **raw_table** — каждая таблица каждого выпуска целиком (сетка ячеек в
  JSON) — сырой слой без потерь, основа для сверок и переразбора.
- **import_batch** — журнал запусков загрузки (число таблиц/фактов, лог).
- **validation_issue** — пометки о качестве (2018 частичный, 2024 предварительный).
- **threshold, indicator_mapping, user, audit_log** — пустые, зарезервированы
  планом: пороги «светофора», карты соответствия «сырая подпись → показатель»,
  роли (admin/analyst/viewer) и журнал изменений.

## Семантика value_status

| Статус | Строк | Смысл |
|---|---|---|
| ok | 62 946 | числовое значение |
| zero | 4 100 | «-» в источнике (структурный ноль, не отсутствие данных) |
| not_calculated | 631 | «н.с.» — не сопоставимо |
| text | 1 | неразобранное значение (известный остаток) |

NULL в `value` при статусе not_calculated/no_data — честное «нет данных»,
никогда не приводится к нулю.

## Примеры запросов

Динамика рождаемости по Удмуртии (полный ряд 2015–2024):

```sql
SELECT f.year, f.value FROM v_current_fact f
JOIN indicator i ON i.id=f.indicator_id
JOIN territory t ON t.id=f.territory_id
JOIN age_group a ON a.id=f.age_group_id
WHERE i.code='DEM.BIRTH' AND t.code='UDM' AND a.code='all' AND f.sex='all'
ORDER BY f.year;
-- 2015: 14.6 … 2018: 10.9 … 2024: 8.0 (монотонное снижение)
```

Рейтинг территорий по смертности от болезней кровообращения, 2024
(агрегаты отсечены фильтром kind):

```sql
SELECT t.name, f.value FROM v_current_fact f
JOIN indicator i ON i.id=f.indicator_id JOIN territory t ON t.id=f.territory_id
JOIN age_group a ON a.id=f.age_group_id
WHERE i.code='MORT.CVD' AND f.year=2024 AND a.code='all' AND f.sex='all'
  AND t.kind IN ('city','district') ORDER BY f.value DESC LIMIT 3;
-- Ярский 882.3 | Киясовский 744.8 | Глазовский 699.5
```

Версионность в действии — естественный прирост ПФО 2022: выпуск 2022 г.
напечатал «5,4» (опечатка: 8,2 − 13,6 = −5,4), выпуск 2023 г. исправил на
«−5,4». В `fact` обе версии, `v_current_fact` отдаёт корректную:

```sql
SELECT f.value, s.year FROM fact f JOIN source_document s ON s.id=f.source_id
JOIN indicator i ON i.id=f.indicator_id JOIN territory t ON t.id=f.territory_id
WHERE i.code='DEM.NATURAL' AND t.code='PFO' AND f.year=2022;
-- 5.4 (выпуск 2022) и -5.4 (выпуск 2023); v_current_fact → -5.4
```

Сопутствующий файл: `data/geo/udmurtia_municipalities.geojson` — границы
30 муниципалитетов, коды `properties.code` совпадают с `territory.code`.
