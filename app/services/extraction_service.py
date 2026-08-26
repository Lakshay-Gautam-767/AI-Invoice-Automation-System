import csv
import io
import json
import re
from datetime import date
from pypdf import PdfReader
import requests
from ..config import settings

REQUIRED = {"customer_name", "items"}

def _normalize_tax_rates(data: dict) -> dict:
    """Normalize decimal fractions such as 0.18 to percentage values such as 18."""
    for item in data.get("items", []):
        if item.get("tax_rate") is not None:
            rate = float(item["tax_rate"])
            if 0 < rate <= 1:
                rate *= 100
            item["tax_rate"] = rate
    return data

def _json_from_text(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("No JSON invoice data found in document")
    return json.loads(match.group(0))

def _gemini_extract(text: str) -> dict | None:
    if not settings.gemini_api_key:
        return None
    prompt = "Extract invoice data from the document. Return JSON only with customer_name, customer_email, customer_address, invoice_date, due_date, currency, payment_method, and items. Each item must contain description, quantity, unit_price, and tax_rate. Always return tax_rate as a percentage number such as 18 for 18%, never as a decimal fraction such as 0.18. Do not invent missing values.\n\nDOCUMENT:\n" + text
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    response = requests.post(url, params={"key": settings.gemini_api_key}, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}, timeout=60)
    response.raise_for_status()
    body = response.json()
    candidates = body.get("candidates", [])
    if not candidates:
        return None
    content = candidates[0].get("content", {}).get("parts", [{}])[0].get("text")
    return _json_from_text(content) if content else None

def _simple_extract(text: str) -> dict:
    data = {"currency": "INR", "invoice_date": date.today().isoformat(), "items": []}
    name = re.search(r"(?:customer|bill\s*to|name)\s*[:\-]\s*(.+)", text, re.I)
    email = re.search(r"[\w.+'-]+@[\w.-]+\.[A-Za-z]{2,}", text)
    if name: data["customer_name"] = name.group(1).strip()
    elif text.strip(): data["customer_name"] = "Extracted Customer"
    if email: data["customer_email"] = email.group(0)
    for line in text.splitlines():
        nums = re.findall(r"\d+(?:\.\d+)?", line)
        if len(nums) >= 2 and not re.search(r"subtotal|total|tax", line, re.I):
            description = re.sub(r"\d+(?:\.\d+)?", "", line).strip(" ,:-") or "Item"
            data["items"].append({"description": description, "quantity": nums[-2], "unit_price": nums[-1], "tax_rate": "0"})
    if not data["items"]:
        raise ValueError("Could not identify invoice line items; provide structured JSON or set GEMINI_API_KEY")
    return data

def _csv_extract(text: str) -> dict:
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows: raise ValueError("CSV has no rows")
    first = rows[0]
    items = [{"description": r.get("description") or r.get("product") or "Item", "quantity": r.get("quantity", 1), "unit_price": r.get("unit_price") or r.get("price") or 0, "tax_rate": r.get("tax_rate") or r.get("tax") or 0} for r in rows]
    return {"customer_name": first.get("customer_name") or first.get("customer") or "CSV Customer", "customer_email": first.get("customer_email") or first.get("email"), "currency": first.get("currency") or "INR", "invoice_date": first.get("invoice_date") or date.today().isoformat(), "items": items}

def extract_invoice_data(raw: bytes, filename: str) -> dict:
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else "txt"
    if suffix == "pdf":
        reader = PdfReader(io.BytesIO(raw))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    else:
        text = raw.decode("utf-8-sig", errors="ignore")
    if suffix == "csv":
        data = _csv_extract(text)
    elif text.lstrip().startswith("{"):
        data = _json_from_text(text)
    else:
        data = _gemini_extract(text) or _simple_extract(text)
    data = _normalize_tax_rates(data)
    missing = REQUIRED - set(data)
    if missing: raise ValueError(f"Missing required fields: {', '.join(sorted(missing))}")
    return data