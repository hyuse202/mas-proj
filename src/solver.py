
import json

# Constants for the simulation
C_air = 15  # Cost per unit for air shipping
C_truck = 5 # Cost per unit for truck shipping
T_air = 1   # Days for air shipping
T_truck = 3 # Days for truck shipping

def solve(x_air, x_truck, shortage_amount, max_budget, deadline, exception=None):
    """
    Calculates the total cost and lead time for a given shipping plan.

    Args:
        x_air (int): Number of items to ship by air.
        x_truck (int): Number of items to ship by truck.
        shortage_amount (int): The total number of items that are short.
        max_budget (float): The maximum budget for shipping.
        deadline (int): The deadline in days.
        exception (dict): Optional exception dict, e.g., {"type": "budget_increase", "amount": 1000} or {"type": "deadline_extension", "days": 1}

    Returns:
        dict: A dictionary containing the cost, lead time, and feasibility status.
    """
    total_cost = C_air * x_air + C_truck * x_truck

    lead_time = 0
    if x_air > 0:
        lead_time = max(lead_time, T_air)
    if x_truck > 0:
        lead_time = max(lead_time, T_truck)

    # Apply exception if present
    adjusted_budget = max_budget
    adjusted_deadline = deadline
    negotiated = False
    if exception:
        negotiated = True
        if exception.get("type") == "budget_increase":
            adjusted_budget += exception.get("amount", 0)
        elif exception.get("type") == "deadline_extension":
            adjusted_deadline += exception.get("days", 0)

    # Check for constraint violations
    quantity_check = x_air + x_truck >= shortage_amount
    budget_check = total_cost <= adjusted_budget
    time_check = lead_time <= adjusted_deadline

    if quantity_check and budget_check and time_check:
        if negotiated:
            result = "Negotiated Pass"
        else:
            result = "Optimal Pass"
    else:
        result = "Fail"

    return {
        "result": result,
        "total_cost": total_cost,
        "lead_time": lead_time,
        "quantity_check": quantity_check,
        "budget_check": budget_check,
        "time_check": time_check,
        "adjusted_budget": adjusted_budget,
        "adjusted_deadline": adjusted_deadline,
        "negotiated": negotiated,
        "reason": {
            "over_budget_by": max(0, total_cost - adjusted_budget),
            "missed_deadline_by": max(0, lead_time - adjusted_deadline),
            "quantity_shortage": max(0, shortage_amount - (x_air + x_truck))
        }
    }

def solver_interface(plan_json, scenario_json):
    """
    A wrapper to be used as a tool by the agents.
    It parses the plan and scenario from JSON strings.
    """
    try:
        plan = json.loads(plan_json)
        x_air = plan.get("ship_air", 0)
        x_truck = plan.get("ship_truck", 0)
        exception = plan.get("exception")
    except (json.JSONDecodeError, AttributeError) as e:
        return f"Error decoding plan JSON: {e}. Please provide a valid JSON with 'ship_air' and 'ship_truck' keys, and optionally 'exception'."

    try:
        scenario = json.loads(scenario_json)
        shortage_amount = scenario.get("shortage", 400)
        max_budget = scenario.get("budget")
        deadline = scenario.get("deadline")
    except (json.JSONDecodeError, AttributeError) as e:
        return f"Error decoding scenario JSON: {e}. Please provide a valid JSON with 'shortage', 'budget', and 'deadline' keys."

    if max_budget is None or deadline is None:
        return "Scenario JSON is missing 'budget' or 'deadline'."

    return json.dumps(solve(x_air, x_truck, shortage_amount, max_budget, deadline, exception), indent=2)

if __name__ == '__main__':
    # Example Usage for direct testing
    test_plan = '{"ship_air": 400, "ship_truck": 0}'
    test_scenario = '{"demand": 1000, "inventory": 600, "shortage": 400, "deadline": 2, "budget": 5000}'

    # Test Case 1: All by Air (Over budget)
    print("--- Test Case 1: All by Air (Over Budget) ---")
    result = solver_interface(test_plan, test_scenario)
    print(result)

    # Test Case 2: Feasible Plan
    print("\n--- Test Case 2: Feasible Plan ---")
    test_plan_2 = '{"ship_air": 250, "ship_truck": 150}'
    result_2 = solver_interface(test_plan_2, test_scenario)
    print(result_2)

    # Test Case 3: Missed Deadline
    print("\n--- Test Case 3: Missed Deadline ---")
    test_plan_3 = '{"ship_air": 0, "ship_truck": 400}'
    result_3 = solver_interface(test_plan_3, test_scenario)
    print(result_3)

    # Test Case 4: Invalid JSON
    print("\n--- Test Case 4: Invalid JSON ---")
    test_plan_4 = '{"ship_air": 400, "ship_truck": 0' # intentionally invalid
    result_4 = solver_interface(test_plan_4, test_scenario)
    print(result_4)
