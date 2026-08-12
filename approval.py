"""
Approval agent:
Simulates a VP-level approve/reject decision
"""
import os
import json
from openai import OpenAI

_api_key = os.environ.get("XAI_API_KEY")
if not _api_key:
    raise RuntimeError(
        "XAI_API_KEY is not set. In your terminal, run:\n"
        "  export XAI_API_KEY=\"xai-...\"\n"
        "then re-run this script from the same terminal window."
    )

client = OpenAI(api_key=_api_key, base_url="https://api.x.ai/v1")
MODEL = "grok-4.6"

SCRUTINY_THRESHOLD = 10_000 

APPROVAL_PROMPT = """You are simulating a VP reviewing an invoice for approval.

Invoice details:
{invoice_json}

Validation results (automated check against inventory):
{validation_json}

This invoice requires {scrutiny_level} scrutiny (amount is {comparison} ${threshold:,}).

Company policy:
- Invoices flagged with unknown items, zero-stock/suspicious items, or data
  integrity issues (like negative quantities) should generally be REJECTED
  unless there is a clear, reasonable explanation.
- Small stock mismatches may still be approved with a note, at your discretion.
- Invoices under high scrutiny should be reasoned through more carefully and
  conservatively.

Think through this step by step, then give your decision. Respond ONLY with
JSON in exactly this shape, no extra commentary, no markdown fences:
{{"decision": "approved" or "rejected", "reasoning": string}}
"""

CRITIQUE_PROMPT = """You previously made this approval decision:
{initial_decision_json}

Original context you were given:
{invoice_json}
{validation_json}

Before finalizing, double check your own reasoning: did you weigh the
validation issues appropriately? Are you being too lenient or too strict
given the scrutiny level? If you still agree with your original decision,
keep it — don't change it just for the sake of changing it.

Respond ONLY with JSON in exactly this shape:
{{"decision": "approved" or "rejected", "reasoning": string, "self_check_notes": string}}
"""


def _call_grok(prompt: str) -> dict:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are a careful, reasoned financial approver. "
                            "Always respond with valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    content = response.choices[0].message.content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:]
    return json.loads(content)


def approve_invoice(fields: dict, validation_result: dict) -> dict:
    amount = fields.get("amount") or 0
    scrutiny_level = "high" if amount > SCRUTINY_THRESHOLD else "standard"
    comparison = "over" if amount > SCRUTINY_THRESHOLD else "under or at"

    # Initial decision
    initial_prompt = APPROVAL_PROMPT.format(
        invoice_json=json.dumps(fields, indent=2),
        validation_json=json.dumps(validation_result, indent=2),
        scrutiny_level=scrutiny_level,
        comparison=comparison,
        threshold=SCRUTINY_THRESHOLD,
    )
    initial_decision = _call_grok(initial_prompt)

    # Self-critique before finalizing
    critique_prompt = CRITIQUE_PROMPT.format(
        initial_decision_json=json.dumps(initial_decision, indent=2),
        invoice_json=json.dumps(fields, indent=2),
        validation_json=json.dumps(validation_result, indent=2),
    )
    final_decision = _call_grok(critique_prompt)

    # Setting the scrutiny level
    final_decision["scrutiny_level"] = scrutiny_level
    final_decision["_initial_decision"] = initial_decision 

    return final_decision


if __name__ == "__main__":
    # Manual test using Invoice 1002 results from ingestion and validation
    sample_fields = {
        "vendor": "Gadgets Co.",
        "amount": 15000,
        "items": [{"item": "GadgetX", "quantity": 20}],
        "due_date": "2026-01-30",
    }
    sample_validation = {
        "status": "flagged",
        "issues": ["GadgetX: requested 20, only 5 in stock — stock mismatch."],
        "requested_quantities": {"GadgetX": 20},
    }
    result = approve_invoice(sample_fields, sample_validation)
    print(json.dumps(result, indent=2))
