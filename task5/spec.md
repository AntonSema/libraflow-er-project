# Специфікація архітектури системи — LibraFlow (`task5/spec.md`)

Документ об'єднує результати Завдань 1–4 (ER-модель `v1.1`, вимоги `UC-03`/`UC-06` та `NFR-01`–`NFR-07`, Sequence-діаграми `SC-01`–`SC-05`, State Machine процесу видачі) у єдину **UML Component Diagram** для контуру оформлення видачі фізичного примірника (`UC-03`).

## 1. Опис модулів і зовнішніх інтеграцій

### 1.1. Внутрішні компоненти (у межах `LibraFlow System`)

| Шар | Компонент | Відповідальність | Provided-інтерфейси | Required-інтерфейси |
| :--- | :--- | :--- | :--- | :--- |
| **UI** | `LibrarianWebUI` | Веб-інтерфейс робочого місця бібліотекаря (`≥1280×720 px`, `NFR-04`); ініціює запит видачі та відображає підтвердження або відмову (`SC-01`–`SC-05`). | — | `ILoanRestApi`, `IAuthRestApi` |
| **API / Backend** | `RestApiGateway` | Єдина REST/JSON точка входу по TLS 1.3 (`NFR-05`, `NFR-07`); маршрутизує запити автентифікації та видачі, застосовує RBAC. | `ILoanRestApi`, `IAuthRestApi` | `IAuthService`, `ILoanService` |
| **Сервіси** | `AuthService` | Керування сесіями, перевірка ролей RBAC (`Бібліотекар`) і блокування після 5 невдалих спроб на 15 хв (`NFR-05`). | `IAuthService` | `IIdentityProvider` *(зовн.)* |
| **Сервіси** | `LoanService` | Оркестрація `UC-03` і `UC-06`: паралельне читання (`ReadFork`), перевірки читача/примірника, розрахунок `due_date`, коротка транзакція (`begin`/`commit`/`rollback`), запуск сповіщення. | `ILoanService` | `IReaderRepository`, `ILoanRepository`, `IBookCopyRepository`, `IReservationRepository`, `ITransactionManager`, `IReceiptNotification` |
| **Сервіси** | `ReceiptNotificationService` | Відправлення квитанції `sendLoanReceipt(loanId, dueDate)` читачу з таймаутом `5 с`; при відсутності `receiptAck` зберігає запис у чергу `ReceiptDeferred`. | `IReceiptNotification` | `INotificationGateway` *(зовн.)*, `IReceiptOutboxRepository` |
| **Data Access** | `ReaderRepository` | Доступ до `READER` та `MEMBERSHIP_PLAN` (`findWithPlan()`). | `IReaderRepository` | `ISqlDataAccess` |
| **Data Access** | `LoanRepository` | Доступ до `LOAN` (`findActiveOrUnpaidByReader()`, `createLoan()` із `fine_status`). | `ILoanRepository` | `ISqlDataAccess` |
| **Data Access** | `BookCopyRepository` | Доступ до `BOOK_COPY`, `BRANCH`, `BOOK` (`findByCode()`, `countAvailableInBranch()`, `updateStatusIfAvailable()`). | `IBookCopyRepository` | `ISqlDataAccess` |
| **Data Access** | `ReservationRepository` | Доступ до `RESERVATION` із фільтрацією за філією (`findReadyForReader()`, `countActiveReadyForOthers()`, `markFulfilled()`). | `IReservationRepository` | `ISqlDataAccess` |
| **Data Access** | `ReceiptOutboxRepository` | Збереження та зчитування відкладених квитанцій (`PendingReceipt` для стану `ReceiptDeferred`). | `IReceiptOutboxRepository` | `ISqlDataAccess` |
| **БД** | `PostgreSQL Database` | Реляційне сховище з ACID-транзакціями (`NFR-03`, `NFR-07`) для 11 сутностей ER-моделі `v1.1` та таблиці outbox-черги. | `ISqlDataAccess`, `ITransactionManager` | — |

### 1.2. Зовнішні інтеграції (строго за межею системи)

