# Специфікація даних (v0.2 — розмежування видання та фізичного примірника)

## 1. Опис домену
Система **LibraFlow** моделює облік бібліографічних видань, фізичних примірників у філіях, читачів, видач і бронювань у міській публічній бібліотеці.

## 2. Сутності та атрибути
- **Reader (Читач)**: `full_name` (string), `email` (string), `phone` (string), `registered_at` (date), `membership_status` (enum), `plan_name` (string), `max_active_loans` (int), `loan_duration_days` (int).
- **Book (Видання / Бібліографічний запис)**: `title` (string), `isbn` (string), `publication_year` (int), `language` (string), `page_count` (int).
- **BookCopy (Фізичний примірник книги)**: `inventory_code` (string), `condition` (enum), `shelf_location` (string), `status` (enum), `acquired_at` (date).
- **Author (Автор)**: `full_name` (string), `birth_year` (int), `country` (string).
- **BookAuthor (Зв'язок книга-автор)**: допоміжна сутність без власних атрибутів для зв'язку `Book` та `Author`.
- **Genre (Жанр)**: `name` (string), `description` (string).
- **Publisher (Видавництво)**: `name` (string), `city` (string), `website` (string).
- **Branch (Філія)**: `name` (string), `address` (string), `opening_hours` (string).
- **Loan (Видача — асоціативна сутність)**: `borrowed_at` (datetime), `due_date` (date), `returned_at` (datetime), `renewal_count` (int), `fine_amount` (decimal).
- **Reservation (Бронювання — асоціативна сутність)**: `requested_at` (datetime), `expires_at` (datetime), `status` (enum), `queue_position` (int).

## 3. Зв'язки словами
- Видавництво публікує нуль або більше видань (`Book`); видання має рівно одне видавництво (`1 : 0..*`).
- Видання (`Book`) представлене одним або більше фізичними примірниками (`BookCopy`); кожен примірник належить рівно одному виданню (`1 : 1..*`).
- Філія (`Branch`) зберігає нуль або більше фізичних примірників (`BookCopy`); кожен примірник закріплений за рівно однією філією (`1 : 0..*`).
- Видання пов'язане з авторами через `BookAuthor`.
- Видання може належати до нуль або більше жанрів; жанр містить нуль або більше видань (`0..* : 0..*`).
- Читач оформлює нуль або більше видач (`Loan`); кожна видача стосується одного читача й одного конкретного фізичного примірника (`BookCopy`).
- Читач створює нуль або більше бронювань (`Reservation`); кожне бронювання стосується одного читача й одного видання (`Book`), адже читач стає в чергу на будь-який вільний примірник.

## 4. Критерії прийняття (v0.2)
- **AC-01**: Модель описана декларативно в синтаксисі Mermaid `erDiagram` без SQL DDL та ORM.
- **AC-02**: Усі зв'язки мають явні кардинальності та зрозумілі дієслівні підписи.
- **AC-03**: Асоціативні сутності `Loan` та `Reservation` містять атрибути самого факту видачі/бронювання.
- **AC-04**: Бібліографічний опис видання (`Book`) відокремлений від фізичного примірника (`BookCopy`) для усунення дублювання бібліографічних даних між філіями та коректної прив'язки видач (`Loan` -> `BookCopy`) і бронювань (`Reservation` -> `Book`).
