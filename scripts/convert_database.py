import json
from pathlib import Path
from openpyxl import load_workbook

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKBOOK_PATH = PROJECT_ROOT / "DATABASE.xlsx"
OUTPUT_DIR = PROJECT_ROOT

# Map from Excel comlumns  to field ín MongoDB
SHEETS = {
    "LOCATION": ("LOCATION", "LOC_ID", (
        "LOC_ID","LOC_NAME", "LOC_FADDRESS", "LOC_DISTRICT", "LOC_TAG",
        "LOC_PHONE", "LOC_RATING", "LOC_REVIEWS", "LOC_PRICE", "LOC_DESCR",
        "LOC_SITE", "LOC_PHOTO", "LOC_LOGO", "LOC_LINK",
    )),
    "TAG": ("TAG", "TAG_ID", (
        "TAG_ID", "TAG_TYPE", "TAG_NAME", "TAG_CATE",
    )),
    "AGVHOUR": ("AVERAGE_SPENDING_TIME", "TYPE_NAME", (
        "TYPE_NAME", "TYPE_AVGHOUR", "TYPE_DESCR",
    ))
}

NUMBER_FIELDS = {
    "LOC_RATING": float,
    "LOC_REVIEWS": int,
    "LOC_PRICE": int,
}

def read_documents(sheet, id_column, fields):
    rows = iter(sheet.values)
    headers = [
        str(cell). partition("\n")[0].strip() if cell is not None else ""
        for cell in next(rows)
    ]
    if id_column not in headers:
        raise ValueError(f"Sheet {sheet.title} lacks of column {id_column}")

    documents = {}
    for row_number, row in enumerate(rows, start=2):
        cells = dict(zip(headers, row))
        raw_id = cells.get(id_column)
        if raw_id is None or not str(raw_id).strip():
            continue

        document_id = str(raw_id).strip()
        if document_id in documents:
            continue

        document = {"_id": document_id}
        for field in fields:
            if field == id_column and field != "TYPE_NAME":
                continue

            value = cells.get(field)
            if value is None or not str(value).strip():
                continue

            convert = NUMBER_FIELDS.get(field)
            try:
                document[field] = convert(value) if convert else str(value).strip()
            except (TypeError, ValueError, OverflowError) as error:
                raise ValueError(f"Sheet {sheet.title}, line {row_number}, column {field}: "
                                 "value is invalid") from error

        documents[document_id] = document

    return list(documents.values())

def main():
    workbook = load_workbook(WORKBOOK_PATH, read_only=True, data_only=True)
    try:
        datasets = {
            collection: read_documents(workbook[sheet], id_column, fields)
            for sheet, (collection, id_column, fields) in SHEETS.items()
        }
    finally:
        workbook.close()

    for collection, documents in datasets.items():
        path = OUTPUT_DIR / f"{collection}.json"
        path.write_text(
            json.dumps(documents, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        print(f"{path} ({len(documents)} records)")

if __name__ == "__main__":
    main()
