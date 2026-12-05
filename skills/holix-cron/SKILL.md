---
name: holix-cron
description: Create and manage persistent one-time and recurring reminders using LUNA's own scheduler and approval gates.
---

# LUNA scheduling workflow

Use this skill when the user asks for a future reminder, a repeated schedule, or a periodic check.

## Available LUNA tools

- list_luna_reminders: inspect active reminders and their exact IDs
- add_luna_reminder: create a one-time reminder
- add_luna_recurring_reminder: create a recurring reminder using LUNA's Arabic/English schedule parser
- cancel_luna_reminder: cancel one reminder by its exact ID

## Procedure

1. Determine the reminder text and exact due date/time. Use an ISO 8601 datetime with the user's local UTC offset for a one-time reminder.
2. For recurring work, preserve the user's wording for the schedule, for example كل يوم الساعة 9 صباحا, كل أسبوع يوم الاثنين الساعة 8, every 30 minutes, or weekdays at 9.
3. Call the relevant LUNA tool. Reminder creation/cancellation always requires the user's live confirmation and the central write permission.
4. Report the returned reminder ID and schedule. Do not say it is saved unless the tool returns an ID.
5. When asked to cancel, list reminders first if the user did not provide an exact ID, then cancel only the selected ID.

## Boundaries

- Use LUNA's persistent reminder manager; do not create OS crontabs, launchd jobs, systemd timers, shell loops, or another scheduler.
- Recurring reminders are durable local reminder events, not arbitrary background code execution.
- Never run a scheduled task with tools or permissions that the user did not approve.
- Do not claim background sub-agents are running. LUNA's current recurring scheduler delivers reminders; it does not execute an unrestricted agent prompt in the background.
