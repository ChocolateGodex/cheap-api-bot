<div align="center">

<img src="assets/logo.png" alt="Cheap API Bot" width="120" height="120">

# Cheap API — Telegram Bot

**Telegram account shop bot — reseller stock, UPI wallet, instant delivery.**

*Created by three minds*

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![python-telegram-bot](https://img.shields.io/badge/python--telegram--bot-20+-2CA5E0?logo=telegram&logoColor=white)](https://python-telegram-bot.org)
[![Cheap API](https://img.shields.io/badge/powered%20by-Cheap%20API-22c55e)](https://cheap-api.godhosting.online)
[![License](https://img.shields.io/badge/License-MIT-22c55e)](LICENSE)

</div>

---

## Ye kya hai?

Ek **single-file** Telegram shop bot (`bot.py`). Customer country chunta hai →
stock dekhta hai → wallet se kharidta hai → account credentials turant milte hain.

Stock **Cheap API** se live aata hai. Bot apna SQLite rakhta hai — users,
wallet, orders, deposits, referral.

```
customer ──▶ bot.py ──▶ Cheap API (live stock)
                │
                └──▶ SQLite (users, wallet, orders)
```

---

## ✨ Features

| | |
|---|---|
| 🛒 **Buy flow** | Country → stock list → buy → instant credentials |
| 💰 **Wallet** | UPI top-up, QR payment, manual admin approval |
| 🎁 **Referral** | 5% referral credit + daily reward |
| 🎟️ **Coupons** | Discount codes with per-user limits |
| 📦 **Orders** | History, status, resend credentials |
| 🆘 **Support** | Inline support buttons, ticket flow |
| 👑 **Admin** | Owner panel, stock reload, balance add/deduct |
| 🎨 **UI** | Premium emoji buttons, compact grids, live counts |
| 🔐 **Force-join** | Channel gate before first use |

---

## ⚡ Setup — do tarike

### Tarika A — values seedha code me daalo (`.env` ki zarurat nahi)

`bot.py` kholo. Sabse upar ek **`SETTINGS`** dict hai:

```python
SETTINGS = {
    "BOT_TOKEN": "",
    "BOT_USERNAME": "",
    "CHEAP_API_KEY": "",
    "ADMIN_IDS": "",
    "SUPPORT_USERNAME": "@yoursupport",
    ...
}
```

Bas apni values bhar do:

```python
SETTINGS = {
    "BOT_TOKEN": "123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "BOT_USERNAME": "my_shop_bot",
    "CHEAP_API_KEY": "sk_live_xxxxxxxxxxxx",
    "ADMIN_IDS": "5551234567",
    "SUPPORT_USERNAME": "@my_support",
    "UPI_ID": "myshop@upi",
    "UPI_NAME": "My Shop",
    "CHANNEL_USERNAME": "@mychannel",
    "CHANNEL_ID": "-1001234567890",
}
```

Phir:

```bash
pip install -r requirements.txt
python bot.py
```

Bas. **Koi `.env` file nahi chahiye.**

### Tarika B — `.env` se (production ke liye behtar)

```bash
cp .env.example .env
nano .env
python bot.py
```

> **Dono ek sath chal sakte hain.** Priority: **env var → `.env` → `SETTINGS` dict**.
> Yaani agar env me value hai to wahi jeetegi, warna code wali value use hogi.

---

## 🔑 Minimum kya bharna hai

| Key | Kya hai | Kahan se milega |
|---|---|---|
| `BOT_TOKEN` | Bot token | [@BotFather](https://t.me/BotFather) → `/newbot` |
| `CHEAP_API_KEY` | Stock API key (`sk_live_…`) | [Cheap API](https://cheap-api.godhosting.online) console → API Keys |
| `ADMIN_IDS` | Tumhara Telegram user ID | [@userinfobot](https://t.me/userinfobot) |
| `UPI_ID` / `UPI_NAME` | Payment ke liye | Tumhari UPI |
| `SUPPORT_USERNAME` | Support handle | `@tumhara_support` |

---

## ⚙️ Saari settings

| Key | Default | Kya karta hai |
|---|---|---|
| `BOT_TOKEN` | — | **required** |
| `BOT_USERNAME` | — | bot ka @handle (without @) |
| `CHEAP_API_KEY` | — | stock API key |
| `ADMIN_IDS` | — | owner IDs, comma separated |
| `ADMIN_USERNAMES` | — | username se bhi admin ban sakte ho |
| `SUPPORT_USERNAME` | `@yoursupport` | support handle |
| `CHANNEL_USERNAME` | `@yourchannel` | force-join channel |
| `CHANNEL_ID` | `0` | channel numeric id |
| `LOGS_CHAT_ID` | — | order/deposit logs (optional) |
| `BOT_NAME` | `Cheap API Bot` | bot ka display naam |
| `UPI_ID` / `UPI_NAME` | — | primary UPI |
| `UPI2_ID` / `UPI2_NAME` | — | second UPI (optional) |
| `PAYMENT_PREFIX` | `CHEAPAPI` | UTR match prefix |
| `CHEAP_API_BASE` | `https://cheap-api.godhosting.online/v1` | API endpoint |
| `CHEAP_MARKUP_INR` | `0.0` | per-account markup (₹) |
| `DEFAULT_ACCOUNT_PRICE` | `25.0` | default price |
| `DB_PATH` | `cheapapi_bot.db` | SQLite file |
| `GMAIL_EMAIL` / `GMAIL_PASSWORD` | — | auto-verify (optional) |
| `MENU_VIDEO_URL` / `MENU_VIDEO_FILE_ID` | — | `/start` video (optional) |

---

## 📁 Files

```
cheap-api-bot/
├── bot.py
├── requirements.txt
├── .env.example
├── README.md
├── SECURITY.md
├── LICENSE
└── assets/logo.png
```

---

## 🖥 Deploy

**Full click-by-click guide for 11 platforms: [DEPLOY.md](DEPLOY.md)**

| Platform | Link | Free tier | Disk safe? |
|---|---|---|---|
| **Bot-Hosting.net** ⭐ | [bot-hosting.net](https://bot-hosting.net) | 256 MB · 512 MB disk | ✅ |
| **WispByte** ⭐ | [wispbyte.com](https://wispbyte.com) | 256 MB · 1 GB | ✅ |
| **Pella** | [pella.app](https://www.pella.app) | 100 MB · 5 GB | ✅ |
| **JustRunMy** | [justrunmy.app](https://justrunmy.app) | 0.25 GB · always-on | ⚠️ backup |
| **Leapcell** | [leapcell.io](https://leapcell.io) | 3 vCPU · 4 GB | ⚠️ check |
| **Serv00** | [serv00.com](https://serv00.com) | 512 MB · 3 GB | ✅ |
| **Railway** | [railway.com](https://railway.com) | $5 credit | ✅ w/ volume |
| **Render** | [render.com](https://render.com) | worker (paid) | ⚠️ paid disk |
| **Fly.io** | [fly.io](https://fly.io) | none (~$3/mo) | ✅ w/ volume |
| **Heroku** | [heroku.com](https://heroku.com) | none (~$5/mo) | ❌ ephemeral |
| **Oracle Cloud** 🏆 | [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) | 4 ARM · 24 GB **free forever** | ✅ |
| **Any VPS** | Hetzner · DO · Contabo | from €4/mo | ✅ |

Step-by-step: **[DEPLOY.md](DEPLOY.md)** — setup, env vars, volumes, troubleshooting.

### Config files included

| File | Kaam |
|---|---|
| `render.yaml` | Render blueprint — worker + 1 GB disk |
| `railway.json` | Railway build/deploy |
| `Dockerfile` | Any Docker host + Fly.io |
| `docker-compose.yml` | Local / VPS with volume |
| `runtime.txt` | Python 3.12 pin (Nixpacks/Render) |
| `Procfile` | Heroku / buildpack hosts |
| `app.json` | One-click deploy metadata |
| `run.py` | Keepalive launcher — stops free-tier sleep |
| `.dockerignore` | Secrets + DB image me na jaye |

### Two start commands

```bash
python bot.py     # normal — any always-on host (VPS, panel, container)
python run.py     # adds /health + self-ping → stops free-tier sleep
```

`run.py` is a launcher: it serves a health endpoint and pings its own public URL
so Render / Koyeb / Heroku don't put the bot to sleep. **`bot.py` is untouched.**

```ini
KEEPALIVE_URL=https://your-app.onrender.com
```

### One-line run

```bash
pip install -r requirements.txt && python bot.py
```

---

## 🔒 Security

- Code me values bhar rahe ho to **file ko share/commit mat karna** — repo me `SETTINGS` khaali hi rakho
- `BOT_TOKEN` leak ho jaye to [@BotFather](https://t.me/BotFather) → `/revoke`
- `CHEAP_API_KEY` console se rotate karo
- Bot ko **non-root** user se chalao
- `*.db` me user data hai — backup rakho, public mat karo

Detail: [SECURITY.md](SECURITY.md)

---

## 📄 License

MIT — [LICENSE](LICENSE) dekho.

---

<div align="center">

### Created by three minds

</div>
