# 💰 Paycheck Planner

**A personal budgeting application that helps you plan around your paychecks, manage bills, and forecast your finances.**

Paycheck Planner is a Python-based budgeting tool built with Streamlit. It helps users understand how their income can cover upcoming expenses by organizing paychecks, tracking additional income, and automatically allocating money toward bills.

The goal is simple: make it easier to see where your money is going, plan ahead, and avoid being caught off guard by upcoming expenses.

---

## ✨ Features

### 📊 Financial Dashboard
- View an overview of your financial forecast.
- Monitor upcoming income and expenses.
- See bill funding progress.
- Visualize income and expenses with interactive charts.
- Identify bills that may not be fully funded.

### 💵 Paycheck Management
- Configure regular paycheck amounts.
- Support multiple paycheck frequencies:
  - Weekly
  - Biweekly
  - Twice monthly
  - Monthly
  - Custom intervals
- Generate future paycheck dates automatically.

### ➕ Additional Income
- Add income outside regular paychecks.
- Track bonuses, overtime, extra payments, and other income.
- Assign dates to additional income.
- Distinguish expected income from confirmed income.
- Include additional income in financial forecasts and bill allocations.

### 🧾 Bill Management
- Create and manage recurring bills.
- Support monthly, quarterly, yearly, custom, and one-time expenses.
- Track bill due dates and payment status.
- Monitor how much money has been allocated toward each bill.

### ⚙️ Automatic Allocation Engine
- Automatically distribute available income toward upcoming bills.
- Split larger expenses across multiple eligible paychecks.
- Preserve leftover paycheck money as reserved funds.
- Prevent allocations from exceeding available income.
- Identify underfunded bills.

### ✏️ Manual Allocations
- Adjust automatic allocation suggestions.
- Choose which income sources fund specific bills.
- Save allocation overrides.
- Validate manual allocations to prevent over-allocation.

### 📅 Financial Forecasting
- Generate a rolling 365-day financial forecast.
- Combine regular paychecks and additional income.
- Project upcoming bills and expenses.
- Track reserved funds and remaining unallocated income.
- Identify potential funding shortfalls before bills are due.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Interactive user interface |
| SQLite | Local database and data persistence |
| Pandas | Data processing |
| Plotly | Interactive charts and visualizations |
| Pytest | Automated testing |

---

## 🖥️ Application Preview

### 📊 Financial Dashboard

View projected income, scheduled bills, paycheck information, and financial progress in one place.

![Paycheck Planner Dashboard](screenshots/dashboard.png)

### 💵 Paycheck Setup

Configure regular paycheck amounts, payment frequency, and scheduling information.

![Paycheck Setup](screenshots/paycheck_setup.png)

### ➕ Additional Income

Manage bonuses, overtime, and other income outside your regular paycheck schedule.

![Additional Income](screenshots/additional_income.png)

### 🧾 Bill Management

Organize recurring and one-time expenses, track due dates, and manage payment status.

![Bill Management](screenshots/bills.png)

### ⚙️ Manual Allocations

Review and customize how available income is allocated toward upcoming bills.

![Manual Allocations](screenshots/manual_allocations.png)

---

## 📁 Project Structure

```text
PaycheckPlanner/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── screenshots/
│   ├── dashboard.png
│   ├── paycheck_setup.png
│   ├── additional_income.png
│   ├── bills.png
│   └── manual_allocations.png
│
├── core/
│   ├── allocation_engine.py
│   ├── paycheck_scheduler.py
│   ├── bill_manager.py
│   └── forecast_engine.py
│
├── database/
│   ├── db.py
│   ├── models.py
│   └── repository.py
│
├── tests/
│   ├── test_allocation_overrides.py
│   ├── test_allocations.py
│   ├── test_bills.py
│   ├── test_database.py
│   ├── test_database_operations.py
│   ├── test_forecast.py
│   ├── test_manual_allocations.py
│   ├── test_paychecks.py
│   └── test_repository.py
│
└── utils/
    ├── currency.py
    └── dates.py
```

---

## 🚀 Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/IanCorey99/PaycheckPlanner.git
```

Navigate into the project directory:

```bash
cd PaycheckPlanner
```

### 2. Create a virtual environment

**Windows:**

```powershell
py -m venv .venv
```

**macOS:**

```bash
python3 -m venv .venv
```

### 3. Activate the virtual environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS:**

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Run the application

```bash
streamlit run app.py
```

Streamlit will provide a local URL where you can open Paycheck Planner in your browser.

---

## 🧪 Running Tests

Paycheck Planner includes an automated test suite using Pytest.

To run the tests:

```bash
python -m pytest -q
```

**Development test results: 64 tests passed.**

The tests cover:

- Paycheck scheduling
- Bill management
- Automatic allocations
- Manual allocation overrides
- Financial forecasting
- Database operations
- Repository functionality

---

## 🔒 Privacy and Data Storage

Paycheck Planner is designed to keep personal financial information local.

- Financial data is stored in a local SQLite database.
- The database is stored outside the project directory.
- Local database files are excluded from Git through `.gitignore`.
- No bank account connection is required.
- Personal financial information is not intentionally uploaded to the GitHub repository.

**Important:** SQLite databases are not encrypted by default. Users should protect access to their computer and local application data.

---

## 🧠 Project Goals and Learning Outcomes

This project was developed to combine practical financial planning with real-world software development concepts.

Key development areas include:

- Modular Python development.
- Database design and CRUD operations.
- Financial forecasting and date calculations.
- Allocation algorithms and business logic.
- Data validation and error handling.
- Automated testing with Pytest.
- Interactive application development with Streamlit.
- Git version control and GitHub project management.

The project is designed to be continuously improved as new features and refinements are developed.

---

## 🔮 Future Improvements

Potential future enhancements include:

- Improved dashboard visualizations.
- More detailed financial reports.
- Exportable forecast reports.
- Enhanced recurring expense management.
- Additional customization options.
- Improved application packaging for desktop use.

---

## 👨‍💻 Developer

**Ian Corey**

Associate's Degree in Computer Science

GitHub: [@IanCorey99](https://github.com/IanCorey99)

**Project Repository:** [PaycheckPlanner](https://github.com/IanCorey99/PaycheckPlanner)

---

*Paycheck Planner is a personal budgeting and forecasting tool. It is not a bank, accounting service, or financial advisory service.*