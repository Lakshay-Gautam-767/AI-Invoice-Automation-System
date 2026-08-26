# AI Invoice Automation System

A production-oriented backend for automating invoice processing from document ingestion to validated PDF generation and MySQL persistence.

The system accepts structured invoice data as well as PDF, CSV, and text-based documents. It extracts the required business information, calculates invoice totals using deterministic financial rules, validates the result, generates a professional PDF invoice, and stores the invoice with its line items in MySQL.

## Overview

Manual invoice preparation usually involves repetitive data entry, tax calculations, validation, PDF creation, and database updates. This project brings those steps into a single API-driven workflow.

For unstructured documents, Gemini is used for document understanding and field extraction. Financial calculations are intentionally performed by backend business logic rather than delegated to the language model. This hybrid approach combines AI-based extraction with predictable and auditable calculations.

```text
PDF / CSV / TXT / JSON
          |
          v
    FastAPI Endpoints
          |
          v
 Document Extraction
   JSON | CSV | PDF | Gemini
          |
          v
 Calculation Engine
 Subtotal | Tax | Grand Total
          |
          v
 Validation Engine
          |
          v
 PDF Invoice Generator
          |
          v
 MySQL Database
 invoices + invoice_items
```

## Key Features

- Create invoices from structured JSON requests.
- Process one or multiple PDF, CSV, and TXT files through a single endpoint.
- Extract invoice fields from unstructured text using the Gemini API.
- Extract text from text-based PDFs using PyPDF.
- Calculate line subtotals, tax amounts, and grand totals with `Decimal` precision.
- Validate required fields, item calculations, tax totals, grand totals, and due dates.
- Generate downloadable PDF invoices with ReportLab.
- Generate unique invoice numbers such as `INV-20260826-0001`.
- Store invoice headers and line items in MySQL using SQLAlchemy.
- Provide interactive API documentation through Swagger UI.
- Include an executable MySQL schema file for database and table creation.
- Include automated API tests for the main invoice workflow.

## Technology Stack

| Category | Technology |
|---|---|
| Language | Python |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| AI extraction | Gemini API |
| PDF text extraction | PyPDF |
| PDF generation | ReportLab |
| ORM | SQLAlchemy |
| Database | MySQL |
| MySQL driver | PyMySQL |
| Validation | Pydantic |
| API testing | Pytest, HTTPX |
| API documentation | Swagger UI / OpenAPI |

## Project Structure

```text
invoice_automation/
├── app/
│   ├── main.py                         # FastAPI application and routes
│   ├── config.py                       # Environment and application settings
│   ├── database.py                     # MySQL engine, models, and sessions
│   ├── schemas.py                      # Pydantic request and response schemas
│   └── services/
│       ├── extraction_service.py       # JSON, CSV, PDF, TXT, and Gemini extraction
│       └── invoice_service.py           # Calculations, validation, numbering, and PDF generation
├── storage/
│   └── .gitkeep
├── tests/
│   └── test_api.py                     # Automated API tests
├── schema.sql                           # MySQL database and table definitions
├── requirements.txt                     # Python dependencies
├── .env.example                         # Environment variable template
├── pytest.ini                           # Pytest configuration
├── SIR_STATUS_SPEECH.md                 # Project explanation notes
└── README.md
```

## Requirements

Install the following before running the application:

- Python 3.10 or newer
- MySQL Server 8.0 or compatible MySQL installation
- A Gemini API key for AI extraction from unstructured documents

## Installation

Clone or download the repository and open a terminal in the project directory.

### Windows

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## MySQL Database Setup

Start MySQL Server and execute the complete `schema.sql` file in MySQL Workbench, phpMyAdmin, or the MySQL command-line client.

```bash
mysql -u root -p < schema.sql
```

The script creates the following database objects:

| Object | Purpose |
|---|---|
| `invoice_db` | Application database |
| `invoices` | Customer, invoice, totals, status, and generated PDF metadata |
| `invoice_items` | Product/service line items and calculated amounts |

The relationship between the tables is one-to-many: one invoice can contain multiple invoice items.

## Environment Configuration

Create a `.env` file in the project root by copying `.env.example`.

