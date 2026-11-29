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
