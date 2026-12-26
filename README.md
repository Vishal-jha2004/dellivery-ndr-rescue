
# Dellivery NDR Rescue

An AI-powered delivery rescue system designed to help D2C brands
recover failed Cash on Delivery (COD) deliveries.

## Problem

Failed delivery attempts can result in Return to Origin (RTO),
causing additional costs for D2C brands.

This project aims to contact customers, understand delivery issues,
coordinate a successful reattempt, and update the Transport
Management System (TMS).

## Tech Stack

- Python
- Requests
- FastAPI
- SQLite
- SQLAlchemy
- Pydantic
- HTML, CSS and JavaScript (planned)
- LLM API (planned)


## Current Progress

### Stage 1: TMS Connection

- [x] TMS tenant creation
- [x] API key generation and secure local storage
- [x] Fetch NDR events
- [x] Fetch shipment details
- [x] Test NDR pagination

### Stage 2: TMS Client Integration

- [x] Reusable TMS client
- [x] Request timeout handling
- [x] API rate limiting (30 requests per minute)
- [x] GET request retries with exponential backoff
- [x] Retry-After header handling
- [x] Safe pagination with repeated-page detection
- [x] Idempotency key support for POST and PATCH
- [x] Local tests for retry, pagination, rate limiting and error handling

### Stage 3: FastAPI and SQLite Backend

- [x] Database connection setup
- [x] SQLAlchemy database models
- [x] Shipment, Conversation and Message models
- [x] Pydantic request and response schemas
- [x] Shipment APIs (create and retrieve)
- [x] Conversation APIs (create and retrieve)
- [x] Message APIs (create and retrieve)
- [x] Database relationship validation
- [x] Duplicate AWB validation
- [x] Automated API tests with isolated test database
- [x] 8 API tests passed



## Project Structure

```text
dellivery-ndr-rescue/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   └── models.py
│   ├── integrations/
│   │   ├── __init__.py
│   │   └── tms_client.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── shipments.py
│   │   ├── conversations.py
│   │   └── messages.py
│   └── schemas/
│       ├── __init__.py
│       ├── shipment.py
│       ├── conversation.py
│       └── message.py
├── scripts/
│   ├── create_tenant.py
│   ├── fetch_ndr.py
│   ├── fetch_shipment.py
│   └── test_pagination.py
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_tms_pagination.py
│   ├── test_tms_idempotency.py
│   ├── test_tms_retry.py
│   ├── test_tms_write_safety.py
│   ├── test_tms_permanent_error.py
│   ├── test_retry_after.py
│   ├── test_pagination_safety.py
│   └── test_rate_limiter.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Local Setup

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file containing:

```text
TMS_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net
TMS_API_KEY=your_api_key_here
```

5. Run the NDR fetch script:

```bash
python scripts/fetch_ndr.py
```

## Security

- API keys are stored in environment variables.
- The `.env` file must never be committed to GitHub.
- Customer personal information should not be exposed in logs.

## Project Status

Currently completed Stage 1, Stage 2 and Stage 3.

Stage 4: AI conversation agent is next.