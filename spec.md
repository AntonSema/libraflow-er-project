# Специфікація взаємодій (Sequence Diagrams) — LibraFlow (Задача 3)

Документ деталізує внутрішні взаємодії системи **LibraFlow** для кожного Gherkin-сценарію складного прецеденту **UC-03 («Оформити видачу фізичного примірника читачу»)** із Задания 2 на основі ER-моделі Задания 1.

## 1. Контекст із Задания 2

- **Обраний прецедент:** `UC-03: Оформити видачу фізичного примірника читачу` (актор-ініціатор: `Бібліотекар`; опціональне розширення: `UC-06: Погасити готову бронь при отриманні примірника`).
- **Перелік Gherkin-сценаріїв для деталізації (1 сценарій = 1 діаграма):**
  - **SC-01** — Стандартна видача вільного примірника активному читачу (`FR-01`, `FR-02`, `FR-03`).
  - **SC-02** — Видача примірника за готовою бронею читача (`UC-06`, `FR-01`–`FR-04`).
  - **SC-03** — Відмова у видачі через неактивний абонемент, прострочення або непогашену пеню (`FR-05`, `FR-06`).
  - **SC-04** — Відмова у видачі через перевищення ліміту тарифного плану (`FR-07`).
  - **SC-05** — Відмова у видачі недоступного примірника або примірника під чужою готовою бронею (`FR-08`).

## 2. Архітектурні рішення та учасники

Прийняті принципи проєктування взаємодій:
1. **Сервісно-репозиторний стиль:** доступ до даних інкапсульовано в репозиторіях (`ReaderRepository`, `LoanRepository`, `BookCopyRepository`, `ReservationRepository`).
2. **Fail-fast на перевірках читача:** у сценаріях відмови за станом читача (`SC-03`, `SC-04`) система зупиняє виконання до звернення до `BookCopyRepository`, `ReservationRepository` та `DB`.
3. **Коротка транзакція навколо запису (`NFR-02`, `NFR-03`):** `DB.begin()` відкривається лише на етапі запису; захист від подвійної видачі забезпечується умовним оновленням `updateStatusIfAvailable(copyId, "loaned")` із `rollback()` при конфлікті.
4. **Паралельне читання (`par`):** у сценаріях повної перевірки (`SC-01`, `SC-02`, `SC-05`) профіль читача й стан фізичного примірника читаються паралельно для зменшення затримки (`p95 ≤ 500 мс`).
5. **Правило `activation bars`:** учасники, що працюють поза умовним фрагментом або у кількох його гілках (`LibrarianUI`, `LoanService`, `DB`), активуються до фрагмента й деактивуються після нього.

### Зведена таблиця учасників

| Учасник | Тип | Відповідність ER-моделі (Задача 1) | Відповідальність |
| :--- | :--- | :--- | :--- |
| `Бібліотекар` | Актор | *Поза ER v1.0 (див. Аудит)* | Ініціює оформлення видачі, отримує підтвердження або причину відмови |
| `LibrarianUI` | UI-компонент | Службовий компонент | Приймає введення (`readerId`, `inventoryCode`, `branchId`), відображає результат |
| `LoanService` | Прикладний сервіс | Службовий компонент | Оркеструє перевірки, розрахунок `dueDate` і транзакцію видачі |
| `DB` | Менеджер транзакцій | Інфраструктура (PostgreSQL, `NFR-07`) | Керує транзакцією: `begin()`, `commit()`, `rollback()` |
| `ReaderRepository` | Репозиторій | `READER`, `MEMBERSHIP_PLAN` | Читання профілю читача разом із параметрами його тарифного плану |
| `LoanRepository` | Репозиторій | `LOAN` | Читання активних видач читача та створення нового запису `Loan` |
| `BookCopyRepository` | Репозиторій | `BOOK_COPY`, `BRANCH` | Пошук примірника у філії, підрахунок вільних примірників, умовна зміна статусу |
| `ReservationRepository` | Репозиторій | `RESERVATION`, `BOOK` | Перевірка готових бронювань `ready_for_pickup` і переведення броні в `fulfilled` |

