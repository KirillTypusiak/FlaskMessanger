"""
Маршрути для роботи з чатами (API, відповідають JSON).

    POST   /chats                    - створити свій чат          {"title": "Назва"}
    DELETE /chats/<chat_id>          - видалити свій чат
    POST   /chats/<chat_id>/delete   - те саме, для HTML-форм (вони не вміють DELETE)
    POST   /chats/<chat_id>/join     - приєднатися до чату

Усі маршрути доступні лише після входу (flask_login.login_required).
Без входу повертається 401 (див. app/login.py).
"""

import flask
import flask_login
from sqlalchemy.exc import IntegrityError

from app.database import DATABASE
from app.models import Chat, ChatMember
from .app import chat_app_blueprint

TITLE_MAX_LENGTH = 100


def _error(message, status):
    return flask.jsonify({"error": message}), status


def _get_request_data():
    """Дані запиту: JSON (Postman, fetch) або звичайна HTML-форма."""
    data = flask.request.get_json(silent = True)
    if isinstance(data, dict):
        return data
    return flask.request.form


@chat_app_blueprint.route("/chats", methods = ["POST"])
@flask_login.login_required
def create_chat():
    user_id = flask_login.current_user.id

    title = str(_get_request_data().get("title", "")).strip()
    if not title:
        return _error("Вкажіть назву чату", 400)
    if len(title) > TITLE_MAX_LENGTH:
        return _error(f"Назва чату не може бути довшою за {TITLE_MAX_LENGTH} символів", 400)

    # Не більше одного власного чату на користувача
    if Chat.query.filter_by(owner_id = user_id).first() is not None:
        return _error("У вас уже є власний чат", 409)

    chat = Chat(title = title, owner_id = user_id)
    # Творець автоматично стає учасником свого чату
    chat.members.append(ChatMember(user_id = user_id))

    DATABASE.session.add(chat)
    try:
        DATABASE.session.commit()
    except IntegrityError:
        # Два одночасні запити: другий упреться в unique-обмеження в базі
        DATABASE.session.rollback()
        return _error("У вас уже є власний чат", 409)

    return flask.jsonify({"chat": chat.to_dict()}), 201


def _delete_chat(chat_id):
    chat = DATABASE.session.get(Chat, chat_id)
    if chat is None:
        return _error("Чат не знайдено", 404)

    # Видаляти можна лише свій чат
    if chat.owner_id != flask_login.current_user.id:
        return _error("Ви можете видалити лише власний чат", 403)

    # Записи учасників видаляються разом із чатом (cascade у моделі Chat.members)
    DATABASE.session.delete(chat)
    DATABASE.session.commit()

    return flask.jsonify({"success": True, "deleted_chat_id": chat_id})


@chat_app_blueprint.route("/chats/<int:chat_id>", methods = ["DELETE"])
@flask_login.login_required
def delete_chat(chat_id):
    return _delete_chat(chat_id)


@chat_app_blueprint.route("/chats/<int:chat_id>/delete", methods = ["POST"])
@flask_login.login_required
def delete_chat_form(chat_id):
    return _delete_chat(chat_id)


@chat_app_blueprint.route("/chats/<int:chat_id>/join", methods = ["POST"])
@flask_login.login_required
def join_chat(chat_id):
    user_id = flask_login.current_user.id

    chat = DATABASE.session.get(Chat, chat_id)
    if chat is None:
        return _error("Чат не знайдено", 404)

    # Не додаємо користувача в той самий чат вдруге
    already_member = ChatMember.query.filter_by(chat_id = chat_id, user_id = user_id).first()
    if already_member is not None:
        return _error("Ви вже є учасником цього чату", 409)

    DATABASE.session.add(ChatMember(chat_id = chat_id, user_id = user_id))
    try:
        DATABASE.session.commit()
    except IntegrityError:
        # Два одночасні запити: другий упреться в unique-обмеження в базі
        DATABASE.session.rollback()
        return _error("Ви вже є учасником цього чату", 409)

    DATABASE.session.refresh(chat)
    return flask.jsonify({"chat": chat.to_dict()}), 201
