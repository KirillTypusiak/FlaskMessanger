"""
Тести маршрутів чатів через Flask test client (без frontend).

Запуск з кореня проєкту (там, де manage.py):
    python -m unittest tests.test_chats -v

Тести працюють з окремою тимчасовою базою, ваша data.db не змінюється.
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path

# Окрема тимчасова база і ключ - ДО імпорту застосунку
_TEMP_DIR = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(_TEMP_DIR) / "test.db").as_posix()
os.environ.setdefault("SECRET_KEY", "test-secret-key")

import werkzeug.security

# Імпортуємо застосунок так само, як manage.py
from app.settings import main_app
import app.urls
import app.database
import app.models
import app.login
from app.database import DATABASE
from app.models import User, Chat, ChatMember

PASSWORD = "password123"


class ChatRoutesTestCase(unittest.TestCase):

    @classmethod
    def tearDownClass(cls):
        with main_app.app_context():
            DATABASE.engine.dispose()
        shutil.rmtree(_TEMP_DIR, ignore_errors = True)

    def setUp(self):
        main_app.config["TESTING"] = True
        self.ctx = main_app.app_context()
        self.ctx.push()
        DATABASE.drop_all()
        DATABASE.create_all()

        self.alice_id = self.create_user("alice@test.com")
        self.bob_id = self.create_user("bob@test.com")

        self.alice = self.login("alice@test.com")
        self.bob = self.login("bob@test.com")

    def tearDown(self):
        DATABASE.session.remove()
        DATABASE.drop_all()
        self.ctx.pop()

    # ---------- допоміжні методи ----------

    def create_user(self, email):
        user = User(
            email = email,
            password_hash = werkzeug.security.generate_password_hash(PASSWORD),
            is_verified = True,
        )
        DATABASE.session.add(user)
        DATABASE.session.commit()
        return user.id

    def login(self, email):
        """Повертає окремий клієнт (браузер), у якому користувач увійшов."""
        client = main_app.test_client()
        response = client.post("/login", data = {"email": email, "password": PASSWORD})
        self.assertEqual(response.status_code, 302, "Не вдалося увійти")
        return client

    def create_chat(self, client, title = "Мій чат"):
        return client.post("/chats", json = {"title": title})

    def count_members(self, chat_id):
        DATABASE.session.expire_all()
        return ChatMember.query.filter_by(chat_id = chat_id).count()

    # ---------- 12. login_required ----------

    def test_all_routes_require_login(self):
        anonymous = main_app.test_client()
        requests = [
            ("POST", "/chats"),
            ("DELETE", "/chats/1"),
            ("POST", "/chats/1/delete"),
            ("POST", "/chats/1/join"),
        ]
        for method, url in requests:
            with self.subTest(method = method, url = url):
                response = anonymous.open(url, method = method, json = {"title": "x"})
                self.assertEqual(response.status_code, 401)
        self.assertEqual(Chat.query.count(), 0)

    # ---------- 4, 6. створення чату ----------

    def test_create_chat_adds_owner_as_member(self):
        response = self.create_chat(self.alice, "Чат Аліси")
        self.assertEqual(response.status_code, 201)

        data = response.get_json()["chat"]
        self.assertEqual(data["title"], "Чат Аліси")
        self.assertEqual(data["owner_id"], self.alice_id)
        self.assertEqual(data["member_ids"], [self.alice_id])

        chat = DATABASE.session.get(Chat, data["id"])
        self.assertEqual(chat.owner.email, "alice@test.com")
        self.assertEqual([user.id for user in chat.users], [self.alice_id])

    def test_create_chat_from_html_form(self):
        response = self.alice.post("/chats", data = {"title": "З форми"})
        self.assertEqual(response.status_code, 201)

    def test_create_chat_validates_title(self):
        for title in ["", "   ", "a" * 101]:
            with self.subTest(title = title[:10]):
                response = self.create_chat(self.alice, title)
                self.assertEqual(response.status_code, 400)
        self.assertEqual(Chat.query.count(), 0)

    # ---------- 5. лише один власний чат ----------

    def test_only_one_own_chat_per_user(self):
        self.assertEqual(self.create_chat(self.alice, "Перший").status_code, 201)

        response = self.create_chat(self.alice, "Другий")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Chat.query.filter_by(owner_id = self.alice_id).count(), 1)

        # Інший користувач свій чат створити може
        self.assertEqual(self.create_chat(self.bob, "Чат Боба").status_code, 201)

    def test_database_blocks_second_own_chat(self):
        """Навіть в обхід маршруту база не дасть створити другий чат."""
        self.create_chat(self.alice)
        DATABASE.session.add(Chat(title = "Обхід", owner_id = self.alice_id))
        with self.assertRaises(Exception):
            DATABASE.session.commit()
        DATABASE.session.rollback()

    # ---------- 7, 8, 9. видалення чату ----------

    def test_owner_can_delete_chat_and_members_are_removed(self):
        chat_id = self.create_chat(self.alice).get_json()["chat"]["id"]
        self.bob.post(f"/chats/{chat_id}/join")
        self.assertEqual(self.count_members(chat_id), 2)

        response = self.alice.delete(f"/chats/{chat_id}")
        self.assertEqual(response.status_code, 200)

        DATABASE.session.expire_all()
        self.assertIsNone(DATABASE.session.get(Chat, chat_id))
        self.assertEqual(self.count_members(chat_id), 0)

    def test_delete_via_post_form_route(self):
        chat_id = self.create_chat(self.alice).get_json()["chat"]["id"]
        response = self.alice.post(f"/chats/{chat_id}/delete")
        self.assertEqual(response.status_code, 200)
        DATABASE.session.expire_all()
        self.assertIsNone(DATABASE.session.get(Chat, chat_id))

    def test_cannot_delete_someone_elses_chat(self):
        chat_id = self.create_chat(self.alice).get_json()["chat"]["id"]
        self.bob.post(f"/chats/{chat_id}/join")

        for method in ("DELETE", "POST"):
            url = f"/chats/{chat_id}" if method == "DELETE" else f"/chats/{chat_id}/delete"
            with self.subTest(method = method):
                response = self.bob.open(url, method = method)
                self.assertEqual(response.status_code, 403)

        DATABASE.session.expire_all()
        self.assertIsNotNone(DATABASE.session.get(Chat, chat_id))
        self.assertEqual(self.count_members(chat_id), 2)

    def test_delete_missing_chat(self):
        self.assertEqual(self.alice.delete("/chats/999").status_code, 404)

    def test_can_create_new_chat_after_deleting_old_one(self):
        chat_id = self.create_chat(self.alice).get_json()["chat"]["id"]
        self.alice.delete(f"/chats/{chat_id}")
        self.assertEqual(self.create_chat(self.alice, "Новий").status_code, 201)

    # ---------- 10, 11. приєднання до чату ----------

    def test_join_chat(self):
        chat_id = self.create_chat(self.alice).get_json()["chat"]["id"]

        response = self.bob.post(f"/chats/{chat_id}/join")
        self.assertEqual(response.status_code, 201)
        self.assertCountEqual(response.get_json()["chat"]["member_ids"], [self.alice_id, self.bob_id])

        bob = DATABASE.session.get(User, self.bob_id)
        self.assertEqual([chat.id for chat in bob.chats], [chat_id])

    def test_cannot_join_same_chat_twice(self):
        chat_id = self.create_chat(self.alice).get_json()["chat"]["id"]

        self.assertEqual(self.bob.post(f"/chats/{chat_id}/join").status_code, 201)
        self.assertEqual(self.bob.post(f"/chats/{chat_id}/join").status_code, 409)
        # Власник уже учасник свого чату
        self.assertEqual(self.alice.post(f"/chats/{chat_id}/join").status_code, 409)

        self.assertEqual(self.count_members(chat_id), 2)

    def test_join_missing_chat(self):
        self.assertEqual(self.bob.post("/chats/999/join").status_code, 404)


if __name__ == "__main__":
    unittest.main()
