# Специфікація бізнес-процесу — LibraFlow (`task4/spec.md`)

Документ моделює бізнес-процес оформлення видачі фізичного примірника читачу (**UC-03** та його розширення **UC-06** із Завдання 2) з урахуванням внутрішніх взаємодій із Завдання 3 (`SC-01`–`SC-05`) та ER-моделі `v1.1` із Завдання 1.

## 1. Опис процесу та прив'язка до попередніх завдань

- **Прив'язка до Завдання 2:** процес деталізує прецедент `UC-03: Оформити видачу фізичного примірника читачу` (включно з розширенням `UC-06: Погасити готову бронь при отриманні примірника`) і охоплює всі 5 сценаріїв `SC-01`–`SC-05`, а також конкурентний конфлікт запису (`NFR-03`).
- **Учасники та ролі (без змішування нотацій):**
  - **Бібліотекар** — ініціює процес повідомленням `submitLoanRequest(readerId, inventoryCode, branchId)`, отримує `showLoanConfirmation` або `showRejection`.
  - **LibraFlow** — виконує паралельне читання даних, валідації читача та примірника, коротку транзакцію БД (`begin`/`commit`/`rollback`) і розсилає підсумкові повідомлення.
  - **Читач** — отримує електронну квитанцію `sendLoanReceipt(loanId, dueDate)` після фіксації видачі; канал доставки може повернути `receiptAck` або завершитися таймаутом `5 с`.
- **Ключові розгалуження (`<<choice>>`):**
  1. `ReaderEligibilityChoice` — статус абонемента (`suspended`/`expired`), прострочення або `fine_status == unpaid`, ліміт `max_active_loans` (`SC-03`, `SC-04`).
  2. `CopyAvailabilityChoice` — статус примірника (`!= available`) або резерв інших читачів у філії (`SC-05`).
  3. `TxOutcomeChoice` — успішне умовне оновлення `updateStatusIfAvailable` vs конкурентний конфлікт із `DB.rollback()` (`SC-01`, `NFR-03`).
  4. `ReservationChoice` — наявність готової броні читача `ready_for_pickup` із `expiresAt > now` (`UC-06`, `SC-02`).
  5. `ReceiptAckChoice` — підтвердження доставки квитанції читачу `receiptAck [≤ 5 с]` vs таймаут `5 с без відповіді`.
- **Паралельні гілки (`<<fork>>` / `<<join>>`):**
  1. `ReadFork` → `FetchingReaderWithPlan` || `FetchingBookCopy` → `ReadJoin` (відповідає `par` у `SC-01`, `SC-02`, `SC-05` Завдання 3).
  2. `PostCommitFork` → (`SendingLibrarianConfirmation` → `LibrarianConfirmed`) || (`SendingReaderReceipt` → `ReceiptDelivered` / `ReceiptDeferred`) → `PostCommitJoin`.

## 2. Обґрунтування вибору нотації

Обрано **машину станів (Mermaid `stateDiagram-v2`)** — рівно одну декларативну нотацію без змішування елементів BPMN або Activity:

1. **Нативний рендер і текстова прозорість у Git:** `stateDiagram-v2` рендериться напряму в GitHub Markdown і VS Code, а дифи в Pull Request залишаються читабельними.
2. **Точне відображення життєвого циклу запиту видачі та паралельності:** нотація нативно підтримує `<<choice>>`, `<<fork>>` і `<<join>>`, що дозволяє без спрощень передати обидві паралельні ділянки процесу (читання та пост-коміт сповіщення).
3. **Коректна робота з повідомленнями та ролями без swimlanes:** у `stateDiagram-v2` відсутні доріжки (swimlanes — це елемент Activity/BPMN), тому участь трьох ролей (`Бібліотекар`, `LibraFlow`, `Читач`) змодельована строго через події-повідомлення на переходах (`recv ...`, `send ...`, `timeout ...`), без порушення правила єдиної нотації.

Детальне порівняння з PlantUML Activity та BPMN 2.0 зафіксовано в [`adr/0001-state-machine-and-async-receipt-timeout.md`](adr/0001-state-machine-and-async-receipt-timeout.md).

## 3. Модель процесу (`Mermaid stateDiagram-v2` — код і нативний рендер)

