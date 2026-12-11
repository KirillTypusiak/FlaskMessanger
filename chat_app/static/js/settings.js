// Модальне вікно налаштувань профілю

const settings_open_button = document.querySelector(".settings_button")
const settings_window = document.querySelector("#settings_modal")
const settings_form = document.querySelector("#settings_form")
const settings_save_button = settings_form.querySelector(".modal_confirm")

const gender_select = document.querySelector("#settings_gender")
const birth_date_input = document.querySelector("#settings_birth_date")
const birth_date_box = settings_form.querySelector(".settings_date")
const birth_date_text = settings_form.querySelector(".settings_date_text")


// ---------- Дата і вік ----------

// Сьогоднішня дата у форматі YYYY-MM-DD за місцевим часом
function getTodayString() {
    const today = new Date()
    const month = String(today.getMonth() + 1).padStart(2, "0")
    const day = String(today.getDate()).padStart(2, "0")
    return `${today.getFullYear()}-${month}-${day}`
}

// "1995-04-14" -> Date (за місцевим часом, без зсуву часового поясу)
function parseDate(value) {
    const [year, month, day] = value.split("-").map(Number)
    return new Date(year, month - 1, day)
}

// Повних років на сьогодні
function calculateAge(birth_date) {
    const today = new Date()
    let age = today.getFullYear() - birth_date.getFullYear()
    const had_birthday =
        today.getMonth() > birth_date.getMonth() ||
        (today.getMonth() === birth_date.getMonth() && today.getDate() >= birth_date.getDate())
    if (!had_birthday) {
        age -= 1
    }
    return age
}

// 30 -> "30 років", 21 -> "21 рік", 23 -> "23 роки"
function formatAge(age) {
    const last_two = age % 100
    const last = age % 10
    let word = "років"
    if (last_two < 11 || last_two > 14) {
        if (last === 1) {
            word = "рік"
        }
        else if (last >= 2 && last <= 4) {
            word = "роки"
        }
    }
    return `${age} ${word}`
}

// Date -> "14 квіт. 1995"
function formatDate(date) {
    const parts = new Intl.DateTimeFormat("uk-UA", {
        day: "numeric",
        month: "short",
        year: "numeric",
    }).formatToParts(date)
    const get = type => parts.find(part => part.type === type)?.value ?? ""
    return `${get("day")} ${get("month")} ${get("year")}`
}

function updateBirthDateText() {
    const value = birth_date_input.value
    if (!value) {
        birth_date_text.textContent = "Оберіть дату народження"
        birth_date_text.classList.add("is_empty")
        return
    }
    const date = parseDate(value)
    birth_date_text.classList.remove("is_empty")
    if (value > getTodayString()) {
        birth_date_text.textContent = formatDate(date)
        return
    }
    birth_date_text.textContent = `${formatDate(date)} (${formatAge(calculateAge(date))})`
}

function validateBirthDate() {
    const value = birth_date_input.value
    if (value && value > getTodayString()) {
        showError("birth_date", "Дата народження не може бути в майбутньому")
        return false
    }
    if (value && value < birth_date_input.min) {
        showError("birth_date", "Рік народження не може бути раніше за 1900")
        return false
    }
    showError("birth_date", "")
    return true
}


function updateGenderPlaceholder() {
    gender_select.classList.toggle("is_empty", !gender_select.value)
}

gender_select.addEventListener("change", updateGenderPlaceholder)


// ---------- Помилки ----------

function showError(field, message) {
    const error_element = settings_form.querySelector(`[data-error-for="${field}"]`)
    if (!error_element) {
        return
    }
    error_element.textContent = message
    error_element.closest(".settings_field")?.classList.toggle("has_error", Boolean(message))
}

function clearErrors() {
    settings_form.querySelectorAll("[data-error-for]").forEach(element => {
        showError(element.dataset.errorFor, "")
    })
}


// ---------- Відкриття вікна ----------

settings_open_button.addEventListener("click", () => {
    // Скидаємо незбережені зміни до значень із сервера
    settings_form.reset()
    gender_select.value = gender_select.dataset.initial
    birth_date_input.max = getTodayString()
    clearErrors()
    updateGenderPlaceholder()
    updateBirthDateText()
    settings_window.showModal()
})

// Клік по рядку з датою відкриває календар
birth_date_box.addEventListener("click", () => {
    try {
        birth_date_input.showPicker()
    }
    catch (err) {
        birth_date_input.focus()
    }
})

birth_date_input.addEventListener("change", () => {
    updateBirthDateText()
    validateBirthDate()
})

birth_date_input.addEventListener("input", updateBirthDateText)


// ---------- Збереження ----------

settings_form.addEventListener("submit", async event => {
    event.preventDefault()
    clearErrors()

    if (!validateBirthDate()) {
        return
    }

    const form_data = new FormData(settings_form)
    const payload = {
        first_name: form_data.get("first_name"),
        last_name: form_data.get("last_name"),
        username: form_data.get("username"),
        gender: gender_select.value,
        birth_date: birth_date_input.value,
    }

    settings_save_button.disabled = true
    try {
        const response = await fetch("/settings", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        })
        const data = await response.json()

        if (response.ok) {
            settings_window.close()
            location.reload()
            return
        }

        if (data.errors) {
            Object.entries(data.errors).forEach(([field, message]) => showError(field, message))
        }
        else {
            showError("common", "Не вдалося зберегти зміни. Спробуйте ще раз.")
            console.error(data.error)
        }
    }
    catch (err) {
        showError("common", "Не вдалося зберегти зміни. Перевірте з'єднання.")
        console.error(err)
    }
    finally {
        settings_save_button.disabled = false
    }
})

// Кнопки "Замінити"/"Видалити" аватар і "Видалити аккаунт" поки без функції
