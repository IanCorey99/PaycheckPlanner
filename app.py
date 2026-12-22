
import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date
from decimal import Decimal

from database.repository import Repository
from core.forecast_engine import build_forecast
from core.paycheck_scheduler import PaySchedule
from core.allocation_engine import income_reference


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Paycheck Planner",
    page_icon="💰",
    layout="wide"
)


# --------------------------------------------------
# CUSTOM APP THEME
# --------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background-color: #f4f7fb;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }

    h1 {
        color: #172b4d;
        font-weight: 750;
        letter-spacing: -1px;
    }

    h2, h3 {
        color: #203b5c;
        font-weight: 650;
    }

    [data-testid="stSidebar"] {
        background-color: #172b4d;
    }

    [data-testid="stSidebar"] * {
        color: #f4f7fb;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        color: #f4f7fb;
    }

    [data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e1e8f0;
        padding: 18px 20px;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(23, 43, 77, 0.04);
    }

    [data-testid="stMetricLabel"] {
        color: #64748b;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #172b4d;
        font-weight: 750;
    }

    [data-testid="stExpander"] {
        background-color: #ffffff;
        border: 1px solid #e1e8f0;
        border-radius: 10px;
    }

    [data-testid="stForm"] {
        background-color: #ffffff;
        border: 1px solid #e1e8f0;
        padding: 22px;
        border-radius: 12px;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s ease;
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        border-color: #0d9488;
        color: #0d9488;
    }

    hr {
        border-color: #dce5ef;
    }

    [data-baseweb="input"],
    [data-baseweb="select"] {
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


st.title("💰 Paycheck Planner")
st.caption(
    "Plan your paychecks, organize your bills, "
    "and see where your money is going."
)

repository = Repository()


# --------------------------------------------------
# LOAD SAVED DATA
# --------------------------------------------------

forecast_inputs = repository.load_forecast_inputs()

pay_schedule = forecast_inputs["pay_schedule"]
additional_incomes = forecast_inputs["additional_incomes"]
bill_definitions = forecast_inputs["bill_definitions"]
allocation_overrides = forecast_inputs["allocation_overrides"]


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def format_money(amount):
    """Format a number as US currency."""
    return f"${Decimal(str(amount)):,.2f}"


def make_forecast():
    """Build the current 365-day forecast."""

    if pay_schedule is None:
        return None

    return build_forecast(
        pay_schedule=pay_schedule,
        additional_incomes=additional_incomes,
        bill_definitions=bill_definitions,
        forecast_start=date.today(),
        forecast_days=365,
        include_expected=True,
        allocation_overrides=allocation_overrides
    )


def override_due_date(override):
    """Normalize an override due date to a date object."""

    value = override["bill_due_date"]

    if isinstance(value, str):
        return date.fromisoformat(value)

    return value


def override_income_category(income):
    """Convert income types into override categories."""

    return (
        "paycheck"
        if income.income_type == "paycheck"
        else "additional"
    )


def get_months(start_date, count=6):
    """Return consecutive calendar months."""

    months = []
    year = start_date.year
    month = start_date.month

    for _ in range(count):
        months.append(date(year, month, 1))

        month += 1

        if month > 12:
            month = 1
            year += 1

    return months


def same_month(first_date, second_date):
    """Check whether two dates belong to the same month."""

    return (
        first_date.year == second_date.year
        and first_date.month == second_date.month
    )


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a page",
    [
        "Dashboard",
        "Paycheck Setup",
        "Additional Income",
        "Bills",
        "Manual Allocations"
    ]
)


# --------------------------------------------------
# PAYCHECK SETUP
# --------------------------------------------------