## 3. Sequence-діаграми за сценаріями

*(Кожен блок `mermaid` нативно рендериться в GitHub Markdown та VS Code Mermaid Preview.)*

### 3.1. `SC-01` — Стандартна видача вільного примірника активному читачу

**Задіяні учасники:** `Бібліотекар`, `LibrarianUI`, `LoanService`, `ReaderRepository`, `BookCopyRepository`, `LoanRepository`, `ReservationRepository`, `DB`.  
**Фрагменти:** `par` (паралельне читання читача й примірника), `loop` (перевірка активних видач), `alt` (атомарний запис / відкат при конфлікті).

```mermaid
sequenceDiagram
    actor L as Бібліотекар
    participant UI as LibrarianUI
    participant LS as LoanService
    participant RR as ReaderRepository
    participant BCR as BookCopyRepository
    participant LR as LoanRepository
    participant RES as ReservationRepository
    participant DB as DB

    L->>UI: submitLoanRequest(readerId, "INV-1042", branchId)
    activate UI
    UI->>LS: issueBookCopy(readerId, "INV-1042", branchId)
    activate LS

    par паралельне читання профілю читача та примірника
        LS->>RR: findWithPlan(readerId)
        activate RR
        RR-->>LS: readerWithPlan(active, limit=5, days=14)
        deactivate RR
    and
        LS->>BCR: findByCode("INV-1042", branchId)
        activate BCR
        BCR-->>LS: bookCopy(copyId, bookId, status="available")
        deactivate BCR
    end

    LS->>LR: findActiveByReader(readerId)
    activate LR
    LR-->>LS: activeLoans[2]
    deactivate LR

    loop для кожної активної видачі в activeLoans
        LS->>LS: verifyNoOverdueAndNoUnpaidFine(loan)
    end

    LS->>LS: verifyLimit(activeLoans.size < plan.maxActiveLoans)
    LS->>RES: countActiveReadyForOthers(bookId, branchId, readerId)
    activate RES
    RES-->>LS: reservedCount = 0
    deactivate RES

    LS->>LS: dueDate = calculateDueDate(now, plan.loanDurationDays)

    LS->>DB: begin()
    activate DB
    LS->>BCR: updateStatusIfAvailable(copyId, "loaned")
    activate BCR
    BCR-->>LS: statusUpdated (true / false)
    deactivate BCR

    alt statusUpdated == true
        LS->>LR: createLoan(readerId, copyId, now, dueDate, renewals=0)
        activate LR
        LR-->>LS: loanRecord(loanId, dueDate)
        deactivate LR
        LS->>DB: commit()
        LS-->>UI: loanCreated(loanId, dueDate)
    else statusUpdated == false (конкурентна видача)
        LS->>DB: rollback()
        LS-->>UI: loanRejected("COPY_ALREADY_LOANED")
    end
    deactivate DB

    deactivate LS
    UI-->>L: showLoanConfirmation(loanId, dueDate)
    deactivate UI
```

---

### 3.2. `SC-02` — Видача примірника за готовою бронею читача (розширення `UC-06`)

**Задіяні учасники:** `Бібліотекар`, `LibrarianUI`, `LoanService`, `ReaderRepository`, `BookCopyRepository`, `LoanRepository`, `ReservationRepository`, `DB`.  
**Фрагменти:** `par` (читання читача й примірника), `opt` (погашення готової броні `UC-06` усередині транзакції).

