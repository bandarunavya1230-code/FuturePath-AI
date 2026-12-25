"""FuturePath AI Flask application factory."""

from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from backend import db as database
from backend.config import Config
from backend.routes.assistant import assistant_bp
from backend.routes.auth import auth_bp
from backend.routes.dashboard import dashboard_bp
from backend.routes.data import data_bp
from backend.routes.intelligence import intelligence_bp
from backend.routes.notices import notices_bp
from backend.routes.profile import profile_bp
from backend.seed import seed_sample_data

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app(config_class=Config) -> Flask:
    """Create and configure the modular FuturePath AI Flask application."""
    app = Flask(
        __name__,
        static_folder=str(PROJECT_ROOT / "assets"),
        static_url_path="/assets",
    )
    app.config.from_object(config_class)

    # Trust X-Forwarded-* headers from Google Cloud Run / HTTPS reverse proxies
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    # Warn if production Cloud Run runs without an explicit persistent secret key
    if app.config.get("USING_EPHEMERAL_SECRET"):
        app.logger.warning(
            "FUTUREPATH_SECRET_KEY is not set in this Cloud Run environment. "
            "Sessions will reset on container restart. Set FUTUREPATH_SECRET_KEY via Secret Manager or env vars."
        )

    # Register database lifecycle & initialize tables + sample data
    database.init_app(app)
    with app.app_context():
        database.init_db()
        seed_sample_data()

    # Register API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(data_bp)
    app.register_blueprint(intelligence_bp)
    app.register_blueprint(notices_bp)
    app.register_blueprint(assistant_bp)
    app.register_blueprint(dashboard_bp)

    # Serve Phase 1 landing page untouched at root
    @app.get("/")
    def index():
        return send_from_directory(PROJECT_ROOT, "index.html")

    # Serve Student Dashboard page
    @app.get("/dashboard")
    @app.get("/dashboard.html")
    def dashboard_page():
        return send_from_directory(PROJECT_ROOT, "dashboard.html")

    # Security response headers
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Clean JSON errors for API routes
    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({"ok": False, "message": "Requested resource was not found."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        return jsonify({"ok": False, "message": "HTTP method not allowed on this endpoint."}), 405

    @app.errorhandler(413)
    def handle_too_large(error):
        return jsonify({"ok": False, "message": "Request payload exceeds the 6 MB limit."}), 413

    @app.errorhandler(500)
    def handle_server_error(error):
        return jsonify({"ok": False, "message": "An unexpected server error occurred."}), 500

    return app
