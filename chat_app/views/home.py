from flask import render_template, url_for
import flask
from ..app import chat_app_blueprint
import flask_login
from app.models import Chat, ChatMember, Message
from app.database import DATABASE
from chat_app.sockets import is_online

def get_chat_data():
    user_id = flask_login.current_user.id
    own_chat = Chat.query.filter_by(owner_id = user_id).first()
    
    user_chats = []
    
    membership = ChatMember.query.filter_by(user_id=user_id).all()
    
    for member in membership:
        chat = DATABASE.session.get(Chat, member.chat_id)
        if chat is not None and chat.owner_id != user_id:
            user_chats.append(chat)
    return own_chat, user_chats

def get_last_messages(chats):
    result = {}
    for chat in chats:
        result[chat.id] = Message.query.filter_by(chat_id=chat.id).order_by(Message.created_at.desc()).first()
    return result    

@chat_app_blueprint.route("/")
@flask_login.login_required
def render_home():
    own_chat, user_chats = get_chat_data()
    all_chats = list(user_chats)
    if own_chat:
        all_chats.append(own_chat)
    last_messages = get_last_messages(all_chats)
    return render_template("home.html", own_chat=own_chat, user_chats=user_chats, last_messages=last_messages)

@chat_app_blueprint.route("/chats/<int:chat_id>/")
@flask_login.login_required
def chat_page(chat_id):
    users_data = []
    
    chat = DATABASE.session.get(Chat, chat_id)
    own_chat, user_chats = get_chat_data()
    user_id = flask_login.current_user.id
    
    if chat is None:
        return flask.abort(404)
        
    member = ChatMember.query.filter_by(user_id=user_id, chat_id=chat_id).first()
    
    if member is None:
        return flask.abort(403)
    
    messages = (Message.query.filter_by(chat_id=chat_id).order_by(Message.created_at).all())
    
    messages_data = []
    for message in messages:
        messages_data.append({
            "author": f"{message.user.first_name or ''} {message.user.last_name or ''}" if message.user else "Видалений користувач",
            "text": message.content,
            "created_at": message.created_at.isoformat() + "Z",
            "user_id": message.user_id,
            "is_pinned": message.is_pinned
        })

    all_chats = list(user_chats)
    if own_chat:
        all_chats.append(own_chat)
    last_messages = get_last_messages(all_chats)
    
    for member in chat.users:
        users_data.append({
            "id": member.id,
            "name": f"{member.first_name or ''} {member.last_name or ''}".strip(),
            "username": member.username or '',
            "avatar": url_for("static", filename=member.avatar_path) if member.avatar_path else None,
            "birth_date": member.birth_date.isoformat() if member.birth_date else None,
            "gender": member.gender,
            "active": member.id == flask_login.current_user.id or is_online(member.id),
        })
    return render_template(
        "home.html",
        active_chat=chat, 
        user_chats=user_chats, 
        own_chat=own_chat, 
        messages_data=messages_data, 
        last_messages=last_messages,
        users_data=users_data)