```mermaid
sequenceDiagram
    actor L as Бібліотекар
    participant UI as LibrarianUI
    participant LS as LoanService
    participant RR as ReaderRepository
    participant BCR as BookCopyRepository
    participant LR as LoanRepository
    participant RES as ReservationRepository
    participant DB as DB

    L->>UI: submitLoanRequest(readerId, "INV-2088", branchId)
    activate UI
    UI->>LS: issueBookCopy(readerId, "INV-2088", branchId)
    activate LS

    par паралельне читання профілю читача та примірника
        LS->>RR: findWithPlan(readerId)
        activate RR
        RR-->>LS: readerWithPlan(active, limit, days)
        deactivate RR
    and
        LS->>BCR: findByCode("INV-2088", branchId)
        activate BCR
        BCR-->>LS: bookCopy(copyId, bookId, status="available")
        deactivate BCR
    end

    LS->>LR: findActiveByReader(readerId)
    activate LR
    LR-->>LS: activeLoans (eligible)
    deactivate LR

    LS->>RES: findReadyForReader(bookId, branchId, readerId)
    activate RES
    RES-->>LS: readyReservation(reservationId, status="ready_for_pickup", expiresAt)
    deactivate RES

    LS->>LS: dueDate = calculateDueDate(now, plan.loanDurationDays)

    LS->>DB: begin()
    activate DB
    LS->>BCR: updateStatusIfAvailable(copyId, "loaned")
    activate BCR
    BCR-->>LS: statusUpdated = true
    deactivate BCR

    LS->>LR: createLoan(readerId, copyId, now, dueDate, renewals=0)
    activate LR
    LR-->>LS: loanRecord(loanId, dueDate)
    deactivate LR

    opt readyReservation != null && readyReservation.expiresAt > now (UC-06)
        LS->>RES: markFulfilled(reservationId)
        activate RES
        RES-->>LS: reservationStatus = "fulfilled"
        deactivate RES
    end

    LS->>DB: commit()
    deactivate DB

    LS-->>UI: loanCreatedWithFulfilledReservation(loanId, dueDate, reservationId)
    deactivate LS
    UI-->>L: showLoanConfirmation(loanId, dueDate, reservationFulfilled=true)
    deactivate UI
```

---

### 3.3. `SC-03` — Відмова у видачі через неактивний абонемент, прострочення або непогашену пеню

**Задіяні учасники:** `Бібліотекар`, `LibrarianUI`, `LoanService`, `ReaderRepository`, `LoanRepository` *(fail-fast: `BookCopyRepository`, `ReservationRepository` та `DB` не викликаються)*.  
**Фрагменти:** `alt` (неактивний статус членства vs перевірка активних видач), `loop` (перевірка прострочень та пені).

```mermaid
sequenceDiagram
    actor L as Бібліотекар
    participant UI as LibrarianUI
    participant LS as LoanService
    participant RR as ReaderRepository
    participant LR as LoanRepository

    L->>UI: submitLoanRequest(readerId, "INV-1042", branchId)
    activate UI
    UI->>LS: issueBookCopy(readerId, "INV-1042", branchId)
    activate LS

    LS->>RR: findWithPlan(readerId)
    activate RR
    RR-->>LS: readerWithPlan(membershipStatus, plan)
    deactivate RR

    alt membershipStatus in ["suspended", "expired"]
        LS->>LS: buildRejection("MEMBERSHIP_INACTIVE", membershipStatus)
    else membershipStatus == "active"
        LS->>LR: findActiveByReader(readerId)
        activate LR
        LR-->>LS: activeLoans
        deactivate LR

        loop для кожної видачі в activeLoans
            LS->>LS: checkOverdueOrUnpaidFine(loan, today)
        end
        LS->>LS: buildRejection("OVERDUE_OR_UNPAID_FINE", violationDetails)
    end

    LS-->>UI: loanRejected(reasonCode, details)
    deactivate LS
    UI-->>L: showRejection(reasonCode, details)
    deactivate UI
```

---

### 3.4. `SC-04` — Відмова у видачі через перевищення ліміту тарифного плану

**Задіяні учасники:** `Бібліотекар`, `LibrarianUI`, `LoanService`, `ReaderRepository`, `LoanRepository` *(fail-fast: `BookCopyRepository`, `ReservationRepository` та `DB` не викликаються)*.  
**Фрагменти:** `loop` (перевірка відсутності прострочень/пені), `opt` (перевищення `maxActiveLoans`).

