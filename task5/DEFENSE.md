# Захист Завдання 5 — LibraFlow (`task5/DEFENSE.md`, DoD §4)

## 1. Як компонентна модель інтегрує весь ланцюжок Завдань 1 → 5
UML Component Diagram (`task5/component-diagram.puml` + `component-diagram.png`) зводить усі чотири попередні моделі в одну архітектурну картину для контуру **UC-03 («Оформити видачу фізичного примірника читачу»)**:

1. **Із Завдання 1 (ER `v1.1`):** 11 сутностей (`Reader`, `MembershipPlan`, `Loan` із `fine_status`, `BookCopy`, `Branch`, `Book`, `Reservation` із філією самовивозу, `Librarian` тощо) відображені у `PostgreSQL Database` і 4 доменні репозиторії (`ReaderRepository`, `LoanRepository`, `BookCopyRepository`, `ReservationRepository`).
2. **Із Завдання 2 (UC + NFR):** `UC-03`/`UC-06` задають сервісний контур `LoanService`; `NFR-04` (`≥1280 px`) визначає `LibrarianWebUI`; `NFR-05` (TLS 1.3, RBAC, 5 спроб / 15 хв) визначає `RestApiGateway`, `AuthService` і зовнішній `Identity Provider`; `NFR-03`/`NFR-07` задають `PostgreSQL Database` із `ITransactionManager (ACID)`.
3. **Із Завдання 3 (Sequence `SC-01`–`SC-05`):** усі 4 репозиторії, `LoanService`, `LibrarianWebUI` та коротка транзакція `DB` перенесені 1-в-1 із точними `provided`/`required`-інтерфейсами.
4. **Із Завдання 4 (State Machine):** пост-коміт повідомлення `sendLoanReceipt` і стан таймауту `ReceiptDeferred` (`5 с`) реалізовані через `ReceiptNotificationService`, `ReceiptOutboxRepository` і зовнішній `Notification Gateway`.

## 2. Що узгоджено і чому межі та інтерфейси проведені саме так
- **Чому лише контур `UC-03`:** кожен компонент і кожен інтерфейс на діаграмі мають пряме обґрунтування в Завданнях 1–4 — без вигаданих сервісів на кшталт `CatalogService`, які не деталізувалися в Завданнях 3–4.
- **Чому чітка межа системи:** усе, чим керує команда розробки (5 шарів: UI, API, Сервіси, Data Access, БД), лежить усередині `LibraFlow System`. Зовнішній `Identity Provider` (SSO/OIDC) і `Notification Gateway` (Email/SMS) винесені за межу за абстрактними інтерфейсами `IIdentityProvider` і `INotificationGateway` — це дозволяє змінити провайдера без переписування `AuthService` або `LoanService`.
- **Чому окремий `AuthService`:** ізолює політику RBAC та блокування входу (`NFR-05`) від маршрутизації в `RestApiGateway`.

## 3. Ключове рішення (ADR) та слід взаємодії з AI
Порівняння варіантів межі системи, виділення `AuthService` та outbox-інтеграції квитанцій зафіксовано в [`adr/0001-state-boundary.md`](adr/0001-state-boundary.md). Слід запитів і моїх архітектурних рішень збережено в [`ai/ai_prompts.md`](ai/ai_prompts.md).

## 4. Опис перевірки
1. **Перевірка шарів і нотації:** підтверджено наявність усіх 5 обов'язкових шарів, 2 зовнішніх інтеграцій поза межею системи, явних `provided` (lollipop) і `required` (socket) інтерфейсів без циклів і безіменних стрілок.
2. **Наскрізний аудит:** кожен компонент протрасовано до Завдань 1–4 (`task5/spec.md §3.1`); зафіксовано топ-3 реальні розходження (`AuthService`/`Identity Provider` vs ER/Sequence, `PendingReceipt` vs ER `v1.1`, вузький контур `UC-03` vs повний каталог `task2`).
3. **Рендер:** візуально перевірено `component-diagram.png` на читабельність, відсутність перетинів тексту та точну відповідність `component-diagram.puml`.
