# Statistics functions

The functions behind every number flightdeck prints, and the PPI estimate judges use. Code:
`src/flightdeck/stats/core.py` and `stats/ppi.py`.

## Functions

<div class="af-table--names" markdown>

| Function | What | Use |
| --- | --- | --- |
| `wilson(k, n)` | Wilson score interval for a rate | Per-arm resolve rates. `wilson(0, 10)` upper ≈ 0.278 |
| `pass_at_k(c, n, k)` | Unbiased pass@k, 1 − C(n−c, k)/C(n, k) | "Can it ever do this?" |
| `pass_hat_k(c, n, k)`, `pass_hat_k_suite` | τ-bench pass^k, C(c, k)/C(n, k), averaged over tasks | "Does it do this every time?" `pass_hat_k(3, 5, 2) = 0.3` |
| `clean_run_bound(n)` | 1 − α^(1/n): upper bound on a failure rate after n clean trials | "Never" at < 5% with 95% confidence needs **59** clean trials |
| `paired_bootstrap(per_task)` | Mean B − A over tasks, percentile interval from resampling tasks | Every A/B, outcomes and process metrics (tool calls, cost, wall time) alike |
| `trial_bootstrap(per_task)` | The naive trial-level interval | Contrast only: it is too narrow when tasks differ |
| `dollars_per_resolved(per_task)` | Total cost / resolved count (ratio of sums), task bootstrap | Cost efficiency. Trials with unknown cost are excluded and counted |
| `mcnemar_discordant(pairs)` | Concordant and discordant task counts, exact McNemar p | Reported with every outcome comparison; feeds adaptive allocation later |
| `cohen_kappa(pairs)` | Cohen's κ for two raters' binary labels | Rater agreement on the knowledge gold set; [judges](judges.md)' calibration |

</div>

Every result is an `Interval` carrying its estimate, bounds, level, number of tasks and trials, the seed, and a note.
Fewer than 10 paired tasks is labelled "underpowered: do not decide on this". No p-value is reported without its
interval and n.

## PPI

Prediction-powered inference (`stats/ppi.py`, used by [judges](judges.md)) estimates a mean from `n` human labels and
`N` judge labels.

PPI++: `θ = λ·mean(f over the N unlabelled) + mean(y − λ·f over the n labelled)`, with
`λ = cov(y, f) / ((1 + n/N)·var(f))` clipped to [0, 1]. The interval is normal, from
`λ²·var(f_unlabelled)/N + var(y − λ·f_labelled)/n`.

The residuals correct the judge's bias, so a biased judge only costs width; `λ = 0` is the human-only mean.
`ppi_stratified` combines per-stratum estimates weighted by each stratum's share of items.

The acceptance simulation uses 100 human labels and 2,000 judge labels from a judge that agrees 85% of the time. Its
95% interval covers the true mean at about the nominal rate, and is narrower than the human-only interval almost
every time (`tests/test_judges.py`). Reports print the PPI estimate, never a raw judge mean alone.

## Next

<div class="af-next" markdown>
- [Statistics](statistics.md) `flightdeck stats compare`, where these functions are printed.
- [Rules for reports](statistics-rules.md) What counts as resolved, and what is left out.
- [Judges](judges.md) Where PPI is used.
- [Weekly metrics](metrics.md) The Wilson interval on every weekly rate.
</div>
