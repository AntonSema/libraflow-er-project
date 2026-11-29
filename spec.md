# Специфікація даних (v0.1 — початкова версія)

## 1. Опис домену
Система **LibraFlow** моделює облік книг, читачів, видач і бронювань у міській бібліотеці з кількома філіями.

## 2. Сутності та атрибути
- **Reader (Читач)**: `full_name` (string), `email` (string), `phone` (string), `registered_at` (date), `membership_status` (enum), `plan_name` (string), `max_active_loans` (int), `loan_duration_days` (int).
- **Book (Книга)**: `title` (string), `isbn` (string), `publication_year` (int), `language` (string), `page_count` (int), `inventory_code` (string), `condition` (enum), `shelf_location` (string), `status` (enum).
- **Author (Автор)**: `full_name` (string), `birth_year` (int), `country` (string).
- **BookAuthor (Зв'язок книга-автор)**: допоміжна сутність без власних атрибутів для зв'язку `Book` та `Author`.
- **Genre (Жанр)**: `name` (string), `description` (string).
- **Publisher (Видавництво)**: `name` (string), `city` (string), `website` (string).
- **Branch (Філія)**: `name` (string), `address` (string), `opening_hours` (string).
- **Loan (Видача — асоціативна сутність)**: `borrowed_at` (datetime), `due_date` (date), `returned_at` (datetime), `renewal_count` (int), `fine_amount` (decimal).
- **Reservation (Бронювання — асоціативна сутність)**: `requested_at` (datetime), `expires_at` (datetime), `status` (enum), `queue_position` (int).

## 3. Зв'язки словами
- Видавництво публікує нуль або більше книг; книга має рівно одне видавництво (`1 : 0..*`).
- Філія зберігає нуль або більше книг; книга належить рівно одній філії (`1 : 0..*`).
- Книга пов'язана з авторами через `BookAuthor`.
- Книга може належати до нуль або більше жанрів; жанр містить нуль або більше книг (`0..* : 0..*`).
- Читач оформлює нуль або більше видач (`Loan`); кожна видача стосується одного читача й однієї книги.
- Читач створює нуль або більше бронювань (`Reservation`); кожне бронювання стосується одного читача й однієї книги.

## 4. Критерії прийняття (v0.1)
- **AC-01**: Модель описана декларативно в синтаксисі Mermaid `erDiagram` без SQL DDL та ORM.
- **AC-02**: Усі зв'язки мають явні кардинальності та зрозумілі дієслівні підписи.
- **AC-03**: Асоціативні сутності `Loan` та `Reservation` містять атрибути самого факту видачі/бронювання.
