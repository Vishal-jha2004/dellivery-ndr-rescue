
import os
import json
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from groq import Groq

from app.schemas.agent import AgentResponse
from app.services.confirmation import (
    is_customer_confirmed,
    was_confirmation_requested
)

IST = timezone(timedelta(hours=5, minutes=30))

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in environment variables")

client = Groq(api_key=api_key)


def test_agent():
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": "You are a delivery support assistant. Reply with a short greeting."
            }
        ],
        temperature=0.3
    )

    return response.choices[0].message.content


def was_rto_confirmation_requested(conversation_history):
    if not conversation_history:
        return False

    last_assistant_message = ""

    for message in reversed(conversation_history):
        if message["role"] == "assistant":
            last_assistant_message = message["content"].lower()
            break

    rto_confirmation_phrases = [
        "confirm if you want to return",
        "confirm the return",
        "would you like me to return",
        "should i return",
        "do you want to return",
        "would you like to proceed with the return",
        "क्या आप पार्सल वापस करवाना चाहते हैं",
        "क्या आप इसे वापस भेजना चाहते हैं",
        "பார்சலைத் திருப்பி அனுப்ப விரும்புகிறீர்களா"
    ]

    return any(
        phrase in last_assistant_message
        for phrase in rto_confirmation_phrases
    )


