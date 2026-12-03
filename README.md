# ti-feed

Relay for the Daily Briefing Review. A GitHub Action fetches the Inoreader
"Cyber News - TI" team feed every hour (weekdays) and every three hours (weekends)
and merges new items into `feed/items.json`, keeping the last five days.
Claude's scheduled runs read that file and fill the review page.

Run it by hand: Actions → "Fetch Inoreader feed" → Run workflow.
