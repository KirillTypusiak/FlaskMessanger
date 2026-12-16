from app.settings import socket_server, main_app
import dotenv

dotenv.load_dotenv("FLASK_APP")

import app.urls
import app.database
import app.models
import app.login

def main():
    try:
        
        socket_server.run(
            main_app,
            port = 8000,
            debug = True,
        )
    except Exception as err:
        print(f"Помилка під час запуску проєкта: {err}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()