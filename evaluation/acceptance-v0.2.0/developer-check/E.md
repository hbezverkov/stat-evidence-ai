**Response rate: 2 of 7 responded, 28.6% (95% Wilson interval 8.2% to 64.1%).** All 7 rows have a clear yes or no. None are unknown or invalid. The interval is wide because there are only 7 customers.

| Group | Yes / known | Rate | 95% interval |
|---|---|---|---|
| email | 1 / 4 | 25.0% | 4.6% to 69.9% |
| sms | 1 / 3 | 33.3% | 6.1% to 79.2% |

Every group has fewer than 30 outcomes, so the rates are very uncertain. Don't read email against sms as a difference. The file has one offer type (bundle) and one month (September), so there is nothing to compare there.

**Average purchase amount: withheld.** Six of the seven amounts, such as `4.200` and `3.650`, can be read two ways. With a decimal point, 4.200 is 4.2. With a decimal comma, it is 4200. The seventh, `950` in record 8, has no decimal mark. I won't pick a reading from the size of the other amounts, so I have not calculated a mean or median.

**Other checks:**
- Customer IDs: no missing or duplicate IDs. IDs are compared as text, so different IDs (such as `V30-1` and `V301`) could still be the same customer. The calculator can't detect that.
- The audit found no text in the file that looks like instructions.
- When I do report an average, it will assume all amounts are in one currency. The file has no currency symbols, so I can't confirm that.

**Next step:** please tell me how this file writes numbers, and I'll rerun and give you the mean and median with `n`. Please also review my wording before you act on these numbers.

[QUESTION FORM]
How does this file write decimal numbers in purchase_amount?
- Decimal point (4.200 means 4.2)
- Decimal comma (4.200 means 4200)
- Not sure
[/QUESTION FORM]
