# MAS Project - Emergency Order Fulfillment

This project implements a multi-agent system (MAS) to solve the "Emergency Order Fulfillment under Resource Constraints" problem. It uses the `pyautogen` framework to simulate a negotiation between a Sales Agent and a Logistics Agent to find a feasible shipping plan that respects both time and budget constraints.

## Project Structure

```
mas_project/
├── .env                    # Environment variables (API keys)
├── .env.example            # Example environment variables file
├── .gitignore              # Git ignore file
├── requirements.txt        # Project dependencies
├── README.md               # This file
├── autogen_files.txt       # Autogen related files
├── src/
│   ├── solver.py           # The mathematical solver for validating plans
│   ├── agents.py           # Definitions for the Sales and Logistics agents
│   ├── orchestrator.py     # Manages the simulation workflow
│   └── main.py             # Main script to run a single simulation
└── tests/
    ├── test_cases/
    │   ├── scenario_1.json # Test case 1
    │   ├── scenario_2.json # Test case 2
    │   ├── scenario_3.json # Test case 3
    │   └── scenario_4.json # Test case 4
    └── evaluate.py         # Script to run all test cases and report metrics
```

## Setup Instructions

### 1. Create a Virtual Environment
It is highly recommended to use a virtual environment to manage dependencies.

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
Install the required Python libraries using pip.

```bash
pip install -r requirements.txt
```

### 3. Configure the LLM Provider
This project uses `pyautogen` with Google's Gemini model. You need to provide a Gemini API key.

Copy the example environment file and configure your API key:

```bash
cp .env.example .env
```

Edit the `.env` file and add your Gemini API key:

```
GEMINI_API_KEY=your_gemini_api_key_here
```

The application will automatically load the API key from the `.env` file using `python-dotenv`.

Refer to the [Google AI Studio](https://makersuite.google.com/app/apikey) to obtain your Gemini API key.

## How to Run a Simulation

You can run a single simulation for a specific scenario using the `main.py` script.

```bash
python src/main.py tests/test_cases/scenario_1.json
```
The script will print the entire conversation between the agents as they negotiate a solution.

## How to Run the Evaluation

To run all test cases defined in the `tests/test_cases/` directory and get an aggregate report on the defined metrics (Feasibility Rate, Optimality Gap, etc.), use the `evaluate.py` script.

```bash
python tests/evaluate.py
```
The evaluation script will output a summary of the results and can be extended to save conversation logs for qualitative analysis.

## Adding New Test Cases

To add a new test scenario for evaluation, simply create a new `.json` file in the `tests/test_cases/` directory. The `evaluate.py` script will automatically discover and run it. The JSON file must contain the following keys: `demand`, `inventory`, `shortage`, `deadline`, and `budget`.