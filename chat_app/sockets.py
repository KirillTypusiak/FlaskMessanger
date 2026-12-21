from app.settings import socket_server
from flask_socketio import join_room, emit, leave_room
import flask_login
from app.models import ChatMember, Message, Chat
from app.database import DATABASE
from flask import render_template


@socket_server.on("get_members")
def get_members(data):
    chat_id = get_allowed_chat_id(data)
    if chat_id is None:
        return
    chat = DATABASE.session.get(Chat, chat_id)
    return render_template("members.html", members=chat.users)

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

@socket_server.on("join")
def on_join(data):
    chat_id = get_allowed_chat_id(data)
    if chat_id is None:
        return
    join_room(str(chat_id))
    

@socket_server.on("connect")
def on_connect():
    user = flask_login.current_user
    if not user.is_authenticated:
        return
    join_room(f"user_{user.id}")
    print("в личной комнате", user.id)
    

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
    emit("members_changed", {"chat_id": chat_id}, to=str(chat_id))
    
    leave_data = {
        "author": f"{flask_login.current_user.first_name or ''} {flask_login.current_user.last_name or ''}", 
        "text": message.content, 
        "created_at": message.created_at.isoformat() + "Z", 
        "user_id": user_id, 
        "is_pinned": True
    }
            
    emit("new_message", leave_data, to=str(chat_id))
    emit("you_left", {"chat_id": chat_id}, to=f"user_{flask_login.current_user.id}")
    
