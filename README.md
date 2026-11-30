# LibraFlow — Концептуальна ER-модель міської публічної бібліотеки

Навчальний проєкт (Задача 1): вибір предметної області, специфікація даних, декларативна ER-модель (Mermaid `erDiagram`), аудит через коміти та захист архітектурних рішень.

## Обраний домен
**LibraFlow** — система обліку бібліотечного фонду, читацьких абонементів, видачі фізичних примірників та черги бронювань у мережі філій міської публічної бібліотеки.

### Межі системи (Scope)
- Бібліографічний каталог видань (`Book`), авторів (`Author`), жанрів (`Genre`) та видавництв (`Publisher`).
- Облік фізичних примірників (`BookCopy`) у розрізі філій (`Branch`).
- Управління читачами (`Reader`) і тарифними планами абонементів (`MembershipPlan`).
- Облік видач (`Loan`) фізичних примірників і черги бронювань (`Reservation`) на видання.

### Поза межами (Out of Scope)
- Фізична схема БД (SQL DDL, типи СУБД, `PK`/`FK`, індекси, ORM-моделі).
- Фінансовий облік закупівель, автентифікація персоналу та система сповіщень.

## Структура проєкту
- `README.md` — опис домену, огляд артефактів і вбудована ER-діаграма.
- `spec.md` — словесна специфікація сутностей, атрибутів, зв'язків і критеріїв прийняття (`AC-01`–`AC-08`).
- `er-model.mmd` — декларативна ER-модель у синтаксисі Mermaid `erDiagram`.
- `er-diagram.svg` / `er-diagram.png` — рендери ER-діаграми, згенеровані з `er-model.mmd`.
- `AUDIT.md` — протокол аудиту v0.1 проти `spec.md` та трасування топ-3 виправлень до git-комітів.
- `DEFENSE.md` — обґрунтування вибору домену, структури зв'язків і нормалізації (3NF).
- `scripts/render_er.py` — скрипт детермінованого рендерингу `er-model.mmd` у SVG та PNG.

## Рендер ER-діаграми

![LibraFlow ER-діаграма](er-diagram.png)

## Декларативна ER-модель (Mermaid `erDiagram`)

```mermaid
erDiagram
    MEMBERSHIP_PLAN {
        string name "Назва тарифу"
        int max_active_loans "Ліміт активних видач"
        int loan_duration_days "Термін видачі у днях"
        decimal annual_fee "Річний внесок"
    }
    READER {
        string full_name "ПІБ читача"
        string email "Електронна пошта"
        string phone "Телефон"
        date registered_at "Дата реєстрації"
        enum membership_status "Статус членства"
    }
    PUBLISHER {
        string name "Назва видавництва"
        string city "Місто"
        string website "Вебсайт"
    }
    BRANCH {
        string name "Назва філії"
        string address "Адреса"
        string opening_hours "Години роботи"
    }
    BOOK {
        string title "Назва видання"
        string isbn "Міжнародний стандартний номер"
        int publication_year "Рік видання"
        string language "Мова"
        int page_count "Кількість сторінок"
    }
    BOOK_COPY {
        string inventory_code "Інвентарний номер"
        enum condition "Стан примірника"
        string shelf_location "Полиця зберігання"
        enum status "Статус доступності"
        date acquired_at "Дата надходження"
    }
    AUTHOR {
        string full_name "ПІБ автора"
        int birth_year "Рік народження"
        string country "Країна"
    }
    GENRE {
        string name "Назва жанру"
        string description "Опис жанру"
    }
    LOAN {
        datetime borrowed_at "Дата видачі"
        date due_date "Гранична дата повернення"
        datetime returned_at "Фактична дата повернення"
        int renewal_count "Кількість продовжень"
        decimal fine_amount "Сума пені"
    }
    RESERVATION {
        datetime requested_at "Час створення броні"
        datetime expires_at "Час завершення броні"
        enum status "Статус бронювання"
        int queue_position "Позиція у черзі"
    }

    MEMBERSHIP_PLAN ||--o{ READER : "defines terms for"
    PUBLISHER ||--o{ BOOK : "publishes"
    BOOK ||--|{ BOOK_COPY : "has physical copy"
    BRANCH ||--o{ BOOK_COPY : "stores"
    BOOK }|--|{ AUTHOR : "written by"
    BOOK }o--|{ GENRE : "categorized as"
    READER ||--o{ LOAN : "borrows via"
    BOOK_COPY ||--o{ LOAN : "issued in"
    READER ||--o{ RESERVATION : "places"
    BOOK ||--o{ RESERVATION : "reserved via"
```

