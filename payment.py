"""
Payment step:
If the invoice was approved, "pay" it. If it was rejected, log why instead of paying.
"""

def mock_payment(vendor: str, amount: float) -> dict:
    print(f"Paid {amount} to {vendor}")
    return {"status": "success"}


def process_payment(fields: dict, approval_result: dict) -> dict:
    if approval_result.get("decision") == "approved":
        result = mock_payment(fields.get("vendor"), fields.get("amount"))
        return {"payment_status": "paid", "payment_result": result}

    return {
        "payment_status": "not_paid",
        "reason": approval_result.get("reasoning", "No reasoning provided."),
    }
