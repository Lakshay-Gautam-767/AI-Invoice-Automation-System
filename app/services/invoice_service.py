import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from sqlalchemy.orm import Session
from ..config import settings
from ..database import Invoice, InvoiceItem
from ..schemas import InvoiceCreate, ValidationIssue

MONEY = Decimal("0.01")

def money(value: Decimal) -> Decimal:
    return value.quantize(MONEY, rounding=ROUND_HALF_UP)

def next_invoice_number(db: Session) -> str:
    today = datetime.utcnow().strftime("%Y%m%d")
    count = db.query(Invoice).filter(Invoice.invoice_number.like(f"INV-{today}-%")).count() + 1
    return f"INV-{today}-{count:04d}"

def calculate(invoice: InvoiceCreate):
    subtotal = Decimal("0")
    tax_total = Decimal("0")
    calculated = []
    for item in invoice.items:
        line_subtotal = money(item.quantity * item.unit_price)
        tax_amount = money(line_subtotal * item.tax_rate / Decimal("100"))
        line_total = money(line_subtotal + tax_amount)
        subtotal += line_subtotal
        tax_total += tax_amount
        calculated.append((item, line_subtotal, tax_amount, line_total))
    return money(subtotal), money(tax_total), money(subtotal + tax_total), calculated

def validate_invoice(invoice: Invoice) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if not invoice.customer_name.strip():
        issues.append(ValidationIssue(field="customer_name", message="Customer name is required"))
    if not invoice.items:
        issues.append(ValidationIssue(field="items", message="At least one item is required"))
    subtotal = sum((Decimal(str(i.line_subtotal)) for i in invoice.items), Decimal("0"))
    tax = sum((Decimal(str(i.tax_amount)) for i in invoice.items), Decimal("0"))
    total = sum((Decimal(str(i.line_total)) for i in invoice.items), Decimal("0"))
    if money(subtotal) != money(invoice.subtotal):
        issues.append(ValidationIssue(field="subtotal", message="Subtotal does not match item calculations"))
    if money(tax) != money(invoice.tax_total):
        issues.append(ValidationIssue(field="tax_total", message="Tax total does not match item calculations"))
    if money(subtotal + tax) != money(invoice.total):
        issues.append(ValidationIssue(field="total", message="Total does not match subtotal plus tax"))
    if invoice.due_date and invoice.due_date < invoice.invoice_date:
        issues.append(ValidationIssue(field="due_date", message="Due date cannot be before invoice date"))
    return issues

def generate_pdf(invoice: Invoice) -> str:
    path = Path(settings.invoice_storage_dir) / f"{invoice.invoice_number}.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=18*mm)
    styles = getSampleStyleSheet()
    story = [Paragraph("<b>INVOICE</b>", styles["Title"]), Spacer(1, 6*mm), Paragraph(f"<b>Invoice No:</b> {invoice.invoice_number}<br/><b>Date:</b> {invoice.invoice_date}<br/><b>Due Date:</b> {invoice.due_date or 'N/A'}", styles["Normal"]), Spacer(1, 5*mm), Paragraph(f"<b>Bill To:</b><br/>{invoice.customer_name}<br/>{invoice.customer_email or ''}<br/>{invoice.customer_address or ''}", styles["Normal"]), Spacer(1, 7*mm)]
    rows = [["Description", "Qty", "Unit Price", "Tax %", "Tax", "Total"]]
    for item in invoice.items:
        rows.append([item.description, str(item.quantity), f"{invoice.currency} {item.unit_price}", f"{item.tax_rate}%", f"{invoice.currency} {item.tax_amount}", f"{invoice.currency} {item.line_total}"])
    rows += [["", "", "", "", "Subtotal", f"{invoice.currency} {invoice.subtotal}"], ["", "", "", "", "Tax Total", f"{invoice.currency} {invoice.tax_total}"], ["", "", "", "", "Grand Total", f"{invoice.currency} {invoice.total}"]]
    table = Table(rows, colWidths=[58*mm, 15*mm, 28*mm, 18*mm, 25*mm, 28*mm])
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1f4e78")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.4, colors.grey), ("ALIGN", (1,1), (-1,-1), "RIGHT"), ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"), ("FONTNAME", (-2,-3), (-1,-1), "Helvetica-Bold"), ("BACKGROUND", (-2,-3), (-1,-1), colors.HexColor("#eaf2f8"))]))
    story.append(table)
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(f"Payment method: {invoice.payment_method or 'Not specified'}", styles["Normal"]))
    doc.build(story)
    return str(path)