## Відтворення рендеру
```bash
python3 scripts/render_er.py
```
Також `er-model.mmd` підтримується напряму в GitHub Markdown, VS Code (Mermaid Preview) та Mermaid Live Editor.

ull Request: feat/task-2-requirements — Специфікація вимог, UC, Gherkin, EARS та аудит (Задача 2)

Що додано

task-2/spec.md:

Актори (Відвідувач, Читач, Бібліотекар) та їхні цілі без деталей реалізації.

Use-case діаграма (PlantUML) з узагальненням акторів (Reader --|> Guest), <<include>> (UC-05 ..> UC-01) та <<extend>> (UC-02 ..> UC-01, UC-06 ..> UC-03, UC-07 ..> UC-04).

Глибока проробка складного прецеденту UC-03 («Оформити видачу фізичного примірника читачу») у 5 Gherkin-сценаріях (SC-01–SC-05: основний, альтернативний із погашенням броні UC-06 та 3 помилкові шляхи).

Функціональні вимоги в нотації EARS (FR-01–FR-08) строго під обрані сценарії.

Вимірювані нефункціональні вимоги (NFR-01–NFR-07) із числовими межами (масштаб, p95, доступність, пристрої, безпека, локалізація, стек).

Розділ «Поза обсягом» (Out of Scope) та матриця трасування FR ↔ Сценарій ↔ UC (M:N) із обґрунтуванням непокритих UC.

Протокол аудиту вимог, діаграми та узгодженості з ER-моделлю Задания 1.

task-2/DEFENSE.md — аргументація меж сценаріїв, вибору акторів, include vs extend, меж NFR та плану усунення розходжень.

Ключові результати аудиту (Топ-3 розходження з ER-моделлю Задания 1)

Актор Бібліотекар vs Out of Scope у Заданні 1: персонал не входив у ER-модель v1.0, але ініціює UC-03 — запропоновано додати LIBRARIAN у v1.1 або винести аудит дій персоналу в системний журнал.

Непогашена пеня (FR-06) vs LOAN.fine_amount: у v1.0 відсутня ознака оплати пені — запропоновано додати fine_status (none, unpaid, paid) або fine_paid_at.

Філія самовивозу (SC-01/SC-02/FR-08) vs RESERVATION: у v1.0 бронювання не прив'язане до BRANCH — запропоновано додати зв'язок BRANCH ||--o{ RESERVATION : "pickup at" у v1.1.

Чек-лист DoD

[x] Один складний UC (UC-03) розписаний вглиб 5 Gherkin-сценаріями (включно з помилковими); окремого розділу User Stories немає.

[x] Усі EARS-вимоги (FR-01–FR-08) однозначні, тестовані та прив'язані до сценаріїв.

[x] NFR (NFR-01–NFR-07) містять числа й межі, не трасуються і не винесені на діаграму.

[x] Матриця трасування підтримує M:N; непокриті UC явно обґрунтовані.

[x] В акторах і UC немає системи та деталей реалізації.

[x] Проведено звірку з ER-моделлю Задания 1 та зафіксовано топ-3 розходження.

[x] Додано розділ «Поза обсягом» і заповнений DEFENSE.md.
