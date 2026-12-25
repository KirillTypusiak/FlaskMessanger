import flask
from ..app import chat_app_blueprint
from app.database import DATABASE
from app.models import User, Chat, ChatMember, Message
import flask_login
from datetime import date
from sqlalchemy.exc import SQLAlchemyError
import re
from PIL import Image, UnidentifiedImageError
from PIL import ImageOps
import uuid
from pathlib import Path
from app.settings import socket_server
from ..sockets import notify_participants, send_online_count, serialize_user


@chat_app_blueprint.route("/create_chat", methods=["POST"])
@flask_login.login_required
def create_chat():
    try:
        user_id = flask_login.current_user.id
        
        data = flask.request.get_json(silent=True)
        if not isinstance(data, dict):
            return flask.jsonify({
                "error": "Некоректні дані запиту."
            }), 400
        
        chat_name = data.get("chat_name", None)
        
        if not isinstance(chat_name, str):
            return flask.jsonify({"error": "Некоректний формат назви чату."}), 400
        
        chat_name = chat_name.strip()
        
        if len(chat_name) > 100 or not chat_name:
            return flask.jsonify({
                "error": "Назва чату повинна містити від 1 до 100 символів."
            }), 400
            
        if Chat.query.filter_by(owner_id = user_id).first():
            return flask.jsonify({
                "error": "Ви вже маєте власний чат."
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
            "error": "Не вдалося створити чат. Спробуйте ще раз."
        }), 500
        
        
@chat_app_blueprint.route("/delete_chat", methods=["POST"])
@flask_login.login_required
def delete_chat():
    try:
        user_id = flask_login.current_user.id
        
        own_chat = Chat.query.filter_by(owner_id = user_id).first()
        
        if own_chat is None:
            return flask.jsonify({
                "error": "У вас немає власного чату."
            }), 404
            
        DATABASE.session.delete(own_chat)
        DATABASE.session.commit()
        return flask.jsonify({
            "success": True
        }), 200
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to delete chat")
        return flask.jsonify({
            "error": "Не вдалося видалити чат. Спробуйте ще раз."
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
                "error": "Некоректні дані запиту."
            }), 400
            
        chat_id = data.get("chat_id", None)
        if type(chat_id) is not int or chat_id <= 0:
            return flask.jsonify({
                "error": "Некоректний ідентифікатор чату."
            }), 400
        
        chat = DATABASE.session.get(Chat, chat_id)
        if chat is None:
            return flask.jsonify({
                "error": "Чат не знайдено."
            }), 404
            
        if ChatMember.query.filter_by(user_id=user_id, chat_id=chat_id).first() is not None:
            return flask.jsonify({
                "error": "Ви вже є учасником цього чату."
            }), 409
            
        participant = ChatMember(user_id=user_id, chat_id=chat_id)
        message = Message(
            content=f"{flask_login.current_user.first_name or ''} {flask_login.current_user.last_name or ''} вступив в чат",
            is_pinned = True,
            user_id=user_id,
            chat_id=chat_id
            )
        DATABASE.session.add(message)
        DATABASE.session.add(participant)
        DATABASE.session.commit()
        
        notify_participants(chat_id, message)
        
        join_data = {
            "author": f"{flask_login.current_user.first_name or ''} {flask_login.current_user.last_name or ''}", 
            "text": message.content, 
            "created_at": message.created_at.isoformat() + "Z", 
            "user_id": user_id, 
            "is_pinned": True
        }
        
        socket_server.emit("user_joined", serialize_user(flask_login.current_user), to=str(chat_id))
        send_online_count(chat_id)
        socket_server.emit("new_message", join_data, to=str(chat_id))
        socket_server.emit("you_joined", {"chat_id": chat_id, "name": chat.name}, to=f"user_{user_id}")
        
        return flask.jsonify({
                "success": True
            }), 200
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to join chat")
        return flask.jsonify({
            "error": "Не вдалося приєднатися до чату. Спробуйте ще раз."
        }), 500

@chat_app_blueprint.route("/update_profile", methods=["POST"])
@flask_login.login_required
def update_profile():
    data = flask.request.get_json(silent=True)
    if not isinstance(data, dict):
        return flask.jsonify({
            "error": "Некоректні дані запиту."
        }), 400
        
    db_first_name = data.get("user_first_name")
    db_last_name  = data.get("user_last_name")
    db_username  = data.get("username")
    db_gender = data.get("gender")
    db_birthdate  = data.get("birthdate")
    
    values = [db_first_name, db_last_name, db_username, db_gender, db_birthdate]
    
    if not all(isinstance(value, str) for value in values):
        return flask.jsonify({
            "error": "Некоректний формат даних."
        }), 400
        
    for value in values:
        value = value.strip()
        if value == "":
            return flask.jsonify({
                "error": "Заповніть усі обов'язкові поля."
            }), 400
    
    db_first_name = db_first_name.strip()
    db_last_name  = db_last_name.strip()
    db_username: str  = db_username.strip()
    db_gender = db_gender.strip()
    db_birthdate  = db_birthdate.strip()
    
    db_username = db_username.removeprefix("@").lower()
    
    if re.fullmatch(r"[a-z0-9_]+", db_username) is None:
        return flask.jsonify({
            "error": "Ім'я користувача може містити лише латинські літери, цифри та символ підкреслення."
        }), 400
    
    if "0" == db_gender:
        db_gender = False
    elif "1" == db_gender:
        db_gender = True
    else:
        return flask.jsonify({
            "error": "Оберіть стать."
        }), 400
    
    if User.query.filter(User.username == db_username, User.id != flask_login.current_user.id).first():
        return flask.jsonify({
            "error": "Це ім'я користувача вже зайняте."
        }), 409
        
    try:
        try:
            current_date = date.today()
            user_birthdate = date.fromisoformat(db_birthdate)
            
            if current_date < user_birthdate:
                return flask.jsonify({
                    "error": "Дата народження не може бути в майбутньому."
                }), 400
        except ValueError:
            return flask.jsonify({
                "error": "Введіть коректну дату народження."
            }), 400
            
        user = flask_login.current_user
        user.first_name = db_first_name
        user.last_name = db_last_name
        user.username = db_username
        user.gender = db_gender
        user.birth_date = user_birthdate
        
        DATABASE.session.commit()

    except SQLAlchemyError:
            DATABASE.session.rollback()
            flask.current_app.logger.exception("Failed to change settings")
            return flask.jsonify({
                "error": "Не вдалося зберегти налаштування. Спробуйте ще раз."
            }), 500
            
    return flask.jsonify({"success": True}), 200


