from utils.data_loader import MySQLError, init_full_database, sync_csv_to_mysql


def main():
    try:
        init_full_database()
        result = sync_csv_to_mysql()
        print(
            "Sync complete:",
            f"{result['num_transactions']} transactions,",
            f"{result['num_rows']} rows inserted into MySQL.",
        )
    except MySQLError as exc:
        print(f"MySQL error: {exc}")


if __name__ == "__main__":
    main()
