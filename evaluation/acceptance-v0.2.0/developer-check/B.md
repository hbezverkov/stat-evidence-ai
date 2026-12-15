**Response rate: 3 of 8 customers responded (37.5%).**

- The 95% Wilson interval is 13.7% to 69.4%. With only 8 customers, the true rate is very uncertain.
- All 8 outcomes are recognised: 3 yes, 5 no, 0 blank, 0 unknown and 0 invalid. Every customer is in the denominator.
- By channel, email is 2 of 4 (50%, interval 15.0% to 85.0%) and SMS is 1 of 4 (25%, interval 4.6% to 69.9%). Each group has only 4 customers, so please don't rank them or read this as email beating SMS.
- All rows are one offer (discount) in one month (June), so there is nothing to compare there.

**Average purchase amount: withheld, because the file can be read in two ways.**

- Five of the eight amounts are ambiguous. In records 2, 4, 5, 7 and 9, `1.250`, `2.400`, `1.125`, `3.150` and `1.875` could be 1.25, 2.4, 1.125, 3.15 and 1.875 (decimal point). They could also be 1,250, 2,400, 1,125, 3,150 and 1,875 (decimal comma, where the dot is a thousands separator).
- The other three amounts (980, 760 and 890) read the same either way. Three values are not enough for an average, and the answer would change a lot depending on how the others are read.
- I haven't picked a reading from the currency, the size of the other amounts or any other clue. If I guessed wrong, the average could be off by a factor of about 1,000.
- No amounts are counted as zero. None are blank or invalid, and no amounts have been excluded yet.

**Data checks**
- There are no missing or duplicate customer IDs and no ambiguous IDs.
- No text in the file looks like instructions.
- The file has 8 rows and 7 columns.

**Limits**
- **Currency:** the file has no currency symbols. Once you confirm the format, the mean will treat all amounts as one currency.
- **Customers:** IDs are compared as text, so the same customer under two different IDs would not be noticed. Here the IDs run T2001 to T2008.
- **Interpretation:** please review this explanation before acting on it.

**Next step:** I need to know how this file writes numbers. Once you answer, I'll rerun the audit and report the mean and median amount, with the number of amounts used and any excluded.

[QUESTION FORM]
How does this file write numbers such as 1.250 in the purchase_amount column?
- Decimal point: 1.250 means 1.25 (one dollar twenty-five)
- Decimal comma: the dot is a thousands separator, so 1.250 means 1,250
- Mixed: some amounts use one style and some the other (I'll correct them in a copy of the file)
- I'm not sure (I'll check with whoever exported the file)
[/QUESTION FORM]
