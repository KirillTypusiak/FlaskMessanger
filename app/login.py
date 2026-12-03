import flask
import flask_login
import os
from dotenv import load_dotenv
from .settings import main_app
from .models import User
from .database import DATABASE

load_dotenv()

main_app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

LOGIN_MANAGER = flask_login.LoginManager(
    app = main_app
)

LOGIN_MANAGER.login_view = "chat.render_auth"
LOGIN_MANAGER.login_message = None

@LOGIN_MANAGER.user_loader 
def load_user(user_id):
    user = DATABASE.session.get(User, int(user_id))
    if user is not None and user.is_verified:
        return user


@LOGIN_MANAGER.unauthorized_handler
def handle_unauthorized():
    """
    Що робити, коли неавторизований користувач відкриває маршрут з login_required.
    Для API чатів повертаємо JSON з кодом 401 (зручно для Postman/fetch),
    для звичайних сторінок - як і раніше, перенаправляємо на сторінку входу.
    """
    if flask.request.path.startswith("/chats"):
        return flask.jsonify({"error": "Потрібно увійти в обліковий запис"}), 401

    return flask.redirect(flask_login.login_url(LOGIN_MANAGER.login_view, next_url = flask.request.url))
