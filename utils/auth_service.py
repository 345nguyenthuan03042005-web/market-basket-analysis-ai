from config import ADMIN_SEED_USERS
from werkzeug.security import check_password_hash, generate_password_hash

from utils.data_loader import (
    MySQLError,
    create_user,
    find_user_by_email,
    get_user_by_id,
    init_auth_tables,
    is_mysql_available,
    set_user_admin,
)


AUTH_STATE = {
    "auth_db_ready": False,
}


def ensure_auth_db():
    if not is_mysql_available():
        AUTH_STATE["auth_db_ready"] = False
        return False
    try:
        init_auth_tables()
        ensure_seed_admin_users()
        AUTH_STATE["auth_db_ready"] = True
        return True
    except MySQLError:
        AUTH_STATE["auth_db_ready"] = False
        return False


def ensure_seed_admin_users():
    for user in ADMIN_SEED_USERS:
        existing_user = find_user_by_email(user["email"])
        if not existing_user:
            user_id = create_user(
                full_name=user["full_name"],
                email=user["email"],
                password_hash=generate_password_hash(user["password"]),
            )
            if user.get("is_admin", False):
                set_user_admin(user["email"], True)
            continue

        if user.get("is_admin", False) and not existing_user.get("is_admin"):
            set_user_admin(user["email"], True)


def get_current_user(user_id):
    if not user_id or not AUTH_STATE["auth_db_ready"]:
        return None
    try:
        return get_user_by_id(user_id)
    except MySQLError:
        AUTH_STATE["auth_db_ready"] = False
        return None


def login_user(email, password):
    user = find_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return None
    return user


def register_user(full_name, email, password):
    existing_user = find_user_by_email(email)
    if existing_user:
        return False
    create_user(full_name, email, generate_password_hash(password))
    return True


def login_seed_user(email, password):
    normalized_email = email.strip().lower()
    for user in ADMIN_SEED_USERS:
        if user["email"].strip().lower() == normalized_email and user["password"] == password:
            return {
                "id": f"seed:{normalized_email}",
                "full_name": user["full_name"],
                "email": normalized_email,
                "is_admin": user.get("is_admin", False),
                "is_seed_user": True,
            }
    return None
