# Metric definitions

Each weekly metric's numerator and denominator. The [conventions](metrics.md#conventions) say what a week, an agent
job, terminal and counted mean.

## Yield

Agent jobs whose PR merged ÷ counted agent jobs that became terminal in the week. A rate, with its interval.

## Agent share

PRs merged in the week that a hangar job opened ÷ all PRs merged in the week on the team's repositories. The
denominator is the `prs` table, from GitHub, humans' and bots' PRs included. An agent PR is matched by its URL.

## Review wait

Hours from the agent PR opening (`pr.open`) to its first counting review (`review.first`), for agent PRs first
reviewed in the week; p50 and p90. The counting review is the first approval hangar's landing counts, bots excluded.
Until hangar records the time a draft is marked ready (`ready_at`), a PR opened as a draft includes its draft time.

## Green to merge

Hours from the PR's checks going green to its merge (hangar's `green_to_merge_seconds` on `pr.merge`), for agent PRs
merged in the week; p50 and p90.

## Steer rate

Human touches on the agent jobs merged in the week ÷ those jobs. A touch is a steer or interrupt during a turn
(`run.json` `steers.n`), or a question the agent asked that a person answered (`questions`). A follow-up turn, every
job turn after the first, is a touch too. Corrections-only counts follow once hangar classifies steers.

## Abandon

Counted agent jobs terminal in the week that were abandoned or whose PR closed unmerged ÷ the same denominator as
yield. Broken down by hangar's abandon reason: `wrong_approach`, `bad_ticket`, `flaky_env`, `too_big`, `superseded`,
`other`. A closed PR or cancelled job without one is `unlabelled`.

## Revert

Take the agent PRs merged two weeks earlier. The rate is those a PR merged within 14 days of them reverts ÷ all of
them. The lag makes every PR in the cohort old enough for its 14 days.

A revert is a PR whose body is GitHub's revert-button text (`Reverts owner/repo#N`), says
`This reverts commit <sha>` for the PR's merge commit, or is titled `Revert "<title>"`. Reverts pushed straight to the
branch are not seen until hangar emits `revert` job events.

## Survival at merge

Defined in [Outcome labels](outcome-labels.md#survival-at-merge).

## Human-edit share

Defined in [Outcome labels](outcome-labels.md#human-edit-share).

## Cost per merged PR

The summed `cost_usd` of every run of the agent jobs merged in the week ÷ those jobs. Review jobs are
separate jobs, and not included until they link to the job they review.

## Active delegators

People with at least 3 agent PRs merged in the week, out of the people with an agent job run that week.

## Infra errors

Runs in the week whose `outcome_class` is `infra_error`: left out of yield and abandon, and reported as a count so
the exclusion is visible.

## Next

<div class="af-next" markdown>
- [Weekly metrics](metrics.md) The command, the conventions and where the data comes from.
- [Outcome labels](outcome-labels.md) Survival at merge and human-edit share, defined.
- [Data plane tables](data-plane-tables.md) The `runs`, `job_events` and `prs` tables behind each ratio.
</div>
