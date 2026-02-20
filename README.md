# notion-process-pusher

CrewAI-friendly Slack agent that reads process definitions from Notion and nudges assignees in Slack until every step is confirmed.

## Features
- Socket Mode Slack bot with DM + @mention commands (`track process <slug> for @user`).
- Notion integration that pulls numbered steps from a database page and автогенерирует to-do чек-лист страничку под процесс.
- Assignment tracker that пингует исполнителей каждый час и синхронизирует галочки в Notion после `done <assignment_id> <step>`.
- Guardrails captured in `config.yaml`, ready for CrewAI orchestration.

## Prerequisites
- Python 3.11+
- Slack workspace where you can install a custom app
- Notion Workspace + database containing the processes

## Environment variables
Copy `.env.example` to `.env` and fill:
- `SLACK_BOT_TOKEN` — Bot User OAuth Token (starts with `xoxb-`).
- `SLACK_APP_TOKEN` — App-level token for Socket Mode (starts with `xapp-`).
- `NOTION_API_KEY` — Internal integration token with access to the database.
- `NOTION_DATABASE_ID` — Target Notion database containing process entries.
- `NOTION_PARENT_PAGE_ID` — Page where generated to-do checklists for assignments will live.

## Slack App Setup
1. Create an app at [api.slack.com/apps](https://api.slack.com/apps) → "From scratch".
2. Enable **Socket Mode** and create an app-level token with scope `connections:write` (store as `SLACK_APP_TOKEN`).
3. Under **OAuth & Permissions**, add bot scopes: `app_mentions:read`, `chat:write`, `im:history`, `users:read`.
4. Install the app to your workspace to obtain the bot token (`SLACK_BOT_TOKEN`).
5. Subscribe to the event `app_mention` and `message.im` (events are delivered via Socket Mode).

## Notion Setup
1. Create a database with at least the properties:
   - `Name` (Title)
   - `Slug` (Rich text) for easy lookup
2. Add the Notion integration to the database (Share → invite the integration).
3. Choose/create a parent page that will host assignment checklists, share it with the same integration, and copy its ID for `NOTION_PARENT_PAGE_ID`.
4. Copy the database ID from the URL (the segment after `https://www.notion.so/<workspace>/`).

## Local Development
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # fill tokens + keys
python -m src.main
```

### Usage
- Mention the bot in any channel: `@notion-process-pusher track process onboarding for @U12345`.
- Or DM the bot with the same command.
- The bot fetches the process from Notion, lists steps, создаёт отдельную страницу‑чеклист и выдаёт ID назначения.
- Исполнитель подтверждает шаги в DM командой `done <assignment_id> <step_number>`; галочки на странице Notion обновляются автоматически.

## Project Layout
```
.
├── README.md
├── config.yaml
├── requirements.txt
├── .env.example
├── src/
│   ├── main.py
│   ├── slack_app.py
│   ├── notion_sync.py
│   ├── tracker.py
│   ├── agents.py
│   ├── tasks.py
│   ├── policies.py
│   └── tools/
```

## Next Steps
- Persist assignments to Redis/Postgres for resilience.
- Extend parser for natural-language commands (рус/eng).
- Integrate CrewAI workflows for escalations and reporting.

## License
MIT
