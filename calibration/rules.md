# Candidate corrections to the buscar criterion

The stopping simulations page can simulate reviews stopped by buscar, by the earlier web calculator's run test,
or by one of seven candidate corrections for rankings whose last records are close to random.
The rules are implemented in `web/plan/rules.mjs`.
`scripts/compare_rules.mjs` compares them on simulated reviews, and `mise run rules` writes the results to `calibration/rules_*.csv`.
The tables below summarise those files.

A review counts as stopped below the target when its recall at the stop is below the target recall.
The share of such reviews should stay at or below 1 − the confidence level.
With 1,000 reviews per scenario the share has a standard error of about 0.7 points near 5%,
with 500 reviews about 1 point, and with 300 reviews near 10% about 1.7 points.

## The rules

The trigger rules fix their start at the first test where buscar's p falls below θ, which is 0.5 unless the key says otherwise (`trigger@0.2` means θ = 0.2).
The grid rules use m window starts evenly spaced from the first record, 20 unless the key says otherwise (`grid@10` means m = 10).
α is 1 − the confidence level.

| Key | Selector label | Stops when | Its error rate rests on |
|---|---|---|---|
| `buscar` | buscar: all windows | the lowest p over the windows of the latest records is below α | the end of the ranking being clearly better than random |
| `run` | Irrelevant run | the run of irrelevant records since the last relevant one has p below α | as buscar |
| `geometric` | Irrelevant run, level split by distance from the target | the run has p below a, where a = α(1 − a^(1/K)) and K is the number of relevant records missing under the null hypothesis | each record being at least as likely to be relevant as the records left on average; nothing else, since the runs' chances of a false stop form a geometric series that sums to at most α |
| `grid` | Fixed window starts, Bonferroni | the window from any of the m starts has p below α / m | repeated tests of one growing window behaving close to one test |
| `trigger` | Trigger, then the window from the trigger | the window from the trigger has p below α | the order after the trigger being no worse than random, and repeated tests as for `grid` |
| `spent` | Trigger, then irrelevant runs with the level split | the k-th run after the trigger has p below α / (k(k + 1)) | the order after the trigger being no worse than random; p only falls within a run, so each run is one test |
| `switch` | Trigger, then random sampling | as `trigger`, with the records after the trigger screened in random order | repeated tests as for `grid` |
| `egrid` | Fixed window starts, averaged e-values | the average of the m e-values reaches 1 / α | Ville's inequality, with each record at least as likely to be relevant as the records left on average |
| `etrigger` | Trigger, then e-values from each run | the e-values of the windows from the trigger and from each relevant record after it, weighted 1 / (k(k + 1)), sum to 1 / α | as `egrid` |

The e-value of a window is a mixture of bets that the relevant records still missing are 0, 0.5 or 0.75 times those missing under the least favourable null,
with weights 0.5, 0.25 and 0.25, divided by the largest probability of the window under any number of relevant records that puts recall below the target.

## Random orders

1,000 reviews per row, 5% of records relevant (R50 means 50 relevant records among 1,000), 95% target and confidence unless the row says 90/90.
"every" tests after every record, "N/500" after every N/500 records.
Share stopped below the target, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random R50 every | 12.6 | 7.6 | 5.1 | 0.5 | 1.0 | 5.0 | 2.4 | 0.7 | 0.7 | 4.7 | 2.6 | 0.1 | 0.5 | 0.5 |
| random R50 N/500 | 11.8 | 7.5 | 4.6 | 0.4 | 0.7 | 4.2 | 1.9 | 0.6 | 0.4 | 4.0 | 2.2 | 0.0 | 0.4 | 0.3 |
| random R100 every | 7.9 | 5.4 | 2.4 | 0.0 | 0.0 | 1.9 | 1.4 | 0.1 | 0.0 | 2.2 | 1.1 | 0.0 | 0.0 | 0.2 |
| random R100 N/500 | 8.1 | 5.2 | 2.5 | 0.1 | 0.2 | 1.6 | 1.0 | 0.1 | 0.2 | 0.8 | 0.5 | 0.0 | 0.2 | 0.1 |
| random R200 every | 16.7 | 13.2 | 3.4 | 0.3 | 0.3 | 2.4 | 2.8 | 0.7 | 0.1 | 2.8 | 2.5 | 0.1 | 0.2 | 0.2 |
| random R200 N/500 | 13.0 | 9.1 | 1.2 | 0.1 | 0.3 | 1.9 | 1.6 | 0.6 | 0.0 | 1.7 | 1.7 | 0.0 | 0.0 | 0.1 |
| random R500 every | 35.1 | 29.3 | 4.1 | 0.5 | 0.5 | 3.3 | 4.5 | 1.5 | 0.0 | 2.9 | 4.2 | 0.0 | 0.0 | 0.0 |
| random R500 N/500 | 25.6 | 19.7 | 1.7 | 0.6 | 0.8 | 2.2 | 2.6 | 1.0 | 0.0 | 2.4 | 4.1 | 0.0 | 0.0 | 0.2 |
| random R1000 every | 53.8 | 47.1 | 4.0 | 0.4 | 0.4 | 4.0 | 5.7 | 4.2 | 0.0 | 3.5 | 4.1 | 0.1 | 0.0 | 0.4 |
| random R1000 N/500 | 38.8 | 27.6 | 1.7 | 0.6 | 1.0 | 2.9 | 4.0 | 1.7 | 0.0 | 2.2 | 4.8 | 0.0 | 0.0 | 0.5 |
| random R100 90/90 every | 32.5 | 27.8 | 5.0 | 1.0 | 1.2 | 5.5 | 4.5 | 1.5 | 0.0 | 6.7 | 5.9 | 0.1 | 0.0 | 0.7 |
| random R500 90/90 every | 86.0 | 83.2 | 7.5 | 2.2 | 2.9 | 7.7 | 12.5 | 8.9 | 0.0 | 8.5 | 11.2 | 0.1 | 0.0 | 0.7 |

