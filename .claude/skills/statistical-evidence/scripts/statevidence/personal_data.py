"""Point out values and column names that may be personal data. These are hints, not a classification.

The patterns miss personal data written in other ways, and they match some values that are not
personal, such as a 16-digit order number that passes the card check.
"""
import re

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}', re.ASCII)
PHONE = re.compile(r'(?<![\w+])\+\d[\d ()./-]{6,18}\d(?!\d)|(?<!\d)\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)', re.ASCII)
US_SSN = re.compile(r'(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)', re.ASCII)
CARD = re.compile(r'(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)', re.ASCII)
# Column names, with letter case, spaces and punctuation removed.
PERSONAL_COLUMN_NAMES = frozenset({
    'name', 'firstname', 'lastname', 'fullname', 'surname', 'givenname', 'familyname', 'customername',
    'contactname', 'email', 'emailaddress', 'phone', 'phonenumber', 'mobile', 'telephone', 'ssn',
    'socialsecuritynumber', 'passport', 'passportnumber', 'address', 'streetaddress', 'zip', 'zipcode',
    'postcode', 'postalcode', 'dateofbirth', 'dob', 'birthdate', 'iban', 'creditcard', 'cardnumber',
    'ipaddress', 'nationalid', 'taxid'})


def personal_data_kinds(text):
    kinds = []
    if '@' in text and EMAIL.search(text):
        kinds.append('email')
    if len(text) >= 10:
        kinds += [kind for kind, found in (('phone', PHONE.search(text)), ('us_ssn_like', US_SSN.search(text)),
                                           ('payment_card_like', has_card_number(text))) if found]
    return kinds


def has_card_number(text):
    return any(passes_luhn_check(re.sub(r'\D', '', match.group())) for match in CARD.finditer(text))


def passes_luhn_check(digits):
    """The Luhn check digit, which payment card numbers end with."""
    total = 0
    for position, digit in enumerate(reversed(digits)):
        value = int(digit) * (2 if position % 2 else 1)
        total += value - 9 if value > 9 else value
    return total % 10 == 0


def column_name_suggests_personal_data(name):
    return re.sub(r'[^a-z0-9]', '', name.casefold()) in PERSONAL_COLUMN_NAMES
