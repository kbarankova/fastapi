import os

from main.app import create_app
from main.fill_db import fill_db

if __name__ == '__main__':
    app = create_app()

    db_path = os.path.join(app.instance_path, "parking.db")
    if not os.path.exists(db_path):
        print("БД не найдена — заполняем...")
        fill_db()
    else:
        print(f"Используем существующую БД: {db_path}")

    app.run()
