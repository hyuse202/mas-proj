
import os
from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv
from .solver import solver_interface

load_dotenv()



def build_agents(tools=None):
    """Initializes and returns the Sales Agent (Gemini), Logistics Agent (Gemini), and User Proxy."""

    user_proxy = UserProxyAgent(name="UserProxy")

    # SalesAgent uses Gemini
    sales_gemini_client = OpenAIChatCompletionClient(model="gemini-2.0-flash", api_key=os.getenv("GEMINI_API_KEY"))
    sales_agent = AssistantAgent(
        name="SalesAgent",
        model_client=sales_gemini_client,
        tools=tools,
    )

    # LogisticsAgent uses Gemini
    logistics_gemini_client = OpenAIChatCompletionClient(model="gemini-2.0-flash", api_key=os.getenv("GEMINI_API_KEY"))
    logistics_agent = AssistantAgent(
        name="LogisticsAgent",
        model_client=logistics_gemini_client,
        tools=tools,
    )

    return user_proxy, sales_agent, logistics_agent


def build_solver_tools(scenario_json):
    """
    Builds the tool functions for the agents to interact with the solver.
    A closure is used to "bake in" the specific scenario for this run.
    """

    def propose_plan_and_check(plan_json: str) -> str:
        """
        Proposes a shipping plan and checks its feasibility using the solver.

        Args:
            plan_json (str): A JSON string describing the shipping plan.
                              Example: '{"ship_air": 400, "ship_truck": 0}'
                              Optionally include 'exception' for negotiated plans, e.g., '{"ship_air": 400, "exception": {"type": "budget_increase", "amount": 1000}}'

        Returns:
            str: The result from the solver, indicating if the plan is feasible.
        """
        print(f"\n--- Checking Plan: {plan_json} ---")
        return solver_interface(plan_json=plan_json, scenario_json=scenario_json)

    def propose_exception(exception_json: str) -> str:
        """
        Proposes an exception to handle infeasible plans, such as budget increase or deadline extension.

        Args:
            exception_json (str): A JSON string describing the exception.
                                  Example: '{"type": "budget_increase", "amount": 1000}' or '{"type": "deadline_extension", "days": 1}'

        Returns:
            str: Confirmation message for the proposal.
        """
        print(f"\n--- Exception Proposed: {exception_json} ---")
        return f"Exception proposed: {exception_json}. This requires agreement from the other agent to proceed as Negotiated Pass."

    return propose_plan_and_check, propose_exception
