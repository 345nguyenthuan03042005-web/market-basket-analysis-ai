from flask import flash, redirect, render_template, request, session, url_for

from config import (
    LOCK_ACTIVE_CSV_TO_CONFIG,
    TOP_N,
    USE_FALLBACK_RECOMMENDATIONS,
    get_active_csv_file,
    list_available_csv_files,
    set_active_csv_file,
)
from utils.auth_service import AUTH_STATE, ensure_auth_db, get_current_user, login_seed_user, login_user, register_user
from utils.data_loader import MySQLError, set_user_admin
from utils.model_service import STATE as MODEL_STATE, ensure_model_state, load_transactions_from_source
from utils.product_catalog import list_catalog_products, save_product_image, upsert_catalog_product
from utils.product_labels import build_product_options, localize_product_names, localize_recommendations
from utils.recommender import (
    fallback_recommend_products,
    merge_recommendations,
    predict_cluster_insight,
    recommend_products,
    score_recommendations_with_decision_trees,
)
from utils.translations import TRANSLATIONS, get_lang, translate
from utils.view_helpers import MODEL_ERROR_KEY, get_authenticated_user, get_model_error_message, get_next_target, is_admin_user


def register_routes(app, admin_email_set):
    def build_page_links(current_page, total_pages):
        if total_pages <= 1:
            return []

        pages = {1, total_pages, current_page - 1, current_page, current_page + 1}
        pages = sorted(page for page in pages if 1 <= page <= total_pages)

        links = []
        previous_page = None
        for page in pages:
            if previous_page is not None and page - previous_page > 1:
                links.append({"type": "ellipsis"})
            links.append({"type": "page", "number": page, "current": page == current_page})
            previous_page = page
        return links

    def paginate_items(items, page, per_page):
        total_items = len(items)
        total_pages = max((total_items + per_page - 1) // per_page, 1)
        page = max(1, min(page, total_pages))
        start = (page - 1) * per_page
        end = start + per_page
        return {
            "items": items[start:end],
            "page": page,
            "per_page": per_page,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
            "prev_page": page - 1,
            "next_page": page + 1,
            "page_links": build_page_links(page, total_pages),
        }

    def ensure_model_ready(lang, show_flash=False):
        try:
            ensure_model_state()
            session.pop(MODEL_ERROR_KEY, None)
            return True
        except Exception:
            app.logger.exception("Failed to load model state")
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
        search_query = request.args.get("q", "").strip()
        page = request.args.get("page", default=1, type=int)
        items = build_product_options(MODEL_STATE["items"], lang)

        if search_query:
            keyword = search_query.casefold()
            items = [
                item
                for item in items
                if keyword in item["label"].casefold() or keyword in item["value"].casefold()
            ]

        pagination = paginate_items(items, page, per_page=24)
        return render_template(
            "recommend.html",
            items=pagination["items"],
            pagination=pagination,
            search_query=search_query,
        )

    @app.route("/result", methods=["POST"])
    def result():
        lang = get_lang(request, session)
        if not ensure_model_ready(lang, show_flash=False):
            return render_template("error.html", message=get_model_error_message(lang))

        selected_items = list(dict.fromkeys(item for item in request.form.getlist("items") if str(item).strip()))
        if not selected_items:
            return render_template("error.html", message=TRANSLATIONS[lang]["error_no_items"])

        apriori_recommendations = recommend_products(
            selected_items,
            MODEL_STATE.get("apriori_rules"),
            TOP_N,
            algorithm_name="Apriori",
        )
        fp_growth_recommendations = recommend_products(
            selected_items,
            MODEL_STATE.get("fp_growth_rules"),
            TOP_N,
            algorithm_name="FP-Growth",
        )
        recommendations = merge_recommendations(
            apriori_recommendations,
            fp_growth_recommendations,
            top_n=TOP_N,
        )
        recommendations = score_recommendations_with_decision_trees(
            selected_items,
            recommendations,
            MODEL_STATE.get("decision_tree_models", {}),
        )
        used_fallback = False
        if USE_FALLBACK_RECOMMENDATIONS and not recommendations:
            transactions = load_transactions_from_source()
            recommendations = fallback_recommend_products(selected_items, transactions, TOP_N)
            used_fallback = len(recommendations) > 0

        cluster_insight = predict_cluster_insight(
            selected_items,
            MODEL_STATE.get("basket_columns", []),
            MODEL_STATE.get("kmeans_model"),
            MODEL_STATE.get("metadata", {}).get("cluster_profiles", []),
        )
        if cluster_insight:
            cluster_insight = {
                **cluster_insight,
                "top_items": localize_product_names(cluster_insight.get("top_items", []), lang),
            }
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
            apriori_count=len(apriori_recommendations),
            fp_growth_count=len(fp_growth_recommendations),
            cluster_insight=cluster_insight,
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

        search_query = request.args.get("q", "").strip()
        product_scope = request.args.get("scope", "all").strip().lower()
        page = request.args.get("page", default=1, type=int)

        products = list_catalog_products(MODEL_STATE.get("items", []))
        if search_query:
            keyword = search_query.casefold()
            products = [
                product
                for product in products
                if keyword in product["name_vi"].casefold() or keyword in product["name_en"].casefold()
            ]

        if product_scope == "model":
            products = [product for product in products if product["in_model"]]
        elif product_scope == "catalog":
            products = [product for product in products if not product["in_model"]]

        pagination = paginate_items(products, page, per_page=18)
        return render_template(
            "admin_products.html",
            products=pagination["items"],
            pagination=pagination,
            available_csv_files=list_available_csv_files(),
            current_csv_file=get_active_csv_file(),
            dataset_switch_locked=LOCK_ACTIVE_CSV_TO_CONFIG,
            search_query=search_query,
            product_scope=product_scope,
        )

    @app.route("/admin/datasets", methods=["POST"])
    def admin_datasets():
        ensure_auth_db()
        lang = get_lang(request, session)
        current_user = get_authenticated_user(session, get_current_user)

        if not is_admin_user(current_user, admin_email_set):
            flash(translate(lang, "admin_access_denied"), "error")
            return redirect(url_for("home", lang=lang))

        if LOCK_ACTIVE_CSV_TO_CONFIG:
            flash("Dataset dang bi khoa theo ACTIVE_CSV_FILE trong config.py.", "error")
            return redirect(url_for("admin_products", lang=lang))

        selected_csv = request.form.get("active_csv_file", "").strip()
        previous_csv = get_active_csv_file()
        try:
            set_active_csv_file(selected_csv)
            ensure_model_state()
        except ValueError:
            flash(translate(lang, "admin_dataset_invalid"), "error")
            return redirect(url_for("admin_products", lang=lang))
        except Exception:
            set_active_csv_file(previous_csv)
            app.logger.exception("Failed to switch active dataset")
            session[MODEL_ERROR_KEY] = get_model_error_message(lang)
            flash(translate(lang, "admin_dataset_switch_error"), "error")
            return redirect(url_for("admin_products", lang=lang))

        session.pop(MODEL_ERROR_KEY, None)
        flash(translate(lang, "admin_dataset_switch_success"), "success")
        return redirect(url_for("admin_products", lang=lang))
