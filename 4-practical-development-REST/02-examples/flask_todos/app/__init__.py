"""Flask Todo API — application factory."""
import logging
import time
from uuid import uuid4

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException

from .blueprints.todos import bp as todos_bp
from .extensions import db


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite:///todos.db",
    )
    if config:
        app.config.update(config)

    db.init_app(app)

    with app.app_context():
        db.create_all()

    app.register_blueprint(todos_bp, url_prefix="/todos")
    register_request_hooks(app)

    # Errors as JSON instead of HTML — Flask doesn't give you this for free (FastAPI does).
    # Without this handler, abort(404) and friends return HTML error pages.
    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        return jsonify({"detail": e.description}), e.code

    return app


log = logging.getLogger("todos.access")


def register_request_hooks(app: Flask) -> None:
    """Runs before and after EVERY view, similar to middleware in FastAPI."""

    @app.before_request
    def start_timer():
        # g lives for exactly one request: room for request-local data
        g.start = time.perf_counter()
        g.request_id = request.headers.get("X-Request-ID") or uuid4().hex[:12]

    @app.after_request
    def add_headers(response):
        ms = (time.perf_counter() - g.start) * 1000
        response.headers["X-Request-ID"] = g.request_id
        response.headers["X-Response-Time"] = f"{ms:.1f}ms"
        log.info("%s %s → %s (%.1f ms) [%s]", request.method, request.path,
                 response.status_code, ms, g.request_id)
        return response  # after_request MUST return the response