| Зовнішня система | Provided-інтерфейс | Хто споживає | Призначення та підстава |
| :--- | :--- | :--- | :--- |
| **Identity Provider (External SSO)** | `IIdentityProvider` (OIDC / OAuth 2.0) | `AuthService` | Перевірка облікових даних бібліотекарів і видача токенів доступу (`NFR-05`, Завдання 2). |
| **Notification Gateway (Email / SMS)** | `INotificationGateway` (timeout `5 с`) | `ReceiptNotificationService` | Доставка квитанції `sendLoanReceipt` читачу та повернення `receiptAck` (Завдання 4). |

## 2. UML Component Diagram (рендер і декларативний код)

![LibraFlow UML Component Diagram](component-diagram.png)

Повний вихідний код PlantUML зберігається у [`component-diagram.puml`](component-diagram.puml):

```plantuml
@startuml
title LibraFlow — UML Component Diagram (Контур UC-03)
skinparam componentStyle uml2
skinparam linetype ortho

rectangle "LibraFlow System (Контур UC-03)" as SystemBoundary {
  package "UI Layer" {
    component [LibrarianWebUI] as UI
  }
  package "API / Backend Layer" {
    interface "ILoanRestApi" as ILoanApi
    interface "IAuthRestApi" as IAuthApi
    component [RestApiGateway] as Gateway
    Gateway -up- ILoanApi
    Gateway -up- IAuthApi
  }
  package "Services Layer" {
    interface "IAuthService" as IAuthSvc
    interface "ILoanService" as ILoanSvc
    interface "IReceiptNotification" as IReceiptNotif
    component [AuthService] as AuthSvc
    component [LoanService] as LoanSvc
    component [ReceiptNotificationService] as ReceiptSvc
    AuthSvc -up- IAuthSvc
    LoanSvc -up- ILoanSvc
    ReceiptSvc -up- IReceiptNotif
  }
  package "Data Access Layer" {
    interface "IReaderRepository" as IReaderRepo
    interface "ILoanRepository" as ILoanRepo
    interface "IBookCopyRepository" as IBookCopyRepo
    interface "IReservationRepository" as IResRepo
    interface "IReceiptOutboxRepository" as IOutboxRepo
    component [ReaderRepository] as ReaderRepo
    component [LoanRepository] as LoanRepo
    component [BookCopyRepository] as BookCopyRepo
    component [ReservationRepository] as ResRepo
    component [ReceiptOutboxRepository] as OutboxRepo
    ReaderRepo -up- IReaderRepo
    LoanRepo -up- ILoanRepo
    BookCopyRepo -up- IBookCopyRepo
    ResRepo -up- IResRepo
    OutboxRepo -up- IOutboxRepo
  }
  package "Database Layer" {
    interface "ISqlDataAccess" as ISql
    interface "ITransactionManager" as ITx
    database "PostgreSQL Database" as PG
    PG -up- ISql
    PG -up- ITx
  }
  UI ..> ILoanApi : requires
  UI ..> IAuthApi : requires
  Gateway ..> IAuthSvc : requires
  Gateway ..> ILoanSvc : requires
  LoanSvc ..> IReaderRepo : requires
  LoanSvc ..> ILoanRepo : requires
  LoanSvc ..> IBookCopyRepo : requires
  LoanSvc ..> IResRepo : requires
  LoanSvc ..> ITx : requires
  LoanSvc ..> IReceiptNotif : requires
  ReceiptSvc ..> IOutboxRepo : requires
  ReaderRepo ..> ISql : requires
  LoanRepo ..> ISql : requires
  BookCopyRepo ..> ISql : requires
  ResRepo ..> ISql : requires
  OutboxRepo ..> ISql : requires
}

interface "IIdentityProvider" as IIdP
component [Identity Provider] as ExtIdP
ExtIdP -left- IIdP

interface "INotificationGateway" as INotifGw
component [Notification Gateway] as ExtNotif
ExtNotif -left- INotifGw

AuthSvc ..> IIdP : requires
ReceiptSvc ..> INotifGw : requires
@enduml
```

## 3. Наскрізний аудит архітектури

### 3.1. Наскрізна трасованість компонентів до Завдань 1–4

