import json
from getpass import getpass
from pathlib import Path
from urllib.parse import urlsplit

from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError, PyMongoError

INPUT_DIR = Path(__file__).resolve().parents[1]
DATABASE_NAME = "AppData"

REQUIRED_FIELDS = {
    "LOCATION": {"LOC_NAME", "LOC_FADDRESS", "LOC_DISTRICT", "LOC_TAG", "LOC_PRICE"},
    "TAG": {"TAG_TYPE", "TAG_NAME", "TAG_CATE"},
    "AVERAGE_SPENDING_TIME": {"TYPE_NAME", "TYPE_AVGHOUR", "TYPE_DESCR"},
}

def load_documents(collection, required_fields):
    path = INPUT_DIR / f"{collection}.json"
    documents = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(documents, list) or not documents:
        raise ValueError(f"{path.name} must contain JSON array which has data")

    seen_ids = set()
    for row_number, document in enumerate(documents, start=1):
        key = document.get("_id") if isinstance(document, dict) else None
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"{path.name}, record {row_number}: lack of valid _id")
        if key in seen_ids:
            raise ValueError(f"{path.name}, record {row_number}: same _id")

        missing = sorted(required_fields - document.keys())
        if missing:
            raise ValueError(f"{path.name}, record {row_number}: lack {', '.join(missing)}")
        seen_ids.add(key)

    return documents

def import_collection(collection, documents):
    operations = [
        UpdateOne(
            {"_id": document["_id"]},
            {"$set": {key: value for key, value in document.items() if key != "_id"}},
            upsert=True,
        )
        for document in documents
    ]
    return collection.bulk_write(operations, ordered=True)

def main():
    try:
        datasets = {
            name: load_documents(name, fields)
            for name, fields in REQUIRED_FIELDS.items()
        }
    except (OSError, ValueError) as error:
        raise SystemExit(f"Cannot read imported data: {error}") from None

    uri = getpass("Paste URI Atlas of destination cluster and Press 'Enter': ").strip()
    try:
        target = urlsplit(uri)
        host = target.hostname
    except ValueError:
        raise SystemExit("URI MongoDB is invalid") from None

    if target.scheme != "mongodb+srv" or not host:
        raise SystemExit("Please use URI mongodb+srv of destination Atlas cluster")

    print(f"Destination cluster: {host}")
    print(f"Destination database: {DATABASE_NAME}")
    for name, documents in datasets.items():
        print(f"{name}: {len(documents)} records")

    if input(f"Type '{DATABASE_NAME}' to validate: ").strip() != DATABASE_NAME:
        print("Cancel import")
        return

    stage = "connect"
    try:
        with MongoClient(uri, serverSelectionTimeoutMS=10_000) as client:
            client.admin.command("ping")
            database = client[DATABASE_NAME]

            for name, documents in datasets.items():
                stage = f"import {DATABASE_NAME}.{name}"
                result = import_collection(database[name], documents)
                print(
                    f"{name}: add {result.upserted_count}, "
                    f"update {result.modified_count}, "
                    f"preverse {result.matched_count - result.modified_count}"
                )
    except BulkWriteError as error:
        details = error.details or {}
        errors = details.get("writeErrors", []) + details.get("writeConcernErrors", [])
        codes = ", ".join(str(item.get("code")) for item in errors)
        raise SystemExit(
            f"There is an error in stage {stage}. MongoDB returned code: {codes or 'None'}"
            "A part of data could be written"
        ) from None
    except PyMongoError as error:
        raise SystemExit(
            f"There is an error in stage {stage}: {type(error).__name__}"
            "Check URI, IP Access List and write permission in AppData"
        ) from None

if __name__ == "__main__":
    main()