# Obsidian Bots

Free GitHub Actions bots for [aiArtist](https://www.youtube.com/@1aiartist) /
Obsidian AI Studio. No servers, no monthly cost.

| Bot | Schedule | What it does |
|---|---|---|
| **New-video announcer** | every 30 min | Watches the aiArtist YouTube RSS feed; posts each new public video (+ shop link) to Discord. First run only records state. |
| **Studio health check** | every 6 hours | Pings https://obsidianaistudio.pages.dev (3 tries); alerts Discord if it stops returning 200. |
| **Weekly analytics** | Mondays 14:30 UTC | Public subscriber count vs the 1,000-sub goal (Feb 1, 2027), views gained on tracked videos, latest-video view counts. Report saved to `analytics/latest.md`, summary posted to Discord. Qualified watch hours are not public and are never estimated. |
| **Link check** | Mondays 14:00 UTC | Every URL in `links.txt` plus markdown links must answer; bot-blocked 403/405/429 are warnings, real failures turn the run red. |
| **Welcome** | on new Issue/Discussion | Greets first posts with YouTube / Discord / Studio / shop links. Skips the owner and bots. The same workflow lives in the assembler, voice, and prompt-kit repos. |

## Setup

One secret: `DISCORD_WEBHOOK` (repo Settings → Secrets and variables → Actions).
Without it, bots still run and log what they would have posted.

## Links

- 🎬 YouTube: https://www.youtube.com/@1aiartist
- 💬 Discord: https://discord.gg/YZTPCbgVPg
- 🎥 Studio: https://obsidianaistudio.pages.dev
- 🛒 Shop: https://the1obsidian.github.io/obsidian-shop/
