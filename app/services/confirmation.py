
def is_customer_confirmed(customer_message):
    customer_reply = customer_message.lower().strip()

    affirmative_phrases = [
        "yes",
        "yeah",
        "sure",
        "that's fine",
        "that is fine",
        "tomorrow is fine",
        "i confirm",
        "confirmed",
        "haan",
        "हाँ",
        "हां",
        "हाँ, कल ठीक है",
        "சரி",
        "ஆம்",
        "நாளை சரி"
    ]

    return any(
        customer_reply == phrase
        or customer_reply.startswith(phrase + " ")
        or customer_reply.startswith(phrase + ",")
        or customer_reply.startswith(phrase + "।")
        or customer_reply.startswith(phrase + "،")
        for phrase in affirmative_phrases
    )


def was_confirmation_requested(conversation_history):
    if not conversation_history:
        return False

    last_assistant_message = ""

    for message in reversed(conversation_history):
        if message["role"] == "assistant":
            last_assistant_message = message["content"].lower()
            break

    confirmation_phrases = [
        "would tomorrow work",
        "please confirm",
        "does that work",
        "would that work",
        "would you like to confirm",
        "is that okay",
        "is that fine",
        "क्या यह ठीक रहेगा",
        "कृपया पुष्टि करें",
        "நாளை சரியாக இருக்குமா",
        "தயவுசெய்து உறுதிப்படுத்தவும்"
    ]

    return any(
        phrase in last_assistant_message
        for phrase in confirmation_phrases
    )
