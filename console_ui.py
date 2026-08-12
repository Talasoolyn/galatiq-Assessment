"""
console_ui:
Shared terminal presentation helpers.
"""
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich.syntax import Syntax
    from rich import box
    _RICH = True
    console = Console()
except ImportError: 
    _RICH = False
    console = None


STAGE_LABELS = {
    1: "Ingestion",
    2: "Validation",
    3: "Approval",
    4: "Payment",
}


def stage_header(step: int, title: str) -> None:
    if _RICH:
        console.rule(f"[bold cyan]Step {step}/4 — {title}[/bold cyan]")
    else:
        print(f"\n[{step}/4] {title}...")


def show_json(label: str, data: dict) -> None:
    import json as _json
    text = _json.dumps(data, indent=2, default=str)
    if _RICH:
        console.print(Panel(Syntax(text, "json", theme="ansi_dark", word_wrap=True),
                             title=label, border_style="grey50", expand=False))
    else:
        print(text)


def show_final_status(payment_status: str, vendor: str, amount) -> None:
    paid = payment_status == "paid"
    if _RICH:
        style = "bold green" if paid else "bold red"
        icon = "✅ PAID" if paid else "❌ NOT PAID"
        console.print(Panel(f"{icon}  —  {vendor}  (${amount:,})" if amount else f"{icon}  —  {vendor}",
                             border_style="green" if paid else "red"))
    else:
        print(f"\n=== Done: {payment_status.upper()} ===")


def render_batch_table(rows: list) -> None:
    if not _RICH:
        for filepath, vendor, val_status, decision, pay_status, issues in rows:
            print(f"{filepath:<45} | {vendor:<25} | validation={val_status:<8} "
                  f"| decision={decision:<9} | payment={pay_status:<9}")
            if issues != "none":
                print(f"    issues: {issues}")
        return

    table = Table(title="Batch Run Summary", box=box.ROUNDED, show_lines=False)
    table.add_column("File", style="dim", overflow="fold")
    table.add_column("Vendor", overflow="fold")
    table.add_column("Validation", justify="center")
    table.add_column("Decision", justify="center")
    table.add_column("Payment", justify="center")
    table.add_column("Issues", overflow="fold")

    for filepath, vendor, val_status, decision, pay_status, issues in rows:
        val_style = "yellow" if val_status == "flagged" else "green" if val_status == "passed" else "red"
        dec_style = "green" if decision == "approved" else "red" if decision == "rejected" else "bright_red"
        pay_style = "green" if pay_status == "paid" else "grey50" if pay_status == "not_paid" else "bright_red"

        table.add_row(
            filepath,
            vendor,
            f"[{val_style}]{val_status}[/{val_style}]",
            f"[{dec_style}]{decision}[/{dec_style}]",
            f"[{pay_style}]{pay_status}[/{pay_style}]",
            issues if issues != "none" else "[dim]—[/dim]",
        )

    console.print(table)

    total = len(rows)
    errors = sum(1 for r in rows if r[2] == "ERROR")
    approved = sum(1 for r in rows if r[3] == "approved")
    rejected = sum(1 for r in rows if r[3] == "rejected")
    console.print(
        f"[bold]{total}[/bold] invoices processed — "
        f"[green]{approved} approved[/green], "
        f"[red]{rejected} rejected[/red], "
        f"[bright_red]{errors} errors[/bright_red]"
    )


def error_line(filepath: str, exc: Exception) -> None:
    if _RICH:
        console.print(f"[bold bright_red]!! {filepath} raised an exception:[/bold bright_red] {exc}")
    else:
        print(f"\n!! {filepath} raised an exception: {exc}")
