# Supply Chain Operations AI Agent

An autonomous Python AI agent that monitors a simulated SQLite supply chain database for delayed shipments and stockout risks, recalculates ETAs, identifies backup suppliers, and drafts human-in-the-loop escalation emails.

## Architecture & Tools
Built with Python, SQLite, and Gemini Function Calling (`gemini-3.5-flash-lite`):
- `get_at_risk_shipments`: Queries joined shipment and inventory tables to calculate days of stock remaining.
- `query_alternative_suppliers`: Ranks backup vendors by fastest lead time and unit cost.
- `recalculate_eta`: Computes updated arrival dates and writes them back to the database.
- `draft_escalation_email`: Saves an escalation brief to `escalation_draft.txt` for human review before sending.

## Quickstart (Google Colab)
1. Open `supply_chain_agent.ipynb` in Google Colab.
2. Add your `GEMINI_API_KEY` in Colab Secrets (or Cell 1).
3. Run Cells 1–6 in order.
