
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const chatMessages = document.getElementById("chatMessages");
const sendButton = document.getElementById("sendButton");
const clearChatButton = document.getElementById("clearChat");
const suggestionButtons = document.querySelectorAll(".suggestion-button");

const API_URL = STYLIST_API_URL;

// Conversation exists only in browser memory.
let conversationHistory = [];
let conversationState = {};
let isSending = false;


// CREATE ELEMENT
function createElement(tag, className, text = "") {

    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (text) {
        element.textContent = text;
    }

    return element;
}


// SCROLL CHAT TO BOTTOM
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// DISPLAY MESSAGE
function displayMessage(role, content) {

    const message = createElement(
        "div",
        role === "user"
            ? "message user-message"
            : "message assistant-message"
    );

    if (role === "assistant") {

        const avatar = createElement(
            "div",
            "message-avatar",
            "S"
        );

        message.appendChild(avatar);
    }

    const messageContent = createElement(
        "div",
        "message-content"
    );

    if (role === "assistant") {

        const sender = createElement(
            "p",
            "message-sender",
            "STYLRAI STYLIST"
        );

        messageContent.appendChild(sender);
    }

    const bubble = createElement(
        "div",
        "message-bubble"
    );

    if (role === "assistant") {

        bubble.innerHTML = DOMPurify.sanitize(
            marked.parse(content)
        );

    } else {

        bubble.textContent = content;

    }

    messageContent.appendChild(bubble);
    message.appendChild(messageContent);

    chatMessages.appendChild(message);

    scrollToBottom();

    return messageContent;
}


// DISPLAY PRODUCT CARDS
function displayProducts(products, messageContent) {

    if (!Array.isArray(products) || products.length === 0) {
        return;
    }

    const productContainer = createElement(
        "div",
        "chat-products"
    );

    products.forEach(product => {

        const card = createElement(
            "article",
            "chat-product-card"
        );

        const image = document.createElement("img");

        image.src = product.image_url;
        image.alt = product.name;
        image.loading = "lazy";

        const info = createElement(
            "div",
            "chat-product-info"
        );

        const name = createElement(
            "h4",
            "",
            product.name
        );

        const price = createElement(
            "p",
            "",
            `₹${product.price}`
        );

        const link = createElement(
            "a",
            "",
            "View Product"
        );

        link.href = product.product_url;

        info.appendChild(name);
        info.appendChild(price);
        info.appendChild(link);

        card.appendChild(image);
        card.appendChild(info);

        productContainer.appendChild(card);
    });

    messageContent.appendChild(productContainer);

    scrollToBottom();
}


// SHOW TYPING INDICATOR
function showTypingIndicator() {

    const indicator = createElement(
        "div",
        "typing-indicator",
        "StylrAI is thinking..."
    );

    indicator.id = "typingIndicator";

    chatMessages.appendChild(indicator);

    scrollToBottom();
}


// REMOVE TYPING INDICATOR
function removeTypingIndicator() {

    const indicator = document.getElementById(
        "typingIndicator"
    );

    if (indicator) {
        indicator.remove();
    }
}


// SEND MESSAGE TO DJANGO API
async function sendMessage(message) {

    if (isSending || !message.trim()) {
        return;
    }

    isSending = true;

    sendButton.disabled = true;
    messageInput.disabled = true;

    displayMessage("user", message);

    const previousHistory = conversationHistory.slice(-10);

    conversationHistory.push({
        role: "user",
        content: message
    });

    showTypingIndicator();

    try {

        const csrfToken = document.querySelector(
            '[name="csrfmiddlewaretoken"]'
        ).value;

        const response = await fetch(API_URL, {

            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrfToken
            },

            body: JSON.stringify({
                message: message,
                history: previousHistory,
                conversation_state: conversationState
            })

        });

        const data = await response.json();

        removeTypingIndicator();

        if (!response.ok) {

            // Remove the failed user message from history.
            conversationHistory.pop();

            throw new Error(
                data.error || "Unable to get a response."
            );
        }

        // Update structured conversation state.
        if (
            data.conversation_state &&
            typeof data.conversation_state === "object"
        ) {
            conversationState = data.conversation_state;
        }

        const assistantContent = displayMessage(
            "assistant",
            data.reply
        );

        conversationHistory.push({
            role: "assistant",
            content: data.reply
        });

        displayProducts(
            data.products,
            assistantContent
        );

    } catch (error) {

        removeTypingIndicator();

        displayMessage(
            "assistant",
            error.message ||
            "Something went wrong. Please try again."
        );

    } finally {

        isSending = false;

        sendButton.disabled = false;
        messageInput.disabled = false;

        messageInput.focus();

        scrollToBottom();
    }
}


// HANDLE FORM SUBMISSION
chatForm.addEventListener("submit", function(event) {

    event.preventDefault();

    const message = messageInput.value.trim();

    if (!message || isSending) {
        return;
    }

    messageInput.value = "";

    sendMessage(message);
});


// SUGGESTED PROMPTS
suggestionButtons.forEach(button => {

    button.addEventListener("click", function() {

        if (isSending) {
            return;
        }

        const message = this.textContent.trim();

        messageInput.value = "";

        sendMessage(message);
    });

});


// NEW CHAT
clearChatButton.addEventListener("click", function() {

    if (isSending) {
        return;
    }

    conversationHistory = [];
    conversationState = {};

    chatMessages.innerHTML = `
        <div class="message assistant-message">

            <div class="message-avatar">S</div>

            <div class="message-content">

                <p class="message-sender">STYLRAI STYLIST</p>

                <div class="message-bubble">
                    Hello again! Welcome to StylrAI.

                    What would you like help styling today?
                </div>

            </div>

        </div>
    `;

    messageInput.value = "";

    scrollToBottom();

});


// ENTER TO SEND, SHIFT + ENTER FOR NEW LINE
messageInput.addEventListener("keydown", function(event) {

    if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.isComposing
    ) {
        event.preventDefault();

        chatForm.requestSubmit();
    }

});
