from flask import render_template
from ..app import chat_app_blueprint
import flask_login
from app.models import Chat, ChatMember
from app.database import DATABASE
from ..profile_utils import profile_to_dict


@chat_app_blueprint.route("/")
@flask_login.login_required
def render_home():
    user_id = flask_login.current_user.id
    own_chat = Chat.query.filter_by(owner_id = user_id).first()
    
    user_chats = []
    
    membership = ChatMember.query.filter_by(user_id=user_id).all()
    
    for member in membership:
        chat = DATABASE.session.get(Chat, member.chat_id)
        if chat is not None and chat.owner_id != user_id:
            user_chats.append(chat)
            
    profile = profile_to_dict(flask_login.current_user)

    return render_template("home.html", own_chat=own_chat, user_chats=user_chats, profile=profile)