## Binormal rankings with σ = 1

500 reviews per row, 5% of records relevant, a test after every N/500 records, 95% target and confidence.
Share stopped below the target, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sigma1 auc0.6 R100 | 2.8 | 2.2 | 0.8 | 0.2 | 0.2 | 0.8 | 0.2 | 0.2 | 0.2 | 1.0 | 0.6 | 0.0 | 0.2 | 0.2 |
| sigma1 auc0.7 R100 | 0.8 | 0.8 | 0.4 | 0.0 | 0.0 | 0.4 | 0.2 | 0.0 | 0.0 | 1.6 | 0.6 | 0.0 | 0.0 | 0.0 |
| sigma1 auc0.8 R100 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.8 | 0.2 | 0.0 | 0.0 | 0.0 |
| sigma1 auc0.6 R500 | 12.6 | 10.0 | 0.6 | 0.2 | 0.2 | 0.0 | 0.8 | 0.2 | 0.0 | 4.0 | 2.8 | 0.2 | 0.0 | 0.2 |
| sigma1 auc0.7 R500 | 5.4 | 4.8 | 0.8 | 0.0 | 0.0 | 0.2 | 0.2 | 0.2 | 0.0 | 2.6 | 3.4 | 0.0 | 0.0 | 0.0 |
| sigma1 auc0.8 R500 | 0.8 | 0.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 4.2 | 1.6 | 0.0 | 0.0 | 0.0 |
| sigma1 auc0.6 R1000 | 23.2 | 20.2 | 1.8 | 0.0 | 0.2 | 0.0 | 1.0 | 0.2 | 0.0 | 3.6 | 4.2 | 0.0 | 0.0 | 0.0 |
| sigma1 auc0.7 R1000 | 6.0 | 5.6 | 0.2 | 0.0 | 0.0 | 0.0 | 0.2 | 0.0 | 0.0 | 4.0 | 5.0 | 0.0 | 0.0 | 0.0 |
| sigma1 auc0.8 R1000 | 1.8 | 1.6 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 4.8 | 2.0 | 0.0 | 0.0 | 0.0 |

Median share of records saved, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sigma1 auc0.6 R100 | 4.8 | 3.8 | 2.8 | 2.0 | 2.2 | 3.4 | 3.0 | 2.2 | 0.8 | 3.6 | 3.2 | 1.0 | 1.2 | 1.6 |
| sigma1 auc0.7 R100 | 7.6 | 6.6 | 4.8 | 3.4 | 3.8 | 5.4 | 5.0 | 3.8 | 1.6 | 5.8 | 5.4 | 1.8 | 2.2 | 2.8 |
| sigma1 auc0.8 R100 | 12.4 | 11.2 | 8.8 | 5.6 | 6.2 | 8.8 | 8.6 | 6.6 | 4.0 | 10.4 | 9.4 | 3.6 | 4.4 | 4.8 |
| sigma1 auc0.6 R500 | 6.8 | 6.0 | 3.6 | 4.2 | 4.4 | 5.0 | 5.2 | 4.6 | 1.2 | 5.4 | 5.6 | 2.8 | 2.6 | 3.2 |
| sigma1 auc0.7 R500 | 11.4 | 10.8 | 7.0 | 7.0 | 7.2 | 7.8 | 8.4 | 7.8 | 2.4 | 8.6 | 9.6 | 5.2 | 4.6 | 6.0 |
| sigma1 auc0.8 R500 | 18.8 | 17.8 | 12.2 | 12.2 | 12.6 | 12.6 | 14.4 | 13.4 | 5.8 | 14.8 | 17.4 | 9.6 | 8.4 | 10.6 |
| sigma1 auc0.6 R1000 | 7.8 | 7.4 | 4.0 | 5.2 | 5.2 | 5.6 | 5.8 | 5.4 | 1.2 | 6.0 | 6.4 | 3.6 | 3.4 | 4.0 |
| sigma1 auc0.7 R1000 | 12.6 | 12.2 | 7.4 | 8.4 | 8.4 | 8.6 | 9.4 | 9.2 | 3.0 | 9.6 | 11.0 | 6.6 | 6.0 | 7.0 |
| sigma1 auc0.8 R1000 | 21.0 | 20.2 | 13.4 | 14.2 | 14.4 | 13.2 | 15.8 | 15.6 | 6.6 | 16.2 | 20.2 | 12.0 | 10.6 | 12.2 |