```env
DATABASE_URL=mysql+pymysql://invoice_user:Invoice%4012345@127.0.0.1:3306/invoice_db
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash
```

Replace the database username, password, host, port, and Gemini API key with your own values. The API key and database password must never be committed to GitHub.

If the database password contains special characters such as `@`, encode them in the connection URL. For example, `@` becomes `%40`.

## Running the API

Start the development server from the project root:

```bash
python -m uvicorn app.main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Interactive Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
http://127.0.0.1:8000/health
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Check whether the service is running |
| `POST` | `/api/v1/invoices` | Create an invoice from JSON data |
| `POST` | `/api/v1/invoices/process` | Process one or multiple PDF, CSV, or TXT files |
| `GET` | `/api/v1/invoices` | List stored invoices |
| `GET` | `/api/v1/invoices/{invoice_id}` | Retrieve one invoice |
| `POST` | `/api/v1/invoices/{invoice_id}/validate` | Revalidate an invoice |
| `GET` | `/api/v1/invoices/{invoice_id}/pdf` | Download the generated invoice PDF |

## Create an Invoice from JSON

Send a `POST` request to `/api/v1/invoices` with the following body:

```json
{
  "customer_name": "Rahul Sharma",
  "customer_email": "rahul.sharma@example.com",
  "invoice_date": "2026-08-26",
  "due_date": "2026-09-25",
  "currency": "INR",
  "payment_method": "UPI",
  "items": [
    {
      "description": "Wireless Keyboard",
      "quantity": 1,
      "unit_price": 2500,
      "tax_rate": 18
    },
    {
      "description": "Wireless Mouse",
      "quantity": 1,
      "unit_price": 1200,
      "tax_rate": 18
    }
  ]
}
```

The backend calculates:

```text
Subtotal:    INR  3,700.00
Tax:         INR    666.00
Grand Total: INR  4,366.00
```

## Process Uploaded Documents

Use `POST /api/v1/invoices/process` to upload one or multiple files. Supported formats are PDF, CSV, and TXT.

For a structured text file, the content can be JSON:

```json
{
  "customer_name": "Priya Verma",
  "customer_email": "priya.verma@example.com",
  "currency": "INR",
  "items": [
    {
      "description": "Bluetooth Speaker",
      "quantity": 1,
      "unit_price": 3500,
      "tax_rate": 18
    }
  ]
}
```

For unstructured PDF or text documents, the extraction service uses Gemini when `GEMINI_API_KEY` is configured. Without a key, structured JSON and CSV processing remain available, along with a limited text fallback parser.

## Validation and Reliability

The system does not rely on the language model for financial arithmetic. The backend independently calculates and verifies every line item and invoice total.

Validation includes required customer information, item presence, quantity and price constraints, tax calculations, subtotal consistency, grand-total consistency, and due-date validity. The invoice status is set to `validated` when all checks pass or `validation_failed` when issues are detected.

## Generated PDF

After an invoice is created, the service generates a PDF containing the invoice number, dates, customer details, line items, tax values, subtotal, grand total, and payment method. The PDF can be downloaded through `/api/v1/invoices/{invoice_id}/pdf`.

Generated files are stored locally in `storage/generated/`. In a production deployment, this can be replaced with object storage such as Amazon S3 or another managed file-storage service.

## Reset Existing Invoice Data

To remove all existing rows from both invoice tables before entering fresh demo data, execute the following commands in MySQL after selecting the application database:

```sql
USE invoice_db;
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE invoice_items;
TRUNCATE TABLE invoices;
SET FOREIGN_KEY_CHECKS = 1;
```

This clears the records and resets the auto-increment counters while keeping the table structure intact. Do not run these commands on production data unless a complete data backup has been taken.

## Testing

Run the automated test suite from the project root:

```bash
pytest -q
```

The tests cover the health endpoint, JSON invoice creation, tax and total calculations, invoice validation, PDF generation, and structured document processing.

## Future Improvements

Potential production enhancements include authentication and role-based access, database migrations, OCR for scanned image-only documents, email delivery, payment and accounting integrations, background processing for large document batches, audit logs, rate limiting, and cloud object storage for generated PDFs.

## License

This project is provided for learning, demonstration, and further development. Add an appropriate open-source license before distributing it publicly.
