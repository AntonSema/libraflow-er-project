# LibraFlow — Концептуальна ER-модель міської публічної бібліотеки (`task1`)

Навчальний проєкт (Завдання 1, оновлено до `v1.1` за результатами аудиту проти Завдань 2–3): вибір предметної області, специфікація даних, декларативна ER-модель (Mermaid `erDiagram`), рендери, аудит, ADR та захист.

## Обраний домен
**LibraFlow** — система обліку бібліотечного фонду, читацьких абонементів, видачі фізичних примірників бібліотекарями та черги бронювань із філією самовивозу в мережі міської публічної бібліотеки.

### Межі системи (Scope)
- Бібліографічний каталог видань (`Book`), авторів (`Author`), жанрів (`Genre`) та видавництв (`Publisher`).
- Облік фізичних примірників (`BookCopy`) і бібліотекарів (`Librarian`) у розрізі філій (`Branch`).
- Управління читачами (`Reader`) і тарифними планами абонементів (`MembershipPlan`).
- Облік видач (`Loan`, включно зі статусом оплати пені) та черги бронювань (`Reservation` із прив'язкою до філії отримання).

### Поза межами (Out of Scope)
- Фізична схема БД (SQL DDL, типи СУБД, сурогатні ключі `PK`/`FK`, індекси, ORM-моделі).
- Фінансовий облік закупівель, онлайн-еквайринг та система email/SMS-сповіщень.

## Структура теки `task1/`
- `README.md` — опис домену, межі системи, вбудована ER-діаграма та рендер.
- `spec.md` — словесна специфікація сутностей (з ознаками унікальності), атрибутів, зв'язків і критеріїв прийняття (`AC-01`–`AC-11`).
- `er-model.mmd` — декларативна ER-модель у синтаксисі Mermaid `erDiagram` (`11` сутностей, `13` зв'язків).
- `er-diagram.svg` / `er-diagram.png` — рендери ER-діаграми, згенеровані з `er-model.mmd`.
- `AUDIT.md` — протокол аудиту v0.1 → v1.0 (з реальними SHA репозиторію) та аудиту проти Завдань 2–3 (v1.0 → v1.1).
- `DEFENSE.md` — односторінковий захист за шаблоном DoD §4.
- `adr/0001-separate-book-and-book-copy.md` — архітектурне рішення у форматі MADR.
- `ai/ai_prompts.md` — слід взаємодії з AI (узгоджений із `lab1promt.md`), відповіді AI та зауваження автора.

## Рендер ER-діаграми (`v1.1`)

![LibraFlow ER-діаграма v1.1](er-diagram.png)

## Декларативна ER-модель (`er-model.mmd`)

```mermaid
erDiagram
    MEMBERSHIP_PLAN {
        string name "Назва тарифу (унікальна)"
        int max_active_loans "Ліміт активних видач"
        int loan_duration_days "Термін видачі у днях"
        decimal annual_fee "Річний внесок"
    }
    READER {
        string full_name "ПІБ читача"
        string email "Електронна пошта (унікальна)"
        string phone "Телефон"
        date registered_at "Дата реєстрації"
        enum membership_status "Статус членства"
    }
    PUBLISHER {
        string name "Назва видавництва (унікальна)"
        string city "Місто"
        string website "Вебсайт"
    }
    BRANCH {
        string name "Назва філії (унікальна)"
        string address "Адреса"
        string opening_hours "Години роботи"
    }
    LIBRARIAN {
        string full_name "ПІБ бібліотекаря"
        string employee_code "Табельний номер (унікальний)"
    }
    BOOK {
        string title "Назва видання"
        string isbn "ISBN (унікальний)"
        int publication_year "Рік видання"
        string language "Мова"
        int page_count "Кількість сторінок"
    }
    BOOK_COPY {
        string inventory_code "Інвентарний номер (унікальний)"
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
        string name "Назва жанру (унікальна)"
        string description "Опис жанру"
    }
    LOAN {
        datetime borrowed_at "Дата видачі"
        date due_date "Гранична дата повернення"
        datetime returned_at "Фактична дата повернення"
        int renewal_count "Кількість продовжень"
        decimal fine_amount "Сума пені"
        enum fine_status "Статус оплати пені"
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
    BRANCH ||--o{ LIBRARIAN : "employs"
    BRANCH ||--o{ RESERVATION : "pickup at"
    BOOK }|--|{ AUTHOR : "written by"
    BOOK }o--|{ GENRE : "categorized as"
    READER ||--o{ LOAN : "borrows via"
    BOOK_COPY ||--o{ LOAN : "issued in"
    LIBRARIAN ||--o{ LOAN : "processes"
    READER ||--o{ RESERVATION : "places"
    BOOK ||--o{ RESERVATION : "reserved via"
```