@chat_app_blueprint.route("/delete_account", methods=["POST"])
@flask_login.login_required
def delete_account():
    try:
        user_id = flask_login.current_user.id
                
        own_chat = Chat.query.filter_by(owner_id = user_id).first()
        
        user = flask_login.current_user
        avatar = user.avatar_path
        chat_ids = [chat.id for chat in user.chats if chat.owner_id != user_id]
        
        if own_chat:
            DATABASE.session.delete(own_chat)
        
        DATABASE.session.delete(user)
        DATABASE.session.commit()
        flask_login.logout_user()
        
        for chat_id in chat_ids:
            socket_server.emit("user_left", {"user_id": user_id}, to=str(chat_id))
            send_online_count(chat_id)
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to delete account")
        return flask.jsonify({
            "error": "Не вдалося видалити акаунт. Спробуйте ще раз."
        }), 500
        
    try:
        if avatar:
            folder = Path(flask.current_app.static_folder) / "avatar"
            old_file = Path(flask.current_app.static_folder) / avatar

            if old_file.resolve().is_relative_to(folder.resolve()):
                old_file.unlink(missing_ok=True)
    except OSError:
        flask.current_app.logger.exception("Failed to delete avatar")
    
    return flask.jsonify({"success": True}), 200

@chat_app_blueprint.route("/upload_avatar", methods=["POST"])
@flask_login.login_required
def upload_avatar():
    file = flask.request.files.get("avatar")
    if file is None or not file.filename:
        return flask.jsonify({
            "error": "Файл пошкоджений або не є зображенням."
        }), 400
    
    file.stream.seek(0, 2)
    file_size = file.stream.tell()
    file.stream.seek(0)
    
    if file_size > 5 * 1024 * 1024:
        return flask.jsonify({
            "error": "Файл занадто великий. Спробуйте інше зображення."
        }), 413
        
    try:
        image = Image.open(file.stream)
        if image.format not in ("JPEG", "PNG", "WEBP"):
            return flask.jsonify({
                "error": "Формат файлу не підтримується. Спробуйте файл JPEG, PNG або WEBP"
            }), 400
            
        if image.width * image.height > 25000000:
            return flask.jsonify({
                "error": "Фото занадто велике. Спробуйте зображення з меншим розміром."
            }), 400
        
        image.verify()
        file.stream.seek(0)
        image = Image.open(file.stream)
        
        image = ImageOps.exif_transpose(image)
        image.thumbnail((512, 512))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return flask.jsonify({
            "error": "Файл пошкоджений або не є зображенням."
        }), 400
    
    try:
        filename = f"{uuid.uuid4().hex}.webp"
        
        folder = Path(flask.current_app.static_folder) / "avatar"

        folder.mkdir(parents=True, exist_ok=True)

        file_path = folder / filename

        image.save(file_path, format="WEBP", quality=85)
    except OSError:
        flask.current_app.logger.exception("Failed to save avatar")
        return flask.jsonify({
            "error": "Не вдалося зберегти зображення. Спробуйте ще раз."
        }), 500
    
    try:
        user = flask_login.current_user
        
        old_path = user.avatar_path
        
        user.avatar_path = f"avatar/{filename}"
        DATABASE.session.commit()
        
    except SQLAlchemyError:
        DATABASE.session.rollback()
        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            flask.current_app.logger.exception("Failed to delete new avatar")
        flask.current_app.logger.exception("Failed to save avatar")
        return flask.jsonify({
            "error": "Не вдалося зберегти зображення. Спробуйте ще раз."
        }), 500
        
    try:
        if old_path:
            old_file = Path(flask.current_app.static_folder) / old_path
            if old_file.resolve().is_relative_to(folder.resolve()):
                old_file.unlink(missing_ok=True)
    except OSError:
        flask.current_app.logger.exception("Failed to delete old avatar")
        
    return flask.jsonify({"success": True}), 200
    

@chat_app_blueprint.route("/delete_avatar", methods=["POST"])
@flask_login.login_required
def delete_avatar():
    try:
        user = flask_login.current_user
        avatar_path = user.avatar_path

        if avatar_path is None:
            return flask.jsonify({
                "error": "Зображення відсутнє."
            }), 400

        old_file = Path(flask.current_app.static_folder) / avatar_path
        user.avatar_path = None
        DATABASE.session.commit()
        
    except SQLAlchemyError:
        DATABASE.session.rollback()
        return flask.jsonify({
            "error": "Не вдалося видалити зображення. Спробуйте ще раз."
        }), 500
        
    try:
        folder = Path(flask.current_app.static_folder) / "avatar"
        if old_file.resolve().is_relative_to(folder.resolve()):
            old_file.unlink(missing_ok=True)
    except OSError:
        flask.current_app.logger.exception("Failed to delete avatar")
    
    return flask.jsonify({"success": True}), 200