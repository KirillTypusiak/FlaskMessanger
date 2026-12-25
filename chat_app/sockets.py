from threading import RLock
from app.settings import main_app, socket_server
from flask_socketio import join_room, emit, leave_room
import flask_login
from app.models import ChatMember, Message, Chat
from app.database import DATABASE
from flask import request, url_for

# скільки секунд чекати нове з'єднання, перш ніж вважати користувача офлайн
# (щоб перехід між сторінками та оновлення не змінювали статус)
OFFLINE_DELAY = 2

connections = {}        # sid -> user_id
user_sids = {}          # user_id -> sid усіх відкритих вкладок
online_users = set()
status_lock = RLock()

def get_allowed_chat_id(data):
    if not flask_login.current_user.is_authenticated:
        print("not authorized")
        return
    try:
        chat_id = int(data["chat_id"])
    except (KeyError, ValueError, TypeError):
        return
    user_id = flask_login.current_user.id
    membership = ChatMember.query.filter_by(user_id=user_id, chat_id=chat_id).first()
    if membership is None:
        return
    return chat_id

def notify_participants(chat_id, message):
    participants = ChatMember.query.filter_by(chat_id=chat_id).all()
    for participant in participants:
        socket_server.emit("chat_updated",
            {"chat_id": chat_id, 
            "text": message.content, 
            "created_at": message.created_at.isoformat() + "Z"}, 
            to=f"user_{participant.user_id}")
        
def is_online(user_id) -> bool:
    return user_id in online_users

def get_online_ids(chat_id):
    members = ChatMember.query.filter_by(chat_id=chat_id).all()
    return [member.user_id for member in members if is_online(member.user_id)]

def send_online_count(chat_id):
    with status_lock:
        socket_server.emit(
            "online_count",
            {"chat_id": chat_id, "count": len(get_online_ids(chat_id))},
            to=str(chat_id)
        )

@socket_server.on("join")
def on_join(data):
    chat_id = get_allowed_chat_id(data)
    if chat_id is None:
        return
    with status_lock:
        join_room(str(chat_id))
        # актуальний стан для вкладки, яка щойно підключилась або відновила зв'язок
        online_ids = get_online_ids(chat_id)
        emit("online_users", {"chat_id": chat_id, "user_ids": online_ids, "count": len(online_ids)})
    
def change_status(user_id, online):
    chat_ids = [m.chat_id for m in ChatMember.query.filter_by(user_id=user_id).all()]
    for chat_id in chat_ids:
        socket_server.emit(
            "user_status",
            {"user_id": user_id, "online": online},
            to=str(chat_id)
        )
        send_online_count(chat_id)

def go_offline(user_id):
    socket_server.sleep(OFFLINE_DELAY)
    with main_app.app_context(), status_lock:
        if user_id in user_sids or not is_online(user_id):
            return
        online_users.discard(user_id)
        change_status(user_id, False)

def serialize_user(user):
    return {
        "id": user.id,
        "name": f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username,
        "username": user.username or "",
        "avatar": url_for("static", filename=user.avatar_path) if user.avatar_path else None,
        "birth_date": user.birth_date.isoformat() if user.birth_date else None,
        "gender": user.gender,
        "active": is_online(user.id),
    }

@socket_server.on("connect")
def on_connect():
    user = flask_login.current_user
    if not user.is_authenticated:
        return
    with status_lock:
        connections[request.sid] = user.id
        user_sids.setdefault(user.id, set()).add(request.sid)
        if not is_online(user.id):
            online_users.add(user.id)
            change_status(user.id, True)
    join_room(f"user_{user.id}")
    
@socket_server.on("disconnect")
def on_disconnect():
    with status_lock:
        user_id = connections.pop(request.sid, None)
        if user_id is None:
            return
        user_sids[user_id].discard(request.sid)
        if user_sids[user_id]:
            return
        del user_sids[user_id]
    socket_server.start_background_task(go_offline, user_id)

@socket_server.on("send_message")
def send_message(data):
    chat_id = get_allowed_chat_id(data)
    if chat_id is None:
        return
    text = data.get("text")
    if not isinstance(text, str):
        return

    text = text.strip()
    if not text or len(text) > 2000:
        return
    
    user_id = flask_login.current_user.id
    
    message = Message(
        user_id = user_id,
        chat_id = chat_id,
        content = text
    )
    
    DATABASE.session.add(message)
    DATABASE.session.commit()
    
    message_data = {
        "author": f"{flask_login.current_user.first_name or ''} {flask_login.current_user.last_name or ''}",
        "text": message.content,
        "created_at": message.created_at.isoformat() + "Z",
        "user_id": message.user_id,
        "is_system": message.is_pinned
    }
    emit("new_message", message_data, to=str(chat_id))
    
    notify_participants(chat_id, message=message)
    
@socket_server.on("leave")
def leave_chat(data):
    chat_id = get_allowed_chat_id(data)
    
    if chat_id is None:
        return
    
    user_id = flask_login.current_user.id
    chat = DATABASE.session.get(Chat, chat_id)
    
    if chat.owner_id == user_id:
        print("хост не может выйти")
        return
    
    membership = ChatMember.query.filter_by(user_id=user_id, chat_id=chat_id).first()
    
    message = Message(
        content=f"{flask_login.current_user.first_name or ''} {flask_login.current_user.last_name or ''} покинув чат",
        is_pinned = True,
        user_id=user_id,
        chat_id=chat_id
        )
    DATABASE.session.add(message)

    DATABASE.session.delete(membership)
    
    DATABASE.session.commit()
    
    notify_participants(chat_id, message)

    leave_room(str(chat_id))
    
    leave_data = {
        "author": f"{flask_login.current_user.first_name or ''} {flask_login.current_user.last_name or ''}", 
        "text": message.content, 
        "created_at": message.created_at.isoformat() + "Z", 
        "user_id": user_id, 
        "is_pinned": True
    }
    
    emit("user_left", {"user_id": user_id}, to=str(chat_id))
    send_online_count(chat_id)
    emit("new_message", leave_data, to=str(chat_id))
    emit("you_left", {"chat_id": chat_id}, to=f"user_{flask_login.current_user.id}")
    
