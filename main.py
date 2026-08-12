"""
Main pipeline — runs one invoice through all 4 stages end-to-end.
"""
import argparse

from ingestion import ingest_invoice
from validation import validate_invoice
from approval import approve_invoice
from payment import process_payment
from console_ui import stage_header, show_json, show_final_status, console, _RICH


def run_pipeline(invoice_path: str) -> dict:
    if _RICH:
        console.rule(f"[bold white on blue] {invoice_path} [/bold white on blue]")
    else:
        print(f"=== Processing {invoice_path} ===")

    stage_header(1, "Ingestion")
    fields = ingest_invoice(invoice_path)
    show_json("Extracted fields", fields)

    stage_header(2, "Validation")
    validation_result = validate_invoice(fields)
    show_json("Validation result", validation_result)

    stage_header(3, "Approval")
    approval_result = approve_invoice(fields, validation_result)
    show_json("Approval decision", approval_result)

    stage_header(4, "Payment")
    payment_result = process_payment(fields, approval_result)
    show_json("Payment result", payment_result)

    show_final_status(payment_result["payment_status"], fields.get("vendor") or "Unknown vendor",
                       fields.get("amount"))

    return {
        "invoice": fields,
        "validation": validation_result,
        "approval": approval_result,
        "payment": payment_result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process a single invoice end-to-end.")
    parser.add_argument("--invoice_path", required=True, help="Path to the invoice file")
    args = parser.parse_args()

    run_pipeline(args.invoice_path)