| Компонент / Інтеграція | Завдання 1 (ER `v1.1`) | Завдання 2 (UC / NFR) | Завдання 3 (Sequence) | Завдання 4 (State Machine) |
| :--- | :--- | :--- | :--- | :--- |
| `LibrarianWebUI` | — | `UC-03`, `NFR-04` | `LibrarianUI` | `submitLoanRequest`, `showLoanConfirmation`, `showRejection` |
| `RestApiGateway` | — | `NFR-05`, `NFR-07` | Межа виклику `UI → LoanService` | Точка прийому `RequestReceived` |
| `AuthService` + `Identity Provider` | *Розходження #1* | `NFR-05` (RBAC, 5/15 хв) | *Розходження #1* | Роль `Бібліотекар` |
| `LoanService` | `Loan`, `BookCopy`, `Reservation`, `Librarian` | `UC-03`, `UC-06`, `FR-01`–`FR-08` | `LoanService` (`SC-01`–`SC-05`) | Усі стани від `ReadFork` до `LoanCommitted` |
| `ReceiptNotificationService` + `Notification Gateway` | — | `Out of Scope` (переглянуто в `task4`) | *Розходження #2* | `SendingReaderReceipt`, `ReceiptDelivered`, `ReceiptDeferred` |
| `ReaderRepository`, `LoanRepository`, `BookCopyRepository`, `ReservationRepository` | `READER`, `MEMBERSHIP_PLAN`, `LOAN`, `BOOK_COPY`, `BRANCH`, `BOOK`, `RESERVATION` | `FR-01`–`FR-08` | 4 репозиторії (`SC-01`–`SC-05`) | `FetchingReaderWithPlan`, `FetchingBookCopy`, `CreatingLoan`, `FulfillingReservation` |
| `ReceiptOutboxRepository` | *Розходження #2* | — | *Розходження #2* | `ReceiptDeferred` (таймаут 5 с) |
| `PostgreSQL Database` | 11 сутностей `v1.1` | `NFR-03`, `NFR-07` | `DB` (`begin`/`commit`/`rollback`) | `TxStarted`, `TxRolledBack`, `LoanCommitted` |

### 3.2. Перевірка межі системи та інтерфейсів
- **Чіткість межі системи:** усі 11 внутрішніх компонентів 5 шарів (UI, API, Сервіси, Data Access, БД) розміщені всередині `LibraFlow System`; зовнішні сервіси (`Identity Provider` і `Notification Gateway`) винесені строго за межу системи.
- **Повнота `provided`/`required`-інтерфейсів:** жодного «безіменного» зв'язку між компонентами немає — кожна залежність іде від споживача (`required` / socket) до іменованого інтерфейсу постачальника (`provided` / lollipop). Немає циклічних залежностей між шарами.

### 3.3. Топ-3 розходження між компонентною моделлю та Завданнями 1–4

| № | Розходження | Вплив | Як усунути |
| :-: | :--- | :--- | :--- |
| **1** | **`AuthService` і зовнішній `Identity Provider` (`NFR-05`) не відображені в ER `v1.1` (Завдання 1) та Sequence-діаграмах (Завдання 3):** `Librarian` у `v1.1` не має поля `external_auth_id` чи лічильника невдалих входів, а `SC-01`–`SC-05` не показують перевірку токена. | Неузгодженість між безпековими вимогами (`NFR-05`), моделлю даних і діаграмами взаємодій. | Додати `auth_subject` у `LIBRARIAN` (ER `v1.2`) і передумову перевірки JWT-токена в `RestApiGateway → AuthService` перед викликом `LoanService`. |
| **2** | **`ReceiptOutboxRepository` (`PendingReceipt`) і `ReceiptNotificationService` є в Завданнях 4–5, але відсутні в ER `v1.1` (Завдання 1) та Sequence (Завдання 3).** | Стан `ReceiptDeferred` із Завдання 4 не має відповідної таблиці в `task1/er-model.mmd` і не показаний після `DB.commit()` у `SC-01`/`SC-02`. | Оновити `task1` (зафіксувати `PendingReceipt` як інфраструктурну outbox-таблицю) та додати пост-коміт `par`-блок у `task3/SC-01` і `SC-02`. |
| **3** | **Звуження контуру до `UC-03` виключає `ReaderWebPortal`, `CatalogService` і `ReservationService` із Завдання 2 (`UC-01`, `UC-02`, `UC-04`, `UC-05`, `UC-07`).** | Компонентна діаграма покриває лише контур видачі бібліотекарем, а не весь функціонал читацького порталу з `task2`. | У наступному релізі архітектури додати паралельний контур `ReaderWebPortal → RestApiGateway → CatalogService / ReservationService` із перевикористанням існуючих репозиторіїв. |
