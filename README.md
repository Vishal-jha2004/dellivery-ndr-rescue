# Dellivery NDR Rescue

An AI-powered delivery rescue platform that helps D2C brands recover failed Cash on Delivery (COD) deliveries by engaging customers, resolving delivery issues, and updating the Transport Management System (TMS).

## Problem Statement

Failed first delivery attempts can lead to Return to Origin (RTO), increasing operational costs for D2C brands.

Dellivery NDR Rescue aims to reduce avoidable RTO by:
- Understanding why a delivery failed.
- Communicating with customers through an AI-assisted chat interface.
- Collecting delivery preferences and corrected information.
- Performing appropriate TMS actions.
- Providing shipment monitoring and human intervention through an operations dashboard.

## Tech Stack

**Backend**
- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic

**AI**
- Groq API
- Structured LLM responses
- Rule-based safety and intent handling

**Integration**
- Requests
- TMS REST API

**Frontend**
- HTML
- CSS
- JavaScript

**Testing**
- Pytest

## Implemented Features

### 1. TMS Integration
- Tenant creation and API authentication.
- NDR event retrieval.
- Shipment detail retrieval.
- Pagination support.
- Request timeouts and retry handling.
- Exponential backoff and Retry-After handling.
- API rate limiting.
- Idempotency key support for write operations.

### 2. Backend and Database
- FastAPI application and REST endpoints.
- SQLAlchemy database integration.
- Shipment, Conversation, Message, ShipmentEvent and TMSAction models.
- Database relationships and persistence.
- Conversation and shipment APIs.

### 3. AI Conversation Agent
- Groq API integration.
- Structured AI responses.
- Delivery issue and intent detection.
- Rescheduling requests.
- Address correction.
- Landmark and prepaid payment intents.
- Refusal and abuse handling.
- Customer confirmation handling.
- Conversation history support.
- Multilingual response support.

### 4. TMS Write-back
- Delivery reattempt scheduling.
- Date and delivery-slot validation.
- Address correction.
- Pincode serviceability validation.
- COD-to-prepaid conversion.
- RTO confirmation.
- Customer opt-out write-back.
- Persistent action records.
- Idempotency support.
- Shipment event timeline.

### 5. Customer Chat Interface
- WhatsApp-style web chat interface.
- Customer and AI message display.
- Backend API integration.
- Conversation persistence.
- Message history after page refresh.
- Loading and error handling.

### 6. Operations Dashboard
- Shipment monitoring.
- Shipment status filters.
- Conversation monitoring.
- Message history.
- Human takeover and resume controls.
- Operational metrics.

### 7. Safety and Evaluation
- PII masking before sending customer context to the LLM.
- Deterministic STOP opt-out handling.
- Evaluation conversation endpoint.
- Evaluation customer-message endpoint.
- Automated test coverage.

### 8. Discovery Documentation
See [docs/discovery.md](docs/discovery.md) for the problem definition, users, current process, scope, success metrics, assumptions and risks.

## Evaluation API

The project exposes two evaluation endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/eval/conversations` | Start an evaluation conversation using an AWB and TMS API key |
| POST | `/api/eval/conversations/{conversation_id}/messages` | Send a customer message and receive the agent response |

Interactive API documentation is available at `/docs` when the backend is running.

## Project Structure

```text
dellivery-ndr-rescue/
├── app/
│