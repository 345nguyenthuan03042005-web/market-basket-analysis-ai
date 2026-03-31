from utils.translations import translate


MODEL_ERROR_KEY = "_model_error_message"


def get_next_target(request):
    target = (request.values.get("next") or "").strip().lower()
    return target if target in {"admin"} else ""


def get_model_error_message(lang):
    return translate(lang, "model_error_message")


def is_admin_user(user, admin_email_set):
    if not user:
        return False
    if user.get("is_admin"):
        return True
    return user.get("email", "").strip().lower() in admin_email_set


def get_authenticated_user(session, get_current_user):
    local_user = session.get("local_user")
    if local_user:
        return local_user
    return get_current_user(session.get("user_id"))


def build_default_metadata():
    return {
        "active_csv_file": "-",
        "num_transactions": 0,
        "num_items": 0,
        "num_rules": 0,
        "num_apriori_rules": 0,
        "num_fp_growth_rules": 0,
        "min_support": 0,
        "min_confidence": 0,
        "kmeans_clusters": 0,
        "decision_tree_targets": [],
        "cluster_profiles": [],
        "trained_at": "-",
        "sample_rules": [],
        "sample_fp_rules": [],
    }
