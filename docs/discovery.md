# Dellivery NDR Rescue — Discovery

## 1. Problem Statement

Dellivery serves approximately 2,000 D2C brands.
Around 18% of Cash on Delivery (COD) orders fail
their first delivery attempt.

Failed deliveries increase Return to Origin (RTO)
costs, estimated at ₹150–₹200 per shipment.

The objective is to reduce avoidable RTO by contacting
customers, understanding delivery issues, and taking
appropriate actions through an AI-assisted agent.

## 2. Users

- Customers: Need to resolve delivery failures quickly.
- Operations team: Monitor failed deliveries and intervene
  when the AI agent cannot resolve an issue.
- D2C brands: Need better delivery success and lower RTO.
- Delivery operations: Need accurate shipment updates.

## 3. Current Process

1. A delivery attempt fails.
2. The Transport Management System (TMS) records an NDR event.
3. The customer needs to communicate their availability
   or correct delivery details.
4. Operations may manually coordinate another attempt.
5. The shipment outcome is updated in the TMS.

## 4. Proposed Solution

Dellivery NDR Rescue uses an AI-assisted conversation
workflow.

1. Fetch open NDR events from the TMS.
2. Start a customer conversation.
3. Understand the delivery failure reason.
4. Ask for relevant information or confirmation.
5. Execute an appropriate TMS action.
6. Record the action and shipment timeline.
7. Allow operations to monitor conversations and take over.

## 5. Success Metrics

- Reduction in avoidable RTO.
- Successful delivery reattempt rate.
- Customer response rate.
- Conversation resolution rate.
- Average resolution time.
- Cost per rescued shipment.
- Correctness of TMS write-back actions.

## 6. Scope

- TMS integration and NDR retrieval.
- Customer conversation interface.
- AI-assisted intent detection.
- Delivery reattempt scheduling.
- Address correction and prepaid conversion.
- Customer opt-out handling.
- Shipment timeline and operations dashboard.
- Conversation evaluation endpoints.

## 7. Out of Scope

- Issuing refunds or discounts.
- Guaranteeing delivery success.
- Replacing the TMS.
- Autonomous decisions for unsupported actions.
- Sending unsolicited messages after customer opt-out.

## 8. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Incorrect AI intent | Validate actions and request confirmation |
| Duplicate TMS writes | Use idempotency keys |
| TMS downtime | Retry transient failures and handle errors |
| Customer privacy | Mask PII in AI prompts |
| Customer opt-out | Handle STOP deterministically |
| Incorrect rescheduling | Validate dates and delivery slots |
| Complex cases | Allow operations takeover |

## 9. Key Assumptions

- TMS is the source of truth for shipment status.
- Customers can respond through the web chat interface.
- TMS actions must be validated before execution.
- Human operations intervention remains available.