```mermaid
stateDiagram-v2
    [*] --> RequestReceived : recv submitLoanRequest(readerId, inventoryCode, branchId) [від Бібліотекаря]

    state ReadFork <<fork>>
    state ReadJoin <<join>>
    state ReaderEligibilityChoice <<choice>>
    state CopyAvailabilityChoice <<choice>>
    state TxOutcomeChoice <<choice>>
    state ReservationChoice <<choice>>
    state PostCommitFork <<fork>>
    state ReceiptAckChoice <<choice>>
    state PostCommitJoin <<join>>

    RequestReceived --> ReadFork

    ReadFork --> FetchingReaderWithPlan : ReaderRepository.findWithPlan()
    ReadFork --> FetchingBookCopy : BookCopyRepository.findByCode()
    FetchingReaderWithPlan --> ReadJoin : readerWithPlan
    FetchingBookCopy --> ReadJoin : bookCopy

    ReadJoin --> CheckingReaderLoans : LoanRepository.findActiveOrUnpaidByReader()
    CheckingReaderLoans --> ReaderEligibilityChoice : перевірка статусу, пені, ліміту

    ReaderEligibilityChoice --> SendingRejection : [membership_status != active] / MEMBERSHIP_INACTIVE
    ReaderEligibilityChoice --> SendingRejection : [overdue або fine_status == unpaid] / OVERDUE_OR_UNPAID_FINE
    ReaderEligibilityChoice --> SendingRejection : [activeLoans >= max_active_loans] / LOAN_LIMIT_EXCEEDED
    ReaderEligibilityChoice --> CheckingCopyAndReservations : [читач допущений]

    CheckingCopyAndReservations --> CopyAvailabilityChoice : перевірка статусу та чужих бронювань у філії

    CopyAvailabilityChoice --> SendingRejection : [bookCopy.status != available] / COPY_UNAVAILABLE
    CopyAvailabilityChoice --> SendingRejection : [availableInBranch <= reservedForOthers] / COPY_RESERVED_BY_OTHER
    CopyAvailabilityChoice --> CalculatingDueDate : [примірник доступний]

    CalculatingDueDate --> TxStarted : DB.begin() + updateStatusIfAvailable()
    TxStarted --> TxOutcomeChoice

    TxOutcomeChoice --> TxRolledBack : [statusUpdated == false] / DB.rollback()
    TxRolledBack --> SendingRejection : COPY_ALREADY_LOANED

    TxOutcomeChoice --> CreatingLoan : [statusUpdated == true] / LoanRepository.createLoan()
    CreatingLoan --> ReservationChoice : перевірка готової броні читача (UC-06)

    ReservationChoice --> FulfillingReservation : [ready_for_pickup && expiresAt > now] / markFulfilled()
    ReservationChoice --> LoanCommitted : [готової броні немає] / DB.commit()
    FulfillingReservation --> LoanCommitted : DB.commit()

    LoanCommitted --> PostCommitFork

    PostCommitFork --> SendingLibrarianConfirmation : send showLoanConfirmation(loanId, dueDate) [→ Бібліотекар]
    SendingLibrarianConfirmation --> LibrarianConfirmed : продовження без очікування відповіді

    PostCommitFork --> SendingReaderReceipt : send sendLoanReceipt(loanId, dueDate) [→ Читач]
    SendingReaderReceipt --> ReceiptAckChoice : очікування підтвердження доставки (до 5 с)
    ReceiptAckChoice --> ReceiptDelivered : recv receiptAck [≤ 5 с]
    ReceiptAckChoice --> ReceiptDeferred : timeout [5 с без відповіді] / постановка в чергу повтору

    LibrarianConfirmed --> PostCommitJoin
    ReceiptDelivered --> PostCommitJoin
    ReceiptDeferred --> PostCommitJoin

    PostCommitJoin --> Completed
    Completed --> [*]

    SendingRejection --> RejectionSent : send showRejection(reasonCode, details) [→ Бібліотекар]
    RejectionSent --> [*]
```

## 4. Аудит моделі процесу