if page == "Paycheck Setup":

    st.header("Paycheck Setup")

    st.write(
        "Enter your regular take-home paycheck information."
    )

    frequencies = [
        "weekly",
        "biweekly",
        "twice_monthly",
        "monthly",
        "custom"
    ]

    with st.form("paycheck_form"):

        amount = st.number_input(
            "Take-home paycheck amount ($)",
            min_value=0.01,
            value=(
                float(pay_schedule.amount)
                if pay_schedule else 1500.00
            ),
            step=50.00
        )

        frequency = st.selectbox(
            "Pay frequency",
            frequencies,
            index=(
                frequencies.index(pay_schedule.frequency)
                if pay_schedule else 1
            )
        )

        start_date = st.date_input(
            "Next paycheck date",
            value=(
                pay_schedule.start_date
                if pay_schedule else date.today()
            )
        )

        second_pay_day = None
        custom_interval = None

        if frequency == "twice_monthly":

            second_pay_day = st.number_input(
                "Second monthly payday",
                min_value=1,
                max_value=31,
                value=15
            )

        if frequency == "custom":

            custom_interval = st.number_input(
                "Days between paychecks",
                min_value=1,
                max_value=365,
                value=14
            )

        submitted = st.form_submit_button(
            "Save Paycheck Schedule"
        )

        if submitted:

            schedule = PaySchedule(
                amount=Decimal(str(amount)),
                start_date=start_date,
                frequency=frequency,
                second_pay_day=second_pay_day,
                custom_interval=custom_interval
            )

            repository.save_pay_schedule(schedule)

            st.success("Paycheck schedule saved!")
            st.rerun()


# --------------------------------------------------
# ADDITIONAL INCOME
# --------------------------------------------------

elif page == "Additional Income":

    st.header("Additional Income")

    st.write(
        "Record bonuses, overtime, tax refunds, gifts, "
        "reimbursements, and other income."
    )

    with st.form("income_form"):

        description = st.text_input(
            "Income description"
        )

        amount = st.number_input(
            "Amount ($)",
            min_value=0.01,
            value=100.00,
            step=25.00
        )

        income_date = st.date_input(
            "Expected payment date",
            value=date.today()
        )

        income_type = st.selectbox(
            "Income type",
            [
                "bonus",
                "overtime",
                "extra_payment",
                "tax_refund",
                "gift",
                "reimbursement",
                "other"
            ]
        )

        status = st.selectbox(
            "Payment status",
            ["expected", "confirmed"]
        )

        submitted = st.form_submit_button(
            "Add Income"
        )

        if submitted:

            if not description.strip():

                st.error("Please enter a description.")

            else:

                repository.add_additional_income(
                    description=description.strip(),
                    amount=Decimal(str(amount)),
                    income_date=income_date,
                    income_type=income_type,
                    status=status
                )

                st.success("Additional income saved!")
                st.rerun()

    st.divider()

    st.subheader("Saved Additional Income")

    if additional_incomes:

        for income in additional_incomes:

            with st.container(border=True):

                col1, col2, col3, col4 = st.columns(
                    [2, 1, 2, 1]
                )

                col1.write(f"**{income.description}**")
                col2.write(format_money(income.amount))

                col3.write(
                    f"{income.income_date} · "
                    f"{income.status.title()}"
                )

                col4.write("")

                st.caption(
                    f"Income type: {income.income_type}"
                )

                confirmation_key = (
                    f"confirm_delete_income_{income.id}"
                )

                if not st.session_state.get(
                    confirmation_key, False
                ):

                    if st.button(
                        "Delete",
                        key=f"delete_income_{income.id}",
                        type="secondary"
                    ):

                        st.session_state[confirmation_key] = True
                        st.rerun()

                else:

                    st.warning(
                        f"Are you sure you want to delete "
                        f"'{income.description}'?"
                    )

                    st.caption(
                        "This will also remove manual allocations "
                        "that reference this additional income."
                    )

                    confirm_col, cancel_col = st.columns(2)

                    if confirm_col.button(
                        "Confirm Delete",
                        key=f"confirm_income_{income.id}",
                        type="primary"
                    ):

                        deleted = repository.delete_additional_income(
                            income.id
                        )

                        st.session_state.pop(
                            confirmation_key,
                            None
                        )

                        if deleted:
                            st.success("Additional income deleted!")
                        else:
                            st.error(
                                "This income entry could not be found."
                            )

                        st.rerun()

                    if cancel_col.button(
                        "Cancel",
                        key=f"cancel_income_{income.id}"
                    ):

                        st.session_state.pop(
                            confirmation_key,
                            None
                        )

                        st.rerun()

    else:

        st.info("No additional income has been added yet.")


