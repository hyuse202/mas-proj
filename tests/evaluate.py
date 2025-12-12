
import json
import os
import glob
from collections import namedtuple
import sys

# Add the project root to the python path to allow importing from 'src'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.orchestrator import run_simulation
from src.solver import solve as solve_plan, C_air, C_truck, T_air, T_truck

# A simple structure to hold evaluation results for a single run
EvalResult = namedtuple("EvalResult", [
    "scenario_name",
    "is_feasible",
    "consensus_rounds",
    "final_cost",
    "optimal_cost",
    "optimality_gap",
    "conversation"
])

def find_optimal_solution(shortage, budget, deadline):
    """
    Finds the mathematically optimal (cheapest) solution for a given scenario.
    This is a simple linear optimization problem.
    """
    # Try to ship as much as possible by truck, as it's cheaper
    x_truck = shortage
    x_air = 0

    # If truck is too slow, we must use air
    if T_truck > deadline:
        x_truck = 0
        x_air = shortage

    # Check if the baseline plan is feasible
    initial_plan = solve_plan(x_air, x_truck, shortage, budget, deadline)

    if initial_plan["result"] == "Pass":
        return initial_plan["total_cost"]

    # If the plan is not feasible (likely over budget with all-air),
    # we need to find a mix. This is a bit more complex.
    # We want to maximize truck usage to reduce cost.
    # Let x_air = s - x_truck.
    # Cost = C_air * (s - x_truck) + C_truck * x_truck
    # C_air * s - C_air * x_truck + C_truck * x_truck <= Budget
    # x_truck * (C_truck - C_air) <= Budget - C_air * s
    # x_truck >= (Budget - C_air * s) / (C_truck - C_air)

    # This logic can get complex. For this evaluation, we'll use a simpler
    # iterative approach to find the best mix.
    best_cost = float('inf')

    for i in range(shortage + 1):
        air = i
        truck = shortage - i

        # Check if this mix meets the deadline
        lead_time = 0
        if air > 0: lead_time = max(lead_time, T_air)
        if truck > 0: lead_time = max(lead_time, T_truck)
        if lead_time > deadline:
            continue

        cost = C_air * air + C_truck * truck
        if cost <= budget and cost < best_cost:
            best_cost = cost

    return best_cost if best_cost != float('inf') else None


def evaluate_run(scenario_path):
    """
    Runs one simulation and evaluates the outcome.
    """
    scenario_name = os.path.basename(scenario_path)
    with open(scenario_path, 'r') as f:
        scenario_json = f.read()
    scenario = json.loads(scenario_json)

    shortage = scenario.get("shortage", 400)
    budget = scenario.get("budget")
    deadline = scenario.get("deadline")

    # Find optimal solution first for comparison
    optimal_cost = find_optimal_solution(shortage, budget, deadline)

    # Run the agent simulation
    chat_history = run_simulation(scenario_json)

    # Analyze the result
    consensus_rounds = len(chat_history) // 2 # Rough estimate of agent back-and-forth

    # Find the last proposed plan
    final_plan_str = None
    for msg in reversed(chat_history):
        if msg.get("name") in ["SalesAgent", "LogisticsAgent"] and "propose_plan" in msg.get("content", ""):
            # This is fragile, depends on AutoGen's output format.
            # A more robust solution would parse the tool_calls part of the message.
            try:
                # Extract the JSON part of the function call
                json_part = msg["content"].split("propose_plan(")[1].split(")")[0]
                final_plan_str = json_part
                break
            except Exception:
                continue

    final_cost = None
    is_feasible = False
    if final_plan_str:
        plan = json.loads(final_plan_str)
        x_air = plan.get("ship_air", 0)
        x_truck = plan.get("ship_truck", 0)

        # Check feasibility with the solver
        solver_result = solve_plan(x_air, x_truck, shortage, budget, deadline)
        if solver_result["result"] == "Pass":
            is_feasible = True
            final_cost = solver_result["total_cost"]

    # Calculate optimality gap
    optimality_gap = None
    if is_feasible and optimal_cost is not None:
        optimality_gap = ((final_cost - optimal_cost) / optimal_cost) * 100 if optimal_cost > 0 else 0

    return EvalResult(
        scenario_name=scenario_name,
        is_feasible=is_feasible,
        consensus_rounds=consensus_rounds,
        final_cost=final_cost,
        optimal_cost=optimal_cost,
        optimality_gap=optimality_gap,
        conversation=chat_history
    )


def main():
    """
    Main function to run all test cases and report metrics.
    """
    test_case_dir = os.path.join(os.path.dirname(__file__), "test_cases")
    scenario_files = glob.glob(os.path.join(test_case_dir, "*.json"))

    if not scenario_files:
        print(f"No scenario files found in {test_case_dir}")
        return

    results = []
    print(f"Found {len(scenario_files)} scenarios to evaluate.")

    # Note: This requires LLM configuration to be set up.
    print("\nNOTE: This script requires a valid OAI_CONFIG_LIST file or environment variable to run.")

    for scenario_path in scenario_files:
        try:
            print(f"\n--- Evaluating Scenario: {os.path.basename(scenario_path)} ---")
            result = evaluate_run(scenario_path)
            results.append(result)
            print(f"  -> Feasible: {result.is_feasible}, Final Cost: {result.final_cost}, Optimal Cost: {result.optimal_cost}")
        except Exception as e:
            print(f"  -> FAILED to evaluate scenario {os.path.basename(scenario_path)}. Error: {e}")
            print("     Please ensure your LLM configuration is correct.")

    # --- Generate Final Report ---
    if not results:
        print("\nNo simulations were successfully run. Cannot generate a report.")
        return

    total_runs = len(results)
    feasible_runs = sum(1 for r in results if r.is_feasible)
    feasibility_rate = (feasible_runs / total_runs) * 100 if total_runs > 0 else 0

    avg_rounds = sum(r.consensus_rounds for r in results) / total_runs if total_runs > 0 else 0

    valid_gaps = [r.optimality_gap for r in results if r.optimality_gap is not None]
    avg_optimality_gap = sum(valid_gaps) / len(valid_gaps) if valid_gaps else 0

    print("\n\n--- EVALUATION SUMMARY ---")
    print("--------------------------")
    print(f"Total Scenarios Run: {total_runs}")
    print(f"Feasibility Rate: {feasibility_rate:.2f}% ({feasible_runs}/{total_runs})")
    print(f"Average Consensus Rounds: {avg_rounds:.2f}")
    print(f"Average Optimality Gap: {avg_optimality_gap:.2f}% (for feasible solutions)")
    print("--------------------------")

    # Optional: Write conversation logs for qualitative analysis
    # ...


if __name__ == "__main__":
    main()
