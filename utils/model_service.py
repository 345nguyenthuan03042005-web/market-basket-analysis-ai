import json
import os
from datetime import datetime

import joblib
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder
from sklearn.cluster import KMeans
from sklearn.tree import DecisionTreeClassifier

from config import (
    BASKET_COLUMNS_PATH,
    DATA_SOURCE,
    DECISION_TREES_PATH,
    DECISION_TREE_MAX_DEPTH,
    DECISION_TREE_TARGET_LIMIT,
    FP_RULES_PATH,
    ITEMS_PATH,
    KMEANS_CLUSTERS,
    KMEANS_MODEL_PATH,
    METADATA_PATH,
    MIN_CONFIDENCE,
    MIN_SUPPORT,
    RULES_PATH,
    get_active_csv_file,
    get_data_path,
)
from utils.data_loader import MySQLError, is_mysql_available, load_transactions
from utils.text_utils import normalize_product_name


STATE = {
    "rules": None,
    "apriori_rules": None,
    "fp_growth_rules": None,
    "items": [],
    "basket_columns": [],
    "kmeans_model": None,
    "decision_tree_models": {},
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

    df = pd.read_csv(get_data_path())
    return normalize_transactions(df)


def build_source_signature(source, transactions):
    if source == "csv":
        data_path = get_data_path()
        return f"csv:{get_active_csv_file()}:{os.path.getmtime(data_path)}:{os.path.getsize(data_path)}"

    normalized_rows = ["|".join(row) for row in transactions]
    return f"mysql:{len(transactions)}:{hash(tuple(normalized_rows))}"


def build_basket_dataframe(transactions):
    if not transactions:
        raise ValueError("Transactions list is empty.")

    encoder = TransactionEncoder()
    encoded = encoder.fit(transactions).transform(transactions)
    basket = pd.DataFrame(encoded, columns=encoder.columns_).astype(int)
    return basket, list(encoder.columns_)


def generate_association_rules(basket, algorithm, min_support=MIN_SUPPORT, min_confidence=MIN_CONFIDENCE):
    if algorithm == "fpgrowth":
        frequent_itemsets = fpgrowth(basket.astype(bool), min_support=min_support, use_colnames=True)
    else:
        frequent_itemsets = apriori(basket.astype(bool), min_support=min_support, use_colnames=True)

    if frequent_itemsets.empty:
        return frequent_itemsets, pd.DataFrame(columns=EMPTY_RULE_COLUMNS)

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


def build_cluster_profiles(basket):
    kmeans_frame = basket.copy()
    kmeans_frame["basket_size"] = kmeans_frame.sum(axis=1)
    feature_names = list(kmeans_frame.columns)

    model = KMeans(n_clusters=KMEANS_CLUSTERS, random_state=42, n_init=10)
    kmeans_frame["cluster"] = model.fit_predict(kmeans_frame)

    item_columns = [column for column in kmeans_frame.columns if column not in {"basket_size", "cluster"}]
    cluster_profiles = []
    for cluster_id in sorted(kmeans_frame["cluster"].unique()):
        cluster_rows = kmeans_frame[kmeans_frame["cluster"] == cluster_id]
        top_items = (
            cluster_rows[item_columns]
            .mean()
            .sort_values(ascending=False)
            .head(5)
        )
        cluster_profiles.append(
            {
                "cluster_id": int(cluster_id),
                "transaction_count": int(len(cluster_rows)),
                "avg_basket_size": round(float(cluster_rows["basket_size"].mean()), 2),
                "top_items": [item for item in top_items.index if top_items.loc[item] > 0],
            }
        )

    return model, feature_names, cluster_profiles


def train_decision_tree_models(basket):
    item_support = basket.mean().sort_values(ascending=False)
    candidate_targets = [item for item, support in item_support.items() if support > 0][:DECISION_TREE_TARGET_LIMIT]

    trained_models = {}
    for target in candidate_targets:
        y = basket[target]
        if y.nunique() < 2:
            continue

        X = basket.drop(columns=target)
        model = DecisionTreeClassifier(max_depth=DECISION_TREE_MAX_DEPTH, random_state=42)
        model.fit(X, y)
        trained_models[target] = {
            "model": model,
            "features": list(X.columns),
            "positive_rate": round(float(y.mean()), 4),
        }

    decision_tree_targets = [
        {
            "item": item,
            "support": round(float(item_support[item]), 4),
        }
        for item in trained_models
    ]
    return trained_models, decision_tree_targets


def train_market_basket_model(transactions, source):
    basket, all_items = build_basket_dataframe(transactions)
    apriori_itemsets, apriori_rules = generate_association_rules(basket, "apriori")
    fp_itemsets, fp_rules = generate_association_rules(basket, "fpgrowth")
    kmeans_model, kmeans_feature_names, cluster_profiles = build_cluster_profiles(basket)
    decision_tree_models, decision_tree_targets = train_decision_tree_models(basket)
    source_signature = build_source_signature(source, transactions)

    metadata = {
        "data_source": source,
        "active_csv_file": get_active_csv_file() if source == "csv" else "",
        "source_signature": source_signature,
        "num_transactions": len(transactions),
        "num_items": len(all_items),
        "num_frequent_itemsets": len(apriori_itemsets),
        "num_rules": len(apriori_rules),
        "num_apriori_rules": len(apriori_rules),
        "num_fp_growth_rules": len(fp_rules),
        "min_support": MIN_SUPPORT,
        "min_confidence": MIN_CONFIDENCE,
        "kmeans_clusters": KMEANS_CLUSTERS,
        "decision_tree_targets": decision_tree_targets,
        "cluster_profiles": cluster_profiles,
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sample_rules": serialize_rule_preview(apriori_rules),
        "sample_fp_rules": serialize_rule_preview(fp_rules),
    }

    return {
        "rules": apriori_rules,
        "apriori_rules": apriori_rules,
        "fp_growth_rules": fp_rules,
        "items": all_items,
        "basket_columns": all_items,
        "kmeans_model": {
            "model": kmeans_model,
            "feature_names": kmeans_feature_names,
        },
        "decision_tree_models": decision_tree_models,
        "metadata": metadata,
    }


def rebuild_artifacts():
    source = get_data_source()
    transactions = load_transactions_from_source()

    if not transactions:
        raise ValueError(f"No transactions found in the {source} data source.")

    training_result = train_market_basket_model(transactions, source)
    return save_training_result(training_result)


def save_training_result(training_result):
    os.makedirs(os.path.dirname(RULES_PATH), exist_ok=True)

    joblib.dump(training_result["rules"], RULES_PATH)
    joblib.dump(training_result["fp_growth_rules"], FP_RULES_PATH)
    joblib.dump(training_result["items"], ITEMS_PATH)
    joblib.dump(training_result["basket_columns"], BASKET_COLUMNS_PATH)
    joblib.dump(training_result["kmeans_model"], KMEANS_MODEL_PATH)
    joblib.dump(training_result["decision_tree_models"], DECISION_TREES_PATH)

    with open(METADATA_PATH, "w", encoding="utf-8") as file_obj:
        json.dump(training_result["metadata"], file_obj, indent=4, ensure_ascii=False)

    return (
        training_result["rules"],
        training_result["fp_growth_rules"],
        training_result["items"],
        training_result["basket_columns"],
        training_result["kmeans_model"],
        training_result["decision_tree_models"],
        training_result["metadata"],
    )


def load_saved_artifacts():
    with open(METADATA_PATH, encoding="utf-8") as file_obj:
        metadata = json.load(file_obj)

    apriori_rules = joblib.load(RULES_PATH)
    fp_growth_rules = joblib.load(FP_RULES_PATH)
    items = joblib.load(ITEMS_PATH)
    basket_columns = joblib.load(BASKET_COLUMNS_PATH)
    kmeans_model = joblib.load(KMEANS_MODEL_PATH)
    decision_tree_models = joblib.load(DECISION_TREES_PATH)
    return apriori_rules, fp_growth_rules, items, basket_columns, kmeans_model, decision_tree_models, metadata


def ensure_model_state():
    source = get_data_source()
    artifact_paths = [
        RULES_PATH,
        FP_RULES_PATH,
        ITEMS_PATH,
        BASKET_COLUMNS_PATH,
        KMEANS_MODEL_PATH,
        DECISION_TREES_PATH,
        METADATA_PATH,
    ]
    artifacts_exist = all(os.path.exists(path) for path in artifact_paths)

    if not artifacts_exist:
        (
            apriori_rules,
            fp_growth_rules,
            items,
            basket_columns,
            kmeans_model,
            decision_tree_models,
            metadata,
        ) = rebuild_artifacts()
    else:
        (
            apriori_rules,
            fp_growth_rules,
            items,
            basket_columns,
            kmeans_model,
            decision_tree_models,
            metadata,
        ) = load_saved_artifacts()

        metadata_source = metadata.get("data_source", "csv")
        needs_rebuild = metadata_source != source

        if source == "csv":
            data_path = get_data_path()
            data_mtime = os.path.getmtime(data_path)
            artifact_mtime = min(os.path.getmtime(path) for path in artifact_paths)
            metadata_csv_file = metadata.get("active_csv_file", "")
            needs_rebuild = needs_rebuild or artifact_mtime < data_mtime or metadata_csv_file != get_active_csv_file()
        else:
            current_transactions = load_transactions_from_source()
            current_signature = build_source_signature(source, current_transactions)
            needs_rebuild = needs_rebuild or metadata.get("source_signature") != current_signature

        if needs_rebuild:
            (
                apriori_rules,
                fp_growth_rules,
                items,
                basket_columns,
                kmeans_model,
                decision_tree_models,
                metadata,
            ) = rebuild_artifacts()

    STATE["rules"] = apriori_rules
    STATE["apriori_rules"] = apriori_rules
    STATE["fp_growth_rules"] = fp_growth_rules
    STATE["items"] = items
    STATE["basket_columns"] = basket_columns
    STATE["kmeans_model"] = kmeans_model
    STATE["decision_tree_models"] = decision_tree_models
    STATE["metadata"] = metadata
    STATE["source_signature"] = metadata.get("source_signature")
    return STATE
