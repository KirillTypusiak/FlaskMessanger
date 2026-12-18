const chat = document.querySelector(".chat")
const messages_container = document.querySelector(".messages_container")
const message_form = document.querySelector(".message_form")
const message_input = document.querySelector(".message_input")
const message_template = document.getElementById("message_template")
const leave_chat_modal = document.getElementById("leave_chat_modal")
const chat_menu_button = document.querySelector(".chat_menu_button")
const leave_chat_button = leave_chat_modal.querySelector(".modal_confirm")
const colors = ["#469FFA", "#8B5CF6", "#10B981", "#F59E0B", "#EC4899", "#EF4444", "#6366F1", "#14B8A6"]

const search_in_chat = document.querySelector(".search_in_chat")

const messages = JSON.parse(document.querySelector("#messages_data").textContent)

const search_message_bar = document.querySelector("#search_message_bar")
const search_message_input = document.querySelector("#search_message_input")
const search_message_close = document.querySelector("#search_message_close")
const search_message_counter = document.querySelector("#search_message_counter")
const prev_button = document.querySelector("#search_message_prev")
const next_button = document.querySelector("#search_message_next")
const scroll_bottom_button = document.querySelector("#scroll_bottom_button")

const user_id = Number(chat.dataset.userId)
const chat_id = Number(chat.dataset.chatId)

function renderMessage(message) {
    if (message.is_pinned) {
        const note = document.createElement("p")
        note.className = "system_message"
        note.textContent = message.text
        messages_container.append(note)
        scrollToBottom()
        return
    }
    const clone = message_template.content.cloneNode(true);

    clone.querySelector(".message_author").textContent = message.author
    clone.querySelector(".message_time").textContent = formatTime(message.created_at)
    clone.querySelector(".message_text").textContent = message.text
    clone.querySelector(".message_avatar").textContent = message.author.slice(0, 1).toUpperCase()
    clone.querySelector(".message_avatar").style.backgroundColor = colors[message.user_id % colors.length]

    if (message.user_id === user_id) {
        clone.querySelector(".message").classList.add("message_own")
    }
    messages_container.appendChild(clone)

    scrollToBottom()
}

function scrollToBottom() {
    messages_container.scrollTop = messages_container.scrollHeight
}

function highlight(element, query) {
    const text = element.textContent
    const lower = text.toLowerCase()
    element.textContent = ""                       // очистили, соберём заново

    let start = 0
    let index = lower.indexOf(query, start)        // где следующее совпадение, или -1

    while (index !== -1) {
        element.append(text.slice(start, index))   // обычный кусок до совпадения
        const mark = document.createElement("mark")
        mark.textContent = text.slice(index, index + query.length)
        element.append(mark)                       // само совпадение
        start = index + query.length
        index = lower.indexOf(query, start)
    }
    element.append(text.slice(start))              // хвост после последнего
}

function clearHighlight() {
    const texts = document.querySelectorAll(".message_text")
    texts.forEach(element => {
        element.textContent = element.textContent
    });
}

messages_container.addEventListener("scroll", () => {
    const distance = messages_container.scrollHeight - messages_container.scrollTop - messages_container.clientHeight
    scroll_bottom_button.hidden = distance < 200
})

scroll_bottom_button.addEventListener("click", () => {
    messages_container.scrollTo({top: messages_container.scrollHeight, behavior: "smooth"})
})

search_in_chat.addEventListener('click', () => {
    search_message_bar.hidden = false
    search_message_input.focus()
})

search_message_close.addEventListener('click', () => {
    search_message_bar.hidden = true
    search_message_input.value = ""
    search_message_counter.textContent = ""
    clearHighlight()
    clearCurrent()
})

search_message_input.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        search_message_close.click()
    }

    if (event.key === "Enter") {
        step(-1)
    }
})

function clearCurrent() {
    document.querySelectorAll(".message_current").forEach((message_current) => {
        message_current.classList.remove("message_current")
    })
}

function step(direction) {
    if (found_notes.length === 0) return

    current_index = (current_index + direction + found_notes.length) % found_notes.length
    showCurrent()
}

prev_button.addEventListener("click", () => step(-1))
next_button.addEventListener("click", () => step(1))

let current_index = -1

function showCurrent() {
    clearCurrent()

    if (found_notes.length === 0) {
        search_message_counter.textContent = "Нічого не знайдено"
        return
    }

    const note = found_notes[current_index]
    note.classList.add("message_current")
    note.scrollIntoView({block: "center"})
    search_message_counter.textContent = `${current_index + 1} з ${found_notes.length}`
}

let found_notes = []

search_message_input.addEventListener("input", () => {
    clearHighlight()

    const query = search_message_input.value.trim().toLowerCase()
    found_notes = []

    if (!query) {
        search_message_counter.textContent = ""
        clearCurrent()
        return
    }

    document.querySelectorAll(".message").forEach((message_element) => {
        const text_element = message_element.querySelector(".message_text")
        const text = text_element.textContent.toLowerCase()
        if (text.includes(query)) {
            highlight(text_element, query)
            found_notes.push(message_element)
        }
    })

    current_index = found_notes.length - 1
    showCurrent()
})

socket.on("connect", () => {
    socket.emit("join", {chat_id: chat_id})
})

socket.on("new_message", (data) => {
    renderMessage(data)
})

messages.forEach((message) => {
    renderMessage(message)
});
scrollToBottom()

chat_menu_button?.addEventListener("click", () => {
    leave_chat_modal.showModal()
})

leave_chat_button.addEventListener("click", () => {
    leave_chat_modal.close()
    socket.emit("leave", {chat_id: chat_id});
})

message_form.addEventListener("submit", (event) => {
    event.preventDefault()
    const text = message_input.value.trim()
    if (!text) return
    socket.emit("send_message", {chat_id: chat_id, text: text});
    message_input.value = ""
})