# --------------------------------------------------
# BILLS
# --------------------------------------------------

elif page == "Bills":

    st.header("Bills and Expenses")

    st.write(
        "Add recurring bills and one-time expenses."
    )

    with st.form("bill_form"):

        name = st.text_input("Bill name")

        amount = st.number_input(
            "Bill amount ($)",
            min_value=0.01,
            value=100.00,
            step=25.00
        )

        first_due_date = st.date_input(
            "First due date",
            value=date.today()
        )

        recurrence = st.selectbox(
            "Recurrence",
            [
                "monthly",
                "quarterly",
                "yearly",
                "one_time",
                "custom"
            ]
        )

        interval_months = 1

        if recurrence == "custom":

            interval_months = st.number_input(
                "Months between bills",
                min_value=1,
                max_value=120,
                value=2
            )

        submitted = st.form_submit_button(
            "Add Bill"
        )

        if submitted:

            if not name.strip():

                st.error("Please enter a bill name.")

            else:

                repository.add_bill(
                    name=name.strip(),
                    amount=Decimal(str(amount)),
                    first_due_date=first_due_date,
                    recurrence=recurrence,
                    interval_months=interval_months
                )

                st.success("Bill saved!")
                st.rerun()

    st.divider()

    st.subheader("Saved Bills")

    if bill_definitions:

        for bill in bill_definitions:

            with st.container(border=True):

                col1, col2, col3, col4 = st.columns(
                    [2, 1, 2, 1]
                )

                col1.write(f"**{bill.name}**")
                col2.write(format_money(bill.amount))

                col3.write(
                    f"First due: {bill.first_due_date}"
                )

                col4.write("")

                st.caption(
                    f"Recurrence: {bill.recurrence}"
                )

                confirmation_key = (
                    f"confirm_delete_bill_{bill.id}"
                )

                if not st.session_state.get(
                    confirmation_key, False
                ):

                    if st.button(
                        "Delete",
                        key=f"delete_bill_{bill.id}",
                        type="secondary"
                    ):

                        st.session_state[confirmation_key] = True
                        st.rerun()

                else:

                    st.warning(
                        f"Are you sure you want to delete "
                        f"'{bill.name}'?"
                    )

                    st.caption(
                        "Deleting this bill also removes its "
                        "saved payment history and manual allocations."
                    )

                    confirm_col, cancel_col = st.columns(2)

                    if confirm_col.button(
                        "Confirm Delete",
                        key=f"confirm_bill_{bill.id}",
                        type="primary"
                    ):

                        deleted = repository.delete_bill(
                            bill.id
                        )

                        st.session_state.pop(
                            confirmation_key,
                            None
                        )

                        if deleted:
                            st.success("Bill deleted!")
                        else:
                            st.error(
                                "This bill could not be found."
                            )

                        st.rerun()

                    if cancel_col.button(
                        "Cancel",
                        key=f"cancel_bill_{bill.id}"
                    ):

                        st.session_state.pop(
                            confirmation_key,
                            None
                        )

                        st.rerun()

    else:

        st.info("No bills have been added yet.")


# --------------------------------------------------
# MANUAL ALLOCATIONS
# --------------------------------------------------

