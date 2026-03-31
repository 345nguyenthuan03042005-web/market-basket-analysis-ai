import csv

from config import DB_CONNECT_TIMEOUT, DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, get_data_path

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
except ModuleNotFoundError:
    mysql = None

    class MySQLError(Exception):
        pass


def is_mysql_available():
    return mysql is not None


def get_server_connection():
    if mysql is None:
        raise MySQLError("mysql-connector-python is not installed.")

    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        connection_timeout=DB_CONNECT_TIMEOUT,
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
    )


def get_db_connection():
    if mysql is None:
        raise MySQLError("mysql-connector-python is not installed.")

    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        connection_timeout=DB_CONNECT_TIMEOUT,
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
    )


def ensure_database_exists():
    conn = get_server_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        conn.commit()
    finally:
        conn.close()


def init_auth_tables():
    ensure_database_exists()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                full_name VARCHAR(120) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                is_admin TINYINT(1) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            ALTER TABLE users
            ADD COLUMN IF NOT EXISTS is_admin TINYINT(1) NOT NULL DEFAULT 0
            """
        )
        conn.commit()
    finally:
        conn.close()


def init_transaction_tables():
    ensure_database_exists()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                transaction_id INT NOT NULL,
                product VARCHAR(150) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_transaction_id (transaction_id),
                INDEX idx_product (product),
                INDEX idx_transaction_product (transaction_id, product),
                UNIQUE KEY uq_transaction_product (transaction_id, product)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        conn.commit()
    finally:
        conn.close()


def init_support_tables():
    ensure_database_exists()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id INT PRIMARY KEY,
                phone VARCHAR(20) NULL,
                avatar_url VARCHAR(255) NULL,
                preferred_language VARCHAR(10) DEFAULT 'vi',
                preferred_data_source VARCHAR(20) DEFAULT 'csv',
                bio TEXT NULL,
                last_login_at DATETIME NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                session_token VARCHAR(255) NOT NULL,
                ip_address VARCHAR(45) NULL,
                user_agent TEXT NULL,
                is_active TINYINT(1) DEFAULT 1,
                expires_at DATETIME NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uq_session_token (session_token),
                INDEX idx_user_sessions_user (user_id),
                INDEX idx_user_sessions_active (user_id, is_active, expires_at),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS recommendation_history (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                data_source VARCHAR(20) NOT NULL DEFAULT 'csv',
                selected_count INT NOT NULL DEFAULT 0,
                recommendation_count INT NOT NULL DEFAULT 0,
                top_confidence DECIMAL(8,4) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_recommendation_history_user (user_id),
                INDEX idx_recommendation_history_created (created_at),
                INDEX idx_recommendation_history_user_created (user_id, created_at),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS recommendation_selected_items (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                history_id BIGINT NOT NULL,
                item_name VARCHAR(150) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_recommendation_selected_history (history_id),
                INDEX idx_recommendation_selected_item (history_id, item_name),
                FOREIGN KEY (history_id) REFERENCES recommendation_history(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS recommendation_results (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                history_id BIGINT NOT NULL,
                item_name VARCHAR(150) NOT NULL,
                confidence DECIMAL(8,4) NULL,
                lift DECIMAL(8,4) NULL,
                rank_order INT NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_recommendation_results_history (history_id),
                INDEX idx_recommendation_results_rank (history_id, rank_order),
                FOREIGN KEY (history_id) REFERENCES recommendation_history(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS data_import_logs (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                source_type VARCHAR(20) NOT NULL,
                source_name VARCHAR(255) NULL,
                imported_transactions INT NOT NULL DEFAULT 0,
                imported_rows INT NOT NULL DEFAULT 0,
                status VARCHAR(30) NOT NULL DEFAULT 'success',
                message TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_data_import_logs_created (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS product_catalog (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name_vi VARCHAR(150) NOT NULL,
                name_en VARCHAR(150) NULL,
                image_url VARCHAR(255) NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                created_by INT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_product_catalog_name_vi (name_vi),
                INDEX idx_product_catalog_active (is_active),
                INDEX idx_product_catalog_name_en (name_en),
                CONSTRAINT fk_product_catalog_created_by FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """
        )
        conn.commit()
    finally:
        conn.close()


def init_full_database():
    init_auth_tables()
    init_transaction_tables()
    init_support_tables()


def find_user_by_email(email):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, full_name, email, password_hash, is_admin FROM users WHERE email = %s",
            (email,),
        )
        return cursor.fetchone()
    finally:
        conn.close()


def create_user(full_name, email, password_hash):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (full_name, email, password_hash)
            VALUES (%s, %s, %s)
            """,
            (full_name, email, password_hash),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def upsert_user_account(full_name, email, password_hash, is_admin=False):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (full_name, email, password_hash, is_admin)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                full_name = VALUES(full_name),
                password_hash = VALUES(password_hash),
                is_admin = VALUES(is_admin)
            """,
            (full_name, email.strip().lower(), password_hash, 1 if is_admin else 0),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_user_by_id(user_id):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, full_name, email, is_admin FROM users WHERE id = %s",
            (user_id,),
        )
        return cursor.fetchone()
    finally:
        conn.close()


def set_user_admin(email, is_admin=True):
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET is_admin = %s WHERE email = %s",
            (1 if is_admin else 0, email.strip().lower()),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def load_product_catalog_from_db():
    init_support_tables()
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT id, name_vi, name_en, image_url, is_active, created_by, created_at, updated_at
            FROM product_catalog
            WHERE is_active = 1
            ORDER BY name_vi
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()


def upsert_product_catalog_in_db(name_vi, name_en=None, image_url=None, created_by=None):
    init_support_tables()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO product_catalog (name_vi, name_en, image_url, created_by, is_active)
            VALUES (%s, %s, %s, %s, 1)
            ON DUPLICATE KEY UPDATE
                name_en = VALUES(name_en),
                image_url = COALESCE(VALUES(image_url), image_url),
                created_by = COALESCE(VALUES(created_by), created_by),
                is_active = 1
            """,
            (name_vi, name_en, image_url, created_by),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def clear_transactions():
    init_transaction_tables()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM transactions")
        conn.commit()
    finally:
        conn.close()


def insert_transactions(transactions):
    init_transaction_tables()
    rows = []
    for transaction_id, items in enumerate(transactions, start=1):
        for product in items:
            product_name = str(product).strip()
            if product_name:
                rows.append((transaction_id, product_name))

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.executemany(
            "INSERT IGNORE INTO transactions (transaction_id, product) VALUES (%s, %s)",
            rows,
        )
        conn.commit()
        return len(rows)
    finally:
        conn.close()


def load_transactions():
    init_transaction_tables()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT transaction_id, product FROM transactions ORDER BY transaction_id, id")
        data = cursor.fetchall()

        transactions = {}
        for transaction_id, product in data:
            transactions.setdefault(transaction_id, []).append(product)

        return list(transactions.values())
    finally:
        conn.close()


def load_transactions_from_csv(csv_path=None):
    csv_path = csv_path or get_data_path()
    transactions = []
    with open(csv_path, encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            items = row.get("items", "")
            parsed_items = [item.strip() for item in items.split(",") if item.strip()]
            if parsed_items:
                transactions.append(parsed_items)
    return transactions


def sync_csv_to_mysql(csv_path=None, replace_existing=True):
    csv_path = csv_path or get_data_path()
    transactions = load_transactions_from_csv(csv_path)
    if replace_existing:
        clear_transactions()
    inserted_rows = insert_transactions(transactions)
    return {
        "num_transactions": len(transactions),
        "num_rows": inserted_rows,
    }
