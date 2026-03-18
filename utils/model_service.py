import json
import os
from datetime import datetime

import joblib
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder

from config import DATA_PATH, DATA_SOURCE, ITEMS_PATH, METADATA_PATH, MIN_CONFIDENCE, MIN_SUPPORT, RULES_PATH
from utils.data_loader import MySQLError, is_mysql_available, load_transactions
from utils.text_utils import normalize_product_name


STATE = {
    "rules": None,
    "items": [],
    "metadata": {},
    "source_signature": None,
}

EMPTY_RULE_COLUMNS = ["antecedents", "consequents", "support", "confidence", "lift"]


def normalize_transactions(df):
    return df["items"].fillna("").apply(
        lambda row: [normalize_product_name(item) for item in row.split(",") if str(item).strip()]
    ).tolist()


def get_data_source():
    source = str(DATA_SOURCE).strip().lower()
    return source if source in {"csv", "mysql"} else "csv"


def load_transactions_from_source(source=None):
    source = source or get_data_source()
    if source == "mysql":
        if not is_mysql_available():
            raise MySQLError("mysql-connector-python is not installed.")
        transactions = load_transactions()
        return [[normalize_product_name(item) for item in row if str(item).strip()] for row in transactions]

    df = pd.read_csv(DATA_PATH)
    return normalize_transactions(df)


def build_source_signature(source, transactions):
    if source == "csv":
        return f"csv:{os.path.getmtime(DATA_PATH)}"

    normalized_rows = ["|".join(row) for row in transactions]
    return f"mysql:{len(transactions)}:{hash(tuple(normalized_rows))}"


def build_basket_dataframe(transactions):
    if not transactions:
        raise ValueError("Transactions list is empty.")

    te = TransactionEncoder()
    te_array = te.fit(transactions).transform(transactions)
    basket = pd.DataFrame(te_array, columns=te.columns_)
    return basket, list(te.columns_)


def generate_association_rules(basket, min_support=MIN_SUPPORT, min_confidence=MIN_CONFIDENCE):
    # Same flow as the reference Apriori example:
    # 1. Build a one-hot encoded basket dataframe
    # 2. Find frequent itemsets with apriori
    # 3. Generate association rules from those itemsets
    frequent_itemsets = apriori(basket, min_support=min_support, use_colnames=True)

    if frequent_itemsets.empty:
        rules = pd.DataFrame(columns=EMPTY_RULE_COLUMNS)
        return frequent_itemsets, rules

    rules = association_rules(
        frequent_itemsets,
        metric="confidence",
        min_threshold=min_confidence,
    )

    if rules.empty:
        rules = pd.DataFrame(columns=EMPTY_RULE_COLUMNS)

    return frequent_itemsets, rules


def serialize_rule_preview(rules, limit=5):
    if rules.empty:
        return []

    preview = []
    sorted_rules = rules.sort_values(["confidence", "lift"], ascending=False).head(limit)
    for _, row in sorted_rules.iterrows():
        preview.append(
            {
                "antecedents": sorted(list(row["antecedents"])),
                "consequents": sorted(list(row["consequents"])),
                "support": round(float(row["support"]), 4),
                "confidence": round(float(row["confidence"]), 4),
                "lift": round(float(row["lift"]), 4),
            }
        )
    return preview


def train_market_basket_model(transactions, source):
    basket, all_items = build_basket_dataframe(transactions)
    frequent_itemsets, rules = generate_association_rules(basket)
    source_signature = build_source_signature(source, transactions)

    metadata = {
        "data_source": source,
        "source_signature": source_signature,
        "num_transactions": len(transactions),
        "num_items": len(all_items),
        "num_frequent_itemsets": len(frequent_itemsets),
        "num_rules": len(rules),
        "min_support": MIN_SUPPORT,
        "min_confidence": MIN_CONFIDENCE,
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sample_rules": serialize_rule_preview(rules),
    }

    return {
        "rules": rules,
        "items": all_items,
        "frequent_itemsets": frequent_itemsets,
        "metadata": metadata,
    }


def rebuild_artifacts():
    source = get_data_source()
    transactions = load_transactions_from_source()

    if not transactions:
        raise ValueError(f"No transactions found in the {source} data source.")

    training_result = train_market_basket_model(transactions, source)
    rules, all_items, metadata = save_training_result(training_result)

    return rules, all_items, metadata


def save_training_result(training_result):
    rules = training_result["rules"]
    all_items = training_result["items"]
    metadata = training_result["metadata"]

    os.makedirs(os.path.dirname(RULES_PATH), exist_ok=True)
    joblib.dump(rules, RULES_PATH)
    joblib.dump(all_items, ITEMS_PATH)

    with open(METADATA_PATH, "w", encoding="utf-8") as file_obj:
        json.dump(metadata, file_obj, indent=4, ensure_ascii=False)

    return rules, all_items, metadata


def ensure_model_state():
    source = get_data_source()
    artifact_paths = [RULES_PATH, ITEMS_PATH, METADATA_PATH]
    artifacts_exist = all(os.path.exists(path) for path in artifact_paths)

    if not artifacts_exist:
        rules, items, metadata = rebuild_artifacts()
    else:
        with open(METADATA_PATH, encoding="utf-8") as file_obj:
            current_metadata = json.load(file_obj)

        metadata_source = current_metadata.get("data_source", "csv")
        needs_rebuild = metadata_source != source

        if source == "csv":
            data_mtime = os.path.getmtime(DATA_PATH)
            artifact_mtime = min(os.path.getmtime(path) for path in artifact_paths)
            needs_rebuild = needs_rebuild or artifact_mtime < data_mtime
        else:
            current_transactions = load_transactions_from_source()
            current_signature = build_source_signature(source, current_transactions)
            metadata_signature = current_metadata.get("source_signature")
            needs_rebuild = needs_rebuild or metadata_signature != current_signature

        if needs_rebuild:
            rules, items, metadata = rebuild_artifacts()
        else:
            rules = joblib.load(RULES_PATH)
            items = joblib.load(ITEMS_PATH)
            metadata = current_metadata

    STATE["rules"] = rules
    STATE["items"] = items
    STATE["metadata"] = metadata
    STATE["source_signature"] = metadata.get("source_signature")
    return STATE
