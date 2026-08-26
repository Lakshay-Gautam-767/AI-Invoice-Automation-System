import os
os.environ["DATABASE_URL"] = "sqlite:///./test_invoices.db"
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db

init_db()
client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_create_validate_and_download():
    payload = {"customer_name":"Acme Ltd","customer_email":"billing@acme.test","currency":"INR","items":[{"description":"Consulting","quantity":2,"unit_price":1000,"tax_rate":18}]}
    response = client.post("/api/v1/invoices", json=payload)
    assert response.status_code == 201
    invoice = response.json()
    assert invoice["subtotal"] == "2000.00"
    assert invoice["tax_total"] == "360.00"
    assert invoice["total"] == "2360.00"
    check = client.post(f"/api/v1/invoices/{invoice['id']}/validate")
    assert check.status_code == 200
    assert check.json()["valid"] is True
    pdf = client.get(f"/api/v1/invoices/{invoice['id']}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"

def test_process_json_document():
    document = b'{"customer_name":"JSON Customer","currency":"INR","items":[{"description":"License","quantity":1,"unit_price":500,"tax_rate":5}]}'
    response = client.post("/api/v1/invoices/process", files={"files": ("invoice.txt", document, "text/plain")})
    assert response.status_code == 201, response.text
    assert response.json()["validation"][0]["valid"] is True
