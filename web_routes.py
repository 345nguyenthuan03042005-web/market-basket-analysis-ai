from flask import flash, redirect, render_template, request, session, url_for

from config import TOP_N, USE_FALLBACK_RECOMMENDATIONS
from utils.auth_service import AUTH_STATE, ensure_auth_db, get_current_user, login_seed_user, login_user, register_user
from utils.data_loader import MySQLError, set_user_admin
from utils.model_service import STATE as MODEL_STATE, ensure_model_state, load_transactions_from_source
from utils.product_catalog import list_catalog_products, save_product_image, upsert_catalog_product
from utils.product_labels import build_product_options, localize_product_names, localize_recommendations
from utils.recommender import fallback_recommend_products, recommend_products
from utils.translations import TRANSLATIONS, get_lang, translate
from utils.view_helpers import MODEL_ERROR_KEY, get_authenticated_user, get_model_error_message, get_next_target, is_admin_user


def register_routes(app, admin_email_set):
    def ensure_model_ready(lang, show_flash=False):
        try:
            ensure_model_state()
            session.pop(MODEL_ERROR_KEY, None)
            return True
        except Exception:
            app.logger.exception("Failed to load Apriori model state")
            session[MODEL_ERROR_KEY] = get_model_error_message(lang)
            if show_flash:
                flash(session[MODEL_ERROR_KEY], "error")
            return False

    @app.route("/")
    def home():
        ensure_model_ready(get_lang(request, session), show_flash=True)
        ensure_auth_db()
        return render_template("index.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        ensure_model_ready(get_lang(request, session), show_flash=False)
        ensure_auth_db()
        lang = get_lang(request, session)
        next_target = get_next_target(request)
        if request.method == "POST":
            if not AUTH_STATE["auth_db_ready"]:
                email = request.form.get("email", "").strip().lower()
                password = request.form.get("password", "")
                seed_user = login_seed_user(email, password)
                if seed_user:
                    session.pop("user_id", None)
                    session["local_user"] = seed_user
                    flash(TRANSLATIONS[lang]["auth_login_success"], "success")
                    if next_target == "admin":
                        return redirect(url_for("admin_dashboard", lang=lang))
                    return redirect(url_for("recommend_page", lang=lang))

                flash(TRANSLATIONS[lang]["auth_db_error"], "error")
                return render_template("login.html", next_target=next_target)

            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            try:
                user = login_user(email, password)
            except MySQLError:
                AUTH_STATE["auth_db_ready"] = False
                flash(TRANSLATIONS[lang]["auth_db_error"], "error")
                return render_template("login.html", next_target=next_target)

            if not user:
                flash(TRANSLATIONS[lang]["auth_invalid_credentials"], "error")
                return render_template("login.html", next_target=next_target)

            session["user_id"] = user["id"]
            session.pop("local_user", None)
            if email in admin_email_set:
                try:
                    set_user_admin(email, True)
                except MySQLError:
                    pass
            flash(TRANSLATIONS[lang]["auth_login_success"], "success")
            if next_target == "admin" and is_admin_user({"email": email, "is_admin": True}, admin_email_set):
                return redirect(url_for("admin_dashboard", lang=lang))
            return redirect(url_for("recommend_page", lang=lang))

        return render_template("login.html", next_target=next_target)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        ensure_model_ready(get_lang(request, session), show_flash=False)
        ensure_auth_db()
        lang = get_lang(request, session)
        next_target = get_next_target(request)
        if request.method == "POST":
            if not AUTH_STATE["auth_db_ready"]:
                flash(TRANSLATIONS[lang]["auth_db_error"], "error")
                return render_template("register.html", next_target=next_target)

            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not full_name:
                flash(TRANSLATIONS[lang]["auth_name_required"], "error")
                return render_template("register.html", next_target=next_target)
            if not email or "@" not in email:
                flash(TRANSLATIONS[lang]["auth_email_required"], "error")
                return render_template("register.html", next_target=next_target)
            if len(password) < 6:
                flash(TRANSLATIONS[lang]["auth_password_short"], "error")
                return render_template("register.html", next_target=next_target)

            try:
                created = register_user(full_name, email, password)
            except MySQLError:
                AUTH_STATE["auth_db_ready"] = False
                flash(TRANSLATIONS[lang]["auth_db_error"], "error")
                return render_template("register.html", next_target=next_target)

            if not created:
                flash(TRANSLATIONS[lang]["auth_email_exists"], "error")
                return render_template("register.html", next_target=next_target)

            if email in admin_email_set:
                try:
                    set_user_admin(email, True)
                except MySQLError:
                    pass

            flash(TRANSLATIONS[lang]["auth_register_success"], "success")
            if next_target:
                return redirect(url_for("login", lang=lang, next=next_target))
            return redirect(url_for("login", lang=lang))

        return render_template("register.html", next_target=next_target)

    @app.route("/logout")
    def logout():
        lang = get_lang(request, session)
        session.pop("user_id", None)
        session.pop("local_user", None)
        flash(translate(lang, "auth_logout_success"), "success")
        return redirect(url_for("home", lang=lang))

    @app.route("/recommend")
    def recommend_page():
        lang = get_lang(request, session)
        if not ensure_model_ready(lang, show_flash=True):
            return render_template("recommend.html", items=[])
        return render_template("recommend.html", items=build_product_options(MODEL_STATE["items"], lang))

    @app.route("/result", methods=["POST"])
    def result():
        lang = get_lang(request, session)
        if not ensure_model_ready(lang, show_flash=False):
            return render_template("error.html", message=get_model_error_message(lang))

        selected_items = request.form.getlist("items")
        if not selected_items:
            return render_template("error.html", message=TRANSLATIONS[lang]["error_no_items"])

        recommendations = recommend_products(selected_items, MODEL_STATE["rules"], TOP_N)
        used_fallback = False
        if USE_FALLBACK_RECOMMENDATIONS and not recommendations:
            transactions = load_transactions_from_source()
            recommendations = fallback_recommend_products(selected_items, transactions, TOP_N)
            used_fallback = len(recommendations) > 0

        top_confidence = max((rec["confidence"] for rec in recommendations), default=0)
        selected_item_labels = localize_product_names(selected_items, lang)
        localized_recommendations = localize_recommendations(recommendations, lang)

        return render_template(
            "result.html",
            selected_items=selected_items,
            selected_item_labels=selected_item_labels,
            recommendations=localized_recommendations,
            top_confidence=top_confidence,
            used_fallback=used_fallback,
        )

    @app.route("/about")
    def about():
        ensure_model_ready(get_lang(request, session), show_flash=True)
        return render_template("about.html")

    @app.route("/admin")
    def admin_dashboard():
        lang = get_lang(request, session)
        current_user = get_authenticated_user(session, get_current_user)

        if not current_user:
            return redirect(url_for("login", lang=lang, next="admin"))

        if not is_admin_user(current_user, admin_email_set):
            flash(translate(lang, "admin_access_denied"), "error")
            return redirect(url_for("home", lang=lang))

        return redirect(url_for("admin_products", lang=lang))

    @app.route("/admin/products", methods=["GET", "POST"])
    def admin_products():
        ensure_auth_db()
        lang = get_lang(request, session)
        ensure_model_ready(lang, show_flash=True)
        current_user = get_authenticated_user(session, get_current_user)

        if not is_admin_user(current_user, admin_email_set):
            flash(translate(lang, "admin_access_denied"), "error")
            return redirect(url_for("home", lang=lang))

        if request.method == "POST":
            name_vi = request.form.get("name_vi", "").strip()
            name_en = request.form.get("name_en", "").strip()
            image = request.files.get("image")

            if not name_vi:
                flash(translate(lang, "admin_name_required"), "error")
                return redirect(url_for("admin_products", lang=lang))

            image_url = None
            try:
                if image and image.filename:
                    image_url = save_product_image(image)
                upsert_catalog_product(
                    name_vi=name_vi,
                    name_en=name_en,
                    image_url=image_url,
                    created_by=current_user.get("id"),
                )
            except ValueError:
                flash(translate(lang, "admin_image_error"), "error")
                return redirect(url_for("admin_products", lang=lang))

            flash(translate(lang, "admin_save_success"), "success")
            return redirect(url_for("admin_products", lang=lang))

        products = list_catalog_products(MODEL_STATE.get("items", []))
        return render_template("admin_products.html", products=products)
