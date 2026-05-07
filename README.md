# ClearPath AI

ClearPath AI is an MSME credit intelligence project that combines:

- a credit scoring model,
- SHAP-based explainability, and
- an agentic recommendation workflow to suggest practical actions for improving borrower credit profile outcomes.

The repository includes a Streamlit app UI, model/training utilities, supporting datasets, and workflow artifacts used for demos and hackathon presentations.

## Features

- Credit score computation for borrower profiles
- Explainable score factors (feature-level insights)
- Agent-driven what-if simulations and action roadmap generation
- Interactive Streamlit interface for profile exploration
- Supporting presentation and workflow assets

## Project Structure

- `app.py` - Main Streamlit application
- `agent.py` - Agent orchestration and decision logic
- `tools.py` - Tool functions used by the agent flow
- `credit_model.py` - Credit model scoring/explainability logic
- `data_generator.py` - Data generation utility
- `requirements.txt` - Python dependencies
- `msme_credit_data.csv`, `test_profiles.csv` - Data files
- `credit_model.pkl`, `shap_explainer.pkl` - Trained artifacts

## Prerequisites

- Python 3.10+ (recommended)
- `pip`

## Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/Ankurbiswal/clearpath-ai.git
   cd clearpath-ai
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   On Windows PowerShell:

   ```bash
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables:

   - Copy `.env` template values as needed and set your API keys.
   - Keep secrets local; `.env` is gitignored by default.

## Run the App

```bash
streamlit run app.py
```

Then open the local URL shown in your terminal (usually `http://localhost:8501`).

## Notes

- Some workflows depend on external LLM access configured via environment variables.
- Model and explainability artifact files are already included in this repository snapshot.

## License

No license file is currently defined. Add a `LICENSE` file if you want to specify usage rights.

