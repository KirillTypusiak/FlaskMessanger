import flask
import os
from datetime import timedelta

main_app = flask.Flask(
    import_name = "app",
)

main_app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024
@main_app.errorhandler(413)
def request_too_large(error):
    return flask.jsonify({
        "error": "Файл занадто великий. Спробуйте інше зображення."
    }), 413

main_app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=7)
main_app.config["REMEMBER_COOKIE_REFRESH_EACH_REQUEST"] = True
