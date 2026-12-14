"""Read a campaign CSV and refuse files whose structure cannot be trusted."""
import csv
from pathlib import Path

REQUIRED = ('customer_id', 'channel', 'offer_type', 'campaign_month',
            'days_since_last_purchase', 'purchase_amount', 'responded')


def read_campaign(path):
    """Return (column names, rows), with surrounding spaces removed from every cell."""
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        if len(columns) != len(set(columns)) or not set(REQUIRED).issubset(columns):
            raise ValueError('Missing required or duplicate CSV headers')
        return columns, [strip_cells(number, record) for number, record in enumerate(reader, 2)]


def strip_cells(number, record):
    """DictReader marks surplus cells with the key None and absent cells with the value None."""
    if None in record or None in record.values():
        raise ValueError(f'Malformed CSV record at record {number}')
    return {column: cell.strip() for column, cell in record.items()}
