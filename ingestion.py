"""
Ingestion agent:
Takes an invoice file in supported formats (txt, json, csv, xml, pdf)
and turn it into a clean, consistent set of fields: vendor, amount, items,
and due date.
"""
import os
import json
import csv
import xml.etree.ElementTree as ET
from openai import OpenAI

_api_key = os.environ.get("XAI_API_KEY")
if not _api_key:
    raise RuntimeError(
        "XAI_API_KEY is not set. In your terminal, run:\n"
        "  export XAI_API_KEY=\"xai-...\"\n"
        "then re-run this script from the same terminal window."
    )

client = OpenAI(
    api_key=_api_key,
    base_url="https://api.x.ai/v1",
)

MODEL = "grok-4.6"


def read_raw_text(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".txt":
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()

    if ext == ".json":
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return json.dumps(data, indent=2)

    if ext == ".csv":
        with open(filepath, "r", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        return "\n".join(",".join(row) for row in rows)

    if ext == ".xml":
        tree = ET.parse(filepath)
        return ET.tostring(tree.getroot(), encoding="unicode")

    if ext == ".pdf":
        import pdfplumber
        text_parts = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                text_parts.append(page.extract_text() or "")
        return "\n".join(text_parts)

    raise ValueError(f"Unsupported file type: {ext}")


EXTRACTION_PROMPT = """You are an invoice-processing assistant. Extract the following fields \
from the raw invoice text below, even if the text is messy, has typos, missing data, \
abbreviations, or unusual formatting.

Return ONLY valid JSON with exactly this shape, no extra commentary, no markdown fences:
{{
  "vendor": string or null,
  "amount": number or null,
  "items": [{{"item": string, "quantity": number}}],
  "due_date": string or null,
  "notes": string
}}

"notes" should flag anything suspicious, missing, or unclear (e.g. negative quantity,
urgent-payment pressure language, unusually vague vendor info).

Raw invoice text:
---
{raw_text}
---
"""


def extract_invoice_fields(raw_text: str) -> dict:
    """ Asks Grok to turn raw text into the 4 structured fields."""
    prompt = EXTRACTION_PROMPT.format(raw_text=raw_text)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "You extract structured data from messy business documents "
                            "and always respond with valid JSON only.",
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


def ingest_invoice(filepath: str) -> dict:
    """Full pipeline for one file"""
    raw_text = read_raw_text(filepath)
    fields = extract_invoice_fields(raw_text)
    fields["_source_file"] = os.path.basename(filepath)
    return fields


if __name__ == "__main__":
    import sys
    filepath = sys.argv[1] if len(sys.argv) > 1 else "data/invoices/invoice_1001.txt"
    result = ingest_invoice(filepath)
    print(json.dumps(result, indent=2))
