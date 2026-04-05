"""Flask application factory."""

from __future__ import annotations

import logging

from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

_backend_root = Path(__file__).resolve().parent.parent
load_dotenv(_backend_root / ".env")
load_dotenv()  # cwd fallback
from flask_cors import CORS

from app.config import Config
from app.routes import register_blueprints


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["MAX_CONTENT_LENGTH"] = config_class.MAX_UPLOAD_MB * 1024 * 1024
    config_class.ensure_dirs()

    logging.basicConfig(
        level=getattr(logging, config_class.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    CORS(
        app,
        resources={r"/*": {"origins": config_class.cors_list()}},
        supports_credentials=True,
    )

    register_blueprints(app)

    @app.errorhandler(413)
    def too_large(_e):
        from flask import jsonify

        return jsonify({"error": "File too large"}), 413

    return app