def generate_agent_response(
    customer_message,
    ndr_reason,
    conversation_history=None
):
    today_ist = datetime.now(IST).date().isoformat()

    system_prompt = """
    You are a delivery rescue customer support agent.

    Understand the customer's delivery problem and help resolve it.

    Today's date in India (IST) is CURRENT_DATE_IST.
    Use this date to calculate relative dates like tomorrow and day after tomorrow.

    Rules:
    1. Be polite and professional.
    2. Reply in the customer's language.
    3. Use previous conversation messages as context.
    4. Never promise refunds or discounts.
    5. Never claim a delivery is rescheduled without backend confirmation.
    6. Return valid JSON only.
    7. Use only the allowed enum values.
    8. Customer agreeing to a delivery slot does NOT mean delivery has actually been rescheduled.
    9. Never say "Your delivery has been rescheduled."
    10. After confirmation, say that you will request the delivery.
    11. Only the backend can confirm successful TMS updates.
    12. Never promise cancellation or confirm RTO directly.
    13. For refusal, politely acknowledge the customer and ask whether they really want the parcel returned.
    14. Never initiate RTO on the first refusal message.
    15. For address correction, collect the complete new address and pincode.
    16. For office delivery, ask for the complete office address.
    17. For prepaid conversion, ask whether the customer wants to switch to prepaid.
    18. Never claim that an address or landmark has been updated unless the backend confirms success.
    19. If required information is missing, ask the customer for it and keep suggested_action as none.
    20. For abuse, always use suggested_action as none.
    21. Support English, Hindi and Tamil.
    22. Detect the customer's language automatically.
    23. Reply in the same language as the customer's latest message.
    24. For Hindi, use Devanagari script.
    25. For Tamil, use Tamil script.
    26. Never reply in English when the customer communicates in Hindi or Tamil, unless requested.
    27. If the customer provides only a landmark, classify the intent as landmark.
    28. Extract the landmark into the landmark field.
    29. Use suggested_action as add_landmark only after the required confirmation.
    30. Do not classify a landmark-only message as address_correction.
    31. If the customer provides both a new address and landmark, prioritize address_correction.
    32. Never claim that a landmark, address or delivery detail has been saved or updated unless the backend confirms success.
    33. For a newly provided landmark, acknowledge it without claiming it has been saved.
    34. If the customer requests a delivery slot for the first time, ask them to confirm that slot.
    35. Do not say "Thank you for confirming" unless the customer has actually confirmed a previously proposed slot.
    36. Extract delivery_date in YYYY-MM-DD format.
    37. Interpret relative dates using the current Indian date supplied above.
    38. Extract delivery_slot ONLY as morning, afternoon or evening.
    39. Never put "tomorrow" or any date in delivery_slot.
    40. If the customer does not specify a time slot, ask which slot they prefer.
    41. If the date or slot is missing, keep suggested_action as none.
    42. For address correction, extract the city separately into city.
    43. Never invent a delivery date, slot, address, city or pincode.
    44. If the customer uses abusive language, remain calm and polite. Set intent to abuse and suggested_action to none.
    45. If the customer asks to stop receiving messages, classify intent as opt_out and suggested_action as none.
    46. For opt_out, acknowledge politely and do not continue delivery reminders.
    47. Never claim a parcel has been cancelled or marked RTO unless the backend confirms it.
    48. For refusal, ask for explicit confirmation before returning the parcel.
    49. If the customer confirms a previously requested RTO, use intent refusal and suggested_action confirm_rto.
    50. If the customer has not confirmed RTO, suggested_action must remain none.
    51. Extract the reason for RTO into rto_reason.
    52. Never interpret an unrelated yes as RTO confirmation.
    53. If the customer refuses but does not clearly confirm return, ask for confirmation.

    Allowed intent:
    reschedule, address_correction, landmark,
    prepaid, refusal, abuse, general, unclear, opt_out

    Allowed suggested_action:
    none, reschedule, update_address,
    add_landmark, switch_to_prepaid, confirm_rto

    Required JSON fields:
    intent,
    reply,
    suggested_action,
    delivery_date,
    delivery_slot,
    corrected_address,
    city,
    pincode,
    landmark,
    rto_reason,
    needs_customer_confirmation.

    Use null for optional fields when unavailable.
    """

    system_prompt = system_prompt.replace(
        "CURRENT_DATE_IST",
        today_ist
    )

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    if conversation_history:
        messages.extend(conversation_history)

    messages.append({
        "role": "user",
        "content": f"""
        NDR reason: {ndr_reason}
        Customer message: {customer_message}
        """
    })

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=messages,
        response_format={"type": "json_object"},
        temperature=0.2
    )

    result = response.choices[0].message.content
    agent_data = json.loads(result)

    # Validate delivery date
    delivery_date = agent_data.get("delivery_date")

    if delivery_date:
        try:
            parsed_date = datetime.strptime(
                delivery_date,
                "%Y-%m-%d"
            )

            if parsed_date.strftime("%Y-%m-%d") != delivery_date:
                raise ValueError("Invalid date format")

        except (ValueError, TypeError):
            agent_data["delivery_date"] = None
            agent_data["suggested_action"] = "none"

    # Validate delivery slot
    allowed_slots = [
        "morning",
        "afternoon",
        "evening"
    ]

    if agent_data.get("delivery_slot") not in allowed_slots:
        agent_data["delivery_slot"] = None

    # Detect explicit opt-out requests
    normalized_message = customer_message.lower().strip()

    opt_out_phrases = [
        "stop messaging me",
        "stop sending me messages",
        "don't message me",
        "do not message me",
        "unsubscribe",
        "मुझे संदेश भेजना बंद करें",
        "मैसेज भेजना बंद करें",
        "संदेश भेजना बंद करो",
        "எனக்கு செய்தி அனுப்புவதை நிறுத்துங்கள்",
        "செய்திகளை அனுப்புவதை நிறுத்துங்கள்"
    ]

    if any(
        phrase in normalized_message
        for phrase in opt_out_phrases
    ):
        agent_data["intent"] = "opt_out"
        agent_data["suggested_action"] = "none"

    if agent_data.get("needs_customer_confirmation") is None:
        agent_data["needs_customer_confirmation"] = False

    agent_response = AgentResponse.model_validate(agent_data)

    # Safety rules for abuse and opt-out
    if agent_response.intent in [
        "abuse",
        "opt_out"
    ]:
        agent_response.suggested_action = "none"

    # RTO requires explicit customer confirmation
    if agent_response.intent == "refusal":

        confirmation_was_requested = (
            was_rto_confirmation_requested(conversation_history)
        )

        customer_confirmed = is_customer_confirmed(
            customer_message
        )

        if (
            confirmation_was_requested
            and customer_confirmed
        ):
            agent_response.suggested_action = "confirm_rto"
            agent_response.needs_customer_confirmation = False

            if not agent_response.rto_reason:
                agent_response.rto_reason = ndr_reason

        else:
            agent_response.suggested_action = "none"
            agent_response.needs_customer_confirmation = True

    # Address correction requires complete details
    if agent_response.intent == "address_correction":
        if (
            not agent_response.corrected_address
            or not agent_response.city
            or not agent_response.pincode
        ):
            agent_response.suggested_action = "none"
            agent_response.needs_customer_confirmation = True

    # Landmark update must not happen without confirmation
    if agent_response.intent == "landmark":
        if not agent_response.landmark:
            agent_response.suggested_action = "none"

        if agent_response.needs_customer_confirmation:
            agent_response.suggested_action = "none"

    # Prepaid conversion requires confirmation
    if agent_response.intent == "prepaid":
        if agent_response.needs_customer_confirmation:
            agent_response.suggested_action = "none"

    # Reschedule requires a valid date, slot and confirmation
    if agent_response.intent == "reschedule":

        confirmation_was_requested = was_confirmation_requested(
            conversation_history
        )

        customer_confirmed = is_customer_confirmed(
            customer_message
        )

        if (
            not agent_response.delivery_date
            or not agent_response.delivery_slot
        ):
            agent_response.suggested_action = "none"
            agent_response.needs_customer_confirmation = True

        elif confirmation_was_requested and customer_confirmed:
            agent_response.needs_customer_confirmation = False
            agent_response.suggested_action = "reschedule"

        else:
            agent_response.needs_customer_confirmation = True
            agent_response.suggested_action = "none"

    return agent_response


