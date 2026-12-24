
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
- FastAPI (planned)
- Requests
- SQLite (planned)
- HTML, CSS and JavaScript (planned)
- LLM API (planned)

## Current Progress

### Stage 1: TMS Connection

- [x] TMS tenant creation
- [x] API key generation and secure local storage
- [x] Fetch NDR events
- [x] Fetch shipment details
- [x] Test NDR pagination

## Project Structure

```text
dellivery-ndr-rescue/
├── scripts/
│   ├── create_tenant.py
│   ├── fetch_ndr.py
│   ├── fetch_shipment.py
│   └── test_pagination.py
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

Currently in Stage 1: Environment setup and TMS integration.

More features and documentation will be added as development progresses.
