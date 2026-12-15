"""Read a campaign CSV and refuse files whose structure cannot be trusted."""
import csv
from pathlib import Path

REQUIRED = ('customer_id', 'channel', 'offer_type', 'campaign_month',
            'days_since_last_purchase', 'purchase_amount', 'responded')


def read_campaign(path):
    """Return (column names, rows, customer IDs as written). Cells in rows have no surrounding spaces."""
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        if len(columns) != len(set(columns)) or not set(REQUIRED).issubset(columns):
            raise ValueError('Missing required or duplicate CSV headers')
        records = [check_record(number, record) for number, record in enumerate(reader, 2)]
    rows = [{column: cell.strip() for column, cell in record.items()} for record in records]
    return columns, rows, [record['customer_id'] for record in records]


def check_record(number, record):
    """DictReader marks surplus cells with the key None and absent cells with the value None."""
    if None in record or None in record.values():
        raise ValueError(f'Malformed CSV record at record {number}')
    return record
