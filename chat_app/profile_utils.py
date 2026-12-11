"""
Допоміжні функції для налаштувань профілю: перевірка даних і підрахунок віку.
Тут немає роботи з базою, тому функції легко тестувати окремо.
"""

import re
from datetime import date

# Стать зберігається в колонці user.gender (Boolean):
#   True  - чоловіча
#   False - жіноча
#   None  - не вказано
GENDER_TO_DB = {
    "male": True,
    "female": False,
}
GENDER_FROM_DB = {value: key for key, value in GENDER_TO_DB.items()}

NAME_MAX_LENGTH = 50
MIN_BIRTH_YEAR = 1900

# Літери будь-якої мови; між частинами можна пробіл, дефіс або апостроф (Анна-Марія, Д'Арк)
NAME_PATTERN = re.compile(r"^[^\W\d_]+(?:[ '’\-][^\W\d_]+)*$")
# Латиниця, цифри, крапка і підкреслення, від 3 до 30 символів
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.]{3,30}$")


def calculate_age(birth_date, today = None):
    """Повних років на сьогодні (день народження ще не настав - мінус рік)."""
    today = today or date.today()
    had_birthday = (today.month, today.day) >= (birth_date.month, birth_date.day)
    return today.year - birth_date.year - (0 if had_birthday else 1)


def format_age(age):
    """30 -> '30 років', 21 -> '21 рік', 23 -> '23 роки'."""
    last_two = age % 100
    last = age % 10
    if 11 <= last_two <= 14:
        word = "років"
    elif last == 1:
        word = "рік"
    elif 2 <= last <= 4:
        word = "роки"
    else:
        word = "років"
    return f"{age} {word}"


def get_initials(user):
    """Ініціали для аватара: з імені й прізвища, або з username, або з email."""
    first_name = (user.first_name or "").strip()
    last_name = (user.last_name or "").strip()
    if first_name or last_name:
        return (first_name[:1] + last_name[:1]).upper()
    source = (user.username or user.email or "?").strip()
    return source[:2].upper()


def _clean_name(value, label, errors, field):
    if value is None:
        return None
    if not isinstance(value, str):
        errors[field] = "Неправильний формат"
        return None
    value = " ".join(value.split())
    if not value:
        return None
    if len(value) > NAME_MAX_LENGTH:
        errors[field] = f"{label} не може бути довшим за {NAME_MAX_LENGTH} символів"
    elif not NAME_PATTERN.match(value):
        errors[field] = f"{label} може містити лише літери, пробіл, дефіс або апостроф"
    return value


def validate_profile(data, today = None):
    """
    Перевіряє дані з форми налаштувань.

    Повертає (cleaned, errors):
        cleaned - словник значень, готових до запису в таблицю user
        errors  - словник {назва_поля: текст помилки}; порожній, якщо все добре
    """
    today = today or date.today()
    errors = {}
    cleaned = {}

    cleaned["first_name"] = _clean_name(data.get("first_name"), "Ім'я", errors, "first_name")
    cleaned["last_name"] = _clean_name(data.get("last_name"), "Прізвище", errors, "last_name")

    # Ім'я користувача
    username = data.get("username")
    if username is not None and not isinstance(username, str):
        errors["username"] = "Неправильний формат"
        username = None
    username = (username or "").strip().lstrip("@")
    if username and not USERNAME_PATTERN.match(username):
        errors["username"] = "Від 3 до 30 символів: латинські літери, цифри, крапка або _"
    cleaned["username"] = username or None

    # Стать - лише один із двох варіантів
    gender = data.get("gender")
    if gender in (None, ""):
        cleaned["gender"] = None
    elif gender in GENDER_TO_DB:
        cleaned["gender"] = GENDER_TO_DB[gender]
    else:
        errors["gender"] = "Оберіть одну зі статей: чоловіча або жіноча"

    # Дата народження: правильна дата, не в майбутньому
    birth_date = data.get("birth_date")
    if birth_date in (None, ""):
        cleaned["birth_date"] = None
    else:
        try:
            if not isinstance(birth_date, str):
                raise ValueError
            parsed = date.fromisoformat(birth_date)
        except ValueError:
            errors["birth_date"] = "Неправильна дата"
        else:
            if parsed > today:
                errors["birth_date"] = "Дата народження не може бути в майбутньому"
            elif parsed.year < MIN_BIRTH_YEAR:
                errors["birth_date"] = f"Рік народження не може бути раніше за {MIN_BIRTH_YEAR}"
            else:
                cleaned["birth_date"] = parsed

    return cleaned, errors


def profile_to_dict(user, today = None):
    """Дані профілю для відповіді JSON."""
    age = calculate_age(user.birth_date, today) if user.birth_date else None
    return {
        "first_name": user.first_name or "",
        "last_name": user.last_name or "",
        "username": user.username or "",
        "gender": GENDER_FROM_DB.get(user.gender, ""),
        "birth_date": user.birth_date.isoformat() if user.birth_date else "",
        "age": age,
        "age_text": format_age(age) if age is not None else "",
        "initials": get_initials(user),
    }
