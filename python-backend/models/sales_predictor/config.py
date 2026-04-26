DEFAULT_ARTIFACT_DIR = "model_artifacts"
DEFAULT_TARGET_CANDIDATES = ("net_amt", "net_amount", "qty")
DATE_COLUMN_CANDIDATES = ("bill_date", "date", "billdate")

PRODUCT_DIMENSIONS = (
    "store",
    "store_id",
    "division",
    "gender",
    "department",
    "sub_dept",
    "style",
    "color",
    "size",
    "size_type",
    "barcode",
    "channel",
)

NUMERIC_AGGREGATIONS = {
    "qty": "sum",
    "net_amt": "sum",
    "mrp": "mean",
    "disc": "mean",
    "disc_pct": "mean",
}

# Size mappingg for converting size categories to numeric values
SIZE_MAPPING = {
    "F": 0,
    "XS": 28,
    "S": 30,
    "S/M": 31,
    "M": 32,
    "M/L": 33,
    "L": 34,
    "L/XL": 35,
    "XL": 36,
    "XL/XXL": 37,
    "XL/2XL": 37,
    "2XL": 38,
    "XXL": 38,
    "3XL": 40,
    "XXXL": 40,
    "XXL/XXXL": 41,
    "2XL/3XL": 41,
    "4XL": 42,
}