```mermaid
sequenceDiagram
    actor L as Бібліотекар
    participant UI as LibrarianUI
    participant LS as LoanService
    participant RR as ReaderRepository
    participant LR as LoanRepository

    L->>UI: submitLoanRequest(readerId, "INV-1042", branchId)
    activate UI
    UI->>LS: issueBookCopy(readerId, "INV-1042", branchId)
    activate LS

    LS->>RR: findWithPlan(readerId)
    activate RR
    RR-->>LS: readerWithPlan(active, maxActiveLoans=3)
    deactivate RR

    LS->>LR: findActiveByReader(readerId)
    activate LR
    LR-->>LS: activeLoans[3]
    deactivate LR

    loop для кожної видачі в activeLoans
        LS->>LS: verifyNoOverdueAndNoUnpaidFine(loan)
    end

    opt activeLoans.size >= plan.maxActiveLoans
        LS->>LS: buildRejection("LOAN_LIMIT_EXCEEDED", current=3, limit=3)
    end

    LS-->>UI: loanRejected("LOAN_LIMIT_EXCEEDED", current=3, limit=3)
    deactivate LS
    UI-->>L: showRejection("LOAN_LIMIT_EXCEEDED", current=3, limit=3)
    deactivate UI
```

---

### 3.5. `SC-05` — Відмова у видачі недоступного примірника або примірника під чужою готовою бронею

**Задіяні учасники:** `Бібліотекар`, `LibrarianUI`, `LoanService`, `ReaderRepository`, `BookCopyRepository`, `LoanRepository`, `ReservationRepository` *(транзакція `DB` не відкривається)*.  
**Фрагменти:** `par` (читання читача й примірника), `alt` (недоступний статус примірника vs перевірка чужої броні), `opt` (усі вільні примірники зарезервовані іншими читачами).

```mermaid
sequenceDiagram
    actor L as Бібліотекар
    participant UI as LibrarianUI
    participant LS as LoanService
    participant RR as ReaderRepository
    participant BCR as BookCopyRepository
    participant LR as LoanRepository
    participant RES as ReservationRepository

    L->>UI: submitLoanRequest(readerId, "INV-3015", branchId)
    activate UI
    UI->>LS: issueBookCopy(readerId, "INV-3015", branchId)
    activate LS

    par паралельне читання профілю читача та примірника
        LS->>RR: findWithPlan(readerId)
        activate RR
        RR-->>LS: readerWithPlan(active, plan)
        deactivate RR
    and
        LS->>BCR: findByCode("INV-3015", branchId)
        activate BCR
        BCR-->>LS: bookCopy(copyId, bookId, status)
        deactivate BCR
    end

    LS->>LR: findActiveByReader(readerId)
    activate LR
    LR-->>LS: activeLoans (eligible)
    deactivate LR

    alt bookCopy.status != "available"
        LS->>LS: buildRejection("COPY_UNAVAILABLE", bookCopy.status)
    else bookCopy.status == "available"
        LS->>RES: countActiveReadyForOthers(bookId, branchId, readerId)
        activate RES
        RES-->>LS: reservedForOthers
        deactivate RES

        LS->>BCR: countAvailableInBranch(bookId, branchId)
        activate BCR
        BCR-->>LS: availableInBranch
        deactivate BCR

        opt availableInBranch <= reservedForOthers
            LS->>LS: buildRejection("COPY_RESERVED_BY_OTHER")
        end
    end

    LS-->>UI: loanRejected(reasonCode, details)
    deactivate LS
    UI-->>L: showRejection(reasonCode, details)
    deactivate UI
```

## 4. Аудит діаграм

### 4.1. Звірка учасників із ER-моделлю Задания 1