## Hard-to-find records

The page's 90/90 scenario: 10,000 records, 691 relevant, a random sample of 500, a test every 20 records, main ranking at AUC 0.925 and σ 0.55,
with a share of the relevant records ranked by a second curve at the AUC given. 300 reviews per row, 10% allowed.
Share stopped below the target, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hard 10% auc0.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 7.3 | 0.3 | 0.0 | 0.0 | 0.0 |
| hard 20% auc0.5 | 58.7 | 55.7 | 2.0 | 1.0 | 1.0 | 0.3 | 7.0 | 3.7 | 0.0 | 12.7 | 16.7 | 0.0 | 0.0 | 0.3 |
| hard 20% auc0.6 | 9.7 | 9.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 15.3 | 9.0 | 0.0 | 0.0 | 0.0 |
| hard 10% auc0.3 | 8.3 | 7.3 | 0.0 | 0.0 | 0.0 | 0.7 | 0.7 | 0.0 | 0.0 | 20.3 | 4.7 | 0.0 | 0.0 | 0.0 |

Median share of records saved, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hard 10% auc0.5 | 53.6 | 53.0 | 40.4 | 40.0 | 40.6 | 38.8 | 44.4 | 43.6 | 22.8 | 49.6 | 51.2 | 36.2 | 33.8 | 37.8 |
| hard 20% auc0.5 | 47.4 | 47.0 | 26.4 | 29.2 | 29.8 | 30.0 | 33.2 | 33.0 | 9.8 | 32.6 | 35.4 | 25.2 | 23.0 | 25.2 |
| hard 20% auc0.6 | 47.6 | 47.2 | 31.0 | 31.8 | 32.4 | 31.2 | 35.2 | 34.8 | 14.6 | 38.2 | 42.4 | 27.8 | 25.2 | 28.0 |
| hard 10% auc0.3 | 55.0 | 54.4 | 43.0 | 43.0 | 43.4 | 40.8 | 47.4 | 46.4 | 22.0 | 44.2 | 47.4 | 38.2 | 36.4 | 40.6 |

## The rankings of Repke et al. (2026)

The 219 rankings fitted in `calibration/fits.csv`, each simulated 20 times with its number of records, relevant records and random sample,
a test after every N/500 records, 95% target and confidence, and each dataset weighted equally.
The last column gives the weighted share of rankings whose median records saved fall more than 10 points below buscar's.

| Rule | Stopped below 95% | Records saved (mean of medians) | Change from buscar | 5th percentile of recall | Rankings losing over 10 points |
|---|---|---|---|---|---|
| buscar | 0.13% | 22.6% | +0.0 | 98.8% | 0% |
| run | 0.13% | 22.2% | -0.5 | 98.8% | 0% |
| geometric | 0.00% | 18.7% | -3.9 | 99.1% | 3% |
| grid | 0.00% | 12.7% | -9.9 | 99.5% | 45% |
| grid@10 | 0.00% | 13.5% | -9.1 | 99.5% | 37% |
| trigger | 0.00% | 18.0% | -4.6 | 99.2% | 4% |
| trigger@0.2 | 0.00% | 16.8% | -5.8 | 99.3% | 8% |
| trigger@0.05 | 0.00% | 13.6% | -9.0 | 99.5% | 38% |
| spent | 0.00% | 13.9% | -8.7 | 99.5% | 35% |
| switch | 1.00% | 21.0% | -1.6 | 97.8% | 0% |
| switch@0.2 | 0.10% | 18.0% | -4.6 | 98.8% | 6% |
| egrid | 0.00% | 11.7% | -10.9 | 99.6% | 58% |
| etrigger | 0.00% | 13.1% | -9.6 | 99.5% | 48% |
| etrigger@0.2 | 0.00% | 12.9% | -9.7 | 99.5% | 46% |

