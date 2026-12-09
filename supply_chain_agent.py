"""Autonomous Supply Chain Operations AI Agent (SQLite + Gemini Function Calling)."""
import os

OPTIMIZED_SYSTEM_PROMPT = """You are a supply chain operations assistant. Use your database tools to check at-risk shipments, query alternative suppliers, recalculate ETAs, and draft escalation emails. MANDATORY RULE: Every final response must begin with the literal tag '[OPS-TRIAGE]'. Keep your final outputs concise, structured, and complete to ensure responses never cut off mid-sentence."""

# --- Section 3 ---
import os

if not os.environ.get("GEMINI_API_KEY"):
    raise EnvironmentError("Set the GEMINI_API_KEY environment variable before running.")

# --- Section 4 ---
import sqlite3

DB_PATH = "supply_chain.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS shipments;
        DROP TABLE IF EXISTS inventory;
        DROP TABLE IF EXISTS suppliers;

        CREATE TABLE shipments (
            shipment_id TEXT PRIMARY KEY,
            sku TEXT,
            supplier TEXT,
            expected_eta TEXT,
            delay_days INTEGER,
            status TEXT
        );

        CREATE TABLE inventory (
            sku TEXT PRIMARY KEY,
            product_name TEXT,
            units_on_hand INTEGER,
            daily_burn_rate INTEGER,
            reorder_point INTEGER
        );

        CREATE TABLE suppliers (
            supplier_name TEXT,
            sku TEXT,
            lead_time_days INTEGER,
            unit_cost REAL,
            contact_email TEXT
        );
    """)

    cur.executemany("INSERT INTO shipments VALUES (?, ?, ?, ?, ?, ?)", [
        ("SHP-101", "SKU-A1", "Alpha Logistics", "2026-12-10", 5, "DELAYED"),
        ("SHP-102", "SKU-B2", "Beta Freight", "2026-12-12", 0, "ON_TIME"),
    ])

    cur.executemany("INSERT INTO inventory VALUES (?, ?, ?, ?, ?)", [
        ("SKU-A1", "Hydraulic Valve", 40, 15, 60),
        ("SKU-B2", "Steel Bearing", 300, 20, 100),
    ])

    cur.executemany("INSERT INTO suppliers VALUES (?, ?, ?, ?, ?)", [
        ("FastTrack Parts", "SKU-A1", 2, 48.50, "orders@fasttrack.example"),
        ("Global Industrial", "SKU-A1", 4, 41.00, "sales@globalind.example"),
    ])

    conn.commit()
    conn.close()
    print("Database created and seeded successfully.")

init_db()

# --- Section 5 ---
import json
from datetime import datetime, timedelta

def get_at_risk_shipments():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT s.shipment_id, s.sku, i.product_name, s.supplier,
               s.expected_eta, s.delay_days, i.units_on_hand, i.daily_burn_rate
        FROM shipments s
        JOIN inventory i ON s.sku = i.sku
        WHERE s.delay_days > 0 OR i.units_on_hand < i.reorder_point
    """)
    rows = cur.fetchall()
    conn.close()

    results = []
    for r in rows:
        days_of_cover = round(r[6] / r[7], 1)
        results.append({
            "shipment_id": r[0],
            "sku": r[1],
            "product": r[2],
            "supplier": r[3],
            "original_eta": r[4],
            "delay_days": r[5],
            "units_on_hand": r[6],
            "days_of_stock_left": days_of_cover
        })
    return json.dumps(results)

