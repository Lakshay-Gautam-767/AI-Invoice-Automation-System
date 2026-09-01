# AI Invoice Automation System

A production-oriented backend service for automating invoice processing from document ingestion to validated PDF generation and database persistence.

The system accepts structured invoice data as well as PDF, CSV, and text-based documents. It extracts the required invoice fields, calculates totals using deterministic financial rules, validates the resulting invoice, generates a downloadable PDF, and stores invoice records with their line items in MySQL.

## Overview

Invoice processing often involves repetitive data entry, tax calculations, validation, document generation, and database updates. This service brings these operations into a single API-driven workflow while separating AI-assisted extraction from business-critical financial calculations.

For unstructured documents, Gemini is used to identify invoice fields. All monetary calculations are performed independently by backend logic using decimal arithmetic, making the final totals predictable, auditable, and easier to validate.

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
    Subtotal | Tax | Total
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

## Features

- Creates invoices from structured JSON payloads.
- Processes one or multiple PDF, CSV, and TXT files through a single endpoint.
- Extracts invoice fields from unstructured documents using the Gemini API.
- Extracts text from text-based PDFs using PyPDF.
- Calculates line subtotals, tax amounts, and grand totals with `Decimal` precision.
- Validates customer details, line items, tax values, totals, and due dates.
- Generates downloadable PDF invoices using ReportLab.
- Generates unique invoice numbers such as `INV-20260826-0001`.
- Stores invoice headers and line items in MySQL through SQLAlchemy.
- Provides interactive API documentation through Swagger UI and OpenAPI.
- Includes an executable SQL schema for database initialization.
- Includes automated API tests for the primary invoice workflow.

## Technology Stack

| Category | Technology |
| --- | --- |
| Language | Python 3.10+ |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| AI-assisted extraction | Gemini API |
| PDF text extraction | PyPDF |
| PDF generation | ReportLab |
| ORM | SQLAlchemy |
| Database | MySQL |
| MySQL driver | PyMySQL |
| Validation | Pydantic |
| Testing | Pytest, HTTPX |
| API documentation | Swagger UI, OpenAPI |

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
└── README.md
```

## Requirements

Before running the service, install the following:

- Python 3.10 or newer
- MySQL Server 8.0 or a compatible MySQL installation
- A Gemini API key for AI-assisted extraction from unstructured documents

Structured JSON and CSV processing can be used without Gemini. Unstructured document extraction requires a configured Gemini API key.

## Installation

Clone the repository and move into the project directory:

```bash
git clone <repository-url>
cd invoice_automation
```

Create and activate a virtual environment.

### Windows

```powershell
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

## Database Setup

Start MySQL and execute the schema file from the project root:

```bash
mysql -u root -p < schema.sql
```

The schema creates the following database objects:

| Object | Purpose |
| --- | --- |
| `invoice_db` | Application database |
| `invoices` | Customer details, invoice totals, status, and generated PDF metadata |
| `invoice_items` | Product or service line items and calculated amounts |

The relationship between `invoices` and `invoice_items` is one-to-many: one invoice can contain multiple line items.

## Environment Configuration

Create a `.env` file from the provided template:

```bash
cp .env.example .env
```

Configure the database connection and Gemini integration:

```env
DATABASE_URL=mysql+pymysql://invoice_user:<password>@127.0.0.1:3306/invoice_db
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=gemini-2.0-flash
```

Replace the placeholder values with your own credentials. **Never commit database passwords, API keys, or `.env` files to GitHub.**

If a database password contains special characters, URL-encode them in the connection string. For example, `@` should be represented as `%40`.

## Running the API

Start the development server from the project root:

```bash
python -m uvicorn app.main:app --reload
```

The service will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

The service health endpoint is:

```text
http://127.0.0.1:8000/health
```

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Checks whether the service is running. |
| `POST` | `/api/v1/invoices` | Creates an invoice from structured JSON data. |
| `POST` | `/api/v1/invoices/process` | Processes one or multiple PDF, CSV, or TXT files. |
| `GET` | `/api/v1/invoices` | Lists stored invoices. |
| `GET` | `/api/v1/invoices/{invoice_id}` | Retrieves a specific invoice. |
| `POST` | `/api/v1/invoices/{invoice_id}/validate` | Revalidates an invoice. |
| `GET` | `/api/v1/invoices/{invoice_id}/pdf` | Downloads the generated invoice PDF. |

## Create an Invoice from JSON

Send a `POST` request to `/api/v1/invoices` with an invoice payload:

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

The calculation engine independently derives the totals:

```text
Subtotal:    INR  3,700.00
Tax:         INR    666.00
Grand Total: INR  4,366.00
```

## Process Uploaded Documents

Use `POST /api/v1/invoices/process` to upload one or multiple files. Supported formats are PDF, CSV, and TXT.

Structured text files may contain JSON invoice data:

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

For unstructured PDF or text documents, the extraction service uses Gemini when `GEMINI_API_KEY` is configured. Without a key, structured JSON and CSV processing remain available, along with a limited text parser.

## Validation and Reliability

The application does not delegate financial arithmetic to the language model. The backend independently calculates and verifies every line item, tax amount, subtotal, and grand total.

Validation covers:

- Required customer information.
- Presence of invoice line items.
- Quantity and unit-price constraints.
- Tax-rate and tax-total consistency.
- Subtotal and grand-total consistency.
- Invoice-date and due-date validity.

An invoice receives the status `validated` when all checks pass. If one or more checks fail, the status is set to `validation_failed`.

## Generated PDF Invoices

After an invoice is created successfully, the service generates a PDF containing the invoice number, dates, customer details, line items, tax values, subtotal, grand total, and payment method.

The generated document can be downloaded through:

```text
GET /api/v1/invoices/{invoice_id}/pdf
```

Generated files are stored in `storage/generated/`. For a production deployment, this directory can be replaced with object storage such as Amazon S3 or another managed file-storage service.

## Reset Invoice Data

To remove all existing records from both invoice tables while preserving the schema, run the following commands after selecting the application database:

```sql
USE invoice_db;
SET FOREIGN_KEY_CHECKS = 0;
TRUNCATE TABLE invoice_items;
TRUNCATE TABLE invoices;
SET FOREIGN_KEY_CHECKS = 1;
```

This operation permanently deletes the stored records and resets the auto-increment counters. Do not execute it against production data without a verified backup.

## Testing

Run the automated test suite from the project root:

```bash
pytest -q
```

The tests cover the health endpoint, JSON invoice creation, tax and total calculations, invoice validation, PDF generation, and structured document processing.

## Production Considerations

Before deploying the service in a production environment, consider adding authentication and role-based access control, database migrations, structured logging, monitoring, rate limiting, audit trails, secure file handling, background processing for large document batches, and cloud object storage for generated PDFs.

Sensitive customer and invoice information should be protected through appropriate access controls, encryption, retention policies, and secure secret management.

## License

Add an appropriate open-source license before distributing the project publicly.
