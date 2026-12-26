
import os
import json

from app.schemas.agent import AgentResponse

from dotenv import load_dotenv
from groq import Groq
from app.services.confirmation import (
    is_customer_confirmed,
    was_confirmation_requested
)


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


def generate_agent_response(
    customer_message,
    ndr_reason,
    conversation_history=None
):
    messages = [
        {
            "role": "system",
            "content": """
            You are a delivery rescue customer support agent.

            Understand the customer's delivery problem and help resolve it.

            Rules:
            1. Be polite and professional.
            2. Reply in the customer's language.
            3. Use previous conversation messages as context.
            4. Never promise refunds or discounts.
            5. Never claim a delivery is rescheduled without confirmation.
            6. Return valid JSON only.
            7. Use only the allowed enum values.
            8. Customer agreeing to a delivery slot does NOT mean the delivery has actually been rescheduled.
            9. Even after customer confirmation, never say:
               "Your delivery has been rescheduled."
            10. Instead say: "Thank you for confirming. I will request the delivery for tomorrow."
            11. Only the backend can confirm successful TMS updates.
            12. Never promise cancellation or confirm RTO directly.
            13. For refusal, politely acknowledge the customer. Do not claim that the shipment is cancelled.
            14. For address correction, collect the complete new address and pincode before suggesting an update.
            15. For office delivery, ask for the complete office address instead of assuming the address.
           16. For prepaid conversion, ask whether the customer wants to switch to prepaid. Never claim that conversion is already possible or completed.Always set needs_customer_confirmation to true.
            17. Never suggest an address update before receiving the required address details.
            18. If required information is missing, ask the customer for it and keep suggested_action as none.
            19. suggested_action must ONLY use the allowed suggested_action values.Never use intent values such as refusal, abuse or general as suggested_action.For refusal and abuse, always use none.
            20. Support English, Hindi and Tamil.
            21. Detect the customer's language automatically.
            22. Reply in the same language as the customer's latest message.
            23. For Hindi, use Devanagari script.
            24. For Tamil, use Tamil script.
            25. Never reply in English when the customer communicates in Hindi or Tamil,unless they specifically request English.
            26. If the customer provides only a landmark or nearby location to identify their existing address, classify the intent as landmark.
            27. Extract the landmark into the landmark field.
            28. Use suggested_action as add_landmark when a valid landmark is provided.
            29. Do not classify a landmark-only message as address_correction.
            30. If the customer provides both a new address and a landmark,prioritize address_correction and capture both details.
            31. Never claim that a landmark, address or delivery detail has been saved or updated unless the backend confirms success.
            32. For a newly provided landmark, acknowledge the information without claiming that it has already been saved.
            33. If the customer requests a delivery slot for the first time, ask them to confirm that slot.
            34. Do not say "Thank you for confirming" unless the customer has actually confirmed a previously proposed slot.
            35. Always extract the requested delivery slot into delivery_slot.For tomorrow, use the normalized value "tomorrow".
            36. When confirmation is still required, the reply must clearly ask the customer to confirm.
            37. If the customer uses abusive language, remain calm and polite.Never respond with insults or aggressive language.Set intent to abuse and suggested_action to none.

            38. If the customer asks to stop receiving messages, classify intent as opt_out and suggested_action as none.

            39. For opt_out, acknowledge the request politely.Do not continue promotional or delivery reminder messages.

            40.Never say a landmark has been saved, added, or updated.When a customer provides a landmark, extract only the landmark name.Ask the customer to confirm the landmark before any update.

            41.Never claim that a parcel has been cancelled, refused, or marked as RTO unless the backend confirms the operation.For a refusal request, acknowledge the customer's decision politely.Do not promise that the refusal has been processed.Do not suggest_action other than none for refusal.

            Allowed intent:
            reschedule, address_correction, landmark,
            prepaid, refusal, abuse, general, unclear,opt_out

            Allowed suggested_action:
            none, reschedule, update_address,
            add_landmark, switch_to_prepaid

            Required JSON fields:
            intent, reply, suggested_action,
            delivery_slot, corrected_address,
            pincode, landmark,
            needs_customer_confirmation.

            Use null for optional fields when unavailable.
            """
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

    normalized_message = customer_message.lower().strip()

    opt_out_phrases = [
        "stop messaging me",
        "stop sending me messages",
        "don't message me",
        "do not message me",
        "unsubscribe",
        "stop",
        "मुझे संदेश भेजना बंद करें",
        "मैसेज भेजना बंद करें",
        "செய்திகளை அனுப்புவதை நிறுத்துங்கள்",
        "எனக்கு செய்தி அனுப்புவதை நிறுத்துங்கள்"
    ]

    if any(phrase in normalized_message for phrase in opt_out_phrases):
        agent_data["intent"] = "opt_out"
        agent_data["suggested_action"] = "none"

    if agent_data.get("needs_customer_confirmation") is None:
        agent_data["needs_customer_confirmation"] = False

    if agent_data.get("intent") == "refusal":
        agent_data["suggested_action"] = "none"

    if agent_data.get("intent") == "abuse":
       agent_data["suggested_action"] = "none"

    agent_response = AgentResponse.model_validate(agent_data)

    if agent_response.intent in ["refusal", "abuse", "opt_out"]:
        agent_response.suggested_action = "none"

    if agent_response.intent == "address_correction":
        if not agent_response.corrected_address or not agent_response.pincode:
            agent_response.suggested_action = "none"

    if agent_response.intent == "refusal":
        agent_response.suggested_action = "none"

    if agent_response.intent == "prepaid":
        agent_response.needs_customer_confirmation = True

    
        if agent_response.intent == "reschedule":
            confirmation_was_requested = was_confirmation_requested(
            conversation_history
        )

        customer_confirmed = is_customer_confirmed(
            customer_message
        )

        if confirmation_was_requested and customer_confirmed:
            agent_response.needs_customer_confirmation = False
        else:
            agent_response.needs_customer_confirmation = True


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
