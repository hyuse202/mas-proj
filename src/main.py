import argparse
import asyncio
import json
import os

from .orchestrator import run_simulation


def main():
    """
    Main function to run the MAS simulation.
    It takes a path to a scenario JSON file as input.
    """
    parser = argparse.ArgumentParser(
        description="Run a multi-agent simulation for supply chain negotiation."
    )
    parser.add_argument(
        "scenario_path",
        type=str,
        help="Path to the JSON file containing the simulation scenario.",
    )
    args = parser.parse_args()

    # Check if the file exists
    if not os.path.exists(args.scenario_path):
        print(f"Error: Scenario file not found at {args.scenario_path}")
        return

    # Read the scenario file
    try:
        with open(args.scenario_path, "r") as f:
            scenario_json = f.read()
        # Validate that it's a valid JSON
        json.loads(scenario_json)
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in {args.scenario_path}")
        return
    except IOError as e:
        print(f"Error reading file: {e}")
        return

    print(f"--- Starting Simulation for Scenario: {args.scenario_path} ---")
    print(f"Scenario content: {scenario_json}")

    # Note: The user must have configured their environment for pyautogen to work.
    # This typically means creating a OAI_CONFIG_LIST file or setting env variables.
    try:
        chat_history = asyncio.run(run_simulation(scenario_json))
        print("\n--- Simulation Finished ---")

        # Pretty print the final conversation
        for message in chat_history:
            sender = getattr(message, 'source', 'system')
            content = getattr(message, 'content', '')

            # Handle different content types
            if isinstance(content, dict):
                content = json.dumps(content, indent=2)
            elif isinstance(content, list):
                # Check if list contains FunctionCall objects
                if content and hasattr(content[0], 'name') and hasattr(content[0], 'arguments'):
                    # FunctionCall
                    content = json.dumps([{"name": fc.name, "arguments": fc.arguments} for fc in content], indent=2)
                elif content and hasattr(content[0], 'content'):
                    # FunctionExecutionResult
                    content = json.dumps([{"name": fer.name, "content": fer.content, "call_id": fer.call_id} for fer in content], indent=2)
                else:
                    content = json.dumps(content, indent=2)

            # Split content by newlines to format it nicely
            content_lines = str(content).strip().split("\n")

            print(f"-----------------------------------")
            print(f">>> FROM: {sender}")
            print(f"-----------------------------------")

            for line in content_lines:
                print(f"    {line}")
            print("\n")

    except Exception as e:
        print(f"\nAn error occurred during the simulation: {e}")
        print(
            "Please ensure your LLM configuration (OAI_CONFIG_LIST) is correct and the API key is valid."
        )


if __name__ == "__main__":
    main()
