
const chatBox = document.getElementById("chat-box");
const userInput = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const clearButton = document.getElementById("clear-button");
const welcomeScreen = document.getElementById("welcome-screen");

const facultySelect = document.getElementById("faculty-select");
const daySelect = document.getElementById("day-select");
const viewTimetableButton = document.getElementById("view-timetable-button");

const weeklyTimetableButton = document.getElementById("weekly-timetable-button");
const weeklyTimetableContainer = document.getElementById("weekly-timetable-container");
const weeklyTimetableHeading = document.getElementById("weekly-timetable-heading");
const weeklyTimetableSubheading = document.getElementById("weekly-timetable-subheading");
const weeklyTimetableContent = document.getElementById("weekly-timetable-content");

const API_URL = "http://127.0.0.1:8000/chat";
const WEEKLY_API_URL = "http://127.0.0.1:8000/weekly-timetable";

let isSending = false;
let isLoadingWeekly = false;


// Add a message to the chat
function addMessage(message, sender) {
    const messageDiv = document.createElement("div");
    messageDiv.classList.add("message", `${sender}-message`);

    const avatar = document.createElement("div");
    avatar.classList.add("message-avatar");
    avatar.textContent = sender === "bot" ? "🤖" : "👤";

    const contentDiv = document.createElement("div");
    contentDiv.classList.add("message-content");
    contentDiv.textContent = message;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);

    chatBox.appendChild(messageDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}


// Show loading animation
function showTyping() {
    const typingDiv = document.createElement("div");

    typingDiv.id = "typing-indicator";
    typingDiv.classList.add("typing");
    typingDiv.textContent = "🤖 Assistant is thinking...";

    chatBox.appendChild(typingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}


// Remove loading animation
function removeTyping() {
    const typingDiv = document.getElementById("typing-indicator");

    if (typingDiv) {
        typingDiv.remove();
    }
}


// Send question to backend
async function sendMessage(question = null) {

    if (isSending || isLoadingWeekly) {
        return;
    }

    const message = question || userInput.value.trim();

    if (!message) {
        return;
    }

    isSending = true;

    if (welcomeScreen) {
        welcomeScreen.style.display = "none";
    }

    if (weeklyTimetableContainer) {
        weeklyTimetableContainer.hidden = true;
    }

    addMessage(message, "user");

    userInput.value = "";

    sendButton.disabled = true;
    sendButton.textContent = "Sending...";

    if (viewTimetableButton) {
        viewTimetableButton.disabled = true;
    }

    if (weeklyTimetableButton) {
        weeklyTimetableButton.disabled = true;
    }

    showTyping();

    try {

        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Something went wrong."
            );
        }

        removeTyping();

        addMessage(
            data.answer || "Sorry, I could not find an answer.",
            "bot"
        );

    } catch (error) {

        console.error("Chat error:", error);

        removeTyping();

        addMessage(
            "Unable to connect or process your request. Please check that the backend is running and try again.",
            "bot"
        );

    } finally {

        isSending = false;

        sendButton.disabled = false;
        sendButton.textContent = "Send ➤";

        if (viewTimetableButton) {
            viewTimetableButton.disabled = false;
        }

        if (weeklyTimetableButton) {
            weeklyTimetableButton.disabled = false;
        }

        userInput.focus();
    }
}


// Display weekly timetable as a table
function displayWeeklyTimetable(data) {

    const timetable = data.timetable || [];

    weeklyTimetableContent.innerHTML = "";

    if (timetable.length === 0) {
        weeklyTimetableContent.textContent =
            data.message || "No weekly timetable found.";
        return;
    }

    const days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday"
    ];

    // Group timetable records by time slot
    const slots = {};

    timetable.forEach(record => {

        const start = record.start_time;
        const end = record.end_time;
        const slotKey = `${start}-${end}`;

        if (!slots[slotKey]) {
            slots[slotKey] = {
                start: start,
                end: end,
                classes: {}
            };
        }

        slots[slotKey].classes[record.day.toLowerCase()] = record;

    });

    const sortedSlots = Object.values(slots).sort((a, b) => {
        return a.start.localeCompare(b.start);
    });

    // Create a scrollable table wrapper
    const wrapper = document.createElement("div");
    wrapper.className = "weekly-timetable-wrapper";

    const table = document.createElement("table");
    table.className = "weekly-timetable";

    // Create table heading
    const thead = document.createElement("thead");
    const headerRow = document.createElement("tr");

    const timeHeader = document.createElement("th");
    timeHeader.textContent = "Time";
    headerRow.appendChild(timeHeader);

    days.forEach(day => {
        const th = document.createElement("th");
        th.textContent = day;
        headerRow.appendChild(th);
    });

    thead.appendChild(headerRow);
    table.appendChild(thead);

    // Create table body
    const tbody = document.createElement("tbody");

    sortedSlots.forEach(slot => {

        const row = document.createElement("tr");

        const timeCell = document.createElement("td");
        timeCell.className = "weekly-time-cell";
        timeCell.textContent = `${slot.start} - ${slot.end}`;

        row.appendChild(timeCell);

        days.forEach(day => {

            const cell = document.createElement("td");
            cell.className = "weekly-class-cell";

            const record = slot.classes[day.toLowerCase()];

            if (record) {

                const subject = document.createElement("strong");
                subject.textContent = record.subject;

                const room = document.createElement("span");
                room.textContent =
                    `Room ${record.room_number}`;

                const building = document.createElement("small");
                building.textContent = record.building || "";

                cell.appendChild(subject);
                cell.appendChild(room);
                cell.appendChild(building);

            } else {

                cell.textContent = "—";
                cell.classList.add("weekly-empty-cell");

            }

            row.appendChild(cell);

        });

        tbody.appendChild(row);

    });

    table.appendChild(tbody);
    wrapper.appendChild(table);
    weeklyTimetableContent.appendChild(wrapper);
}


