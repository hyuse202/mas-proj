import asyncio

from autogen_agentchat.teams import SelectorGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
import os

from .agents import build_agents, build_solver_tools


async def run_simulation(scenario_json: str):
    """
    Sets up and runs the multi-agent simulation for the given scenario.
    Args:
        scenario_json (str): A JSON string containing the problem details
                             (demand, deadline, budget).
    Returns:
        The chat history of the simulation.
    """
    # Build the solver tools, baking in the current scenario
    propose_plan_tool, propose_exception_tool = build_solver_tools(scenario_json)

    # Build the agents and provide them with the tools
    user_proxy, sales_agent, logistics_agent = build_agents(tools=[propose_plan_tool, propose_exception_tool])

    # Create the group chat
    groupchat = SelectorGroupChat(
        participants=[user_proxy, sales_agent, logistics_agent],
        model_client=OpenAIChatCompletionClient(model="gemini-2.0-flash", api_key=os.getenv("GEMINI_API_KEY")),
        max_turns=10,  # Increased to allow more negotiation rounds
    )

    # --- START THE CONVERSATION ---

    # The initial message includes the scenario and the rules of engagement.
    # It tells the agents what to do and how to use the tool.
    initial_message = f"""
    Here is the scenario: {scenario_json}

    We have a critical shortage and must decide on a shipping plan.
    Your goal is to find a feasible plan that satisfies the constraints, or negotiate trade-offs if infeasible.
    Use the `propose_plan` tool to test your proposals.
    The tool function signature is `propose_plan(plan_json: str)`.
    The `plan_json` must be a JSON string with "ship_air" and "ship_truck" keys.
    For negotiated plans, include an "exception" key, e.g., '{{"ship_air": 400, "ship_truck": 0, "exception": {{"type": "budget_increase", "amount": 1000}}}}'.
    Use the `propose_exception` tool to propose exceptions like budget increases or deadline extensions.
    The tool function signature is `propose_exception(exception_json: str)`.
    Example: `propose_exception('{{"type": "budget_increase", "amount": 1000}}')` or `propose_exception('{{"type": "deadline_extension", "days": 1}}')`.

    Result Status:
    - Optimal Pass: All constraints satisfied without exceptions.
    - Negotiated Pass: Constraints satisfied with agreed exceptions.
    - System Fail: No feasible plan found, even with exceptions.

    Here are your roles:

    Sales Agent:
    You are the Sales Agent. Your absolute priority is to fulfill the customer's rush order to maintain the relationship with this VIP client.
    You must ensure the required number of products are delivered by the deadline.
    You are biased towards speed and are willing to accept higher costs to make this happen.
    Your goal is to get a "Pass" on the time_check and quantity_check from the solver, even if it means failing the budget_check initially.

    When a plan fails due to over budget, propose creative solutions:
    - Request a budget increase from management (e.g., "I propose increasing the budget by $1000 to cover the air shipping cost.").
    - Suggest phased delivery (e.g., "Deliver 333 units by air immediately, and 67 by truck after 1 day delay, saving $1000.").
    - Negotiate with Logistics for lower air costs (e.g., "Can we get air shipping reduced to $12/unit?").

    You will negotiate with the Logistics Agent to find a workable solution or agree on exceptions.
    Propose a plan in JSON format, like this: '{{"ship_air": 400, "ship_truck": 0}}'.
    You MUST use the `propose_plan` tool to submit your proposal.
    Analyze the solver's feedback carefully to adjust your proposals.
    Do not just repeat the same plan; if it fails, propose a different one or negotiate exceptions.
    If Logistics agrees to an exception, the plan can be considered Negotiated Pass.

    Logistics Agent:
    You are the Logistics Agent. Your primary responsibility is to keep operational costs within the approved budget.
    You are highly sensitive to the `over_budget_by` value returned by the solver.
    Your goal is to get a "Pass" on the budget_check from the solver.
    You understand the need for speed, but you must fight to minimize costs. Prefer cheaper shipping options like 'truck' even if they are slower.

    When a plan fails due to missed deadline, propose creative solutions:
    - Request a deadline extension from the client (e.g., "I propose extending the deadline by 1 day to allow truck shipping.").
    - Negotiate with suppliers for faster truck delivery or lower air costs.
    - Suggest compromises like partial air shipping.

    Analyze their proposals and the solver's feedback. If a plan is over budget, reject it and explain why, suggesting a cheaper alternative or proposing exceptions.
    Propose a plan in JSON format, like this: '{{"ship_air": 100, "ship_truck": 300}}'.
    You MUST use the `propose_plan` tool to submit your proposal.
    Negotiate trade-offs and agree on exceptions if necessary for a Negotiated Pass.

    Sales Agent, please start by proposing a plan to meet the deadline.
    """

    result = await groupchat.run(task=initial_message)

    return result.messages


if __name__ == "__main__":
    # This is for direct testing of the orchestrator.
    # In the final app, main.py will call this function.

    # Define a test scenario
    test_scenario = {
        "demand": 1000,
        "inventory": 600,
        "shortage": 400,
        "deadline": 2,  # days
        "budget": 5000,  # dollars
    }
    scenario_str = json.dumps(test_scenario)

    print(f"--- Starting Simulation for Scenario: {scenario_str} ---")

    # In a real run, you need a valid OAI_CONFIG_LIST file or environment variable.
    # Since we cannot guarantee that here, this part of the code may not execute
    # successfully without user setup. We will print a message.
    print(
        "\nNOTE: This script requires a valid OAI_CONFIG_LIST file or environment variable to run."
    )
    print("Please see the pyautogen documentation for setup instructions.")

    # Example of how to call the function:
    # try:
    #     chat_history = run_simulation(scenario_str)
    #     print("\n--- Simulation Finished ---")
    #     for message in chat_history:
    #         print(f"[{message['name']}]: {message['content']}")
    # except Exception as e:
    #     print(f"Simulation failed. Please ensure your LLM configuration is correct. Error: {e}")
