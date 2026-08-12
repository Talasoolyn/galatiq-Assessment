"""
Validation agent:
Takes the structured fields from the ingestion agent and checks them
against inventory.db.
"""
import sqlite3


def get_inventory(db_path: str = "inventory.db") -> dict:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    rows = cursor.execute("SELECT item, stock FROM inventory").fetchall()
    conn.close()
    return dict(rows)


def validate_invoice(fields: dict, db_path: str = "inventory.db") -> dict:
    """
    Check an ingested invoice's line items against inventory.
    """
    inventory = get_inventory(db_path)
    issues = []
    requested = {}

    for line in fields.get("items", []):
        name = line.get("item")
        qty = line.get("quantity")

        if not name:
            issues.append("A line item is missing an item name.")
            continue
        if qty is None:
            issues.append(f"{name}: missing quantity.")
            continue
        if qty < 0:
            issues.append(f"{name}: negative quantity ({qty}) — data integrity issue.")
            continue

        requested[name] = requested.get(name, 0) + qty

    for name, qty in requested.items():
        if name not in inventory:
            issues.append(f"{name}: unknown item, not found in inventory.")
            continue

        stock = inventory[name]
        if stock == 0:
            issues.append(f"{name}: zero stock on record — flagged as out of stock/suspicious.")
        elif qty > stock:
            issues.append(f"{name}: requested {qty}, only {stock} in stock — stock mismatch.")

    status = "flagged" if issues else "passed"
    return {"status": status, "issues": issues, "requested_quantities": requested}


if __name__ == "__main__":
    sample_ingested_invoice = {
        "vendor": "Gadgets Co.",
        "amount": 15000,
        "items": [{"item": "GadgetX", "quantity": 20}],
        "due_date": "2026-01-30",
        "notes": "typo-ridden header",
        "_source_file": "invoice_1002.txt",
    }
    import json
    print(json.dumps(validate_invoice(sample_ingested_invoice), indent=2))
