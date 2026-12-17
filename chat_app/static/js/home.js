const socket = io()

const create_button = document.querySelector(".create_chat_button")
const delete_button = document.querySelector(".delete_own_chat")
const create_window = document.querySelector("#create_chat_modal")
const delete_window = document.querySelector("#delete_chat_modal")
const chat_name_input = document.querySelector("#chat_name")

const search_chat_input = document.querySelector(".input_search")

const image_input = document.getElementById("image_input")
const load_image_button = document.querySelector(".load_image")
const delete_image_button = document.querySelector(".delete_image")

const modal_confirm_button_create = create_window.querySelector(".modal_confirm")
const modal_confirm_button_delete = delete_window.querySelector(".modal_confirm")

const delete_account_modal = document.getElementById("delete_account_modal")
const delete_account_button = document.querySelector(".delete_account_block")
const delete_account_confirm = delete_account_modal.querySelector(".modal_confirm")

const chat_template = document.querySelector("#chat_card_template")
const empty_chat_card_template = document.getElementById("empty_chat_card_template")
const chats_list = document.querySelector(".chats_list")

const settings_modal = document.getElementById("settings_modal")
const settings_button = document.querySelector(".settings_button")

const settings_form = document.getElementById("settings_form")

const join_window = document.querySelector("#join_chat_modal")
let selected_chat_id = null

const join_confirm_button = join_window.querySelector(".modal_confirm")

const original_chats = chats_list.innerHTML

function renderSearchResults(chats) {
    chats_list.replaceChildren()
    const search_title = document.createElement("p")
    search_title.className = "search_results_title"
    search_title.textContent = "Результати пошуку"
    chats_list.appendChild(search_title)
    if(chats.length === 0) {
        const result_title = document.createElement("p")
        result_title.textContent = "Чатів не знайдено"
        chats_list.appendChild(result_title)
        result_title.className = "search_empty"
        return
    }

    chats.forEach(chat => {
        const card = chat_template.content.cloneNode(true)
        card.querySelector(".chat_name").textContent = chat.name
        card.querySelector(".chat_avatar").textContent = chat.name.slice(0, 2).toUpperCase()
        card.querySelector(".chat_last_message").textContent = `Власник: ${chat.owner_name}`

        const chat_card = card.querySelector(".chat_card")

        if(chat.is_member === true) {
            card.querySelector(".chat_status").textContent = "Учасник"
        }
        else{
            card.querySelector(".chat_status").textContent = ""
            chat_card.addEventListener('click', () => {
                selected_chat_id = chat.id
                join_window.showModal()
            })
        }

        chats_list.appendChild(card)

    });
}

function formatTime(iso) {
    const time = new Date(iso)
    return time.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: true })
}

document.querySelectorAll(".chat_time").forEach((item) => {
    if (item.dataset.time) {
        item.textContent = formatTime(item.dataset.time)
    }
})

delete_image_button.addEventListener('click', async () => {
    try{
        const response = await fetch("/delete_avatar", {
            method: "POST"
        })
        if(response.ok) {
            location.reload()
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
})

image_input.addEventListener('change', async () => {
    try{
        const file = image_input.files[0]

        if (!file) {
            return
        }

        const data = new FormData()
        data.append("avatar", file)

        const response = await fetch("/upload_avatar", {
            method: "POST",
            body: data
        })

        if(response.ok) {
            location.reload()
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
    finally{
        image_input.value = ""
    }
})

load_image_button.addEventListener('click', () => {
    image_input.click()
})

delete_account_confirm.addEventListener('click', async () => {
    delete_account_confirm.disabled = true
    try{
        const response = await fetch("/delete_account", {
            method: "POST"
        })
        if(response.ok) {
            delete_account_modal.close()
            location.href = "/login"
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
    finally{
        delete_account_confirm.disabled = false
    }
})

delete_account_button.addEventListener('click', () => {
    delete_account_modal.showModal()
})

settings_form.addEventListener('submit', async (event) => {
    event.preventDefault()
    const data = new FormData(settings_form)

    const user_data = Object.fromEntries(data)

    const result = JSON.stringify(user_data)

    try{
        const response = await fetch("/update_profile", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: result
        })

        if(response.ok) {
            settings_modal.close()
            location.reload()
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
})

settings_button.addEventListener('click', () => {
    settings_modal.showModal()
})

join_confirm_button.addEventListener('click', async () => {
    if (!selected_chat_id) {
        return
    }
    join_confirm_button.disabled = true
    try{
        const response = await fetch("/join_chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                chat_id: selected_chat_id
            })
        })
        if(response.ok) {
            join_window.close()
            location.reload()
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
    finally {
        join_confirm_button.disabled = false
    }
})

modal_confirm_button_delete.addEventListener('click', async () => {
    modal_confirm_button_delete.disabled = true
    try{
        const response = await fetch("/delete_chat", {
            method: "POST"
        })
        if(response.ok) {
            delete_window.close()
            location.reload()
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
    finally{
        modal_confirm_button_delete.disabled = false
    }
})

modal_confirm_button_create.addEventListener('click', async () => {
    const chat_name = chat_name_input.value.trim()
    if (!chat_name) {
        return
    }
    
    modal_confirm_button_create.disabled = true
    try {
        const response = await fetch("/create_chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                chat_name: chat_name
            })
        })
        if(response.ok) {
            create_window.close()
            location.reload()
        }
        else{
            const data = await response.json()
            alert(data.error)
        }
    }
    catch(err) {
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
    finally{
        modal_confirm_button_create.disabled = false
    }
})

search_chat_input.addEventListener('input', async () => {
    try {
        const query = search_chat_input.value.trim()
        if (!query) {
            chats_list.innerHTML = original_chats
            return
        }
        const response = await fetch(`/search_chats?q=${encodeURIComponent(query)}`)
        const data = await response.json()
        if(response.ok) {
            renderSearchResults(data.chats)
        }
        else{
            alert(data.error)
        }
    }
    catch(err){
        console.error(err)
        alert("Сталася помилка. Спробуйте ще раз.")
    }
})

create_button?.addEventListener('click', () => {
    chat_name_input.value = ""
    create_window.showModal()
})

delete_button?.addEventListener('click', () => {
    delete_window.showModal()
})

let modal_close_buttons = document.querySelectorAll(".modal_close, .modal_cancel")

modal_close_buttons.forEach(button => {
    button.addEventListener('click', () => {
        let modal = button.closest("dialog")
        modal.close()
    })
});

socket.on("you_joined", (data) => {
    console.log("you_joined", data)
    const href = `/chats/${data.chat_id}/`
    if (document.querySelector(`a[href="${href}"]`)) return

    const clone = empty_chat_card_template.content.cloneNode(true)
    clone.querySelector(".chat_link").href = href
    clone.querySelector(".chat_avatar").textContent = data.name.slice(0, 2).toUpperCase()
    clone.querySelector("h3").textContent = data.name
    chats_list.append(clone)
})

socket.on("you_left", (data) => {
    const href = `/chats/${data.chat_id}/`
    if (window.location.pathname === href) {
        window.location.href = "/"
    }
    else {
        const chat_link = document.querySelector(`a[href="/chats/${data.chat_id}/"]`)
        if (chat_link) chat_link.remove()
    }
})

socket.on("chat_updated", (data) => {
    const link = document.querySelector(`a[href="/chats/${data.chat_id}/"]`)
    if (!link) return

    link.querySelector(".chat_last_message").textContent = data.text
    link.querySelector(".chat_time").textContent = formatTime(data.created_at)
})