elif page == "Manual Allocations":

    st.header("Manual Bill Allocations")

    st.write(
        "Choose which paycheck or additional income should "
        "fund a particular bill."
    )

    st.info(
        "A manual allocation replaces automatic allocation "
        "for that bill occurrence. If you want to split a bill "
        "between multiple income sources, add each contribution "
        "until the total reaches the bill amount."
    )

    if pay_schedule is None:

        st.warning(
            "Set up your regular paycheck schedule before "
            "creating manual allocations."
        )

    elif not bill_definitions:

        st.info("Add at least one bill before creating allocations.")

    else:

        try:

            forecast = make_forecast()

            unpaid_occurrences = [
                occurrence
                for occurrence in forecast.bill_occurrences
                if occurrence.status == "unpaid"
            ]

            if not unpaid_occurrences:

                st.info(
                    "There are no unpaid bill occurrences in "
                    "the current 365-day forecast."
                )

            else:

                occurrence_lookup = {
                    occurrence.id: occurrence
                    for occurrence in unpaid_occurrences
                }

                def occurrence_label(occurrence_id):

                    occurrence = occurrence_lookup[occurrence_id]

                    return (
                        f"{occurrence.name} — "
                        f"{occurrence.due_date} — "
                        f"{format_money(occurrence.amount)}"
                    )

                st.subheader("1. Choose a bill")

                selected_occurrence_id = st.selectbox(
                    "Bill occurrence",
                    options=list(occurrence_lookup.keys()),
                    format_func=occurrence_label
                )

                selected_occurrence = occurrence_lookup[
                    selected_occurrence_id
                ]

                selected_bill_result = next(
                    (
                        result
                        for result in forecast.allocation_plan.bills
                        if result.bill_id == selected_occurrence_id
                    ),
                    None
                )

                st.write(
                    f"**Bill amount:** "
                    f"{format_money(selected_occurrence.amount)}"
                )

                st.write(
                    f"**Due date:** {selected_occurrence.due_date}"
                )

                # Find saved overrides for this bill occurrence.

                current_overrides = [
                    override
                    for override in allocation_overrides
                    if (
                        override["bill_id"]
                        == selected_occurrence.source_bill_id
                        and override_due_date(override)
                        == selected_occurrence.due_date
                    )
                ]

                current_override_total = sum(
                    (
                        Decimal(str(override["amount"]))
                        for override in current_overrides
                    ),
                    Decimal("0.00")
                )

                st.divider()
                st.subheader("2. Choose an income source")

                eligible_incomes = [
                    income
                    for income in forecast.incomes
                    if (
                        income.income_date
                        <= selected_occurrence.due_date
                        and income.status in ("expected", "confirmed")
                    )
                ]

                if not eligible_incomes:

                    st.warning(
                        "There is no eligible income dated on or before "
                        "this bill's due date."
                    )

                else:

                    income_lookup = {
                        income.id: income
                        for income in eligible_incomes
                    }

                    def income_label(income_id):

                        income = income_lookup[income_id]

                        source_name = (
                            "Regular paycheck"
                            if income.income_type == "paycheck"
                            else (
                                f"Additional income "
                                f"({income.income_type})"
                            )
                        )

                        return (
                            f"{income.income_date} · "
                            f"{income.description} · "
                            f"{source_name} · "
                            f"{format_money(income.amount)} · "
                            f"{income.status}"
                        )

                    selected_income_id = st.selectbox(
                        "Income source",
                        options=list(income_lookup.keys()),
                        format_func=income_label
                    )

                    selected_income = income_lookup[
                        selected_income_id
                    ]

                    selected_reference = income_reference(
                        selected_income
                    )

                    selected_category = override_income_category(
                        selected_income
                    )

                    # Calculate how much of this income is already
                    # assigned to other bills.

                    used_by_income = Decimal("0.00")

                    for bill_result in forecast.allocation_plan.bills:

                        if bill_result.bill_id == selected_occurrence_id:
                            continue

                        for allocation in bill_result.allocations:

                            if allocation.income_id == selected_income_id:

                                used_by_income += Decimal(
                                    str(allocation.amount)
                                )

                    available_for_this_bill = (
                        Decimal(str(selected_income.amount))
                        - used_by_income
                    )

                    if available_for_this_bill < Decimal("0.00"):
                        available_for_this_bill = Decimal("0.00")

                    # Find any existing override for this income source.

                    existing_source_amount = Decimal("0.00")

                    for override in current_overrides:

                        if (
                            override["income_reference"]
                            == selected_reference
                            and override["income_type"]
                            == selected_category
                        ):

                            existing_source_amount += Decimal(
                                str(override["amount"])
                            )

                    other_manual_amounts = (
                        current_override_total
                        - existing_source_amount
                    )

                    max_bill_contribution = (
                        Decimal(str(selected_occurrence.amount))
                        - other_manual_amounts
                    )

                    max_allowed = min(
                        available_for_this_bill,
                        max_bill_contribution
                    )

                    if max_allowed < Decimal("0.00"):
                        max_allowed = Decimal("0.00")

                    st.write(
                        f"**Available from this income for this bill:** "
                        f"{format_money(max_allowed)}"
                    )

                    if max_allowed <= Decimal("0.00"):

                        st.warning(
                            "This income source has no available amount "
                            "left for this bill. Choose another source or "
                            "review allocations to other bills."
                        )

                    else:

                        default_amount = min(
                            existing_source_amount
                            if existing_source_amount > Decimal("0.00")
                            else min(
                                Decimal("100.00"),
                                max_allowed
                            ),
                            max_allowed
                        )

                        with st.form("manual_allocation_form"):

                            allocation_amount = st.number_input(
                                "Amount to reserve ($)",
                                min_value=0.01,
                                max_value=float(max_allowed),
                                value=float(default_amount),
                                step=10.00
                            )

                            save_allocation = st.form_submit_button(
                                "Save Manual Allocation"
                            )

                        if save_allocation:

                            amount_decimal = Decimal(
                                str(allocation_amount)
                            ).quantize(Decimal("0.01"))

                            new_total = (
                                other_manual_amounts
                                + amount_decimal
                            )

                            if amount_decimal <= Decimal("0.00"):

                                st.error(
                                    "Allocation amount must be greater than zero."
                                )

                            elif amount_decimal > max_allowed:

                                st.error(
                                    "That amount exceeds the available "
                                    "income for this bill."
                                )

                            elif new_total > Decimal(
                                str(selected_occurrence.amount)
                            ):

                                st.error(
                                    "Manual allocations cannot exceed "
                                    "the bill amount."
                                )

                            else:

                                repository.save_allocation_override(
                                    bill_id=selected_occurrence.source_bill_id,
                                    bill_due_date=selected_occurrence.due_date,
                                    income_type=selected_category,
                                    income_reference=selected_reference,
                                    amount=amount_decimal
                                )

                                st.success(
                                    "Manual allocation saved!"
                                )

                                st.rerun()

                st.divider()
                st.subheader("3. Current manual allocations")

                if current_overrides:

                    for index, override in enumerate(current_overrides):

                        category_label = (
                            "Regular paycheck"
                            if override["income_type"] == "paycheck"
                            else "Additional income"
                        )

                        col1, col2 = st.columns([4, 1])

                        col1.write(
                            f"**{category_label}** "
                            f"({override['income_reference']})"
                        )

                        col1.caption(
                            f"Allocated: "
                            f"{format_money(override['amount'])}"
                        )

                        if col2.button(
                            "Remove",
                            key=(
                                f"remove_override_"
                                f"{selected_occurrence.source_bill_id}_"
                                f"{selected_occurrence.due_date}_"
                                f"{index}"
                            )
                        ):

                            repository.delete_allocation_override(
                                bill_id=selected_occurrence.source_bill_id,
                                bill_due_date=selected_occurrence.due_date,
                                income_type=override["income_type"],
                                income_reference=override["income_reference"]
                            )

                            st.success("Manual allocation removed!")
                            st.rerun()

                    st.write(
                        f"**Manually assigned total:** "
                        f"{format_money(current_override_total)}"
                    )

                    remaining_manual_amount = (
                        Decimal(str(selected_occurrence.amount))
                        - current_override_total
                    )

                    st.write(
                        f"**Still to assign manually:** "
                        f"{format_money(max(remaining_manual_amount, Decimal('0.00')))}"
                    )

                else:

                    st.caption(
                        "No manual allocations have been saved for "
                        "this bill occurrence. Automatic allocation "
                        "is currently being used."
                    )

                if selected_bill_result is not None:

                    st.divider()
                    st.subheader("Current forecast result")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Allocated",
                        format_money(selected_bill_result.allocated)
                    )

                    col2.metric(
                        "Bill amount",
                        format_money(selected_bill_result.bill_amount)
                    )

                    col3.metric(
                        "Remaining",
                        format_money(selected_bill_result.shortfall)
                    )

        except Exception as error:

            st.error(
                "Unable to load the manual allocation screen."
            )

            st.exception(error)


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

