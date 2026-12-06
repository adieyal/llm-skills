---
name: samwise-setup
description: >-
  Use when the owner wants to change which repos samwise, the codebase gardener,
  gardens or when its weekly offer goes out. Use for /samwise-setup.
---
# Samwise setup

Settings live in `~/.config/samwise/config.toml`; the weekly offer is a T3 scheduled task whose id is `t3_scheduled_task_id` there.

- Repos changed: edit the `[[repo]]` entries (GitHub slug plus local path, empty if none, and an optional `branch` name pattern for repos with their own branch rules).
- Weekly time changed: update `weekly_offer` and update the existing T3 task in place with `schedule_task` (`scheduledTaskId` from the config, `schedule: {type: "fixed_time", timeOfDay, weekdays}`). Never create a second task. If the id is empty or the task is gone, create one with prompt `/samwise-offer` and save the new id.
- If they ask for a one-time pass now, run the samwise-gardening skill. If they didn't say yes, don't start it.
