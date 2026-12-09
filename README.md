# Supply Chain Operations AI Agent

An autonomous Python AI agent that monitors a relational SQLite supply chain database for delayed shipments and stockout risks, recalculates ETAs, ranks backup suppliers, and stages human-in-the-loop escalation emails.

## Repository Structure

* `supply_chain_agent.py` — Standalone Python module and CLI entrypoint powered by `OPTIMIZED_SYSTEM_PROMPT`.
* `supply_chain_agent.ipynb` — Interactive Google Colab notebook for step-by-step execution and database inspection.
* `requirements.txt` — Python dependencies (`aisuite`, `google-genai`, `pydantic`).

## Architecture & Tools

Built with Python, SQLite, and Gemini tool calling (`gemini-3.5-flash-lite`), the agent orchestrates four deterministic database and file tools:

* `get_at_risk_shipments` — Queries joined `shipments` and `inventory` tables to calculate exact days of stock remaining.
* `query_alternative_suppliers` — Ranks approved backup vendors for an at-risk SKU by fastest lead time and unit cost.
* `recalculate_eta` — Computes revised arrival dates from shipment delay metrics and writes updated ETAs back to SQLite.
* `draft_escalation_email` — Writes a structured escalation brief to `escalation_draft.txt` for human review before external delivery.

## Meta-Agent Prompt Optimization

The production system prompt (`OPTIMIZED_SYSTEM_PROMPT` in `supply_chain_agent.py`) was evolved and regression-tested using [Meta-Agent Optimizer](https://github.com/tuoyo-lang/meta-agent-optimizer), a closed-loop Supervisor-Critic prompt optimization engine:

* **Deterministic Triage Tagging (`[OPS-TRIAGE]`):** Enforces structured triage headers across operational reports for downstream parsing and auditability.
* **Human-in-the-Loop Escalation Guardrail:** Restricts `draft_escalation_email` during read-only stockout or supplier audits unless escalation is explicitly requested.
* **Holdout-Validated Promotion:** Upgraded from an under-specified baseline (`33.3%` pass rate) to `100.0%` on training and unseen holdout benchmarks within character and latency ceilings.

## CLI Quickstart (`supply_chain_agent.py`)

1. **Clone the repository and install dependencies:**
   ~~~bash
   git clone https://github.com/tuoyo-lang/supply-chain-ai-agent.git
   cd supply-chain-ai-agent
   pip install -r requirements.txt
   ~~~

2. **Set your Gemini API key:**
   ~~~bash
   export GEMINI_API_KEY="your-gemini-api-key"
   ~~~

3. **Run the standalone agent from the command line:**
   ~~~bash
   python supply_chain_agent.py
   ~~~
   Running the script seeds the local SQLite database (`supply_chain.db`), evaluates active shipments, updates delayed ETAs, ranks backup suppliers, prints an `[OPS-TRIAGE]` executive report, and saves `escalation_draft.txt`.

4. **Run programmatic queries in Python:**
   ~~~python
   from supply_chain_agent import run_agent

   report = run_agent(
       "Check which shipments are at risk of stockout and look up backup suppliers. Do not draft an escalation email yet."
   )
   print(report)
   ~~~

## Quickstart (Google Colab)

1. Open `supply_chain_agent.ipynb` in Google Colab.
2. Add `GEMINI_API_KEY` to **Colab Secrets** (key icon on the left sidebar) and enable notebook access.
3. Click **Runtime → Run all** to initialize the SQLite database and execute the agent workflow.
