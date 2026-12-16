const chat = document.querySelector(".chat")
const messages_container = document.querySelector(".messages_container")
const message_form = document.querySelector(".message_form")
const message_input = document.querySelector(".message_input")
const message_template = document.getElementById("message_template")
const leave_chat_modal = document.getElementById("leave_chat_modal")
const chat_menu_button = document.querySelector(".chat_menu_button")
const leave_chat_button = leave_chat_modal.querySelector(".modal_confirm")
const colors = ["#469FFA", "#8B5CF6", "#10B981", "#F59E0B", "#EC4899", "#EF4444", "#6366F1", "#14B8A6"]

const messages = JSON.parse(document.querySelector("#messages_data").textContent)

const socket = io()

const user_id = Number(chat.dataset.userId)
const chat_id = Number(chat.dataset.chatId)

function formatTime(iso) {
    const time = new Date(iso)
    return time.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: true })
}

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

socket.on("connect", () => {
    socket.emit("join", {chat_id: chat_id})
})

socket.on("new_message", (data) => {
    renderMessage(data)
    scrollToBottom()
})

socket.on("you_left", () => {
    window.location.href = "/"
})

socket.on("member_left", (data) => {
    const note = document.createElement("p")
    note.textContent = `${data.name} покинув чат`
    messages_container.append(note)
    note.className = "system_message"
    scrollToBottom()
})

socket.on("join_chat", (data) => {
    const note = document.createElement("p")
    note.textContent = `${data.name} вступив в чат`
    messages_container.append(note)
    note.className = "system_message"
    scrollToBottom()
})

messages.forEach((message) => {
    renderMessage(message)
});
scrollToBottom()

chat_menu_button.addEventListener("click", () => {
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