| Учасник діаграм | Сутність у ER-моделі (Задача 1) | Статус перевірки |
| :--- | :--- | :--- |
| `ReaderRepository` | `READER`, `MEMBERSHIP_PLAN` | Збігається (`membership_status`, `max_active_loans`, `loan_duration_days`) |
| `LoanRepository` | `LOAN` | Частковий збіг (див. Розходження #1 щодо статусу оплати пені) |
| `BookCopyRepository` | `BOOK_COPY`, `BRANCH` | Збігається (`inventory_code`, `status`, зв'язок `Branch ||--o{ BookCopy`) |
| `ReservationRepository` | `RESERVATION`, `BOOK` | Частковий збіг (див. Розходження #2 щодо `branchId` у `Reservation`) |
| `LibrarianUI`, `LoanService`, `DB` | Службові / інфраструктурні компоненти | Допустимо (не є сутностями предметної області) |
| `Бібліотекар` | Відсутній у ER v1.0 | Зафіксовано в Заданні 2 (персонал був у `Out of Scope` ER v1.0) |

### 4.2. Звірка кроків із Gherkin (Задача 2) та перевірка `activation bars`

| Сценарій | Покриття кроків Gherkin (`Given`/`When`/`Then`) | Перевірка `activation bars` |
| :--- | :--- | :--- |
| `SC-01` | Повне: статус `active`, перевірка просрочень/пені/ліміту, `dueDate`, `loaned`, підтвердження (+ гілка конкурентної видачі для `NFR-03`) | `UI`, `LS`, `DB` активовані до фрагментів і деактивовані після них |
| `SC-02` | Повне: перевірки читача, `ready_for_pickup` (не прострочена), `createLoan`, `loaned`, `markFulfilled` (`UC-06`) | `UI`, `LS`, `DB` охоплюють `opt`, `RES` активується/деактивується всередині `opt` |
| `SC-03` | Повне: відмова при `suspended`/`expired` або простроченні/пені, `Loan` не створюється, статус примірника незмінний | `UI`, `LS` активні поза `alt`; `LR` активується/деактивується всередині `else` |
| `SC-04` | Повне: відмова при досягненні `maxActiveLoans`, без звернення до запису | `UI`, `LS` активні поза `loop`/`opt`, усі виклики збалансовані |
| `SC-05` | Повне: відмова при `status != available` або резерві іншого читача, стан примірника незмінний | `UI`, `LS` активні поза `par`/`alt`; `RES` і `BCR` збалансовані всередині `else` |

### 4.3. Топ-3 розходження між діаграмами, ER-моделлю та Gherkin

| № | Розходження | Вплив | Як усунути |
| :-: | :--- | :--- | :--- |
| **1** | **Перевірка непогашеної пені в `LoanRepository.findActiveByReader()` (`SC-01`, `SC-03`) vs `LOAN` у Заданні 1:** метод шукає лише *активні* видачі (`returned_at IS NULL`), але неоплачена пеня може залишитися і на вже *повернутій* видачі; до того ж у `LOAN` немає ознаки оплати пені (`fine_status`). | Читач із повернутою книгою, але несплаченою пенею зможе пройти перевірку, або ж сплачена пеня хибно блокуватиме видачі. | Додати в ER-модель v1.1 атрибут `LOAN.fine_status` (`none`, `unpaid`, `paid`) і замінити виклик на `findActiveOrUnpaidByReader(readerId)`. |
| **2** | **Фільтрація бронювань за `branchId` у `ReservationRepository` (`SC-01`, `SC-02`, `SC-05`) vs відсутність зв'язку `BRANCH` — `RESERVATION` в ER-моделі v1.0.** | У мережі з кількох філій неможливо виконати `findReadyForReader(bookId, branchId, readerId)` без посилання на філію отримання. | Оновити `spec.md` та `er-model.mmd` Задания 1: додати зв'язок `BRANCH ||--o{ RESERVATION : "pickup at"`. |
| **3** | **Гілка конкурентної видачі (`statusUpdated == false` → `DB.rollback()`) у `SC-01` відсутня в Gherkin Задания 2:** коротка транзакція навколо запису вимагає обробки конфлікту для виконання `NFR-03`, але Gherkin Задания 2 містить лише бізнес-відмови `SC-03`–`SC-05`. | Невідповідність між технічним шляхом відкату на діаграмі `SC-01` і переліком бізнес-сценаріїв у Заданні 2. | Додати в `task-2/spec.md` сценарій `SC-06` (одночасна видача одного примірника двома бібліотекарями) та вимогу `FR-09` у EARS. |
