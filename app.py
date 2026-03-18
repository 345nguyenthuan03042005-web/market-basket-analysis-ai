from flask import Flask, request, session

from config import ADMIN_EMAILS, SECRET_KEY
from utils.auth_service import AUTH_STATE, get_current_user
from utils.model_service import STATE as MODEL_STATE
from utils.product_labels import localize_product_names
from utils.translations import TRANSLATIONS, build_lang_urls, get_lang
from utils.view_helpers import MODEL_ERROR_KEY, build_default_metadata, get_authenticated_user, is_admin_user
from web_routes import register_routes


app = Flask(__name__)
app.secret_key = SECRET_KEY

ADMIN_EMAIL_SET = {email.strip().lower() for email in ADMIN_EMAILS}


@app.before_request
def persist_lang():
    session["lang"] = get_lang(request, session)


@app.context_processor
def inject_globals():
    lang = get_lang(request, session)
    current_user = get_authenticated_user(session, get_current_user)
    metadata = MODEL_STATE.get("metadata") or build_default_metadata()
    preview_groups = localize_product_names((MODEL_STATE.get("items") or [])[:12], lang)
    return {
        "lang": lang,
        "lang_urls": build_lang_urls(request.endpoint),
        "t": TRANSLATIONS[lang],
        "metadata": metadata,
        "preview_groups": preview_groups,
        "current_user": current_user,
        "is_admin": is_admin_user(current_user, ADMIN_EMAIL_SET),
        "auth_db_ready": AUTH_STATE["auth_db_ready"],
        "model_ready": bool(MODEL_STATE.get("items")),
        "model_error_message": session.get(MODEL_ERROR_KEY),
    }


register_routes(app, ADMIN_EMAIL_SET)


if __name__ == "__main__":
    app.run(debug=True)
