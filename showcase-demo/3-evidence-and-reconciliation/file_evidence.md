# File evidence

What the user's files show about how the process really runs. Reconcile every signal with the narrated steps: confirm steps, correct times/volumes, and ask about anything unexplained.

## Process signals (reconcile these with the map)
- **APAC_pack_Oct.pptx**: 3 slide(s) have pictures but no native charts/tables - charts/tables are probably pasted as images (manual copy-paste each cycle).
- **APAC_pack_Oct.pptx**: About 42 numbers typed in slide text - commentary numbers must tie to the data (an automated check is valuable).
- **BU_DACH_adjustments.csv**: 1 duplicate row(s) - is de-duplication a manual step?
- **BU_DACH_adjustments.csv**: Negative numbers in brackets e.g. (1,234) - text-formatted numbers need cleaning before use.
- **BvA_master_Oct.xlsx**: 'GL_dump': 1,501 rows of pasted values, no formulas - a data dump/extract pasted in each cycle.
- **BvA_master_Oct.xlsx**: 'Calc': 40 lookup formulas into 'GL_dump', 'Mapping', 'Budget' - a mapping/matching step exists (is the mapping table maintained, and by whom?).
- **BvA_master_Oct.xlsx**: 'Calc': 77 SUMIFS/COUNTIFS-type formulas - aggregation/reporting logic (rules a script could reproduce).
- **BvA_master_Oct.xlsx**: 'Calc': 1 formulas reference other files/paths.
- **BvA_master_Oct.xlsx**: 'Calc' column C: 2 typed-in number(s) among 38 formulas (e.g. C9, C17) - manual overrides/adjustments; who makes them and why?
- **BvA_master_Oct.xlsx**: Sheet 'Old_map_2024' is hidden - legacy logic or a step nobody mentioned?
- **BvA_master_Oct.xlsx**: Sheet 'GL_dump' is input/reference data used by 194 formulas elsewhere (mapping, rates or raw data tab).
- **BvA_master_Oct.xlsx**: Sheet 'Mapping' is input/reference data used by 40 formulas elsewhere (mapping, rates or raw data tab).
- **RE_ India reforecast.eml**: Numbers typed in the email body with no attachment - data arrives unstructured (AI extraction + total check, or a standard template).

## File inventory
| File | Type | Size | Summary |
|---|---|---|---|
| APAC_pack_Oct.pptx | powerpoint | 30 KB | 3 slides |
| BU_DACH_adjustments.csv | csv | 127 B | 3 rows × 4 cols |
| BvA_master_Oct.xlsx | excel | 46 KB | 4 sheets (1 hidden), 198 formulas |
| RE_ India reforecast.eml | email | 260 B | "RE: India reforecast" · 0 attachment(s) |

### BvA_master_Oct.xlsx
- **GL_dump** (visible; 1501×5; 0 formulas)
  - columns: Company, Cost Center, Account, Period, Amount
- **Mapping** (visible; 6×2; 0 formulas)
  - columns: Account, P&L line
- **Calc** (visible; 41×5; 198 formulas; uses SUMIFS×77, VLOOKUP×40; reads from GL_dump, Mapping, Budget)
  - columns: Account, P&L line, Actual, Budget, Variance
- **Old_map_2024** (hidden; 2×2; 0 formulas)
  - columns: Account, Line

### APAC_pack_Oct.pptx
- 1. APAC BvA October - charts 0, tables 0, pictures 1
- 2. Revenue vs budget - charts 0, tables 0, pictures 1
- 3. Opex by line - charts 0, tables 0, pictures 1

### BU_DACH_adjustments.csv
- columns: Entity, Account, Adjustment, Reason
- numeric: Account, Adjustment · dates: —
