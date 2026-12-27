# Dellivery NDR Rescue 🚚

**AI-Powered Non-Delivery Report (NDR) Recovery Platform**

Dellivery NDR Rescue is an AI-powered delivery recovery platform designed to help Direct-to-Consumer (D2C) brands reduce avoidable Return to Origin (RTO) by engaging customers after failed delivery attempts, understanding delivery issues, and taking appropriate actions through a Transport Management System (TMS).

The platform combines an AI conversation agent, TMS integration, persistent shipment tracking, and an operations dashboard to make delivery recovery more efficient.

---

## 1. Problem Statement

Failed delivery attempts, especially for Cash on Delivery (COD) orders, can result in Return to Origin (RTO), increasing logistics costs and reducing successful deliveries.

Common reasons include:

- Customer unavailable at delivery time.
- Incorrect or incomplete delivery address.
- Missing landmarks or location details.
- Customer unable to pay COD.
- Customer refusing the delivery.

Dellivery NDR Rescue aims to reduce avoidable RTO through automated customer communication and intelligent delivery resolution.

## 2. Key Features

### AI-Powered Customer Conversations
- AI-assisted customer support through a WhatsApp-style chat interface.
- Delivery failure reason understanding.
- Structured intent detection.
- Delivery rescheduling and slot selection.
- Address correction and landmark handling.
- COD-to-prepaid conversion flow.
- Conversation history and persistent messaging.
- Multilingual response support.

### TMS Integration
- TMS API authentication.
- NDR event retrieval.
- Shipment detail retrieval.
- Paginated data fetching.
- Request timeout and retry handling.
- Exponential backoff and Retry-After support.
- API rate limiting.
- Idempotency key support for write operations.

### Delivery Recovery Actions
- Schedule delivery reattempts.
- Validate delivery dates and time slots.
- Validate pincode serviceability.
- Update customer delivery addresses.
- Switch COD orders to prepaid.
- Confirm Return to Origin.
- Process customer opt-out requests.
- Maintain shipment event timelines.

### Operations Dashboard
- Monitor shipments and delivery status.
- Filter shipments by status.
- View customer conversations.
- Inspect message history.
- Human takeover and resume controls.
- Track operational metrics.

### Safety and Reliability
- PII masking before sending customer context to the LLM.
- Deterministic STOP opt-out handling.
- Customer confirmation handling.
- Structured AI responses.
- Persistent TMS action records.
- Idempotency support.
- Automated tests using Pytest.

## 3. System Architecture

```text
              TMS Sandbox API
                    |
                    v
             NDR / Shipment Data
                    |
                    v
          FastAPI Backend Application
                    |
          +---------+----------+
          |                    |
          v                    v
    AI Agent Service       TMS Client
          |                    |
          v                    v
    Customer Chat          TMS Actions
          |                    |
          +---------+----------+
                    |
                    v
              Neon PostgreSQL
                    |
          +---------+----------+
          |                    |
          v                    v
    Customer Chat UI      Ops Dashboard
```

## 4. Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database ORM | SQLAlchemy |
| Local Database | SQLite |
| Production Database | Neon PostgreSQL |
| Database Driver | Psycopg |
| AI Integration | Groq API |
| AI Response Format | Structured JSON / Pydantic |
| API Integration | Requests, REST API |
| Frontend | HTML, CSS, JavaScript |
| Testing | Pytest |
| Backend Deployment | Render |
| Frontend Deployment | Vercel |
| Database Hosting | Neon |

## 5. Project Structure