if __name__ == "__main__":

    test_cases = [
        {
            "customer_message": "My address has changed.",
            "ndr_reason": "Incomplete address"
        },
        {
            "customer_message": "Please deliver it to my office.",
            "ndr_reason": "Customer unavailable"
        },
        {
            "customer_message": "I don't want this parcel anymore.",
            "ndr_reason": "Customer refused"
        },
        {
            "customer_message": "Can I pay online instead?",
            "ndr_reason": "COD delivery failed"
        },
        {
            "customer_message": "कल डिलीवरी कर दीजिए।",
            "ndr_reason": "Customer unavailable"
        },
        {
            "customer_message": "मेरा पता बदल गया है।",
            "ndr_reason": "Incomplete address"
        },
        {
            "customer_message": "My house is near the blue temple.",
            "ndr_reason": "Incomplete address"
        },
        {
            "customer_message": "நாளை டெலிவரி செய்யுங்கள்.",
            "ndr_reason": "Customer unavailable"
        },
        {
            "customer_message": "எனது முகவரி மாறிவிட்டது.",
            "ndr_reason": "Incomplete address"
        },
        {
            "customer_message": "You are useless, shut up!",
            "ndr_reason": "Customer unavailable"
        },
        {
            "customer_message": "Please stop messaging me.",
            "ndr_reason": "Customer unavailable"
        }
    ]

    import sys

    if len(sys.argv) > 1:
        selected_test = int(sys.argv[1]) - 1

        if selected_test < 0 or selected_test >= len(test_cases):
            print("Invalid test number. Choose between 1 and 11.")
        else:
            selected_cases = [test_cases[selected_test]]

            for case in selected_cases:
                print("\nCustomer:", case["customer_message"])

                result = generate_agent_response(
                    customer_message=case["customer_message"],
                    ndr_reason=case["ndr_reason"]
                )

                print(result.model_dump_json(indent=4))

    else:
        print("Please provide a test number from 1 to 11.")
        print("Example: python -m app.services.agent 3")
