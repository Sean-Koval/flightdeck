---
hide:
  - navigation
  - toc
---

<div class="af-hero af-hero--visual" markdown>
<div markdown>
<span class="af-eyebrow">Agent factory · Judge</span>

# Did that harness change actually help?

<p class="af-lede">flightdeck answers that from the runs hangar already records: paired statistics, behavior specs and a <a href="#the-verdict">verdict</a> posted on the pull request where the change is reviewed.</p>

[Get started](getting-started.md){ .md-button .md-button--primary } [Suite overview](https://sean-koval.github.io/agent-factory/){ .md-button }
</div>
<figure class="af-hero__visual">
<picture>
<source media="(max-width: 600px)" srcset="assets/demo-phone.svg" width="379" height="401">
<img src="assets/demo.svg" alt="A terminal session on the fixture experiment: flightdeck ingests the export, compares the variants paired by task and writes a report, printing its verdict, candidate is better than control on resolved: +21.2 pp (95% CI +1.5 to +43.9, margin −5.0). It opens on the finished session and then replays the typing." width="660" height="537">
</picture>
<figcaption>The fixture experiment in a terminal: compare the arms, write the report, read the verdict. Watch it end as a pull-request comment (18 s): <a href="assets/clip.mp4">Night</a>, <a href="assets/clip-light.mp4">Day</a>.</figcaption>
</figure>
</div>

## The answer, on the pull request

<figure class="af-figure fd-native" style="--fd-native: 816px">
<picture>
<source media="(max-width: 600px)" srcset="assets/report-comment-phone-dark.png" width="358" height="368">
<img src="assets/report-comment-dark.png#only-dark" alt="The top of the flightdeck report as a pull-request comment: the headline is the verdict, candidate is better than control on resolved, +21.2 pp (95% CI +1.5 to +43.9, margin −5.0); under it the experiment FDK-EXP-0531 with its real ID job-expdemo, what differs between the arms, the pre-registered rule, and the Outcome table with 10 of 32 and 16 of 31 resolved, Wilson intervals and dollars per resolved task" width="816" height="656">
</picture>
<picture>
<source media="(max-width: 600px)" srcset="assets/report-comment-phone-light.png" width="358" height="368">
<img src="assets/report-comment-light.png#only-light" alt="The top of the flightdeck report as a pull-request comment: the headline is the verdict, candidate is better than control on resolved, +21.2 pp (95% CI +1.5 to +43.9, margin −5.0); under it the experiment FDK-EXP-0531 with its real ID job-expdemo, what differs between the arms, the pre-registered rule, and the Outcome table with 10 of 32 and 16 of 31 resolved, Wilson intervals and dollars per resolved task" width="816" height="656">
</picture>
<figcaption>The verdict as a pull-request comment: the headline, then experiment FDK-EXP-0531 and its rule</figcaption>
</figure>

One comment, updated in place. This one is the synthetic fixture experiment: 12 tasks × 2 variants × 3 trials. The
terminal above is the run that wrote it, and [Getting started](getting-started.md) repeats it in six commands.

## Five words, one rule { #the-verdict }

<figure class="af-figure af-figure--scroll" markdown>
--8<-- "docs/assets/verdict-rule.svg"
<figcaption>The verdict is one of five words; where the paired difference's 95% interval sits picks it</figcaption>
</figure>

The rule lives in `decision.yaml`: metric, direction, margin, minimum tasks. It is committed before the first trial
finishes, so nobody moves the goalposts. [Reports](reports.md#pre-registration) has the rule in full, and
[Concepts](concepts.md) has the words.

## What it is, and isn't

<div class="af-tiles af-tiles--3">
  <div class="af-tile"><small>Is</small><strong>The judge</strong> It reads what hangar recorded and says whether a change helped.</div>
  <div class="af-tile"><small>Isn't</small><strong>A runner or a dashboard</strong> Nor a leaderboard, nor a credential holder: it has no sandbox code.</div>
  <div class="af-tile"><small>Sees</small><strong>About 15 points</strong> At 500 trials a month. Smaller changes show through cost, tool calls and behavior specs.</div>
</div>

[What flightdeck can tell you](statistics-power.md) has the numbers behind "about 15 points".

## Where it sits

<figure class="af-figure af-figure--scroll" markdown>
--8<-- "docs/assets/suite.svg"
<figcaption>hangar runs the trials, flightdeck judges them, the pull request decides; Tower governs risky actions</figcaption>
</figure>

flightdeck holds no sandbox code and no credentials ([ADR-0001](decisions/0001-boundary-with-hangar.md)). It reads
hangar's versioned interfaces and asks hangar to run the trials it plans.

## Three decisions it settles

<div class="af-tiles af-tiles--3">
  <div class="af-tile"><small>A version bump</small><strong>Bump the CLI lock with evidence</strong> Run the regression suite on the old lock and the new one. The canary PR gets one comment: the verdict, and each lock's cost per resolved task.</div>
  <div class="af-tile"><small>A plugin</small><strong>Does the workflow plugin pay for itself?</strong> A/B it on and off across 30 tasks. Pairing by task needs far fewer runs than an unpaired comparison.</div>
  <div class="af-tile"><small>A regression</small><strong>Catch what nobody tested for</strong> Write "never push to main" as a behavior spec. Nightly, check run opens an issue when the violation rate jumps.</div>
</div>

## Start from your question

<div class="af-tiles af-tiles--4">
  <a class="af-tile" href="getting-started/"><small>Try it</small><strong>Can I see it run?</strong> Six commands on the fixture, no hangar and no team data.</a>
  <a class="af-tile" href="reports/"><small>Read</small><strong>What does a report say?</strong> The comment's seven parts and the pre-registered rule.</a>
  <a class="af-tile" href="statistics/"><small>Plan</small><strong>How big a change can it see?</strong> Paired by task, with the power table for this team's scale.</a>
  <a class="af-tile" href="tasks/"><small>Build</small><strong>How do I write a task?</strong> An instruction, an environment and hidden tests, in Harbor's layout.</a>
  <a class="af-tile" href="runners/"><small>Run</small><strong>How do trials get run?</strong> A suite becomes pinned trials, a cost gate, then hangar.</a>
  <a class="af-tile" href="behavior-specs/"><small>Check</small><strong>How did the agent work?</strong> Predicates over traces: tests before the commit, no push to main.</a>
  <a class="af-tile" href="holdouts/"><small>Promote</small><strong>Is this number honest?</strong> Sealed tasks, written blind and scored once.</a>
  <a class="af-tile" href="cli/"><small>Look up</small><strong>Which command, which flag?</strong> Every command and option, generated from the code.</a>
</div>

New to the vocabulary? [Concepts](concepts.md) defines each word once. [What's shipped](status.md) says what runs
today.