```text
dellivery-ndr-rescue/
│
├── app/
│   ├── database/
│   │   ├── connection.py
│   │   └── models.py
│   │
│   ├── integrations/
│   │   └── tms_client.py
│   │
│   ├── routes/
│   │   ├── chat.py
│   │   ├── conversations.py
│   │   ├── eval.py
│   │   ├── ops.py
│   │   └── shipments.py
│   │
│   ├── schemas/
│   │   ├── agent.py
│   │   ├── chat.py
│   │   ├── conversation.py
│   │   └── eval.py
│   │
│   ├── services/
│   │   ├── agent.py
│   │   ├── confirmation.py
│   │   ├── eval_sessions.py
│   │   ├── pii_masking.py
│   │   ├── reattempt.py
│   │   └── writeback.py
│   │
│   └── main.py
│
├── frontend/
│   ├── css/
│   │   ├── style.css
│   │   └── ops.css
│   │
│   ├── js/
│   │   ├── app.js
│   │   └── ops.js
│   │
│   ├── index.html
│   └── ops.html
│
├── docs/
│   └── discovery.md
│
├── scripts/
│   ├── create_tenant.py
│   ├── fetch_ndr.py
│   ├── fetch_shipment.py
│   └── test_pagination.py
│
├── tests/
│   ├── test_pii_masking.py
│   ├── test_writeback.py
│   └── ...
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 6. Evaluation API

The application provides dedicated evaluation endpoints.

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/eval/conversations` | Start an evaluation conversation using AWB and TMS API key |
| POST | `/api/eval/conversations/{conversation_id}/messages` | Send a customer message and receive the agent response |

Interactive API documentation:

```text
http://localhost:8000/docs
```

## 7. Installation and Local Setup

### Prerequisites

- Python 3.11+
- Git
- Neon PostgreSQL account (for production database)
- Groq API key
- TMS sandbox API credentials

### Clone Repository

```bash
git clone https://github.com/Vishal-jha2004/dellivery-ndr-rescue.git
cd dellivery-ndr-rescue
```

### Create Virtual Environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**Linux / macOS**
```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

Create a `.env` file in the project root:

```env
TMS_BASE_URL=your_tms_base_url
TMS_API_KEY=your_tms_api_key
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=your_database_url
```

For local development, the application can use SQLite as its fallback database. For production, configure the Neon PostgreSQL connection string.

**Important:** Never commit `.env` or expose API keys, database passwords, or other credentials.

### Run Backend

```bash
uvicorn app.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Run Customer Chat and Operations Dashboard

From the project root, start a static frontend server:

```bash
python -m http.server 5500
```

Customer chat:

```text
http://127.0.0.1:5500/frontend/index.html
```

Operations dashboard:

```text
http://127.0.0.1:5500/frontend/ops.html
```

## 8. Running Tests

Run the automated test suite:

```bash
pytest -v
```

The test suite covers areas such as:

- TMS write-back behavior.
- Idempotency handling.
- Delivery reattempt validation.
- Customer confirmation handling.
- PII masking.
- Evaluation and conversation workflows.

## 9. Discovery Documentation

Product discovery and requirements are documented in:

[`docs/discovery.md`](docs/discovery.md)

It includes:

- Problem definition.
- Target users.
- Existing delivery recovery process.
- Proposed solution.
- Success metrics.
- Scope and non-scope.
- Risks and assumptions.

## 10. Deployment

The application is deployed using the following production architecture:

| Component | Platform | Live URL |
|---|---|---|
| Backend API | Render | https://dellivery-ndr-rescue-oy8p.onrender.com |
| Customer Chat | Vercel | https://dellivery-ndr-rescue-frontend-ten.vercel.app/ |
| Operations Dashboard | Vercel | https://dellivery-ndr-rescue-frontend-ten.vercel.app/ops.html |
| Production Database | Neon PostgreSQL | Hosted database |

### Deployment Verification

- Backend API successfully deployed and responding.
- Customer chat successfully connected to the production backend.
- Operations dashboard successfully loading production shipment data.
- Production database connected to Neon PostgreSQL.
- Automated test suite: 53 tests passing locally.

### Deployment Architecture

- Frontend hosted on Vercel.
- FastAPI backend hosted on Render.
- PostgreSQL database hosted on Neon.
- Frontend communicates with backend through REST API endpoints.

## 11. Future Improvements

- WhatsApp Business API integration.
- Persistent evaluation session storage.
- Automated customer reminders.
- Advanced multilingual support.
- Brand-specific configuration.
- Larger-scale conversation evaluation.
- Cost-per-rescued-shipment analytics.
- Improved human-agent collaboration.

## 12. Author

**Developed as part of the India AI Open Forward Deployed Engineer Challenge.**

GitHub Repository:  
https://github.com/Vishal-jha2004/dellivery-ndr-rescue

---

*Dellivery NDR Rescue — Turning failed deliveries into successful deliveries.*