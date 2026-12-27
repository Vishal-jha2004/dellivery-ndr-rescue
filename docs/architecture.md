# Dellivery NDR Rescue — System Architecture

![Dellivery NDR Rescue system architecture](architecture.png)

*Modular FastAPI application with application-controlled TMS write-back.*

## 1. Overview

Dellivery NDR Rescue is an AI-assisted delivery exception resolution platform. Customers use a web chat interface to discuss failed deliveries, while operations teams use a separate dashboard to monitor shipments and conversations.

The frontend applications communicate with a modular FastAPI backend. The backend coordinates conversation handling, AI-assisted intent interpretation, TMS operations and persistence in Neon PostgreSQL.

## 2. Architecture

```mermaid
flowchart TB
    CUSTOMER([Customer])
    OPERATOR([Operations team])

    subgraph VERCEL["Frontend — Vercel"]
        CHAT["Customer Chat UI<br/>HTML · CSS · JavaScript"]
        OPS_UI["Operations Dashboard<br/>HTML · CSS · JavaScript"]
    end

    subgraph RENDER["Backend — Render"]
        subgraph FASTAPI["FastAPI application"]
            CONV["Conversation APIs"]
            CHAT_API["Chat API"]
            SHIP_API["Shipment APIs"]
            OPS_API["Operations APIs"]
            EVAL_API["Evaluation APIs"]
        end

        subgraph AGENT["AI agent orchestration"]
            RECEIVE["Receive customer message"]
            CONTEXT["Load conversation and shipment context"]
            MASK["Mask PII before LLM prompt"]
            GROQ_CALL["Call Groq"]
            PARSE["Parse structured agent response"]
            VALIDATE["Validate intent and proposed action"]
            CONFIRM["Check customer confirmation when required"]
            ACTION["Execute approved application action"]
            REPLY["Prepare customer response"]

            RECEIVE --> CONTEXT --> MASK --> GROQ_CALL --> PARSE
            PARSE --> VALIDATE --> CONFIRM --> ACTION --> REPLY
        end

        subgraph TMS_CLIENT["TMS integration client"]
            READ["Read: shipment · NDR · pincode"]
            WRITE["Write: reattempt · address · prepaid · RTO · opt-out"]
            POLICIES["API-key authentication · pagination<br/>per-instance rate limiting · GET retry/backoff<br/>idempotency keys on writes"]
            POLICIES --- READ
            POLICIES --- WRITE
        end
    end

    subgraph DATA["Neon PostgreSQL"]
        SHIPMENTS[("Shipments")]
        CONVERSATIONS[("Conversations")]
        MESSAGES[("Messages")]
        EVENTS[("Shipment Events")]
        ACTIONS[("TMS Actions")]
    end

    GROQ["External Groq API"]
    TMS["External TMS REST API"]
    TESTS["Pytest automated test suite"]

    CUSTOMER --> CHAT
    CHAT --> CHAT_API
    CHAT_API --> RECEIVE
    REPLY --> CHAT

    OPERATOR --> OPS_UI
    OPS_UI --> OPS_API

    CONV --> CONVERSATIONS
    CHAT_API --> MESSAGES
    SHIP_API --> SHIPMENTS
    OPS_API --> SHIPMENTS
    OPS_API --> CONVERSATIONS
    OPS_API --> MESSAGES
    OPS_API --> EVENTS
    OPS_API --> ACTIONS
    EVAL_API --> CHAT_API

    CONTEXT <--> DATA
    ACTION --> WRITE
    READ <--> TMS
    WRITE <--> TMS
    MASK --> GROQ_CALL
    GROQ_CALL <--> GROQ

    ACTION --> ACTIONS
    ACTION --> EVENTS
    REPLY --> MESSAGES

    TESTS -. tests .-> FASTAPI
```

## 3. Main components

### Frontend

- **Customer Chat:** Browser-based interface for customers to send messages and view agent responses.
- **Operations Dashboard:** Interface for shipment monitoring, conversation review, operational metrics, and operator takeover/resume actions.
- Both interfaces are built with HTML, CSS and JavaScript and hosted on Vercel.

### FastAPI backend

The backend is a single modular FastAPI application hosted on Render. Its API groups cover:

