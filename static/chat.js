function handleEnter(e) {
    if (e.key === 'Enter') {
        sendMessage();
    }
}

async function sendMessage() {
    const input = document.getElementById("userMsg");
    const text = input.value.trim();
    const chatBox = document.getElementById("chatBox");

    if (!text) return;

    // 1. Add User Message
    addMessage(text, 'user');
    input.value = "";

    // 2. Add Loading Indicator
    const loadingId = addMessage("Thinking...", 'bot', true);

    // 3. Send to Backend
    try {
        const response = await fetch("/get_response", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text })
        });
        const data = await response.json();

        // Remove loading and add bot response
        document.getElementById(loadingId).remove();
        addMessage(data.response, 'bot');

    } catch (error) {
        document.getElementById(loadingId).remove();
        addMessage("Sorry, I am having trouble connecting to my brain right now.", 'bot');
    }
}

function addMessage(text, sender, isLoading=false) {
    const chatBox = document.getElementById("chatBox");
    const msgDiv = document.createElement("div");
    msgDiv.classList.add("message", sender === 'user' ? 'user-msg' : 'bot-msg');
    
    // Generate unique ID for loading
    const msgId = "msg-" + Date.now();
    msgDiv.id = msgId;

    msgDiv.innerHTML = `
        <div class="msg-bubble" style="${isLoading ? 'font-style:italic; opacity:0.7' : ''}">
            ${text}
        </div>
    `;

    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight; // Auto scroll to bottom
    return msgId;
}