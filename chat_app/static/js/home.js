
const create_button = document.querySelector(".create_chat_button")
const delete_button = document.querySelector(".delete_own_chat")
const create_window = document.querySelector("#create_chat_modal")
const delete_window = document.querySelector("#delete_chat_modal")
const chat_name_input = document.querySelector("#chat_name")

const search_chat_input = document.querySelector(".input_search")

const modal_confirm_button_create = create_window.querySelector(".modal_confirm")
const modal_confirm_button_delete = delete_window.querySelector(".modal_confirm")

const chat_template = document.querySelector("#chat_card_template")
const chats_list = document.querySelector(".chats_list")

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
            console.error(data.error)
        }
    }
    catch(err) {
        console.error(err)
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
            create_window.close()
            location.reload()
        }
        else{
            const data = await response.json()
            console.error(data.error)
        }
    }
    catch(err) {
        console.error(err)
    }
    finally{
        modal_confirm_button_create.disabled = false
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
            console.error(data.error)
        }
    }
    catch(err) {
        console.error(err)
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
            console.error(data.error)
        }
    }
    catch(err){
        console.error(err)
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

const settings_button = document.querySelector(".settings_button")
const settings_window = document.querySelector("#settings_modal")
const settings_form = document.querySelector("#settings_form")
const settings_error = document.querySelector("#settings_error")

settings_button?.addEventListener("click", () => {
    settings_error.textContent = ""
    settings_window.showModal()
})

settings_form.addEventListener("submit", async (event) => {
    event.preventDefault()
    settings_error.textContent = ""

    const save_button = settings_form.querySelector(".settings_save")
    save_button.disabled = true

    try {
        const response = await fetch("/update_profile", {
            method: "POST",
            body: new FormData(settings_form)
        })
        const data = await response.json()

        if (response.ok) {
            settings_window.close()
            location.reload()
        }
        else {
            settings_error.textContent = data.error
        }
    }
    catch (error) {
        settings_error.textContent = "Не вдалося зберегти налаштування. Спробуйте ще раз."
        console.error(error)
    }
    finally {
        save_button.disabled = false
    }
})
