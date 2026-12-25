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


const users = JSON.parse(document.querySelector("#users_data").textContent)
const users_list = document.querySelector(".users_list")
const user_template = document.getElementById("user_template")
const users_counter = document.querySelector(".users_counter")
const users_online = document.querySelector(".users_online")

function renderUser(user) {
    const node = user_template.content.cloneNode(true)
    node.querySelector(".user_name").textContent = user.name
    
    const avatar = node.querySelector(".user_avatar")

    fillAvatar(avatar, user)

    node.querySelector(".user_status").classList.toggle("status_online", user.active)
    node.querySelector(".user_card").dataset.userId = user.id
    node.querySelector(".user_card").classList.toggle("user_own", user.id === user_id)

    users_list.append(node)
}

function shortTitle(title) {
    const words = title.trim().split(" ").filter(Boolean)
    return words.slice(0, 2).map(word => word[0]).join("").toUpperCase() || "?"
}

function updateCounters() {
    users_counter.textContent = `${users_list.querySelectorAll(".user_card").length} користувача`
}

function showOnlineCount(count) {
    users_online.textContent = `${count} онлайн`
}

function setUserStatus(card, online) {
    card.querySelector(".user_status").classList.toggle("status_online", online)

    if (!user_info.hidden && user_info.dataset.userId === card.dataset.userId) {
        user_info.querySelector(".user_status").classList.toggle("status_online", online)
    }
}

users.forEach(renderUser)
updateCounters()
showOnlineCount(users.filter(user => user.active).length)

const user_name_info = document.querySelector(".user_name_info")
const user_username_info = document.querySelector(".user_username_info")
const user_info = document.querySelector(".user_info")
const user_info_close = document.querySelector(".user_info_close")
const user_info_birthdate = document.querySelector(".user_info_birthdate")
const user_info_gender = document.querySelector(".user_info_gender")

user_info_close.addEventListener('click', () => {
    user_info.hidden = true
})

users_list.addEventListener("click", (event) => {
    const row = event.target.closest(".user_card")
    if (!row) return

    const contact = users.find((item) => item.id === Number(row.dataset.userId))

    user_info.dataset.userId = contact.id

    const user_avatar_info = user_info.querySelector(".user_avatar_info")
    user_avatar_info.replaceChildren()          // убрать аватар прошлого пользователя
    fillAvatar(user_avatar_info, contact)

    const dot = document.createElement("span")
    dot.className = "user_status"
    dot.classList.toggle("status_online", row.querySelector(".user_status").classList.contains("status_online"))
    user_avatar_info.append(dot)

    user_name_info.textContent = contact.name
    user_username_info.textContent = contact.username ? `@${contact.username}` : ""
    user_info_birthdate.textContent = format_birthdate(contact.birth_date)
    user_info_gender.textContent = contact.gender === null ? "—" : contact.gender ? "Чоловік" : "Жінка"
    user_info.hidden = false
})

function get_age(iso) {
    const founded = new Date(iso)
    const today = new Date()

    let years = today.getFullYear() - founded.getFullYear()
    const had_anniversary =
        today.getMonth() > founded.getMonth() ||
        (today.getMonth() === founded.getMonth() && today.getDate() >= founded.getDate())

    if (!had_anniversary) years -= 1
    return years
}

function format_birthdate(iso) {
    if (!iso) return "—"

    const date = new Date(iso).toLocaleDateString("uk-UA", {
        day: "numeric",
        month: "short",
        year: "numeric",
        timeZone: "UTC"
    })

    return `${date} (${get_age(iso)} років)`
}

function fillAvatar(avatar, user) {
    if (user.avatar) {
        const img = document.createElement("img")
        img.src = user.avatar
        avatar.prepend(img)
    } else {
        avatar.prepend(shortTitle(user.name))
    }
    avatar.style.backgroundColor = colors[user.id % colors.length]
}


socket.on("user_status", (data) => {
    const card = users_list.querySelector(`.user_card[data-user-id="${data.user_id}"]`)
    if (card) setUserStatus(card, data.online)
})

// повний список приходить після кожного підключення, зокрема після втрати зв'язку
socket.on("online_users", (data) => {
    users_list.querySelectorAll(".user_card").forEach((card) => {
        setUserStatus(card, data.user_ids.includes(Number(card.dataset.userId)))
    })
    showOnlineCount(data.count)
})

socket.on("online_count", (data) => {
    showOnlineCount(data.count)
})

socket.on("user_joined", (user) => {
    if (users_list.querySelector(`.user_card[data-user-id="${user.id}"]`)) return
    users.push(user)
    renderUser(user)
    updateCounters()
})

socket.on("user_left", (data) => {
    const card = users_list.querySelector(`.user_card[data-user-id="${data.user_id}"]`)
    if (card) card.remove()

    if (!user_info.hidden && Number(user_info.dataset.userId) === data.user_id) {
        user_info.hidden = true
    }
    updateCounters()
})