// Fetch and display weekly timetable
async function showWeeklyTimetable() {

    if (isSending || isLoadingWeekly) {
        return;
    }

    const faculty = facultySelect.value;

    if (!faculty) {
        alert("Please select a faculty member.");
        return;
    }

    isLoadingWeekly = true;

    if (welcomeScreen) {
        welcomeScreen.style.display = "none";
    }

    if (weeklyTimetableContainer) {
        weeklyTimetableContainer.hidden = false;
    }

    weeklyTimetableHeading.textContent = "Weekly Timetable";
    weeklyTimetableSubheading.textContent =
        `Loading timetable for ${faculty}...`;

    weeklyTimetableContent.textContent =
        "Please wait while we retrieve the timetable.";

    weeklyTimetableButton.disabled = true;

    if (sendButton) {
        sendButton.disabled = true;
    }

    if (viewTimetableButton) {
        viewTimetableButton.disabled = true;
    }

    try {

        const response = await fetch(WEEKLY_API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                faculty_name: faculty
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Unable to retrieve weekly timetable."
            );
        }

        weeklyTimetableHeading.textContent =
            "Weekly Timetable";

        weeklyTimetableSubheading.textContent =
            `Faculty: ${data.faculty_name || faculty}`;

        displayWeeklyTimetable(data);

    } catch (error) {

        console.error("Weekly timetable error:", error);

        weeklyTimetableSubheading.textContent =
            `Faculty: ${faculty}`;

        weeklyTimetableContent.textContent =
            error.message || "Unable to load weekly timetable.";

    } finally {

        isLoadingWeekly = false;

        weeklyTimetableButton.disabled = false;

        if (sendButton) {
            sendButton.disabled = false;
        }

        if (viewTimetableButton) {
            viewTimetableButton.disabled = false;
        }

    }

}


// Send button
sendButton.addEventListener("click", function() {
    sendMessage();
});


// Press Enter to send
userInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        sendMessage();
    }

});


// Clear chat
clearButton.addEventListener("click", function() {

    if (isSending || isLoadingWeekly) {
        return;
    }

    // Remove chat messages and loading indicators
    chatBox.querySelectorAll(".message, .typing").forEach(element => {
        element.remove();
    });

    // Hide weekly timetable
    if (weeklyTimetableContainer) {
        weeklyTimetableContainer.hidden = true;
    }

    if (weeklyTimetableContent) {
        weeklyTimetableContent.innerHTML = "";
    }

    // Show welcome screen again
    if (welcomeScreen) {
        welcomeScreen.style.display = "block";
        chatBox.prepend(welcomeScreen);
    }

    userInput.value = "";
    userInput.focus();

});


// Faculty and day dropdown timetable selection
if (viewTimetableButton) {

    viewTimetableButton.addEventListener("click", function() {

        const faculty = facultySelect.value;
        const day = daySelect.value;

        if (!faculty || !day) {
            alert("Please select both faculty and day.");
            return;
        }

        const question = `Show ${faculty} timetable on ${day}`;

        sendMessage(question);

    });

}


// Weekly timetable button
if (weeklyTimetableButton) {

    weeklyTimetableButton.addEventListener(
        "click",
        showWeeklyTimetable
    );

}


// Suggested questions in sidebar and welcome cards
document.querySelectorAll("[data-question]").forEach(button => {

    button.addEventListener("click", function() {

        const question = this.getAttribute("data-question");

        sendMessage(question);

    });

});
