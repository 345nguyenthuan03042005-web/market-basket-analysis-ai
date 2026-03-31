import pandas as pd

from utils.text_utils import normalize_product_name


def normalize_selected_items(selected_items):
    return {normalize_product_name(item) for item in selected_items if str(item).strip()}


def recommend_products(selected_items, rules, top_n=5, algorithm_name=None):
    selected_items = normalize_selected_items(selected_items)
    if rules is None:
        return []
    recommendations = []

    for _, row in rules.iterrows():
        antecedents = set(row["antecedents"])
        consequents = set(row["consequents"])

        if antecedents.issubset(selected_items):
            for item in consequents:
                if item in selected_items:
                    continue
                recommendations.append(
                    {
                        "item": item,
                        "confidence": round(float(row["confidence"]), 3),
                        "lift": round(float(row["lift"]), 3),
                        "algorithms": [algorithm_name] if algorithm_name else [],
                    }
                )

    unique = {}
    for rec in recommendations:
        current = unique.get(rec["item"])
        if current is None or (rec["confidence"], rec["lift"]) > (current["confidence"], current["lift"]):
            unique[rec["item"]] = rec

    sorted_recs = sorted(
        unique.values(),
        key=lambda rec: (rec["confidence"], rec["lift"]),
        reverse=True,
    )
    return sorted_recs[:top_n]


def merge_recommendations(*recommendation_lists, top_n=5):
    merged = {}

    for recommendation_list in recommendation_lists:
        for rec in recommendation_list:
            current = merged.get(rec["item"])
            if current is None:
                merged[rec["item"]] = {
                    **rec,
                    "algorithms": list(rec.get("algorithms", [])),
                }
                continue

            current["confidence"] = round(max(current["confidence"], rec["confidence"]), 3)
            current["lift"] = round(max(current["lift"], rec["lift"]), 3)
            current["algorithms"] = sorted(set(current.get("algorithms", [])) | set(rec.get("algorithms", [])))

    return sorted(
        merged.values(),
        key=lambda rec: (len(rec.get("algorithms", [])), rec["confidence"], rec["lift"]),
        reverse=True,
    )[:top_n]


def score_recommendations_with_decision_trees(selected_items, recommendations, decision_tree_models):
    normalized_selected = normalize_selected_items(selected_items)

    for rec in recommendations:
        model_bundle = decision_tree_models.get(rec["item"])
        if not model_bundle:
            rec["tree_probability"] = None
            continue

        features = model_bundle["features"]
        row = pd.DataFrame([[1 if feature in normalized_selected else 0 for feature in features]], columns=features)
        proba = float(model_bundle["model"].predict_proba(row)[0][1])
        rec["tree_probability"] = round(proba, 3)

    return sorted(
        recommendations,
        key=lambda rec: (
            rec["tree_probability"] is not None,
            rec["tree_probability"] or 0,
            len(rec.get("algorithms", [])),
            rec["confidence"],
            rec["lift"],
        ),
        reverse=True,
    )


def predict_cluster_insight(selected_items, basket_columns, kmeans_bundle, cluster_profiles):
    if not kmeans_bundle or not basket_columns:
        return None

    normalized_selected = normalize_selected_items(selected_items)
    item_columns = list(basket_columns)
    feature_names = kmeans_bundle.get("feature_names", [])
    model = kmeans_bundle.get("model")
    if not model or not feature_names:
        return None

    row = {item: int(item in normalized_selected) for item in item_columns}
    row["basket_size"] = sum(row.values())
    ordered_row = pd.DataFrame([[row.get(feature, 0) for feature in feature_names]], columns=feature_names)
    cluster_id = int(model.predict(ordered_row)[0])

    for profile in cluster_profiles:
        if int(profile.get("cluster_id", -1)) == cluster_id:
            return profile

    return {"cluster_id": cluster_id, "transaction_count": 0, "avg_basket_size": 0, "top_items": []}


def fallback_recommend_products(selected_items, transactions, top_n=5):
    selected_items = normalize_selected_items(selected_items)
    candidate_scores = {}
    candidate_hits = {}
    matched_transactions = 0

    for transaction in transactions:
        normalized_transaction = [normalize_product_name(item) for item in transaction if str(item).strip()]
        transaction_set = set(normalized_transaction)
        overlap_count = len(selected_items.intersection(transaction_set))

        if overlap_count == 0:
            continue
        matched_transactions += 1

        for item in transaction_set:
            if item in selected_items:
                continue

            score = candidate_scores.get(item, 0)
            candidate_scores[item] = score + overlap_count
            candidate_hits[item] = candidate_hits.get(item, 0) + 1

    sorted_candidates = sorted(candidate_scores.items(), key=lambda pair: (-pair[1], pair[0]))
    recommendations = []
    for item, score in sorted_candidates[:top_n]:
        hit_count = candidate_hits.get(item, 0)
        recommendations.append(
            {
                "item": item,
                "confidence": round(hit_count / max(matched_transactions, 1), 3),
                "lift": round(score, 3),
                "algorithms": ["Fallback"],
                "is_fallback": True,
                "tree_probability": None,
            }
        )

    return recommendations
