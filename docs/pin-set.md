# The pin set

What a trial is pinned by, field by field: what hangar records today and where each value lands in the data plane.

The seam between hangar and flightdeck is a trial run against an immutable **pin set**: what the trial runs with,
content-addressed. So a baseline pinned today re-runs identically next month (hangar
[`docs/api/trials.md`](https://github.com/Sean-Koval/hangar/blob/main/docs/api/trials.md), `hangar.pinset/v1`).

flightdeck owns the sampling: which tasks, how many trials, against which pin sets, when to stop. hangar runs each
trial as pinned. flightdeck still submits batch experiments, whose variants hangar records as pin sets; submitting
trials against pin sets directly is not built yet ([Running experiments](runners.md#backends)).

| Field | What it pins | In hangar today | In flightdeck's data plane |
| --- | --- | --- | --- |
| `harness_digest` | A SHA-256 over the harness lock's identity fields (the lock projected onto the manifest's harness sections), equal to the manifest's `harness_digest` | Optional in manifests (absent from those stored before it); required with its lock in a pin set; an overlay variant's is null until its first trial finishes | `runs.harness_digest`, `manifests.harness_digest`; null for older records |
| `environment_digest` | Image, build, effective egress, resources and isolation | Optional in manifests and in pin sets: without it a pin set pins `environment_spec_digest`, and the trial cache keys on `environment_digest`, else `environment_spec_digest` | `runs.environment_digest`; `manifests.environment_digest` and `environment_spec_digest` |
| `model_id` | The concrete model id ([Pins and the cost gate](pins.md#models)) | Required to be concrete; null when the harness runs its own default | `runs.model_id`, `manifests.model_id` |
| `base_sha` | Each task's base commit | Required per task in a pin set; `pins.tasks.<id>.base_sha` in the experiment index | `runs.base_sha` |
| `grader_digest` | The grader's command, files, mode, network and timeout | In pin sets; not in the experiment index or the outbox's `grade.json` | `grades.grader_digest`: null today. The trial cache uses `task_digest`, which covers the tests and the grader command, in its place |
| `knowledge_snapshot` | What a retrieval tool could read | Optional, once a retrieval tool exists; the manifest schema has no `knowledge` section yet | `manifests.knowledge_snapshot`: null today |

hangar's pin set also records the harness and its CLI version, the lock reference, the environment, the approvals
policy and the egress policy's digest.

Until every trial carries `harness_digest` and `environment_digest`, flightdeck's reports and cache fall back to
`config_digest`, which mixes the two halves. The cache adds the manifest's `environment.build.id`. See the report's
Pins table ([Reports](reports.md#anatomy)) and the cache key ([The trial cache](cache.md)).

## Next

<div class="af-next" markdown>
- [Pins and the cost gate](pins.md) The pin checks a plan passes before it is sent.
- [The trial cache](cache.md) The cache key built from these digests.
- [Reports](reports.md#anatomy) The Pins table in a report.
- [Contracts](contracts.md) The interfaces these fields travel in.
</div>
