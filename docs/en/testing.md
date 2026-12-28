# Testing

This page answers: **how far can Divo's numbers be trusted?** Every version must pass more than 1,600 automatic tests in the `tests` folder of this repository. The comparisons below matter most.

## Compared with other programs

The same formulas were written twice: once in Divo and once in a comparison program that deliberately uses none of Divo's modules. Both receive the same random problems, and their results are compared year by year.

| What is tested | Compared with | Problems | Tolerance |
|---|---|---|---|
| Core formulas | `tests/manual_acuan.py`, written directly from the manual and solved through `scipy` | 40 random projects, each in two ways | Cost 0.01%, emissions 0.1% |
| Asset life and cost details | `tests/manual_aset.py` | 400 random projects | $10^{-6}$ relative |
| Energy supply, RECs, Scope 2 | `tests/manual_pasokan.py` | 400 random projects | $10^{-6}$ relative |
| Equipment balance in PFDs | `tests/manual_pfd.py` | 600 random drawings | $10^{-6}$ relative |
| Time-series functions | `numpy` | 300 random series | $10^{-9}$ relative |
| Operators and arithmetic functions | Python | 2,000 random formulas | $10^{-9}$ relative |

If a problem has no answer, both must fail in the same first year.

One limit of this comparison should be known: `scipy` also uses HiGHS, though with the interior-point method. What is truly separate is the formulas and the structure of the model, not the solver library.

## Hand calculations

Every equation is also tested with small examples calculated by hand. The calculation is written next to the test, in `tests/test_v01_hitungan_tangan.py` and other files, so anyone can check it.

## Other tests

| Test | What it makes sure of |
|---|---|
| Greenhouse gases | CO2e matches hand calculations, GWP values match the GHG Protocol table, and without CO2e the results do not change |
| Sensitivity | Test results match recalculating a project with each number changed one at a time |
| Finance | Cash flows are checked against a separate calculation from the result tables; the formulas in the Excel export are recalculated and must match Divo |
| Two modes | An optimization result copied into accounting gives the same energy, emissions, and cost |
| Compatibility | Without new features, the problem sent to the solver is exactly that of v1.0 |
| Units | The cement and steel examples give the same result in any unit |
| Reference results | Example results do not change without a recorded reason |
| Files | Saving, opening, importing, exporting, and damaged files |
| Guide | Every formula example in the documentation is recalculated |
| Language | Every text has an English counterpart, and the numbers are the same in both languages |
| Screens | Click tests in Microsoft Edge in two languages and two window widths, plus random clicking |

## Running them yourself

```powershell
python -m pip install -e ".[test,excel]"
```

```powershell
python -m pytest
```

The full set takes several minutes. For the comparisons only:

```powershell
python -m pytest tests/test_v02_v05.py tests/test_v11_aset.py tests/test_v11_pasokan.py
```

## What has not been tested

- Divo has not been compared with results of the original program behind the reference manual. The comparison program was written from the manual, not from the original program.
- Divo has not been reviewed by outside parties.
- The installer has been tested on Windows 11 only.

If you find a number you doubt, please [report it](https://github.com/kyman-code/divo/issues) with the steps to reproduce it.
