# Reconciliation: new.csv vs original orig.xlsx:Pack

Keys: entity, line · values: actual, budget · tolerance ±0.5

**Result: DIFFERENCES FOUND** - match: 3, only in original: 1, value differs: 1

## Totals
| Value | Original | New | Difference |
|---|---:|---:|---:|
| actual | 245,000.00 | 207,500.00 | -37,500.00 |
| budget | 253,000.00 | 205,000.00 | -48,000.00 |

## Largest differences (top 25)
| entity | line | status | actual diff | budget diff |
|---|---|---|---|---|
| uk | salaries | only in original | -50,000.00 | -48,000.00 |
| dach | salaries | value differs | 12,500.00 | 0.00 |

## How to read this
- *only in original*: the automation is missing these rows - an input, mapping or filter gap.
- *only in new*: the original excluded these - an unmentioned manual exclusion or a different scope.
- *value differs*: a manual adjustment, rounding rule, FX or timing difference. Ask the user; if it's a legitimate recurring adjustment it is a process step - add it to the model and the skill.
