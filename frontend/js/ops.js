
const API_BASE_URL = "https://dellivery-ndr-rescue-oy8p.onrender.com";

const shipmentRows = document.getElementById("shipmentRows");
const statusFilter = document.getElementById("statusFilter");

async function apiRequest(url, options = {}) {
    const response = await fetch(`${API_BASE_URL}${url}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "API request failed");
    }

    return data;
}

async function loadMetrics() {
    const data = await apiRequest("/ops/metrics");

    document.getElementById("totalShipments").textContent = data.total_shipments;
    document.getElementById("contacted").textContent = data.contacted;
    document.getElementById("resolved").textContent = data.resolved;
    document.getElementById("rescued").textContent = data.rescued;
    document.getElementById("rescuedPercent").textContent = `${data.rescued_percent}%`;
    document.getElementById("resolutionTime").textContent =
        `${data.average_resolution_minutes} min`;
}

async function loadShipments() {
    shipmentRows.innerHTML = "<tr><td colspan='5'>Loading...</td></tr>";

    try {
        const status = statusFilter.value;
        const shipments = await apiRequest(`/ops/shipments?status=${status}`);

        shipmentRows.innerHTML = "";

        if (!shipments.length) {
            shipmentRows.innerHTML =
                "<tr><td colspan='5'>No shipments found.</td></tr>";
            return;
        }

        shipments.forEach(shipment => {
            const row = document.createElement("tr");

            const values = [
                shipment.awb,
                shipment.customer_name || "N/A",
                shipment.status,
                shipment.conversation_status || "No conversation"
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            const actionCell = document.createElement("td");

            if (shipment.conversation_id) {
                const viewButton = document.createElement("button");
                viewButton.textContent = "View";
                viewButton.onclick = () =>
                    loadConversation(shipment.conversation_id);

                actionCell.appendChild(viewButton);
            } else {
                actionCell.textContent = "No conversation";
            }

            row.appendChild(actionCell);
            shipmentRows.appendChild(row);
        });

    } catch (error) {
        shipmentRows.innerHTML =
            `<tr><td colspan="5">${error.message}</td></tr>`;
    }
}

async function loadConversation(conversationId) {
    try {
        const messages = await apiRequest(
            `/ops/conversations/${conversationId}/messages`
        );

        document.getElementById("conversationInfo").textContent =
            `Conversation ID: ${conversationId}`;

        const container = document.getElementById("conversationMessages");
        container.innerHTML = "";

        messages.forEach(message => {
            const bubble = document.createElement("div");
            const sender = message.sender.toLowerCase();

            bubble.className =
                `message ${sender === "customer" ? "customer" : "assistant"}`;

            const content = document.createElement("div");
            content.textContent = message.content;

            const time = document.createElement("small");
            time.textContent = new Date(message.created_at).toLocaleString();

            bubble.appendChild(content);
            bubble.appendChild(time);
            container.appendChild(bubble);
        });

        const controls = document.getElementById("takeoverControls");
        controls.innerHTML = "";

        const takeoverButton = document.createElement("button");
        takeoverButton.textContent = "Human Takeover";
        takeoverButton.onclick = () => updateTakeover(conversationId, "takeover");

        const resumeButton = document.createElement("button");
        resumeButton.textContent = "Resume AI";
        resumeButton.className = "secondary";
        resumeButton.onclick = () => updateTakeover(conversationId, "resume");

        controls.appendChild(takeoverButton);
        controls.appendChild(resumeButton);

    } catch (error) {
        document.getElementById("conversationInfo").textContent =
            error.message;
    }
}

async function updateTakeover(conversationId, action) {
    try {
        const result = await apiRequest(
            `/ops/conversations/${conversationId}/${action}`,
            { method: "POST" }
        );

        alert(result.message);
        await loadShipments();

    } catch (error) {
        alert(error.message);
    }
}

statusFilter.addEventListener("change", loadShipments);

async function initializeDashboard() {
    try {
        await loadMetrics();
        await loadShipments();
    } catch (error) {
        alert(error.message);
    }
}

initializeDashboard();
