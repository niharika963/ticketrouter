const API = "/api";

const form = document.getElementById("ticketForm");
const result = document.getElementById("result");
const tickets = document.getElementById("tickets");

form.addEventListener("submit", async function(event) {
    event.preventDefault();

    const data = {
        customer_name: document.getElementById("customer_name").value,
        customer_email: document.getElementById("customer_email").value,
        subject: document.getElementById("subject").value,
        description: document.getElementById("description").value,
        priority: document.getElementById("priority").value
    };

    result.textContent = "Processing ticket...";

    try {
        const response = await fetch(`${API}/tickets`, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const prediction = await response.json();
        result.replaceChildren();

        const fields = [
            ["Ticket ID", prediction.ticket_number],
            ["Predicted Queue", prediction.predicted_queue],
            ["Assigned Queue", prediction.assigned_queue],
            ["Confidence", (prediction.confidence * 100).toFixed(2) + "%"],
            ["Status", prediction.status],
            ["Needs Review", prediction.needs_review ? "Yes" : "No"]
        ];

        fields.forEach(([label, value]) => {
            const p = document.createElement("p");
            p.textContent = `${label}: ${value}`;
            result.appendChild(p);
        });

        const heading = document.createElement("h3");
        heading.textContent = "Top Predictions";
        result.appendChild(heading);

        (prediction.top_predictions || []).forEach(item => {
            const p = document.createElement("p");
            p.textContent =
                `${item.queue}: ${(item.confidence * 100).toFixed(2)}%`;
            result.appendChild(p);
        });

        form.reset();
        await loadTickets();

    } catch (error) {
        result.textContent = "Error: " + error.message;
    }
});

async function loadTickets() {
    try {
        const response = await fetch(`${API}/tickets`);

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        const list = Array.isArray(data) ? data : (data.tickets || []);

        tickets.replaceChildren();

        list.forEach(ticket => {
            const div = document.createElement("div");
            div.className = "ticket";

            div.textContent =
                `${ticket.ticket_number} | ${ticket.subject} | ` +
                `${ticket.assigned_queue} | ${ticket.status}`;

            tickets.appendChild(div);
        });

    } catch (error) {
        tickets.textContent = "Unable to load tickets: " + error.message;
    }
}

document.getElementById("refresh")
    .addEventListener("click", loadTickets);

loadTickets();
