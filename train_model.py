from pprint import pprint

from config import DATA_SOURCE
from utils.data_loader import MySQLError
from utils.model_service import (
    get_data_source,
    load_transactions_from_source,
    save_training_result,
    train_market_basket_model,
)


def train_with_source(source):
    transactions = load_transactions_from_source(source)
    if not transactions:
        raise ValueError(f"{source.upper()} source has no transactions.")
    training_result = train_market_basket_model(transactions, source)
    return transactions, training_result


def main():
    source = get_data_source()

    try:
        transactions, training_result = train_with_source(source)
        active_source = source
    except (MySQLError, ValueError) as exc:
        if source != "mysql":
            raise

        print(f"MySQL training failed: {exc}")
        print("Falling back to CSV source for training.")
        transactions, training_result = train_with_source("csv")
        active_source = "csv"

    print(f"Data source: {active_source}")
    print(f"Transactions: {len(transactions)}")
    print(f"Products: {training_result['metadata']['num_items']}")
    print(f"Frequent itemsets: {training_result['metadata']['num_frequent_itemsets']}")
    print(f"Apriori rules: {training_result['metadata']['num_apriori_rules']}")
    print(f"FP-Growth rules: {training_result['metadata']['num_fp_growth_rules']}")
    print(f"K-Means clusters: {training_result['metadata']['kmeans_clusters']}")
    print(f"Decision Tree targets: {len(training_result['metadata']['decision_tree_targets'])}")

    if training_result["metadata"]["sample_rules"]:
        print("Sample rules:")
        pprint(training_result["metadata"]["sample_rules"])
    else:
        print("Sample rules: []")

    if active_source != source:
        print(
            "Artifacts were not overwritten because config is still set to "
            f"'{DATA_SOURCE}'. Switch DATA_SOURCE to 'csv' if you want to save CSV-trained artifacts."
        )
        return

    save_training_result(training_result)
    print("Model artifacts saved successfully.")


if __name__ == "__main__":
    main()
