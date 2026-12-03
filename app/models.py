from datetime import datetime, timezone

import flask_login
from app.database import DATABASE as DB


def utc_now():
    """Поточний час у UTC без часового поясу (так само, як в інших місцях проєкту)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(DB.Model, flask_login.UserMixin):
    __table_args__ = {"sqlite_autoincrement": True}

    id = DB.Column(DB.Integer, primary_key = True)
    email = DB.Column(DB.String, unique = True, nullable=False)

    password_hash = DB.Column(DB.String, nullable=False)

    first_name = DB.Column(DB.String)
    last_name = DB.Column(DB.String)
    username = DB.Column(DB.String, unique=True)
    gender = DB.Column(DB.Boolean)
    birth_date = DB.Column(DB.Date)
    avatar_path = DB.Column(DB.String)
    is_verified = DB.Column(DB.Boolean, default=False, nullable=False)
    last_verification_sent_at = DB.Column(DB.DateTime, nullable=True)

    # Власний чат користувача (не більше одного - див. Chat.owner_id)
    own_chat = DB.relationship(
        "Chat",
        back_populates = "owner",
        uselist = False,
    )

    # Записи про участь користувача в чатах
    memberships = DB.relationship(
        "ChatMember",
        back_populates = "user",
        cascade = "all, delete-orphan",
    )

    # Усі чати, де користувач є учасником (тільки для читання)
    chats = DB.relationship(
        "Chat",
        secondary = "chat_member",
        viewonly = True,
    )


class Chat(DB.Model):
    __tablename__ = "chat"
    __table_args__ = (
        # Один користувач може мати лише один власний чат
        DB.UniqueConstraint("owner_id", name = "uq_chat_owner_id"),
    )

    id = DB.Column(DB.Integer, primary_key = True)
    title = DB.Column(DB.String(100), nullable = False)
    created_at = DB.Column(DB.DateTime, nullable = False, default = utc_now)

    owner_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("user.id", name = "fk_chat_owner_id_user", ondelete = "CASCADE"),
        nullable = False,
    )

    owner = DB.relationship(
        "User",
        back_populates = "own_chat",
    )

    # При видаленні чату автоматично видаляються всі записи про учасників
    members = DB.relationship(
        "ChatMember",
        back_populates = "chat",
        cascade = "all, delete-orphan",
    )

    # Усі користувачі-учасники чату (тільки для читання)
    users = DB.relationship(
        "User",
        secondary = "chat_member",
        viewonly = True,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "owner_id": self.owner_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "member_ids": [member.user_id for member in self.members],
        }


class ChatMember(DB.Model):
    __tablename__ = "chat_member"
    __table_args__ = (
        # Один користувач не може бути доданий в один чат двічі
        DB.UniqueConstraint("chat_id", "user_id", name = "uq_chat_member_chat_id_user_id"),
    )

    id = DB.Column(DB.Integer, primary_key = True)
    joined_at = DB.Column(DB.DateTime, nullable = False, default = utc_now)

    chat_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("chat.id", name = "fk_chat_member_chat_id_chat", ondelete = "CASCADE"),
        nullable = False,
    )
    user_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("user.id", name = "fk_chat_member_user_id_user", ondelete = "CASCADE"),
        nullable = False,
    )

    chat = DB.relationship(
        "Chat",
        back_populates = "members",
    )
    user = DB.relationship(
        "User",
        back_populates = "memberships",
    )
