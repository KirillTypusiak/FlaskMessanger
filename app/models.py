import flask_login
from app.database import DATABASE as DB
from datetime import datetime, timezone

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
    
    chats = DB.relationship(
        "Chat",
        back_populates = "users",
        secondary = "chat_member"
    )
    
    messages = DB.relationship(
        "Message",
        back_populates = "user",
        uselist = True
    )

class Chat(DB.Model):
    id = DB.Column(DB.Integer, primary_key = True)
    
    name = DB.Column(DB.String(100), nullable=False)
    owner_id = DB.Column(DB.Integer, DB.ForeignKey("user.id"), nullable=False, unique=True, )
    
    users = DB.relationship(
        "User",
        back_populates = "chats",
        secondary = "chat_member"
    )
    
    messages = DB.relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete-orphan"
    )
    
class ChatMember(DB.Model):
    
    user_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("user.id"),
        primary_key=True
    )
    
    chat_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("chat.id"),
        primary_key=True
    )
    
class Message(DB.Model):
    
    id = DB.Column(DB.Integer, primary_key = True)
    content = DB.Column(DB.Text, nullable=False)
    
    user_id = DB.Column(
        DB.Integer, 
        DB.ForeignKey("user.id", name="fk_message_user_id", ondelete="SET NULL"),
    )
    
    chat_id = DB.Column(
        DB.Integer, 
        DB.ForeignKey("chat.id", ondelete="CASCADE"), 
        nullable = False
    )
    
    created_at = DB.Column(
        DB.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    
    user = DB.relationship(
        "User",
        back_populates="messages"
    )
    
    chat = DB.relationship("Chat", back_populates="messages")
    
    is_pinned = DB.Column(DB.Boolean, nullable=False, default=False, server_default=DB.false())