def query_alternative_suppliers(sku: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT supplier_name, lead_time_days, unit_cost, contact_email
        FROM suppliers
        WHERE sku = ?
        ORDER BY lead_time_days ASC
    """, (sku,))
    rows = cur.fetchall()
    conn.close()

    results = [
        {
            "supplier": r[0],
            "lead_time_days": r[1],
            "unit_cost": r[2],
            "email": r[3]
        }
        for r in rows
    ]
    return json.dumps(results)

def recalculate_eta(shipment_id: str, delay_days: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT expected_eta FROM shipments WHERE shipment_id = ?", (shipment_id,))
    row = cur.fetchone()

    if not row:
        conn.close()
        return json.dumps({"error": f"Shipment {shipment_id} not found"})

    old_date = datetime.strptime(row[0], "%Y-%m-%d")
    new_eta = (old_date + timedelta(days=delay_days)).strftime("%Y-%m-%d")

    cur.execute("UPDATE shipments SET expected_eta = ? WHERE shipment_id = ?", (new_eta, shipment_id))
    conn.commit()
    conn.close()
    return json.dumps({"shipment_id": shipment_id, "new_eta": new_eta})

def draft_escalation_email(recipient: str, subject: str, body: str):
    draft_text = f"TO: {recipient}\nSUBJECT: {subject}\n\n{body}\n"
    with open("escalation_draft.txt", "w") as f:
        f.write(draft_text)
    return json.dumps({"status": "draft_saved", "file": "escalation_draft.txt"})

# --- Section 6 ---
TOOL_MAP = {
    "get_at_risk_shipments": get_at_risk_shipments,
    "query_alternative_suppliers": query_alternative_suppliers,
    "recalculate_eta": recalculate_eta,
    "draft_escalation_email": draft_escalation_email,
}

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_at_risk_shipments",
            "description": "Check the database for delayed shipments or low-inventory SKUs.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_alternative_suppliers",
            "description": "Find backup suppliers for a given SKU, sorted by fastest lead time.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string", "description": "The product SKU, e.g. SKU-A1"}
                },
                "required": ["sku"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "recalculate_eta",
            "description": "Recalculate and update a shipment's ETA in the database given delay_days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "shipment_id": {"type": "string", "description": "The shipment ID, e.g. SHP-101"},
                    "delay_days": {"type": "integer", "description": "Number of days the shipment is delayed"}
                },
                "required": ["shipment_id", "delay_days"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "draft_escalation_email",
            "description": "Save an escalation email draft to a file for human review.",
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient": {"type": "string", "description": "Email address of the recipient"},
                    "subject": {"type": "string", "description": "Email subject line"},
                    "body": {"type": "string", "description": "Full body of the escalation email"}
                },
                "required": ["recipient", "subject", "body"]
            }
        }
    }
]

# --- Section 7 ---
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

SYSTEM_PROMPT = """
You are a Supply Chain Operations Agent.
Follow these rules strictly:
1. Always inspect the database first using get_at_risk_shipments.
2. If no shipments are at risk, stop immediately and report that all shipments are healthy.
3. For any delayed shipment with stockout risk, recalculate its ETA and query alternative suppliers.
4. Draft an escalation email to operations@company.example summarizing the risk, the new ETA, and the fastest backup supplier.
5. Finish with a concise executive summary of the actions you took.
"""

def run_agent(user_prompt: str, max_steps: int = 8):
    messages = [
        {"role": "system", "content": OPTIMIZED_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt}
    ]

    for step in range(max_steps):
        response = client.chat.completions.create(
            model="models/gemini-3.5-flash-lite",
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto"
        )

        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            return msg.content

        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            print(f"[Step {step + 1}] Agent calling -> {tool_name}({tool_args})")

            tool_function = TOOL_MAP[tool_name]
            tool_result = tool_function(**tool_args)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

    return "Stopped: reached max_steps without finishing."

# --- Section 8 ---
if __name__ == "__main__":
    report = run_agent("Monitor current shipments for delays or stockout risks and prepare resolution steps.")

    print("\n================ FINAL AGENT REPORT ================\n")
    print(report)

    print("\n================ SAVED EMAIL DRAFT ================\n")
    if os.path.exists("escalation_draft.txt"):
        with open("escalation_draft.txt", "r") as f:
            print(f.read())
    else:
        print("No escalation email was drafted.")