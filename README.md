# OptiCheck

Can a program reproduce the answer in a paper and still solve the wrong problem?

This small Python example checks whether a bandwidth constraint in a paper and one written in Python allow the same plans. It then finds how little a request's value must change before the discrepancy affects a decision or the best score.

## Run the example

Use Python 3.10 or later. The prototype uses only the standard library. No Gurobi installation, API key or network connection is needed.

```bash
python3 OptiCheck_Demo.py
```

A link can carry 100 Gbit/s. Requests A, B and C require 40, 50 and 60 Gbit/s respectively. Their values are 4, 5 and 3. The Python constraint accidentally counts C as 50 Gbit/s. Both models select A and B for a score of 9, so a test that checks the score passes.

Try changing the value of C while holding all bandwidths fixed.

| Value of C | Best plans on paper | Best plans in code | What changes |
| --- | --- | --- | --- |
| 3 | A+B (9) | A+B (9) | The error is hidden. |
| 4 | A+B (9) | A+B or B+C (9) | B+C can tie even though it requires 110 Gbit/s. |
| 5 | A+B or A+C (9) | B+C (10) | The best scores now differ. |

The first threshold matters if a researcher uses the selected plan. The second matters even if they report only the score.

## Check the fix and replay the result

```bash
python3 OptiCheck_Demo.py --repair
python3 OptiCheck_Demo.py --replay example.json
python3 -m unittest -v test_opticheck
```

The repair restores the 60 Gbit/s coefficient. Replay recomputes the saved example and checks it against the recorded results. To save another copy, run `python3 OptiCheck_Demo.py --json my_case.json` with an unused filename.

## Reproduce the pilot

```bash
python3 OptiCheck_Demo.py --grid
```

The grid combines 16 link capacities from 0 to 150 Gbit/s in steps of 10 with all six permutations of the three values. Each row below uses the same 96 inputs.

| Constraint | Same feasible plans | Different plans, same best score | Different best scores |
| --- | ---: | ---: | ---: |
| Incorrect coefficient | 72 | 11 | 13 |
| Corrected coefficient | 96 | 0 | 0 |
| Corrected, reordered and rescaled | 96 | 0 | 0 |

For the 11 hidden cases, the search changes one value at a time, trying integers from 1 to 8. In six cases, the smallest change that lets an invalid plan tie is one point, and the best scores differ after two points. For the other five cases, those distances are two and three points.

These counts describe one deliberately introduced error. They do not estimate how often AI assistants make mistakes.

## Scope

This prototype recognizes one indexed LaTeX sum and one explicit Python constraint for three binary decisions. It checks all eight subsets without executing the supplied Python text. The values and bandwidths are defined in the example. General LaTeX parsing and export from live Gurobi models are outside this prototype.

The code was developed with AI assistance. The tests include an independent table of bandwidths and checks of both thresholds.

## License

[MIT](LICENSE)
