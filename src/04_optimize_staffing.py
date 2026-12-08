"""Step 3: choose daily labor hours with a two-variable linear program."""
import math
from scipy.optimize import linprog

# Illustrative assumptions, not verified KK operating requirements.
HOURLY_COST = 17
MIN_HOURS = 10
MAX_HOURS = 400


def optimize_staffing(demand, capacity=6, penalty=5):
    """Return the lowest-cost allocation for predicted daily entries.

    capacity: modeled entries served per labor hour
    penalty: hypothetical dollars per uncovered entry
    """
    if not all(math.isfinite(x) for x in (demand, capacity, penalty)):
        raise ValueError('Inputs must be finite numbers.')
    if demand < 0 or capacity <= 0 or penalty < 0:
        raise ValueError('Demand and penalty must be nonnegative; capacity must be positive.')

    # Decision variables: x = [h, u] (labor hours, uncovered entries).
    # Minimize 17*h + penalty*u.
    # scipy requires <= constraints, so capacity*h + u >= demand
    # is written as -capacity*h - u <= -demand.
    result = linprog(
        c=[HOURLY_COST, penalty],
        A_ub=[[-capacity, -1]],
        b_ub=[-demand],
        bounds=[(MIN_HOURS, MAX_HOURS), (0, None)],
        method='highs',
    )
    if not result.success:
        raise RuntimeError(result.message)

    hours = float(result.x[0])
    # When marginal labor cost equals avoided penalty, choose the
    # minimum-hour optimum so the Python and browser demos agree.
    if math.isclose(capacity * penalty, HOURLY_COST, rel_tol=0, abs_tol=1e-9):
        hours = float(MIN_HOURS)
    # For a given h, use the smallest feasible shortage, including when p=0.
    uncovered = max(0.0, demand - capacity * hours)
    labor_cost = HOURLY_COST * hours
    shortage_cost = penalty * uncovered
    return {
        'labor_hours': hours,
        'uncovered_entries': uncovered,
        'covered_entries': min(demand, capacity * hours),
        'labor_cost': labor_cost,
        'shortage_cost': shortage_cost,
        'total_cost': labor_cost + shortage_cost,
    }


def self_test():
    """Check the solver against the analytical solution at representative inputs."""
    cases = [(900, 6, 5, 150), (3500, 6, 5, 400), (30, 6, 5, 10),
             (900, 6, 1, 10), (900, 4, 17/4, 10), (900, 6, 0, 10),
             (0, 6, 5, 10)]
    for demand, capacity, penalty, expected_hours in cases:
        r = optimize_staffing(demand, capacity, penalty)
        assert math.isclose(r['labor_hours'], expected_hours, abs_tol=1e-7)
        assert math.isclose(r['uncovered_entries'], max(0, demand-capacity*expected_hours), abs_tol=1e-7)
        assert r['labor_hours'] >= MIN_HOURS and r['labor_hours'] <= MAX_HOURS
    assert math.isclose(optimize_staffing(900)['total_cost'], 2550)
    print(f'All {len(cases)} optimization checks passed.')


if __name__ == '__main__':
    self_test()
    print('\nExample: expected attendance = 900 entries, capacity = 6, penalty = $5')
    for name, value in optimize_staffing(900).items():
        print(f'{name.replace("_", " ").capitalize()}: {value:,.2f}')
