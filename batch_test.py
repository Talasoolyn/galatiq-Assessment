"""
Batch test:
Runs the full pipeline against every sample invoice and prints
a color-coded summary table.
"""
import csv
import glob
import os
import traceback

from main import run_pipeline
from console_ui import render_batch_table, error_line, console, _RICH

INVOICE_DIR = "data/invoices"
OUTPUT_DIR = "data/output"
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "batch_summary.csv")

def main():
    files = sorted(glob.glob(f"{INVOICE_DIR}/*"))
    if _RICH:
        console.print(f"[bold]Found {len(files)} invoice files.[/bold]\n")
    else:
        print(f"Found {len(files)} invoice files.\n")

    summary_rows = []

    for filepath in files:
        try:
            result = run_pipeline(filepath)
            vendor = result["invoice"].get("vendor") or "?"
            status = result["validation"].get("status") or "?"
            decision = result["approval"].get("decision") or "?"
            payment_status = result["payment"].get("payment_status") or "?"
            issues = "; ".join(result["validation"].get("issues") or []) or "none"
            summary_rows.append(
                (filepath, vendor, status, decision, payment_status, issues)
            )
        except Exception as e:
            summary_rows.append((filepath, "?", "ERROR", "ERROR", "ERROR", str(e)))
            error_line(filepath, e)
            traceback.print_exc()

    # Render the compact summary table.
    if _RICH:
        console.rule("[bold]Summary[/bold]")
    else:
        print("\n\n" + "=" * 100)
        print("SUMMARY")
        print("=" * 100)
    render_batch_table(summary_rows)

    _write_csv(summary_rows)


def _write_csv(rows) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "vendor", "validation", "decision", "payment_status", "issues"])
        writer.writerows(rows)

    if _RICH:
        console.print(f"\n[dim]Full results written to {OUTPUT_CSV}[/dim]")
    else:
        print(f"\nFull results written to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
