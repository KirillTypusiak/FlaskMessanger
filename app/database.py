import flask_sqlalchemy
import flask_migrate
import os

from .settings import main_app

# Шлях до бази можна змінити змінною середовища DATABASE_URL
# (наприклад, тести використовують окрему тимчасову базу)
main_app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///data.db")

DATABASE = flask_sqlalchemy.SQLAlchemy(app = main_app)

MIGRATE = flask_migrate.Migrate(
    app= main_app, 
    db=DATABASE,
    directory = os.path.abspath(os.path.join(__file__, "..", "migrations"))
)