elif page == "Dashboard":

    st.header("Financial Dashboard")

    st.caption(
        "Your upcoming income, bills, and funding progress "
        "in one place."
    )

    if pay_schedule is None:

        st.warning(
            "You haven't set up your paycheck schedule yet."
        )

        st.info(
            "Visit Paycheck Setup to enter your regular "
            "take-home paycheck information."
        )

    else:

        try:

            forecast = make_forecast()
            today = date.today()

            # ------------------------------------------
            # MONTHLY OVERVIEW
            # ------------------------------------------

            st.subheader("Monthly Overview")

            months = get_months(today, 12)

            selected_month = st.selectbox(
                "Select a month",
                options=months,
                format_func=lambda value: value.strftime(
                    "%B %Y"
                )
            )

            monthly_income = sum(
                (
                    income.amount
                    for income in forecast.incomes
                    if same_month(
                        income.income_date,
                        selected_month
                    )
                ),
                Decimal("0.00")
            )

            monthly_bills = sum(
                (
                    bill.amount
                    for bill in forecast.bill_occurrences
                    if same_month(
                        bill.due_date,
                        selected_month
                    )
                ),
                Decimal("0.00")
            )

            monthly_unpaid = sum(
                (
                    bill.amount
                    for bill in forecast.bill_occurrences
                    if (
                        same_month(
                            bill.due_date,
                            selected_month
                        )
                        and bill.status == "unpaid"
                    )
                ),
                Decimal("0.00")
            )

            monthly_difference = (
                monthly_income - monthly_bills
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Projected Income",
                format_money(monthly_income)
            )

            col2.metric(
                "Scheduled Bills",
                format_money(monthly_bills)
            )

            col3.metric(
                "Income After Bills",
                format_money(monthly_difference),
                help=(
                    "Projected income minus scheduled bills. "
                    "This is not your actual bank balance."
                )
            )

            st.caption(
                f"Unpaid bills scheduled for this month: "
                f"{format_money(monthly_unpaid)}"
            )

            st.divider()

            # ------------------------------------------
            # PAYCHECK SUMMARY
            # ------------------------------------------

            st.subheader("Your Paycheck")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Regular Paycheck",
                format_money(pay_schedule.amount)
            )

            col2.metric(
                "Pay Frequency",
                pay_schedule.frequency.replace(
                    "_", " "
                ).title()
            )

            col3.metric(
                "Additional Income Sources",
                len(additional_incomes)
            )

            st.divider()

            # ------------------------------------------
            # SIX-MONTH INCOME VS. BILLS CHART
            # ------------------------------------------

            st.subheader("Income vs. Expenses")

            chart_months = get_months(today, 6)

            chart_data = []

            for month_start in chart_months:

                month_income = sum(
                    (
                        income.amount
                        for income in forecast.incomes
                        if same_month(
                            income.income_date,
                            month_start
                        )
                    ),
                    Decimal("0.00")
                )

                month_bills = sum(
                    (
                        bill.amount
                        for bill in forecast.bill_occurrences
                        if same_month(
                            bill.due_date,
                            month_start
                        )
                    ),
                    Decimal("0.00")
                )

                chart_data.append({
                    "Month": month_start.strftime("%b %Y"),
                    "Income": float(month_income),
                    "Bills": float(month_bills)
                })

            chart_df = pd.DataFrame(chart_data)

            chart_df = chart_df.melt(
                id_vars="Month",
                value_vars=["Income", "Bills"],
                var_name="Category",
                value_name="Amount"
            )

            figure = px.bar(
                chart_df,
                x="Month",
                y="Amount",
                color="Category",
                barmode="group",
                title="Projected Monthly Income and Bills",
                labels={
                    "Amount": "Amount ($)",
                    "Month": "Month"
                }
            )

            figure.update_layout(
                legend_title_text="",
                hovermode="x unified"
            )

            st.plotly_chart(
                figure,
                use_container_width=True
            )

            st.caption(
                "This chart compares scheduled income with "
                "scheduled bills. It does not include a starting "
                "bank balance."
            )

            st.divider()

            # ------------------------------------------
            # UPCOMING BILLS
            # ------------------------------------------

            st.subheader("Upcoming Bills")

            upcoming_bills = sorted(
                [
                    bill
                    for bill in forecast.bill_occurrences
                    if (
                        bill.due_date >= today
                        and bill.status == "unpaid"
                    )
                ],
                key=lambda bill: bill.due_date
            )

            allocation_lookup = {
                result.bill_id: result
                for result in forecast.allocation_plan.bills
            }

            if upcoming_bills:

                for bill in upcoming_bills[:10]:

                    result = allocation_lookup.get(bill.id)

                    with st.container(border=True):

                        col1, col2 = st.columns([3, 1])

                        col1.write(f"**{bill.name}**")

                        col1.caption(
                            f"Due {bill.due_date.strftime('%B %d, %Y')}"
                        )

                        col2.metric(
                            "Amount",
                            format_money(bill.amount)
                        )

                        if result:

                            progress = (
                                float(result.allocated)
                                / float(result.bill_amount)
                                if result.bill_amount > 0
                                else 0
                            )

                            progress = max(
                                0.0,
                                min(progress, 1.0)
                            )

                            st.progress(progress)

                            st.caption(
                                f"{format_money(result.allocated)} "
                                f"funded out of "
                                f"{format_money(result.bill_amount)}"
                            )

                            if result.fully_funded:

                                st.success("Fully funded")

                            else:

                                st.warning(
                                    f"{format_money(result.shortfall)} "
                                    "still needs funding"
                                )

            else:

                st.success(
                    "You have no upcoming unpaid bills."
                )

            st.divider()

            # ------------------------------------------
            # OVERALL FUNDING SUMMARY
            # ------------------------------------------

            st.subheader("Overall Funding Summary")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Money Reserved",
                format_money(forecast.total_reserved)
            )

            col2.metric(
                "Unallocated Money",
                format_money(forecast.total_unallocated)
            )

            col3.metric(
                "Funding Shortfall",
                format_money(forecast.total_shortfall)
            )

            if forecast.underfunded_bills:

                st.warning(
                    f"{len(forecast.underfunded_bills)} "
                    "bill occurrence(s) need additional funding."
                )

            else:

                st.success(
                    "All bills in the forecast are fully funded!"
                )

            st.divider()

            # ------------------------------------------
            # UPCOMING INCOME
            # ------------------------------------------

            st.subheader("Upcoming Income")

            upcoming_income = sorted(
                [
                    income
                    for income in forecast.incomes
                    if income.income_date >= today
                ],
                key=lambda income: income.income_date
            )

            if upcoming_income:

                for income in upcoming_income[:10]:

                    col1, col2, col3 = st.columns([2, 2, 1])

                    col1.write(f"**{income.description}**")

                    col2.write(
                        income.income_date.strftime(
                            "%B %d, %Y"
                        )
                    )

                    col3.write(
                        format_money(income.amount)
                    )

                    st.caption(
                        f"{income.income_type.replace('_', ' ').title()} "
                        f"· {income.status.title()}"
                    )

            else:

                st.info("No upcoming income found.")

            st.divider()

            # ------------------------------------------
            # ALLOCATION DEBUG INFORMATION
            # ------------------------------------------

            with st.expander(
                "Allocation Debug Information",
                expanded=False
            ):

                st.subheader("Income Events")

                for income in forecast.incomes:

                    st.write({
                        "description": income.description,
                        "amount": str(income.amount),
                        "date": str(income.income_date),
                        "type": income.income_type,
                        "status": income.status
                    })

                st.subheader("Saved Allocation Overrides")

                st.write(allocation_overrides)

                st.subheader("Bill Allocation Results")

                for bill in forecast.allocation_plan.bills:

                    st.write({
                        "bill": bill.bill_name,
                        "due_date": str(bill.due_date),
                        "amount": str(bill.bill_amount),
                        "allocated": str(bill.allocated),
                        "shortfall": str(bill.shortfall)
                    })

            st.caption(
                "Leftover paycheck money remains reserved "
                "rather than automatically assigned elsewhere."
            )

        except Exception as error:

            st.error(
                "Unable to generate the financial dashboard."
            )

            st.exception(error)
