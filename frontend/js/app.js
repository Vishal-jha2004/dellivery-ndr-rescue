
const API_BASE_URL = "https://dellivery-ndr-rescue-oy8p.onrender.com";;

const messageInput = document.getElementById("messageInput");
const sendButton = document.getElementById("sendButton");
const chatMessages = document.getElementById("chatMessages");

let conversationId = localStorage.getItem("conversationId");
let sending = false;

function addMessage(text, sender) {
    const message = document.createElement("div");
    message.className = `message ${sender}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = String(text);

    message.appendChild(bubble);
    chatMessages.appendChild(message);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function getErrorMessage(data) {
    if (typeof data?.detail === "string") {
        return data.detail;
    }

    return JSON.stringify(data?.detail ?? data);
}

async function startConversation() {
    const response = await fetch(`${API_BASE_URL}/conversations/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ shipment_id: 1 })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(getErrorMessage(data));
    }

    conversationId = data.id || data.conversation_id;

    if (!conversationId) {
        throw new Error("Conversation ID missing");
    }

    localStorage.setItem("conversationId", conversationId);
}

async function loadHistory() {
    if (!conversationId) return;

    const response = await fetch(
        `${API_BASE_URL}/messages/conversation/${conversationId}`
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(getErrorMessage(data));
    }

    const messages = Array.isArray(data) ? data : data.messages || [];

    chatMessages.innerHTML = "";

    for (const item of messages) {
        const sender = item.sender === "customer" ? "customer" : "assistant";
        addMessage(item.content || item.message || "", sender);
    }
}

async function sendMessage() {
    if (sending) return;

    const text = messageInput.value.trim();
    if (!text) return;

    sending = true;
    sendButton.disabled = true;
    messageInput.disabled = true;

    addMessage(text, "customer");
    messageInput.value = "";

    try {
        if (!conversationId) {
            await startConversation();
        }

        const response = await fetch(
            `${API_BASE_URL}/conversations/${conversationId}/chat`,
            {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    customer_message: text
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(getErrorMessage(data));
        }

        const reply =
            data.reply ||
            data.agent_reply ||
            data.response?.reply;

        if (reply) {
            addMessage(reply, "assistant");
        } else {
            await loadHistory();
        }

    } catch (error) {
        console.error(error);
        addMessage("Sorry: " + error.message, "assistant");

    } finally {
        sending = false;
        sendButton.disabled = false;
        messageInput.disabled = false;
        messageInput.focus();
    }
}

sendButton.addEventListener("click", sendMessage);

messageInput.addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        event.preventDefault();
        sendMessage();
    }
});

window.addEventListener("DOMContentLoaded", async () => {
    try {
        if (conversationId) {
            await loadHistory();
        }
    } catch (error) {
        console.error("History loading failed:", error);
        addMessage("Could not load chat history: " + error.message, "assistant");
    }
});
