import flask
import flask_login
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from ..app import chat_app_blueprint
from app.database import DATABASE
from app.models import User
from ..profile_utils import validate_profile, profile_to_dict


@chat_app_blueprint.route("/settings", methods=["POST"])
@flask_login.login_required
def save_settings():
    data = flask.request.get_json(silent=True)
    if not isinstance(data, dict):
        return flask.jsonify({"error": "Invalid type"}), 400

    cleaned, errors = validate_profile(data)

    user = flask_login.current_user

    # Ім'я користувача має бути унікальним
    if cleaned.get("username") and "username" not in errors:
        taken = User.query.filter(
            User.username == cleaned["username"],
            User.id != user.id,
        ).first()
        if taken is not None:
            errors["username"] = "Це ім'я користувача вже зайняте"

    if errors:
        return flask.jsonify({"errors": errors}), 400

    try:
        user.first_name = cleaned["first_name"]
        user.last_name = cleaned["last_name"]
        user.username = cleaned["username"]
        user.gender = cleaned["gender"]
        user.birth_date = cleaned["birth_date"]
        DATABASE.session.commit()
    except IntegrityError:
        # Хтось зайняв це ім'я користувача одночасно з нами
        DATABASE.session.rollback()
        return flask.jsonify({"errors": {"username": "Це ім'я користувача вже зайняте"}}), 409
    except SQLAlchemyError:
        DATABASE.session.rollback()
        flask.current_app.logger.exception("Failed to save settings")
        return flask.jsonify({"error": "Failed to save settings"}), 500

    return flask.jsonify({"success": True, "user": profile_to_dict(user)}), 200