- Conversations and messages
- Customer chat
- Shipments and shipment events
- Operations dashboard
- Evaluation endpoints

The backend coordinates agent execution, database access and TMS operations.

### AI agent orchestration

1. Receive the customer's message.
2. Load conversation and shipment context.
3. Mask supported PII patterns before constructing the LLM prompt.
4. Send the masked context to the Groq API.
5. Parse the structured agent response.
6. Validate the intent and proposed action in application code.
7. Check customer confirmation where required.
8. Execute an approved action through the TMS integration client.
9. Prepare and persist the customer-facing response.

**Responsibility boundary:** Groq is used for language understanding and structured response generation. The LLM does not directly call the TMS. The application controls validation and external write-back.

PII masking is applied before LLM prompts. It should not be interpreted as proof that all database records or application logs are masked.

### TMS integration client

The client communicates with the external TMS REST API and supports:

**Read operations**
- Fetch shipment details
- Fetch NDR records
- Check pincode serviceability

**Write operations**
- Schedule a delivery reattempt
- Update a delivery address
- Switch payment mode to prepaid
- Confirm return to origin (RTO)
- Record customer opt-out

**Reliability controls**
- API-key authentication
- Paginated reads
- Rate limiting per client instance
- Retries with exponential backoff for selected GET failures, including handling `Retry-After`
- Idempotency keys on write requests
- Writes are not automatically retried by the client

### Database

Neon PostgreSQL is accessed through SQLAlchemy. The application stores:

| Entity | Purpose |
|---|---|
| `Shipments` | Shipment and customer delivery details |
| `Conversations` | Customer conversation state |
| `Messages` | Customer and agent messages |
| `Shipment Events` | Shipment activity timeline |
| `TMS Actions` | Records of TMS actions and their outcomes |

### Operations dashboard

The dashboard uses the Operations APIs to retrieve shipment lists, conversation messages and metrics. Operators can take over a conversation and resume agent handling through the corresponding backend endpoints.

### Evaluation and testing

The evaluation API exposes the conversation-start and message-send endpoints used by the challenge evaluation flow. Pytest covers application behaviour, including API logic, TMS client behaviour, write-back, confirmation handling and PII masking.

## 4. Customer resolution flow

1. A customer sends a message through the Customer Chat UI.
2. The Chat API loads the conversation and shipment context.
3. The backend masks supported PII patterns before sending context to Groq.
4. Groq returns a structured response containing the interpreted intent and proposed response/action.
5. Application code validates the proposed action and checks confirmation where required.
6. If an action is approved, the TMS integration client sends the corresponding write request.
7. The backend records relevant messages, events and TMS action information in PostgreSQL.
8. The customer receives the response in the chat interface.

## 5. Operations workflow

1. An operator opens the Operations Dashboard.
2. The dashboard calls the Operations APIs.
3. The backend reads shipment, conversation, message, event and metrics data from PostgreSQL.
4. The operator reviews a shipment and its conversation history.
5. The operator can take over the conversation or resume agent handling.

## 6. Deployment

| Component | Technology | Hosting |
|---|---|---|
| Customer Chat UI | HTML, CSS, JavaScript | Vercel |
| Operations Dashboard | HTML, CSS, JavaScript | Vercel |
| Backend API | Python, FastAPI | Render |
| Database | PostgreSQL | Neon |
| Language model API | Groq | External service |
| Logistics integration | TMS REST API | External service |
| Automated tests | Pytest | Run in development/CI environment |

### Production links

- **Customer Chat:** https://dellivery-ndr-rescue-frontend-ten.vercel.app/
- **Operations Dashboard:** https://dellivery-ndr-rescue-frontend-ten.vercel.app/ops.html
- **Backend API documentation:** https://dellivery-ndr-rescue-oy8p.onrender.com/docs
- **Source code:** https://github.com/Vishal-jha2004/dellivery-ndr-rescue

## 7. Verification status

- Automated test suite: **57 tests passed locally** at the time of documentation.
- Backend deployed on Render.
- Customer Chat and Operations Dashboard deployed on Vercel.
- Production UI and backend connectivity were manually checked.

The evaluation endpoints are present in the deployed API documentation. A complete live evaluation run against a fresh TMS shipment has not been confirmed as part of this verification.
