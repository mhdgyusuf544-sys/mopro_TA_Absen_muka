import logging
from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash
from config import Config
from db import connect
from routes.web import web
from routes.api import api

csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    csrf.init_app(app)
    app.register_blueprint(web)
    app.register_blueprint(api)
    app.config["FACE_MODEL_DIR"].mkdir(parents=True, exist_ok=True)

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="Ukuran permintaan terlalu besar."), 413

    @app.cli.command("init-admin")
    def init_admin():
        """Create initial admin from ADMIN_USERNAME / ADMIN_PASSWORD in .env."""
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO admins(username,password_hash) VALUES(%s,%s) ON DUPLICATE KEY UPDATE password_hash=VALUES(password_hash)",
                (
                    app.config["ADMIN_USERNAME"],
                    generate_password_hash(app.config["ADMIN_PASSWORD"]),
                ),
            )
            conn.commit()
            print(
                "Admin siap. Segera ganti kredensial awal di .env lalu jalankan ulang init-admin."
            )
        finally:
            conn.close()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", False))
