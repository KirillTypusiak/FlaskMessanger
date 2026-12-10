
from flask import render_template
import flask
from ..app import chat_app_blueprint
import werkzeug.security
from app.database import DATABASE
from app.models import User
import flask_login
from ..tokens import generate_token
from ..email_sender import send_verification_email
from datetime import datetime, timezone
import smtplib
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError


@chat_app_blueprint.route("/reg", methods=["GET", "POST"])
def render_registration():
    if flask_login.current_user.is_authenticated:
        return flask.redirect("/")

    user_id = flask.session.get("pending_user_id")

    if user_id is not None:
        user = DATABASE.session.get(User, user_id)
        if user is not None:
            return flask.redirect("/waiting")
        else:
            flask.session.pop("pending_user_id", None)
        
    if flask.request.method == "POST":
        email = flask.request.form.get("email", "").lower().strip()
        password = flask.request.form.get("password")
        confirm_password = flask.request.form.get("confirm_password")
        
        if email and password and confirm_password:
            if password != confirm_password:
                data = {
                    "error": "Паролі не збігаються",
                    "email": email,
                }
                return flask.render_template("register.html", **data)
            if len(password) < 8:
                data = {
                    "error": "Пароль має містити щонайменше 8 символів.",
                    "email": email,
                }
                return flask.render_template("register.html", **data)
            
            existing_user = User.query.filter_by(email=email).first()
            if existing_user is not None:
                data = {
                    "error": "Ця електронна пошта вже зареєстрована.",
                    "email": email,
                }
                return flask.render_template("register.html", **data)
            
            password_hash = werkzeug.security.generate_password_hash(password)
            
            user = User(
                email = email, 
                password_hash = password_hash
            )
            
            DATABASE.session.add(user)
            DATABASE.session.commit()
            
            flask.session["pending_user_id"] = user.id
            
            token = generate_token(user.id)
            access_url = flask.url_for("chat.verify_email", token=token, _external=True)
            
            try:
                send_verification_email(user.email, access_url)
            except (smtplib.SMTPException, OSError) as error:
                flask.flash("Не вдалося надіслати лист. Спробуйте ще раз.", "error")
            else:
                user.last_verification_sent_at = datetime.now(timezone.utc).replace(tzinfo=None)
                DATABASE.session.commit()
            
            return flask.redirect(flask.url_for("chat.waiting_verification"))
        else:
            data = {
                "error": "Заполните все обязательные поля",
                "email": email,
            }
            return flask.render_template("register.html", **data)
        
    return render_template("register.html")


@chat_app_blueprint.route("/login", methods=["POST", "GET"])
def render_auth():
    
    print("Authenticated:", flask_login.current_user.is_authenticated)
    print("User ID:", flask_login.current_user.get_id())
    print("Session:", dict(flask.session))
    
    if flask_login.current_user.is_authenticated:
        return flask.redirect("/")
    
    if flask.request.method == "GET":
        return render_template("auth.html")
    
    if flask.request.method == "POST":
        email = flask.request.form.get("email", "").strip().lower()
        password = flask.request.form.get("password")
        
        user = User.query.filter_by(email=email).first()
        
        if not user or not werkzeug.security.check_password_hash(user.password_hash, password):
            return render_template(
                "auth.html",
                error="Невірна електронна пошта або пароль. Якщо у вас ще немає облікового запису, зареєструйтеся.",
                email=email
            ), 401
            
        if user.is_verified:
            flask_login.login_user(user, remember=True)
            return flask.redirect("/")
        else:
            return render_template(
                "auth.html",
                error="Будь ласка, підтвердьте свою електронну пошту.",
                email=email
            ), 403
            

@chat_app_blueprint.route("/update_profile", methods=["POST"])
@flask_login.login_required
def update_profile():
    first_name = flask.request.form.get("first_name", "").strip()
    last_name = flask.request.form.get("last_name", "").strip()
    username = flask.request.form.get("username", "").strip()

    if not first_name or not last_name or not username:
        return flask.jsonify({"error": "Заповніть усі поля."})

    user = User.query.filter_by(username=username).first()

    if user is not None and user.id != flask_login.current_user.id:
        return flask.jsonify({"error": "Це ім'я користувача вже зайняте."})

    current_user = User.query.get(flask_login.current_user.id)

    current_user.first_name = first_name
    current_user.last_name = last_name
    current_user.username = username

    DATABASE.session.commit()

    return flask.jsonify({"success": True})