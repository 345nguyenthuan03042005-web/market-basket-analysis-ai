import os

from flask import Flask, request, session

from config import ADMIN_EMAILS, SECRET_KEY, get_active_csv_file
from utils.auth_service import AUTH_STATE, get_current_user
from utils.model_service import STATE as MODEL_STATE
from utils.product_catalog import list_catalog_products
from utils.product_labels import build_product_options, localize_product_names
from utils.translations import TRANSLATIONS, build_lang_urls, get_lang
from utils.view_helpers import MODEL_ERROR_KEY, build_default_metadata, get_authenticated_user, is_admin_user
from web_routes import register_routes


ADMIN_EMAIL_SET = {email.strip().lower() for email in ADMIN_EMAILS}


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = SECRET_KEY

    @app.before_request
    def persist_lang():
        session["lang"] = get_lang(request, session)

    @app.context_processor
    def inject_globals():
        lang = get_lang(request, session)
        current_user = get_authenticated_user(session, get_current_user)
        metadata = MODEL_STATE.get("metadata") or build_default_metadata()
        model_items = MODEL_STATE.get("items") or []
        preview_groups = localize_product_names(model_items[:12], lang)
        product_options = build_product_options(model_items[:24], lang)
        catalog_products = list_catalog_products([])
        featured_products = [
            {
                "value": item["name_vi"],
                "label": item["name_vi"] if lang == "vi" else item["name_en"],
                "image_url": item.get("image_url"),
            }
            for item in catalog_products
            if item.get("image_url")
        ][:8]
        if len(featured_products) < 8:
            featured_products.extend(
                item for item in product_options if item.get("image_url") and item not in featured_products
            )
            featured_products = featured_products[:8]
        return {
            "lang": lang,
            "lang_urls": build_lang_urls(request.endpoint),
            "t": TRANSLATIONS[lang],
            "metadata": metadata,
            "active_csv_file": get_active_csv_file(),
            "preview_groups": preview_groups,
            "featured_products": featured_products,
            "current_user": current_user,
            "is_admin": is_admin_user(current_user, ADMIN_EMAIL_SET),
            "auth_db_ready": AUTH_STATE["auth_db_ready"],
            "model_ready": bool(MODEL_STATE.get("items")),
            "model_error_message": session.get(MODEL_ERROR_KEY),
        }

    register_routes(app, ADMIN_EMAIL_SET)
    return app


def get_server_port():
    try:
        return int(os.getenv("FLASK_PORT", "5000"))
    except ValueError:
        return 5000


def get_debug_mode():
    return os.getenv("FLASK_DEBUG", "true").strip().lower() in {"1", "true", "yes", "on"}


app = create_app()


if __name__ == "__main__":
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=get_server_port(),
        debug=get_debug_mode(),
    )