### 4.1. Перевірка повноти переходів, досяжності та `fork` / `join`
- **Досяжність і відсутність тупиків:** усі 16 станів досяжні з початкового `[*]`, жоден не є «мертвим», і кожен шлях гарантовано завершується в термінальному `[*]` через `Completed` або `RejectionSent`.
- **Повнота умов (`<<choice>>`):** усі 5 точок вибору мають взаємовиключні й вичерпні переходи (кожна булева або статусна перевірка має як позитивну, так і негативну гілку).
- **Коректність `fork` / `join`:**
  - `ReadFork` має 2 гілки (`FetchingReaderWithPlan`, `FetchingBookCopy`), обидві безумовно сходяться в `ReadJoin`.
  - `PostCommitFork` має 2 гілки: гілка підтвердження бібліотекарю (`LibrarianConfirmed`) і гілка квитанції читачу, де обидва результати `ReceiptAckChoice` (`ReceiptDelivered` і `ReceiptDeferred`) сходяться в `PostCommitJoin`. Незакритих паралельних гілок немає.

### 4.2. Розбір кожного повідомлення

| № | Повідомлення | Відправник | Отримувач | Очікувана відповідь | Поведінка процесу за відсутності відповіді |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | `submitLoanRequest(readerId, inventoryCode, branchId)` | `Бібліотекар` | `LibraFlow` | Синхронний результат (`showLoanConfirmation` або `showRejection`) | Вхідна подія-тригер; процес не запускається без отримання запиту. |
| **2** | `showRejection(reasonCode, details)` | `LibraFlow` | `Бібліотекар` | Не вимагається | Fire-and-forget: процес не чекає відповіді, переходить у `RejectionSent` і завершується (`[*]`). |
| **3** | `showLoanConfirmation(loanId, dueDate)` | `LibraFlow` | `Бібліотекар` | Не вимагається | Fire-and-forget: одразу після відправлення в UI гілка переходить у `LibrarianConfirmed` і входить у `PostCommitJoin`. |
| **4** | `sendLoanReceipt(loanId, dueDate)` | `LibraFlow` | `Читач` | `receiptAck` протягом `≤ 5 с` | **Таймаут `5 с без відповіді`:** видача **не відкочується** (бо `DB.commit()` уже відбувся); процес переходить у `ReceiptDeferred` (фіксує відкладене доставлення), входить у `PostCommitJoin` і завершується успішно (`Completed`). |

### 4.3. Звірка з UC (Завдання 2) і Sequence-діаграмами (Завдання 3) та Топ-3 розходження

| № | Розходження між Завданням 4 та Завданнями 2–3 | Вплив | Як усунути |
| :-: | :--- | :--- | :--- |
| **1** | **Повідомлення `sendLoanReceipt` і роль `Читач` після `commit()` відсутні в Завданнях 2–3:** у Завданні 2 сповіщення були в `Out of Scope`, а в Sequence-діаграмах Завдання 3 немає взаємодії з читачем після `DB.commit()`. | Невідповідність між переліком повідомлень у `task4` та `task2`/`task3`. | Або перенести доставку квитанції з `Out of Scope` у `task2/spec.md` (`FR-10`, таймаут 5 с у `NFR-08`) та додати `par`-блок у `SC-01`/`SC-02` Завдання 3, або зафіксувати `sendLoanReceipt` як розширення процесу v1.2. |
| **2** | **Паралельне читання `ReadFork` виконується завжди, тоді як у `SC-03` і `SC-04` (Завдання 3) застосовано fail-fast без звернення до `BookCopyRepository`:** у машині станів `FetchingBookCopy` запускається паралельно з `FetchingReaderWithPlan` ще до перевірки статусу читача. | У разі відмови за статусом читача робиться один зайвий `SELECT` до `BookCopyRepository`, хоча латентність залишається мінімальною завдяки паралельності. | Зафіксувати в `task3/spec.md` єдиний `par`-патерн на старті для всіх сценаріїв `UC-03`, або винести `ReadFork` після перевірки `Reader.membership_status == active`. |
| **3** | **Стан `ReceiptDeferred` потребує зберігання відкладених квитанцій, але в ER-моделі `v1.1` (Завдання 1) немає сутності `NotificationOutbox` / `PendingReceipt`:** при таймауті 5 с системі потрібно десь фіксувати чергу повторного надсилання. | Без таблиці/черги відкладеної доставки квитанція загубиться при перезапуску сервісу. | У наступній ітерації ER-моделі (`v1.2`) додати інфраструктурну чергу `PendingReceipt` (або явно зафіксувати її поза доменною ER-моделлю як елемент інфраструктури обміну повідомленнями). |
