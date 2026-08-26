import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload
from pypdf import PdfReader
from .database import Invoice, InvoiceItem, get_db, init_db
from .schemas import InvoiceCreate, InvoiceOut, ProcessOut, ValidationOut, ValidationIssue
from .services.invoice_service import calculate, generate_pdf, next_invoice_number, validate_invoice
from .services.extraction_service import extract_invoice_data

app = FastAPI(title="AI Auto-Invoicing Backend", version="1.0.0", description="Backend-only invoice extraction, generation, validation, storage, and PDF download API.")

@app.on_event("startup")
def startup():
    init_db()

def create_invoice(db: Session, payload: InvoiceCreate, source_filename: str | None = None) -> Invoice:
    subtotal, tax_total, total, calculated = calculate(payload)
    invoice = Invoice(invoice_number=next_invoice_number(db), customer_name=payload.customer_name, customer_email=payload.customer_email, customer_address=payload.customer_address, invoice_date=payload.invoice_date, due_date=payload.due_date, currency=payload.currency, payment_method=payload.payment_method, subtotal=subtotal, tax_total=tax_total, total=total, status="generated", source_filename=source_filename)
    for item, line_subtotal, tax_amount, line_total in calculated:
        invoice.items.append(InvoiceItem(description=item.description, quantity=item.quantity, unit_price=item.unit_price, tax_rate=item.tax_rate, line_subtotal=line_subtotal, tax_amount=tax_amount, line_total=line_total))
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    invoice.pdf_path = generate_pdf(invoice)
    db.commit()
    return invoice

def get_invoice(db: Session, invoice_id: int) -> Invoice:
    invoice = db.query(Invoice).options(joinedload(Invoice.items)).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(404, "Invoice not found")
    return invoice

@app.get("/health")
def health():
    return {"status": "ok", "service": "ai-auto-invoicing"}

@app.post("/api/v1/invoices", response_model=InvoiceOut, status_code=201)
def generate_invoice(payload: InvoiceCreate, db: Session = Depends(get_db)):
    return create_invoice(db, payload)

@app.post("/api/v1/invoices/process", response_model=ProcessOut, status_code=201)
async def process_documents(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    if not files:
        raise HTTPException(400, "At least one PDF, CSV, or text file is required")
    created, validations = [], []
    for upload in files:
        raw = await upload.read()
        try:
            data = extract_invoice_data(raw, upload.filename or "uploaded")
            invoice = create_invoice(db, InvoiceCreate.model_validate(data), upload.filename)
            issues = validate_invoice(invoice)
            invoice.status = "validated" if not issues else "validation_failed"
            db.commit()
            created.append(invoice)
            validations.append(ValidationOut(invoice_id=invoice.id, valid=not issues, issues=issues, checked_at=datetime.utcnow()))
        except Exception as exc:
            raise HTTPException(422, f"Could not process {upload.filename}: {type(exc).__name__}: {exc}") from exc
    return {"invoices": created, "validation": validations}

@app.get("/api/v1/invoices", response_model=list[InvoiceOut])
def list_invoices(db: Session = Depends(get_db)):
    return db.query(Invoice).options(joinedload(Invoice.items)).order_by(Invoice.created_at.desc()).all()

@app.get("/api/v1/invoices/{invoice_id}", response_model=InvoiceOut)
def invoice_details(invoice_id: int, db: Session = Depends(get_db)):
    return get_invoice(db, invoice_id)

@app.post("/api/v1/invoices/{invoice_id}/validate", response_model=ValidationOut)
def validate(invoice_id: int, db: Session = Depends(get_db)):
    invoice = get_invoice(db, invoice_id)
    issues = validate_invoice(invoice)
    invoice.status = "validated" if not issues else "validation_failed"
    db.commit()
    return ValidationOut(invoice_id=invoice.id, valid=not issues, issues=issues, checked_at=datetime.utcnow())

@app.get("/api/v1/invoices/{invoice_id}/pdf")
def download_pdf(invoice_id: int, db: Session = Depends(get_db)):
    invoice = get_invoice(db, invoice_id)
    if not invoice.pdf_path or not Path(invoice.pdf_path).exists():
        invoice.pdf_path = generate_pdf(invoice)
        db.commit()
    return FileResponse(invoice.pdf_path, media_type="application/pdf", filename=f"{invoice.invoice_number}.pdf")
