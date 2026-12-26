# Dellivery NDR Rescue

An AI-powered delivery rescue system designed to help D2C brands recover failed Cash on Delivery (COD) deliveries.

## Problem

Failed delivery attempts can result in Return to Origin (RTO), causing additional costs for D2C brands.

This project aims to contact customers, understand delivery issues, coordinate a successful reattempt, and update the Transport Management System (TMS).

## Tech Stack

- Python
- Requests
- FastAPI
- SQLite
- SQLAlchemy
- Pydantic
- Groq API (LLM integration)
- Pytest
- HTML, CSS and JavaScript (planned for frontend)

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
- [x] ShipmentEvent and TMSAction models
- [x] Pydantic request and response schemas
- [x] Shipment APIs
- [x] Conversation APIs
- [x] Message APIs
- [x] Chat API
- [x] Database relationship validation
- [x] Duplicate AWB validation
- [x] Automated API tests with isolated test database

### Stage 4: AI Conversation Agent

- [x] Groq API integration
- [x] Structured AI responses using Pydantic
- [x] Delivery issue intent detection
- [x] Rescheduling intent handling
- [x] Address correction handling
- [x] Landmark and prepaid intent handling
- [x] Refusal and abuse handling
- [x] Customer opt-out intent
- [x] Conversation history support
- [x] Customer confirmation handling
- [x] Hindi and multilingual response support

### Stage 5: TMS Write-back and Shipment Timeline

- [x] Delivery reattempt scheduling
- [x] Reattempt date and slot validation
- [x] Address correction write-back
- [x] Pincode serviceability validation
- [x] COD to prepaid conversion
- [x] RTO confirmation
- [x] Customer opt-out write-back
- [x] Persistent TMS action records
- [x] Idempotency key support for write operations
- [x] Duplicate action prevention
- [x] Shipment event timeline
- [x] Automated write-back and timeline tests

**Current automated test result: 48 passed.**

### Stage 6: Customer Chat Interface (Planned)

- [ ] WhatsApp-style customer chat UI
- [ ] Backend API integration
- [ ] Customer and AI message display
- [ ] Loading and error states
- [ ] Responsive design

### Stage 7: Operations Dashboard (Planned)

- [ ] Shipment dashboard
- [ ] Conversation monitoring
- [ ] Shipment timeline view
- [ ] Conversation filters
- [ ] Human takeover
- [ ] Operational metrics

### Stage 8: Testing, Security and Deployment (Planned)

- [ ] PII masking
- [ ] STOP opt-out safety validation
- [ ] Evaluation endpoints and testing
- [ ] Final integration testing
- [ ] Deployment
- [ ] Documentation

### Stage 9: Bonus Features (Planned)

- [ ] Pincode serviceability improvements
- [ ] Hindi and Tamil native-script support improvements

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
│   │   ├── messages.py
│   │   ├── chat.py
│   │   └── events.py
│   ├── schemas/
│   │   ├── shipment.py
│   │   ├── conversation.py
│   │   ├── message.py
│   │   ├── chat.py
│   │   ├── agent.py
│   │   └── event.py
│   └── services/
│       ├── agent.py
│       ├── reattempt.py
│       └── writeback.py
├── scripts/
│   ├── create_tenant.py
│   ├── fetch_ndr.py
│   ├── fetch_shipment.py
│   └── test_pagination.py
├── tests/
│   ├── test_api.py
│   ├── test_confirmation.py
│   ├── test_reattempt.py
│   ├── test_writeback.py
│   ├── test_timeline.py
│   ├── test_persistent_idempotency.py
│   └── [TMS integration and safety tests]
├── .env
├── .gitignore
├── requirements.txt
├── README.md
└── dellivery.db
```

## Local Setup

1. Clone the repository:

```bash
git clone https://github.com/Vishal-jha2004/dellivery-ndr-rescue.git
cd dellivery-ndr-rescue
```

2. Create and activate a Python virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file containing:

```text
TMS_BASE_URL=https://d2fx6o52qv8n2b.cloudfront.net
TMS_API_KEY=your_api_key_here
GROQ_API_KEY=your_groq_api_key_here
```

5. Run the backend:

```bash
uvicorn app.main:app --reload
```

6. Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

7. Run automated tests:

```bash
pytest -v
```

## Security

- API keys are stored in environment