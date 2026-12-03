# buscar

The buscar stopping criterion for prioritised screening in systematic reviews
(Callaghan & Müller-Hansen 2020), in JavaScript with no dependencies.
It computes a p-value for the hypothesis h0 that screening has missed its recall target.
Screening can stop once p is below 1 minus the confidence level.

The functions follow the Python package [buscarpy](https://github.com/pik-ecs/buscarpy)
for bias 1 and take the same arguments, with names in camelCase.
The package is not published to npm yet.
The calculator pages in this repository import it through the link `web/buscar`.

## Usage

```js
import { calculateH0, irrelevantRunH0, irrelevantRunThreshold, recallFrontier } from "buscar";

// 1 for a relevant record and 0 for an irrelevant one, in screening order:
// 60 relevant records among the first 400, then 1,000 irrelevant ones.
const labels = [
  ...Array.from({ length: 400 }, (_, i) => (i % 20 < 3 ? 1 : 0)),
  ...Array(1000).fill(0),
];

// 1,400 of 2,000 records screened, with a recall target of 95%.
calculateH0(labels, 2000, 0.95); // 0.0188, below 0.05, so screening can stop

// The test on the run of irrelevant records, from counts:
// 60 relevant records found and 1,017 irrelevant records since the last one.
irrelevantRunH0(2000, 1400, 60, 1017, 0.95); // 0.0188

// The threshold of the corrected run test for 60 relevant records found, at 95% confidence:
// 4 relevant records are missed under h0, and the threshold is 0.0293.
irrelevantRunThreshold(60, 0.95, 0.95); // 0.0293, above 0.0188, so screening can stop

// p for recall targets from 0.99 downwards, until p is below 0.01.
recallFrontier(labels, 2000); // { recallTarget: [0.99, 0.985, ...], p: [...] }
```

## Functions

| Function | buscarpy | Returns |
| --- | --- | --- |
| `calculateH0(labels, N, recallTarget = 0.95, bias = 1)` | `calculate_h0` | p |
| `recallFrontier(labels, N, bias = 1)` | `recall_frontier` | `{ recallTarget, p }` |
| `retrospectiveH0(labels, N, recallTarget = 0.95, bias = 1, batchSize = 1000, confidenceLevel = 0.95)` | `retrospective_h0` | `{ batchSizes, p }` |
| `irrelevantRunH0(N, screened, relevant, run, recallTarget = 0.95)` | none | p |
| `irrelevantRunThreshold(relevant, recallTarget = 0.95, confidenceLevel = 0.95)` | none | threshold for `irrelevantRunH0` |

`labels` is an array or typed array of 0s and 1s, or of booleans, in screening order.
`N` is the number of records to be screened in total, including those not yet screened.

`calculateH0` takes the lowest p over the last 1, 2, … n screened records,
each tested as a sample drawn from itself and the unscreened records.
`irrelevantRunH0` tests only the run of irrelevant records since the last relevant one,
as the buscar web calculator does, so its p is never below that of `calculateH0`.

`irrelevantRunThreshold` gives the threshold of the corrected run test,
which stops when `irrelevantRunH0` is below a, where a = α(1 − a^(1/K)),
α is 1 minus the confidence level and K is the number of relevant records missed under h0.
Each relevant record found starts a new run, and each run is a further chance to stop below the target.
Tested at α, these chances add up over the runs of a screening
when the records ranked last are close to random.
At the threshold a, the chances form a geometric series that sums to at most α,
provided each record screened is at least as likely to be relevant as the records left on average.
The threshold falls as K grows: 0.0476 for K = 1, 0.0233 for K = 6 and 0.0048 for K = 53 at 95% confidence.

A `bias` other than 1 throws a `RangeError`.
buscarpy computes those values with the Wallenius noncentral hypergeometric distribution,
which this package does not implement.

When fewer records remain unscreened than the relevant records h0 says were missed,
h0 is impossible and the functions return p = 0.
buscarpy 0.0.2 returns NaN in that case, and its development version returns 0.

## Tests

`node --test test/buscar.test.mjs` compares the functions with buscarpy 0.0.2
on the values in `test/conformance.json`,
which `mise run conformance` writes from the repository root.

## Reference

Callaghan, M. W. and Müller-Hansen, F. (2020).
Statistical stopping criteria for automated screening in systematic reviews.
*Systematic Reviews* 9, 273.
https://doi.org/10.1186/s13643-020-01521-4
