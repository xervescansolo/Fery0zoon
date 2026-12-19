# Fery0zoon™

A Discord app focused on productivity and professional server management:
**523 commands** in 31 categories (85 top-level slash commands/groups).
Slash commands work in DMs, group DMs and servers (User Install + Guild
Install). Prefix commands (`+`) work in servers where the bot is added,
and in DM with the bot.

Professional server suite: AFK, Moderation (`/mod`, `/server`), Automod,
AntiNuke, Logging (`/logs`), Tickets, Voice (incl. join-to-create temp
channels) and Automations (welcome/farewell, auto-role, auto-react,
autopost, sticky, button reaction-roles, reminders, todos). Guild-only
commands need the bot added to the server with the matching permissions
and its role placed high in the role list.

## Setup (simple steps)

1. Go to the Discord Developer Portal and create an application.
2. Open **Bot**, create the bot, copy the token. Turn ON these intents:
   **Message Content Intent** and **Server Members Intent**.
3. Open **Installation**:
   - Turn ON **User Install** and **Guild Install**.
   - User Install scope: `applications.commands`
   - Guild Install scopes: `bot` + `applications.commands`
4. Copy `.env.example` to `.env` and fill in:
   - `DISCORD_TOKEN` — your bot token (never share it)
   - `CLIENT_ID` — your application ID
   - `OWNER_IDS` — your Discord user ID
   - Optional: `SUPPORT_SERVER_URL`, `ANNOUNCE_CHANNEL_ID`, API keys
5. Install and run:

```bash
pip install -r requirements.txt
python main.py
```

6. Invite the bot to a server with the Guild Install link, or use the
   Install App button in `/help` for User Install.
7. First commands: `/help`, `/ping`, `+help`

## Custom emojis

The bot ships with 343 static + 250 animated emojis in `assets/emojis/`
(see `assets/emojis/LICENSE-ATTRIBUTION.md`).

**Automatic on startup:** the bot checks its application emojis, uploads
only the missing ones, updates `emoji.py` + `emojis.json`, then loads
cogs and syncs commands. Existing emojis are skipped and never deleted.
Set `EMOJI_SYNC_ON_START=0` in `.env` to skip the check. You can also run
it manually anytime:

```text
+emoji app-upload
```

**Optional (guild emojis):**

```text
+emoji upload
```

Run this inside a server where the bot has **Manage Expressions**
permission. A normal server has 50 static + 50 animated emoji slots, so use
a server with empty emoji slots for a full upload. Existing emojis are never
deleted. Check anytime with `+emoji status` and `+emoji list`.

## Termux (phone)

```bash
pkg install python ffmpeg
pip install -r requirements.txt
python main.py
```

Keep Termux open (or use a wake-lock) so the bot stays online. For 24/7,
run it on a PC/VPS instead.

## Video commands

`/video` commands need **ffmpeg** installed on the machine
(`ffmpeg -version` to check). Everything else works without it.

## Optional API keys

Only the commands that need a key ask for one, and they tell you exactly
which `.env` variable to set:

| Key | Used by |
|---|---|
| `OPENAI_API_KEY` | `/main chatgpt`, AI summaries |
| `ELEVENLABS_API_KEY` | `/tts elevenlabs` |
| `VIRUSTOTAL_API_KEY` | `/virus ...` |
| `UNSPLASH_ACCESS_KEY` | `/misc getimage` |
| `LASTFM_API_KEY` | `/lastfm ...` |
| `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` | `/spotify ...` |
| `TWITCH_CLIENT_ID` / `TWITCH_CLIENT_SECRET` | `/twitch live` |
| `REPLICATE_API_TOKEN` | optional `/imagine` fallback (free image API is used first, no key needed) |
| `TELEGRAM_BOT_TOKEN` | `/telegram me`, ID resolving |

Weather, dictionary, GitHub, Roblox, crypto prices, exchange rates, RDAP
and search use free public APIs with no key.

## Wallet safety

Wallets are **watch-only**: the bot saves public addresses and shows
balances/QR codes. It never asks for or stores private keys or seed
phrases, and it never sends crypto for you. Always send from your own
wallet app. Anyone asking for your private key is trying to steal funds.

## Data

All data is saved in `data/fery0zoon.db` (SQLite), created automatically:
users, premium, keys, tags, saved embeds, giveaways, economy, vouches,
seller settings and watch-only wallet addresses. Back up that file to keep
your data.

## Project structure

```text
main.py          bot entry, blacklist checks, status rotation
config.py        .env settings
handler.py       auto-loads every cog
emoji.py         custom emoji mapping (auto-updated)
emojis.json      custom emoji mapping (auto-updated)
core/            database, help UI, HTTP guards, image tools, prices
cogs/<category>/ one folder per category
assets/emojis/   200 static PNG + 200 animated GIF
tools/           emoji generator + COMMANDS.md generator
data/            SQLite database (runtime)
```

Full command list: see `COMMANDS.md` or run `/help` in Discord.
