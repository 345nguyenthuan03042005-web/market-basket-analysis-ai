from utils.text_utils import normalize_product_name


def recommend_products(selected_items, rules, top_n=5):
    selected_items = {normalize_product_name(item) for item in selected_items if str(item).strip()}
    recommendations = []

    for _, row in rules.iterrows():
        antecedents = set(row["antecedents"])
        consequents = set(row["consequents"])

        if antecedents.issubset(selected_items):
            for item in consequents:
                if item not in selected_items:
                    recommendations.append(
                        {
                            "item": item,
                            "confidence": round(row["confidence"], 3),
                            "lift": round(row["lift"], 3),
                        }
                    )

    # Keep the strongest rule for each item instead of the first one encountered.
    unique = {}
    for rec in recommendations:
        current = unique.get(rec["item"])
        if current is None or (rec["confidence"], rec["lift"]) > (current["confidence"], current["lift"]):
            unique[rec["item"]] = rec

    # Prioritize confidence first, then use lift as a tie-breaker.
    sorted_recs = sorted(
        unique.values(),
        key=lambda rec: (rec["confidence"], rec["lift"]),
        reverse=True,
    )

    return sorted_recs[:top_n]


def fallback_recommend_products(selected_items, transactions, top_n=5):
    selected_items = {normalize_product_name(item) for item in selected_items if str(item).strip()}
    candidate_scores = {}

    for transaction in transactions:
        normalized_transaction = [normalize_product_name(item) for item in transaction if str(item).strip()]
        transaction_set = set(normalized_transaction)
        overlap_count = len(selected_items.intersection(transaction_set))

        if overlap_count == 0:
            continue

        for item in transaction_set:
            if item in selected_items:
                continue

            score = candidate_scores.get(item, 0)
            candidate_scores[item] = score + overlap_count

    sorted_candidates = sorted(candidate_scores.items(), key=lambda pair: (-pair[1], pair[0]))
    recommendations = []
    for item, score in sorted_candidates[:top_n]:
        recommendations.append(
            {
                "item": item,
                "confidence": round(score / max(len(selected_items), 1), 3),
                "lift": round(score, 3),
                "is_fallback": True,
            }
        )

    return recommendations
