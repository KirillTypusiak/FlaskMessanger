from flask import render_template
import flask
from ..app import chat_app_blueprint
import werkzeug.security
from app.database import DATABASE
from app.models import User, Chat, ChatMember
import flask_login
from ..tokens import generate_token, verify_token
from ..email_sender import send_verification_email
from ..mail_provider import get_mail_url
from datetime import datetime, timedelta, timezone
import smtplib
import math
from sqlalchemy.exc import SQLAlchemyError

@chat_app_blueprint.route("/create_chat", methods=["POST"])
@flask_login.login_required
def create_chat():
    try:
        user_id = flask_login.current_user.id
        
        data = flask.request.get_json(silent=True)
        if not isinstance(data, dict):
            return flask.jsonify({
                "error": "Invalid type"
            }), 400
        
        chat_name = data.get("chat_name", None)
        
        if not isinstance(chat_name, str):
            return flask.jsonify({"error": "Invalid type"}), 400
        
        chat_name = chat_name.strip()
        
        if len(chat_name) > 100 or not chat_name:
            return flask.jsonify({
                "error": "Invalid data"
            }), 400
            
        if Chat.query.filter_by(owner_id = user_id).first():
            return flask.jsonify({
                "error": "You have already the owner of this chat"
            }), 409
            
        owned_chat = Chat(name=chat_name, owner_id=user_id)
        
        DATABASE.session.add(owned_chat)
        DATABASE.session.flush()
        chat_id = owned_chat.id
        participant = ChatMember(user_id=user_id, chat_id=chat_id)
        DATABASE.session.add(participant)
        DATABASE.session.commit()
        
        return flask.jsonify({
            "success": True
        }), 200
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to create chat")
        return flask.jsonify({
            "error": "Failed to create chat"
        }), 500
        
        
@chat_app_blueprint.route("/delete_chat", methods=["POST"])
@flask_login.login_required
def delete_chat():
    try:
        user_id = flask_login.current_user.id
        
        own_chat = Chat.query.filter_by(owner_id = user_id).first()
        
        if own_chat is None:
            return flask.jsonify({
                "error": "Own_chat not found"
            }), 404
            
        ChatMember.query.filter_by(chat_id=own_chat.id).delete()
        DATABASE.session.delete(own_chat)
        DATABASE.session.commit()
        return flask.jsonify({
            "success": True
        }), 200
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to create chat")
        return flask.jsonify({
            "error": "Failed to create chat"
        }), 500
        

@chat_app_blueprint.route("/search_chats", methods=["GET"])
@flask_login.login_required
def search_chats():
    user_id = flask_login.current_user.id
    query = flask.request.args.get("q", "").strip()
    
    if not query:
        return flask.jsonify({"chats": []}), 200
    
    all_chats = []
    
    chats = Chat.query.filter(
        Chat.name.ilike(f"%{query}%"),
        Chat.owner_id != user_id
    ).all()
    
    for chat in chats:
        is_member = bool(ChatMember.query.filter_by(user_id=user_id, chat_id=chat.id).first())
        user = DATABASE.session.get(User, chat.owner_id)
        owner_name = ""
        if user is not None and user.username:
            owner_name = user.username
        else:
            owner_name = f"Користувач #{chat.owner_id}"
        all_chats.append({
            "id": chat.id,
            "name": chat.name,
            "owner_name": owner_name,
            "is_member": is_member
        })
    
    return flask.jsonify({"chats": all_chats}), 200


@chat_app_blueprint.route("/join_chat", methods=["POST"])
@flask_login.login_required
def join_chat():
    try:
        user_id = flask_login.current_user.id
        
        data = flask.request.get_json(silent=True)
        if not isinstance(data, dict):
            return flask.jsonify({
                "error": "Invalid type"
            }), 400
            
        chat_id = data.get("chat_id", None)
        if type(chat_id) is not int or chat_id <= 0:
            return flask.jsonify({
                "error": "Invalid type"
            }), 400
        
        chat = DATABASE.session.get(Chat, chat_id)
        if chat is None:
            return flask.jsonify({
                "error": "Chat is not found"
            }), 404
            
        if ChatMember.query.filter_by(user_id=user_id, chat_id=chat_id).first() is not None:
            return flask.jsonify({
                "error": "User has already in chat"
            }), 409
            
        participant = ChatMember(user_id=user_id, chat_id=chat_id)
        DATABASE.session.add(participant)
        DATABASE.session.commit()
        
        return flask.jsonify({
                "success": True
            }), 200
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to join chat")
        return flask.jsonify({
            "error": "Failed to join chat"
        }), 500
