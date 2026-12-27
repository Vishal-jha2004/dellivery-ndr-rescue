# Dellivery NDR Rescue

**AI-assisted delivery exception resolution for logistics operations**

Dellivery NDR Rescue is a customer communication and operations platform designed to help resolve Non-Delivery Reports (NDRs). Customers can discuss a failed delivery through a web chat interface. The backend interprets the conversation, validates any proposed action, and can write an approved outcome to an external Transportation Management System (TMS). Operations teams can monitor shipments and conversations through a separate dashboard.

---

## 1. Live application links

The project has three production entry points. The first two are user-facing applications; the third is the backend API documentation.

| Application | Link | What it is for |
|---|---|---|
| **Customer Chat** | [Open Customer Chat](https://dellivery-ndr-rescue-frontend-ten.vercel.app/) | The customer-facing interface for starting or continuing a delivery-related conversation. Customers can explain an NDR issue and interact with the AI-assisted agent. |
| **Operations Dashboard** | [Open Operations Dashboard](https://dellivery-ndr-rescue-frontend-ten.vercel.app/ops.html) | The operations-facing interface for viewing shipment records, operational metrics and conversation history, and for taking over or resuming conversations. |
| **Backend API Documentation** | [Open API Documentation (Swagger)](https://dellivery-ndr-rescue-oy8p.onrender.com/docs) | Interactive documentation for the FastAPI backend. Evaluators and developers can inspect available endpoints and their request/response schemas. |

### How the three links work together

1. A customer uses the **Customer Chat** link to send a message.
2. The chat frontend sends the request to the **FastAPI backend** hosted on Render.
3. The backend loads the relevant conversation and shipment context, uses Groq for language understanding, validates any proposed action, and communicates with the TMS when an action is approved.
4. The backend stores application data in **Neon PostgreSQL**.
5. An operator opens the **Operations Dashboard**, which requests shipment, conversation and metrics data from the same backend.
6. The **API Documentation** link provides a technical view of the backend routes; it is not a separate customer interface.

> **Hosting note:** The two frontend links are hosted on Vercel. The backend is hosted on Render and the database is hosted on Neon. Render's free service may sleep after a period of inactivity, so the first request after inactivity can take longer while the service wakes up.

---

## 2. Project overview

A failed delivery can require a customer to clarify an address, choose another delivery attempt, change payment mode, or decline further contact. This project provides a conversational interface for handling such delivery exceptions and a dashboard for operations teams.

### Main capabilities

- Customer-facing web chat for delivery-related conversations.
- AI-assisted interpretation of customer messages using the Groq API.
- Structured agent responses for supported delivery intents.
- Application-side validation and confirmation checks before relevant actions.
- TMS integration for shipment/NDR reads and supported delivery updates.
- Shipment, conversation, message, event and TMS-action persistence.
- Operations dashboard with shipment views, metrics and conversation review.
- Operator takeover and resume endpoints.
- Evaluation endpoints for starting a conversation by AWB and sending evaluation messages.
- PII masking for supported patterns before information is included in LLM prompts.
- Customer opt-out handling, including STOP.

The application is a **modular FastAPI backend**, not a microservices architecture.

---

## 3. System architecture

The architecture separates the browser interfaces, backend application, AI-assisted orchestration, TMS integration and persistent storage.

![Dellivery NDR Rescue system architecture](docs/architecture.png)

For the written architecture, Mermaid source and component-by-component explanation, see **[System Architecture](docs/architecture.md)**.

The project discovery and scope document is available at **[Product Discovery](docs/discovery.md)**.

### High-level request flow

**Customer resolution flow**

1. The customer sends a message through the Customer Chat UI.
2. The backend loads conversation and shipment context.
3. Supported PII patterns are masked before the LLM prompt is sent.
4. Groq returns a structured response.
5. Application code validates the intent and proposed action and checks confirmation where required.
6. The backend calls the TMS integration client for an approved operation.
7. Relevant messages, events and TMS action information are persisted in PostgreSQL.
8. The backend returns a response to the customer chat.

**Operations flow**

1. An operator opens the Operations Dashboard.
2. The dashboard calls the backend Operations APIs.
3. The backend reads shipment, conversation, message, event and metrics data from PostgreSQL.
4. The operator reviews a shipment and its conversation.
5. The operator can use the available takeover and resume operations.

### AI and application responsibility boundary

Groq is used for language understanding and structured response generation. The LLM does **not** directly call the TMS. The backend is responsible for validating the proposed action, applying confirmation checks and executing external write operations.

PII masking is applied before LLM prompts. This does not mean all database records or application logs are masked.

---

## 4. Technology stack

| Layer | Technology | Responsibility |
|---|---|---|
| Customer frontend | HTML, CSS, JavaScript | Customer chat interface |
| Operations frontend | HTML, CSS, JavaScript | Shipment and conversation operations dashboard |
| Backend | Python, FastAPI | REST APIs and application orchestration |
| ORM | SQLAlchemy | Database access and persistence |
| Database | Neon PostgreSQL | Persistent application data |
| AI provider | Groq API | Language understanding and structured agent response |
| Logistics integration | External TMS REST API | Shipment/NDR retrieval and delivery-related write-back |
| Automated tests | Pytest | Backend, integration-client and application behaviour tests |
| Frontend hosting | Vercel | Customer Chat and Operations Dashboard hosting |
| Backend hosting | Render | FastAPI service hosting |

---

## 5. TMS integration

The TMS integration client communicates with the external logistics API.

### Read operations

- Retrieve shipment details.
- Retrieve NDR records using paginated requests.
- Check pincode validity and serviceability.

### Write operations

- Schedule a delivery reattempt.
- Update a delivery address.
- Switch payment mode to prepaid.
- Confirm return to origin (RTO).
- Record customer opt-out.

### Reliability measures

- API-key authentication.
- Pagination support for list retrieval.
- Per-client-instance request rate limiting.
- Retry with exponential backoff for selected transient GET failures.
- `Retry-After` handling where provided.
- Idempotency keys on write requests.
- TMS writes are not automatically retried by the client.

The backend records TMS action information so that relevant outcomes can be inspected in the application.

---

## 6. Database structure

The application uses Neon PostgreSQL through SQLAlchemy.

| Entity | Stored information / purpose |
|---|---|
| `Shipments` | Shipment and delivery-related details |
| `Conversations` | Conversation state and shipment association |
| `Messages` | Customer and agent conversation messages |
| `Shipment Events` | Shipment activity and timeline events |
| `TMS Actions` | Records of TMS write actions and their outcomes |

The database supports the customer conversation experience and the operations dashboard.

---

## 7. API overview

The backend exposes the following API groups. The interactive Swagger page contains the full request schemas, response schemas and parameter details.

**[Open interactive API documentation](https://dellivery-ndr-rescue-oy8p.onrender.com/docs)**

| API group | Main endpoints | Purpose |
|---|---|---|
| Shipments | `GET /shipments/`, `POST /shipments/`, `GET /shipments/{shipment_id}` | Create and retrieve shipment records |
| Conversations | `POST /conversations/`, `GET /conversations/{conversation_id}` | Create and retrieve conversations |
| Messages | `POST /messages/`, `GET /messages/conversation/{conversation_id}` | Store and retrieve conversation messages |
| AI Chat | `POST /conversations/{conversation_id}/chat` | Send a customer message to the agent workflow |
| Shipment Timeline | `POST /events/`, `GET /events/shipment/{shipment_id}` | Create and retrieve shipment events |
| Operations | `/ops/shipments`, `/ops/conversations/{conversation_id}/messages`, `/ops/metrics` | Shipment views, conversation history and metrics |
| Operator Controls | `/ops/conversations/{conversation_id}/takeover`, `/ops/conversations/{conversation_id}/resume` | Take over or resume a conversation |
| Evaluation | `POST /api/eval/conversations`, `POST /api/eval/conversations/{conversation_id}/messages` | Start and continue an evaluator conversation |

### Evaluation API contract

- `POST /api/eval/conversations` accepts an AWB and TMS API key to start an evaluation conversation.
- `POST /api/eval/conversations/{conversation_id}/messages` accepts a customer message and returns the agent response.

The endpoints are present in the deployed API documentation. A complete live evaluation run against a fresh TMS shipment has **not** been confirmed in the final production smoke test.

---

## 8. Run locally

### Prerequisites

- Python installed.
- Git installed.
- Access credentials for the TMS sandbox and Groq API.
- A PostgreSQL database URL for PostgreSQL-backed local testing, or use the project's configured SQLite fallback where applicable.

### Clone the repository

```bash
git clone https://github.com/Vishal-jha2004/dellivery-ndr-rescue.git
cd dellivery-ndr-rescue
```

### Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a local `.env` file in the project root. Add the credentials and database URL for your own environment:

```env
TMS_BASE_URL=your_tms_base_url
TMS_API_KEY=your_tms_api_key
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=your_database_url
```

Do not commit `.env` or publish API keys, database credentials or customer data.

### Start the backend

```bash
uvicorn app.main:app --reload
```

The local API documentation is available at:

`http://127.0.0.1:8000/docs`

### Run the frontend locally

From the repository root, start a simple static server:

```bash
py -m http.server 5500
```

Open the customer interface at:

`http://127.0.0.1:5500/frontend/index.html`

Open the operations dashboard at:

`http://127.0.0.1:5500/frontend/ops.html`

The frontend API base URL must point to the local backend (`http://127.0.0.1:8000`) when running locally. The deployed frontend uses the production Render backend URL.

---

## 9. Run tests

Activate the virtual environment, install dependencies, then run:

```bash
pytest -v
```

**Latest recorded local result: 57 tests passed.**

The test suite includes coverage for application/API behaviour, TMS client behaviour, write-back logic, confirmation handling and PII masking. This is the recorded local test result; it should not be interpreted as a completed live end-to-end evaluation against a fresh external TMS shipment.

---

## 10. Production deployment

| Service | Deployment |
|---|---|
| Customer Chat and Operations Dashboard | Vercel |
| FastAPI backend | Render |
| PostgreSQL database | Neon |
| LLM requests | Groq API |
| Shipment operations | External TMS REST API |

### Production verification performed

- Render showed the backend service as deployed for commit `1dfe691`.
- The deployed Swagger documentation opened successfully.
- Customer Chat was manually opened and a new conversation was tested after clearing an old opted-out conversation ID from browser local storage.
- Operations Dashboard was manually opened and shipment/conversation views were checked.
- The local automated test suite reported 57 passing tests.

### Operational notes

- Render's free web service may sleep after inactivity; allow time for the first request to wake the backend.
- The deployed chat uses the production database. Use only test shipment/customer data when demonstrating the application.
- An old conversation marked as opted out cannot be used as an active conversation. Start a new conversation for a fresh chat test.
- Evaluation endpoints are deployed, but a fresh-AWB end-to-end evaluator run remains to be verified.

---

## 11. Security and implementation notes

- Keep API keys and database credentials in environment variables, never in source control.
- PII masking is applied to supported patterns before LLM prompts; it is not a claim of complete PII removal from the database or logs.
- The backend, not the LLM, performs TMS operations.
- Relevant delivery actions are subject to application-side validation and confirmation handling.
- TMS write requests carry idempotency keys; the client does not automatically retry writes.
- Customer opt-out requests are handled by the application.

---

## 12. Project documentation

- **[System Architecture](docs/architecture.md)** — architecture diagram, system components, customer resolution flow, operations workflow and deployment mapping.
- **[Architecture Diagram](docs/architecture.png)** — high-level visual architecture.
- **[Product Discovery](docs/discovery.md)** — discovery, problem context, scope and product considerations.
- **[Backend API Documentation](https://dellivery-ndr-rescue-oy8p.onrender.com/docs)** — interactive production API reference.
- **[GitHub Repository](https://github.com/Vishal-jha2004/dellivery-ndr-rescue)** — source code.

---

## 13. Project summary

Dellivery NDR Rescue brings customer communication, AI-assisted intent interpretation, application-controlled TMS actions and operations visibility into one modular application. It is deployed with Vercel for the frontend, Render for the backend and Neon PostgreSQL for persistent storage.

The system is designed to help operations teams handle delivery exceptions through a traceable customer conversation and controlled backend actions.