## Page scenarios

500 reviews per row. "page default" is the page's default input; "page sigma1 auc0.6" is the page's 90/90 scenario at σ = 1 and AUC 0.6.
Median share of records saved, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| page default | 35.4 | 35.4 | 30.8 | 20.2 | 20.6 | 30.0 | 26.8 | 21.2 | 26.6 | 33.6 | 27.6 | 20.6 | 24.0 | 21.6 |
| page sigma1 auc0.6 | 18.4 | 18.2 | 8.4 | 10.2 | 10.4 | 11.2 | 11.6 | 11.0 | 3.2 | 11.8 | 12.8 | 8.2 | 7.4 | 8.2 |
| median sigma 0.64 auc0.9 R500 | 39.4 | 38.6 | 32.4 | 29.8 | 30.4 | 30.4 | 34.4 | 32.8 | 26.6 | 42.4 | 39.2 | 27.4 | 26.6 | 29.6 |

Share stopped below the target, in percent:

| Scenario | buscar | run | geometric | grid | grid@10 | trigger | trigger@0.2 | trigger@0.05 | spent | switch | switch@0.2 | egrid | etrigger | etrigger@0.2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| page default | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| page sigma1 auc0.6 | 60.8 | 57.6 | 1.6 | 0.0 | 0.2 | 0.0 | 2.0 | 1.8 | 0.0 | 11.2 | 13.0 | 0.0 | 0.0 | 0.2 |
| median sigma 0.64 auc0.9 R500 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.2 | 0.0 | 0.0 | 0.0 | 0.0 |

## Findings

buscar and the run test exceed their level on random orders at every size tested.
At 95/95 they stop below the target in up to 54% and 47% of reviews, and at 90/90 with 500 relevant records in 86% and 83%.
On the Repke et al. rankings buscar stops below 95% in 0.13% of reviews.

The run test with the level split by distance from the target kept its level in every scenario:
at most 5.1% on random orders at 95/95, within noise of 5%, 7.5% at 90/90, and 2.0% with hard-to-find records against 10% allowed.
It saves 18.7% of records on the Repke et al. rankings against buscar's 22.6%,
the smallest loss among the candidates that held their level everywhere.
It needs no trigger, keeps the screening order, and its threshold comes from a closed form.
A run one relevant record short of the target stops below it with a chance of at most a, by Bernoulli's inequality,
and each relevant record further below multiplies that chance by a^(1/K),
so setting a = α(1 − a^(1/K)) makes the chances over all runs sum to at most α.
The sum stayed at or below α for every number of relevant records up to 3,000, at targets from 80% to 99% and confidence levels from 90% to 99%;
a written proof for every number of relevant records is still to do.
Its one assumption is the condition on the order shared by the e-values.

The trigger at p below 0.5 also kept its level everywhere (at most 5.0% at 95/95 and 7.7% at 90/90) and saves 18.0%,
but its error rate has no guarantee.
Repeated tests of the window from the trigger add up when the trigger falls shortly before the target, as the lower thresholds show.
Lower trigger thresholds save less on the Repke et al. rankings (16.8% at θ = 0.2 and 13.6% at 0.05) and do not lower the error:
θ = 0.2 stopped below the target in 12.5% of random 90/90 reviews with 500 relevant records and in 5.7% at 95/95 with 1,000.
A later trigger starts the window closer to the target, where repeated tests of one window add up.

Switching to random sampling after the trigger saves the most among the candidates (21.0% on the Repke et al. rankings).
It stops below the target in 1.0% of those reviews, and above the level when the switch happens just below the target:
in 12.7% to 20.3% of reviews in three of the four hard-to-find scenarios at 90/90, against 10% allowed.
The window from the switch is then tested many times close to the target, and those tests add up.
In the recalculated 2020 validation the error rose to 5.8% when sampling started at 87.5% recall, the start closest to the 95% target.

The grid rules, the level split over runs after a trigger and the e-values stayed far below their level, mostly under 1%,
and save 11.7% to 13.9% on the Repke et al. rankings.
The e-values, the level split over runs after a trigger and the level split by distance from the target hold their error rate by construction under tests after every record,
given their condition on the order, with the bound of the last checked numerically;
the cost of the e-values comes from hedging against relevant records that still turn up.

The run test with the level split by distance from the target is the candidate to develop further.
Open work: a written proof of its bound, its behaviour at σ between 0.6 and 1 with low AUC,
and e-value bets fitted to the tails of the Repke et al. rankings.
