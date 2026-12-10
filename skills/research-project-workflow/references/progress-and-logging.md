# Workflow progress and logging

## Overall and task-level progress

When one invocation runs several meaningful subtasks, have the parent runner show a labeled `tqdm` bar counting finished work units. Choose the unit from the resolved run plan, such as combinations for an ablation sweep or seeds for a single-combination multi-seed run. Use the planned total when known. Advance once per unit after its final outcome is recorded and any required successful outputs are saved. Count retries under the original unit. Report successes and failures separately, for example `Sweep 2/6 finished | 1 succeeded | 1 failed | 2 running`. If the run stops early, leave unstarted units pending and report the incomplete run status.

Use a task-level `tqdm` bar for meaningful inner progress such as training epochs or batches. Show the task identity, current epoch or step, total when known, and a few useful metrics. For sequential work, keep the active task's bar on a separate line beneath the overall bar. For parallel or distributed work, let the parent process own terminal rendering and update the overall bar as results arrive. Route detailed worker progress to task logs when the parent cannot render separate rows reliably. Keep actionable worker warnings and failures visible.

Disable animated bars when output is redirected or non-interactive. Emit concise periodic updates with the same overall counts and keep refresh frequency reasonable in interactive runs.

## Console and file logging

Use a run-specific file logger for full diagnostics and a concise console handler for user-facing status. Capture Python warnings into logging where appropriate, and route known non-actionable categories/messages to the file handler only. Apply such filtering to the console handler, so these records still reach the log. Configure relevant third-party loggers similarly, avoiding duplicate propagation. Do not blanket-ignore all warnings, redirect all stderr away from the user, or hide a warning merely because it is frequent; issues affecting correctness, numerical validity, unavailable resources, or recoverable failures remain visible.

Give status messages consistent prefixes: `[INFO]` for milestones and output locations, `[SUCCESS]` after the named operation succeeds, `[WARNING]` for an actionable issue or degraded behavior, and `[FAIL]` for a failed operation. File records should also include timestamps, level, and task/process identity when needed. Preserve exception details in the file and show the terminal a concise failure reason plus the log path. Successful training and successful plotting are separate statuses; do not report overall success after required post-processing fails.

Coordinate the console logger with `tqdm` using a compatible logging redirect or `tqdm.write` for occasional messages, rather than letting ordinary prints break the active bar. Progress indicators themselves need no status prefix, and machine-readable stdout must remain clean when it is an explicit CLI interface; put human-readable status on stderr in that case.

## Verify changed logging

For a changed multi-task runner, check with a bounded run that overall progress advances once per finished unit, including when workers finish out of order or a task is retried. Check that final counts distinguish success, failure, and unfinished work and that task-level output leaves the overall bar readable. Check that known non-actionable warnings reach the file but not the console, actionable warnings and failures remain visible, and redirected output includes progress counts without animated artifacts.
