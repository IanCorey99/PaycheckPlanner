
"""
Paycheck Planner - Allocation Engine

Responsible for distributing available income across upcoming bills.

Rules:
1. Large bills are split across eligible paychecks.
2. Leftover paycheck money stays reserved for future bills.
3. Income cannot be allocated more than once.
4. Additional income, such as bonuses, is included.
5. Expected income can be excluded for conservative planning.
6. Bills are funded only with income received on or before their due date.
7. Manual allocation adjustments override automatic allocation for a bill.
8. Manual allocations cannot exceed available income or bill amounts.

All currency calculations use Decimal to avoid floating-point
rounding errors.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value) -> Decimal:
    """Convert a value into a two-decimal currency amount."""
    return Decimal(str(value)).quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )


@dataclass
class IncomeEvent:
    id: int
    description: str
    amount: Decimal
    income_date: date
    income_type: str = "paycheck"
    status: str = "expected"

    def __post_init__(self):
        self.amount = money(self.amount)

        if self.amount < ZERO:
            raise ValueError("Income cannot be negative.")

        if self.status not in ("expected", "confirmed"):
            raise ValueError("Invalid income status.")


@dataclass
class Bill:
    id: int
    name: str
    amount: Decimal
    due_date: date
    status: str = "unpaid"
    definition_id: int | None = None

    def __post_init__(self):
        self.amount = money(self.amount)

        if self.amount < ZERO:
            raise ValueError("Bill amount cannot be negative.")

        if self.status not in ("unpaid", "paid"):
            raise ValueError("Invalid bill status.")


@dataclass
class Allocation:
    bill_id: int
    bill_name: str
    income_id: int
    income_description: str
    amount: Decimal
    income_date: date


@dataclass
class BillResult:
    bill_id: int
    bill_name: str
    due_date: date
    bill_amount: Decimal
    allocated: Decimal
    shortfall: Decimal
    allocations: list[Allocation] = field(default_factory=list)

    @property
    def fully_funded(self) -> bool:
        return self.shortfall == ZERO


@dataclass
class AllocationPlan:
    bills: list[BillResult]
    total_income: Decimal
    total_reserved: Decimal
    total_unallocated: Decimal

    @property
    def total_shortfall(self) -> Decimal:
        return money(
            sum(
                (bill.shortfall for bill in self.bills),
                ZERO
            )
        )


def split_amount(
    amount: Decimal,
    capacities: dict[int, Decimal]
) -> tuple[dict[int, Decimal], Decimal]:
    """
    Split a bill across eligible income events.

    Contributions are distributed as evenly as possible.
    No income event can contribute more than its remaining capacity.
    """

    remaining = money(amount)
    contributions = {}

    active = [
        income_id
        for income_id, capacity in capacities.items()
        if capacity > ZERO
    ]

    while remaining > ZERO and active:

        share = money(remaining / len(active))

        if share == ZERO:
            share = CENT

        progressed = False

        for income_id in list(active):

            available = capacities[income_id]

            contribution = min(
                share,
                available,
                remaining
            )

            contribution = money(contribution)

            if contribution > ZERO:
                contributions[income_id] = money(
                    contributions.get(income_id, ZERO)
                    + contribution
                )

                capacities[income_id] = money(
                    available - contribution
                )

                remaining = money(
                    remaining - contribution
                )

                progressed = True

            if capacities[income_id] == ZERO:
                active.remove(income_id)

            if remaining == ZERO:
                break

        if not progressed:
            break

    return contributions, money(remaining)


def income_reference(income: IncomeEvent) -> str:
    """
    Return a stable reference for an income event.

    Regular paychecks use their date.
    Additional income uses its database ID.
    """

    if income.income_type == "paycheck":
        return f"paycheck:{income.income_date.isoformat()}"

    return f"additional:{income.id}"


def allocate_bills(
    incomes: list[IncomeEvent],
    bills: list[Bill],
    include_expected: bool = True,
    allocation_overrides: list[dict] | None = None
) -> AllocationPlan:
    """
    Generate a bill allocation plan.

    Income is allocated chronologically to unpaid bills.

    Manual overrides replace automatic allocation for the
    corresponding bill occurrence.

    Expected override format:

    [
        {
            "bill_id": 1,
            "bill_due_date": date(2027, 1, 1),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("600.00")
        }
    ]
    """

    # Check that every income event has a unique ID.
    income_ids = [income.id for income in incomes]

    if len(income_ids) != len(set(income_ids)):
        raise ValueError("Income event IDs must be unique.")

    # Select income events that can be used.
    eligible_incomes = [
        income for income in incomes
        if (
            income.status == "confirmed"
            or (
                include_expected
                and income.status == "expected"
            )
        )
    ]

    # Sort income chronologically.
    eligible_incomes.sort(
        key=lambda income: (income.income_date, income.id)
    )

    # Track remaining available income.
    capacities = {
        income.id: money(income.amount)
        for income in eligible_incomes
    }

    income_lookup = {
        income.id: income
        for income in eligible_incomes
    }

    # Index income by stable reference.
    reference_lookup = {}

    for income in eligible_incomes:

        reference = income_reference(income)

        if reference in reference_lookup:
            raise ValueError(
                f"Duplicate income reference: {reference}"
            )

        reference_lookup[reference] = income

    # Group manual overrides by bill occurrence.
    overrides_by_bill = {}

    for override in allocation_overrides or []:

        bill_id = override["bill_id"]
        due_date = override["bill_due_date"]

        if isinstance(due_date, str):
            due_date = date.fromisoformat(due_date)

        key = (bill_id, due_date)

        overrides_by_bill.setdefault(key, []).append(override)

    results = []

    # Process unpaid bills in due-date order.
    unpaid_bills = sorted(
        (bill for bill in bills if bill.status == "unpaid"),
        key=lambda bill: (bill.due_date, bill.id)
    )

    for bill in unpaid_bills:

        # Use the definition ID when available.
        # Otherwise, use the bill occurrence ID.
        definition_id = (
            bill.definition_id
            if bill.definition_id is not None
            else bill.id
        )

        override_key = (definition_id, bill.due_date)

        manual_overrides = overrides_by_bill.get(
            override_key,
            []
        )

        contributions = {}

        if manual_overrides:

            # Manual allocations replace automatic allocation.
            for override in manual_overrides:

                amount = money(override["amount"])

                if amount <= ZERO:
                    raise ValueError(
                        "Manual allocation must be greater than zero."
                    )

                income_type = override["income_type"]
                reference = override["income_reference"]

                if income_type not in ("paycheck", "additional"):
                    raise ValueError("Invalid manual income type.")

                income = reference_lookup.get(reference)

                if income is None:
                    raise ValueError(
                        f"Income reference not found or unavailable: {reference}"
                    )

                # All non-paycheck income belongs to the
                # additional-income category.
                expected_type = (
                    "paycheck"
                    if income.income_type == "paycheck"
                    else "additional"
                )

                if income_type != expected_type:
                    raise ValueError(
                        "Manual allocation income type does not match."
                    )

                if income.income_date > bill.due_date:
                    raise ValueError(
                        "Income cannot fund a bill before its income date."
                    )

                available = capacities[income.id]

                if amount > available:
                    raise ValueError(
                        f"Manual allocation exceeds available income "
                        f"for {income.description}."
                    )

                contributions[income.id] = money(
                    contributions.get(income.id, ZERO) + amount
                )

                # Reduce shared income capacity immediately.
                capacities[income.id] = money(
                    available - amount
                )

            allocated = money(
                sum(contributions.values(), ZERO)
            )

            if allocated > bill.amount:
                raise ValueError(
                    f"Manual allocations exceed the amount of {bill.name}."
                )

            shortfall = money(bill.amount - allocated)

        else:

            # Automatic allocation.
            available_income = {
                income.id: capacities[income.id]
                for income in eligible_incomes
                if (
                    income.income_date <= bill.due_date
                    and capacities[income.id] > ZERO
                )
            }

            contributions, shortfall = split_amount(
                bill.amount,
                available_income
            )

            # Update shared paycheck balances.
            for income_id, amount in contributions.items():
                capacities[income_id] = money(
                    capacities[income_id] - amount
                )

            allocated = money(
                sum(contributions.values(), ZERO)
            )

        # Create allocation records.
        allocations = []

        for income_id, amount in contributions.items():

            income = income_lookup[income_id]

            allocations.append(
                Allocation(
                    bill_id=bill.id,
                    bill_name=bill.name,
                    income_id=income.id,
                    income_description=income.description,
                    amount=amount,
                    income_date=income.income_date
                )
            )

        results.append(
            BillResult(
                bill_id=bill.id,
                bill_name=bill.name,
                due_date=bill.due_date,
                bill_amount=bill.amount,
                allocated=allocated,
                shortfall=shortfall,
                allocations=allocations
            )
        )

    # Calculate total eligible income.
    total_income = money(
        sum(
            (income.amount for income in eligible_incomes),
            ZERO
        )
    )

    # Calculate total reserved income.
    total_reserved = money(
        sum(
            (bill.allocated for bill in results),
            ZERO
        )
    )

    # Calculate income not assigned to bills.
    total_unallocated = money(
        total_income - total_reserved
    )

    return AllocationPlan(
        bills=results,
        total_income=total_income,
        total_reserved=total_reserved,
        total_unallocated=total_unallocated
    )
