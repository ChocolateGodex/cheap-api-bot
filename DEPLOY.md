<div align="center">

# ⚡ Deployment Guide

**Cheap API Bot — 11 platforms, click-by-click.**

[Best pick](#-best-pick) · [Compare](#-compare-all) · [Platforms](#-platform-guides) · [Stop the sleep](#-stop-the-sleep--platform-by-platform) · [Troubleshooting](#-troubleshooting)

</div>

---

## ⚠️ Two things to know before you start

### 1. This bot polls, it doesn't serve

It uses `getUpdates` — a process that must run forever. That rules out
**serverless** hosts (Vercel, Cloudflare Workers, Deno Deploy, Cloud Run): they
only run when a request arrives. Panel hosts, containers and VPS all work.

### 2. Its database is a file

`wallets`, `orders`, `deposits` — all in `cheapapi_bot.db` (SQLite), sitting next
to `bot.py`. **If a host wipes its disk on restart, every balance is gone.**

**How to protect it — pick whichever applies:**

| Your host | What to do |
|---|---|
| Bot-Hosting · WispByte · Pella · Serv00 · VPS · Oracle | Nothing — the disk persists ✅ |
| JustRunMy · Leapcell | Set a daily backup (below) |
| Railway | Attach a volume: `railway volume add --mount-path /data` then `DB_PATH=/data/cheapapi_bot.db` |
| Render | Paid disk at `/var/data` + `DB_PATH=/var/data/cheapapi_bot.db` |
| Fly.io | `fly volumes create bot_data --size 1` + mount at `/app/data` |
| Heroku | Ephemeral — no fix without Postgres. Prefer another host |

**Daily backup — 3 ways:**

```bash
# 1. cron (any Linux host)
0 3 * * * cp /opt/cheapapi-bot/cheapapi_bot.db /opt/cheapapi-bot/backup-$(date +\%F).db

# 2. right now, manually
cp cheapapi_bot.db backup-$(date +%F).db

# 3. inside the bot
#    Admin panel → 💾 Backup → file Telegram pe aa jayegi
```

> On Render/Koyeb free web services the disk is wiped on **every deploy** — so
> download a backup before you push an update.

---

## 🏆 Best pick

| Rank | Platform | Why |
|---|---|---|
| 🥇 | **[Bot-Hosting.net](https://bot-hosting.net)** | Free 256 MB / 512 MB disk, built for Telegram bots, **disk persists**, no card. Renew in panel every 4 days. |
| 🥈 | **[WispByte](https://wispbyte.com)** | Free 256 MB / 1 GB, panel host, **disk persists**, dead simple. |
| 🥉 | **[Oracle Cloud Always Free](https://www.oracle.com/cloud/free/)** | **Free forever VPS** — 4 ARM cores, 24 GB RAM. No sleep, no wipe. Best if you can survive signup. |
| 💎 | **[Pella](https://www.pella.app)** | Free 100 MB / 5 GB. Tight RAM but this bot idles ~50 MB. |
| 💎 | **[Railway](https://railway.com)** | $5 credit, add a volume → bulletproof. |

> **Avoid for free:** Render (sleeps + wipes disk), Koyeb (no free tier for new
> accounts), Heroku (no free dynos), Fly.io (no free tier).
> See [dead free tiers](#-dead-free-tiers-honest-list).

---

## 📊 Compare all

| Platform | Link | Free tier | Sleep? | Disk safe? | Card? | Verdict |
|---|---|---|---|---|---|---|
| **Bot-Hosting.net** | [bot-hosting.net](https://bot-hosting.net) | 256 MB RAM · 512 MB disk | ❌ always on | ✅ | No | ⭐ Best free |
| **WispByte** | [wispbyte.com](https://wispbyte.com) | 256 MB · 1 GB | ❌ | ✅ | No | ⭐ Best free |
| **Pella** | [pella.app](https://www.pella.app) | 100 MB · 5 GB | ❌ | ✅ | No | ✅ Good |
| **JustRunMy** | [justrunmy.app](https://justrunmy.app) | 0.25 GB · 0.3 GB disk | ❌ | ⚠️ backup | No | ✅ Good |
| **Leapcell** | [leapcell.io](https://leapcell.io) | 3 vCPU · 4 GB | ❌ | ⚠️ check | No | ✅ Generous |
| **Serv00** | [serv00.com](https://serv00.com) | 512 MB · 3 GB (FreeBSD) | ❌ | ✅ | No | ⚠️ FreeBSD quirks |
| **Railway** | [railway.com](https://railway.com) | $5 credit | ❌ | ✅ w/ volume | Yes | ✅ Great |
| **Render** | [render.com](https://render.com) | web (free) / worker (paid) | ✅ fixable (run.py) | ⚠️ paid disk | Yes | ⚠️ see [Path A/B](#-render) |
| **Fly.io** | [fly.io](https://fly.io) | ❌ none | ❌ | ✅ w/ volume | Yes | 💰 ~$3/mo |
| **Heroku** | [heroku.com](https://heroku.com) | ❌ none | ✅ fixable (run.py) | ❌ ephemeral | Yes | 💰 ~$5/mo |
| **Oracle Cloud** | [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) | 4 ARM · 24 GB **forever** | ❌ | ✅ | Yes (verify) | 🏆 Best overall |
| **Hetzner** | [hetzner.com](https://www.hetzner.com) | ❌ | ❌ | ✅ | Yes | 💰 €4/mo, excellent |
| **Any VPS** | DigitalOcean, Contabo… | ❌ | ❌ | ✅ | Yes | ✅ Full control |

---

## 🔑 The config — same for every platform

Five values. Put them in `bot.py`'s `SETTINGS` dict **or** in env vars — never both.

```ini
BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxx
CHEAP_API_KEY=sk_live_xxxxxxxxxxxx
ADMIN_IDS=5551234567
UPI_ID=myshop@upi
SUPPORT_USERNAME=@mysupport
```

Where to get them:

| Value | Source |
|---|---|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) → `/newbot` |
| `CHEAP_API_KEY` | [cheap-api.godhosting.online](https://cheap-api.godhosting.online) → Console → API Keys |
| `ADMIN_IDS` | [@userinfobot](https://t.me/userinfobot) → your numeric id |
| `UPI_ID` / `UPI_NAME` | your UPI |
| `SUPPORT_USERNAME` | `@yoursupport` |

**Start command everywhere:** `python bot.py`
**Install command everywhere:** `pip install -r requirements.txt`

---

# 🧭 Platform guides

---

## 🥇 Bot-Hosting.net

🔗 **<https://bot-hosting.net>** · Free 256 MB RAM · 0.2 vCPU · 512 MB disk · no card

> Free plan needs a **manual renewal every 4 days** in the panel. Set a reminder.

### Steps

**1.** Sign up at <https://bot-hosting.net> → verify email

**2.** Dashboard → **New Deployment** (or **Create Bot**)

**3.** Choose:
- Runtime → **Python**
- Source → **GitHub** (connect your GitHub) **or** **Archive** (upload zip)
- If GitHub: pick `ChocolateGodex/cheap-api-bot`, branch `main`
- Main file / start file → **`bot.py`**

**4.** **Startup / Command** field → set exactly:

```bash
python bot.py
```

**5.** **Environment Variables** tab → add:

```
BOT_TOKEN         = 123456789:AA...
CHEAP_API_KEY     = sk_live_...
ADMIN_IDS         = 5551234567
UPI_ID            = myshop@upi
SUPPORT_USERNAME  = @mysupport
PYTHONUNBUFFERED  = 1
```

**6.** Press **Start** / **Deploy**

**7.** Open **Console** → you should see:

```
✅ Bot is running! 100% premium button UI.
```

If you see `No module named telegram`, the dependencies didn't install. Console me run:

```bash
pip install -r requirements.txt
```

then restart.

### Tips

- **Disk persists** here — `cheapapi_bot.db` survives restarts. Good.
- Free plan expiry: panel me **Renew** button dabao har 4 din me.
- Zip upload kar rahe ho to sirf `bot.py` + `requirements.txt` + `assets/` bhejo (no `.git`, no `.db`).

---

## 🥈 WispByte

🔗 **<https://wispbyte.com>** · Free 256 MB RAM · 1 GB disk · Pterodactyl-style panel

### Steps

**1.** Sign up at <https://wispbyte.com>

**2.** **Create Server** → category: **Bots** → choose **Python** egg/runtime

**3.** Plan: **Free**

**4.** Server create hone ke baad open karo → **Startup** tab

Fill in:

| Field | Value |
|---|---|
| **Startup Command** | `python bot.py` |
| **Additional Python Packages** | `python-telegram-bot pyrogram tgcrypto httpx qrcode pillow python-dotenv` |

> "Additional Python Packages" is the reliable path — WispByte's egg may or may
> not auto-read `requirements.txt`.

**5.** **Files** tab → upload:
- `bot.py`
- `requirements.txt`
- `assets/logo.png` (optional)

**6.** **Startup → Variables** tab → add:

```
BOT_TOKEN         = 123456789:AA...
CHEAP_API_KEY     = sk_live_...
ADMIN_IDS         = 5551234567
UPI_ID            = myshop@upi
SUPPORT_USERNAME  = @mysupport
```

**7.** **Console** tab → **Start**

### Tips

- Disk persists ✅ — DB safe.
- Console me `✅ Bot is running!` dikhna chahiye.
- If `pip` fails: Console me `pip install -r requirements.txt` manually chalao.
- Egg Python 3.12 deta hai — `python-telegram-bot 20+` fine.

---

## 💎 Pella

🔗 **<https://www.pella.app>** · Free 0.1 CPU · 100 MB RAM · 5 GB disk · no card

> 100 MB RAM is tight. This bot idles at ~50 MB, so it fits — but don't run
> anything else on the same server. The **Nano plan ($3/year)** gives 256 MB and
> is genuinely worth it.

### Steps

**1.** Sign up at <https://www.pella.app>

**2.** **Create Server** → Runtime: **Python** → Plan: **Free** (or Nano)

**3.** Region: closest to your users (India → EU/US both fine)

**4.** Server ready hone pe → **File Manager** kholo

**5.** Upload: `bot.py`, `requirements.txt`

**6.** **Console** tab → run:

```bash
pip install --no-cache-dir -r requirements.txt
python bot.py
```

**7.** Agar panel **Startup Command** maange:

```bash
python bot.py
```

### Tips

- Disk persists ✅ (5 GB — sabse zyada free me).
- Pella ka console SSH/SFTP deta hai — bade uploads ke liye wahi use karo.
- RAM 100 MB hai, so `Pillow` + `pyrogram` + `httpx` sab load honge but barely.
  Agar OOM mile → Nano plan lo.

---

## 💎 JustRunMy.app

🔗 **<https://justrunmy.app>** · Free 0.15 vCPU · 0.25 GB RAM · 0.3 GB disk · 1 app · **always-on**

### Steps (Zip upload — easiest)

**1.** Zip banao — **sirf** ye files:

```
bot.py
requirements.txt
```

> No `.git`, no `__pycache__`, no `.db`.

**2.** Sign up at <https://justrunmy.app>

**3.** **Create Application** → Deployment method: **Zip**

**4.** Base image / Runtime: **Python**

**5.** Upload zip

**6.** **Environment Variables** → add the five values

**7.** **Start command**:

```bash
python bot.py
```

Agar auto-install na ho:

```bash
sh -c "pip install -r requirements.txt && python bot.py"
```

**8.** **Deploy**

### Steps (Git)

Repo connect karo → same start command → deploy.

### Steps (Docker)

Repo me pehle se `Dockerfile` hai — deployment method **Docker** chuno, kuch aur nahi karna.

### Tips

- ⚠️ Container restart pe disk reset ho sakta hai → **`cheapapi_bot.db` ka backup lo**.
- 0.3 GB disk chhota hai. `No space left on device` aaye to `__pycache__` delete karo.

---

## 🆓 Leapcell

🔗 **<https://leapcell.io>** · Free 3 vCPU · 4 GB RAM · no card

> Sabse generous free resources. Python native, Git deploy.

### Steps

**1.** Sign up at <https://leapcell.io> (GitHub se login)

**2.** **Create Service** / **New Project**

**3.** Connect GitHub → select `cheap-api-bot`

**4.** Runtime: **Python**

**5.** **Build command**:

```bash
pip install -r requirements.txt
```

**6.** **Start command**:

```bash
python bot.py
```

**7.** **Environment Variables** → add the five values

**8.** **Deploy**

### Tips

- 4 GB RAM = zero memory worries.
- Disk persistence platform ke plan pe depend karta hai — deploy ke baad check
  karo ki `cheapapi_bot.db` restart ke baad bacha hai. Backup script chalao.
- Bot ko HTTP port ki zarurat nahi — agar panel "port" maange, koi bhi value
  (like `8080`) daal do, bot use nahi karta.

---

## 🆓 Serv00

🔗 **<https://serv00.com>** · Free FreeBSD shell · 512 MB RAM · 3 GB SSD · SSH access

> Real shell access, free forever. But it's **FreeBSD**, so a couple of packages
> need care.

### Steps

**1.** Sign up at <https://serv00.com> — approval me time lag sakta hai

**2.** SSH karo:

```bash
ssh youruser@s1.serv00.com
```

**3.** Python setup:

```bash
mkdir -p ~/cheapapi && cd ~/cheapapi
python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip
```

**4.** Upload files (local se):

```bash
scp bot.py requirements.txt youruser@s1.serv00.com:~/cheapapi/
```

**5.** Install:

```bash
cd ~/cheapapi
.venv/bin/pip install -r requirements.txt
```

**6.** `.env` banao:

```bash
nano .env
```

```
BOT_TOKEN=...
CHEAP_API_KEY=...
ADMIN_IDS=...
UPI_ID=...
SUPPORT_USERNAME=@mysupport
```

**7.** Test run:

```bash
.venv/bin/python bot.py
```

**8.** Background me chalao (SSH band hone pe bhi chale):

```bash
pkg install tmux    # ya: use `screen`
tmux new -s bot
.venv/bin/python bot.py
# Ctrl+B, D  → detach
```

Ya `cron` se `@reboot` pe start karo.

### Tips

- `tgcrypto` FreeBSD pe compile nahi hota → `requirements.txt` se hata do,
  bot bina uske bhi chalta hai (bas thoda slow encrypt/decrypt).
- Disk persists ✅ — 3 GB.
- Serv00 idle processes ko kill karta hai — tmux/screen use karna zaruri hai.

---

## 🟡 Railway

🔗 **<https://railway.com>** · $5 free credit · volume support

### Steps (CLI — fastest)

**1.** Install CLI:

```bash
npm i -g @railway/cli
```

**2.** Login + init:

```bash
railway login
railway init
```

**3.** Env vars:

```bash
railway variables set BOT_TOKEN=123456789:AA...
railway variables set CHEAP_API_KEY=sk_live_...
railway variables set ADMIN_IDS=5551234567
railway variables set UPI_ID=myshop@upi
railway variables set SUPPORT_USERNAME=@mysupport
```

**4.** Volume (warna DB wipe hoga):

```bash
railway volume add --mount-path /data
railway variables set DB_PATH=/data/cheapapi_bot.db
```

**5.** Deploy:

```bash
railway up
```

### Steps (Dashboard)

**1.** <https://railway.com> → **New Project** → **Deploy from GitHub repo**

**2.** Repo select karo — `railway.json` auto-read hoga

**3.** **Variables** tab → five values + `DB_PATH=/data/cheapapi_bot.db`

**4.** **Settings → Volumes → New Volume** → mount at **`/data`**

**5.** Deploy

### Tips

- `railway.json` already repo me hai (`startCommand: python bot.py`)
- `runtime.txt` Python 3.12 pin karta hai
- Volume ke bina **har deploy pe users gayab** — mat bhoolna

---

## 🟠 Render

🔗 **<https://render.com>** · worker = paid · free web service **sleeps + wipes**

Render's free tier sleeps after 15 minutes. **Two ways to fix it:**

- **Free:** deploy as a *Web Service* with `python run.py` + a free pinger on
  `/health` → [Stop the sleep → Render](#-render)
- **Paid:** deploy as a *Worker* (never sleeps) + a 1 GB disk (data survives) →
  the blueprint below

Pick A if you have $0. Pick B if you have ~$7/month and want it bulletproof.

### Path A — Free, no sleep (web service + run.py)

**1.** Push the repo (already contains `run.py`)

**2.** <https://render.com> → **New** → **Web Service**

**3.** Connect repo · Runtime **Python 3**

**4.** Build Command:

```bash
pip install -r requirements.txt
```

**5.** Start Command:

```bash
python run.py
```

**6.** **Environment** →

```
BOT_TOKEN         = 123456789:AA...
CHEAP_API_KEY     = sk_live_...
ADMIN_IDS         = 5551234567
UPI_ID            = myshop@upi
SUPPORT_USERNAME  = @mysupport
KEEPALIVE_URL     = https://your-app.onrender.com
```

> `KEEPALIVE_URL` must be your own Render URL — copy it after the first deploy,
> paste it in Environment, and Render auto-restarts.

**7.** Free pinger so 15-minute sleep never triggers:

- <https://cron-job.org> → new cronjob → URL `https://your-app.onrender.com/health`
  → every **5 minutes**

> The free filesystem is wiped on redeploy → **take DB backups**
> (Admin panel → Backup, or `cp cheapapi_bot.db backup.db`).

### Path B — Paid Worker + disk (recommended)

### Steps (Blueprint — recommended)

**1.** <https://render.com> → **New** → **Blueprint**

**2.** Connect repo — `render.yaml` auto-detect ho jayega

**3.** **Apply** → Render creates the worker + 1 GB disk

**4.** **Environment** → five values bharo (`sync: false` wali)

**5.** Deploy

### Steps (Manual)

**1.** **New** → **Worker** (not Web Service)

**2.** Repo connect → Runtime **Python 3**

**3.** Build: `pip install -r requirements.txt`
   Start: `python bot.py`

**4.** **Environment** → five values + `DB_PATH=/var/data/cheapapi_bot.db`

**5.** **Disks** → **Add Disk** → mount `/var/data`, size 1 GB

**6.** Deploy

### Why worker?

A worker has no HTTP port, never idles for lack of traffic, and is exactly what a
polling bot is. A Web Service would need a dummy HTTP server — pointless.

### Cost

Worker `starter` ≈ $7/mo + disk ~$0.25/GB. If that's too much, use Bot-Hosting
or a VPS.

---

## 🔵 Fly.io

🔗 **<https://fly.io>** · no free tier (~$3/mo for 512 MB)

### Steps

**1.** Install `flyctl`:

```bash
curl -L https://fly.io/install.sh | sh
```

**2.** Login (card required now):

```bash
fly auth signup
```

**3.** Repo folder me:

```bash
fly launch --no-deploy
```

Prompts:
- App name → `cheapapi-bot`
- Region → `bom` (Mumbai) or `sin` (Singapore)
- Postgres/Redis → **No**
- Deploy now → **No**

**4.** Volume banao (DB ke liye):

```bash
fly volumes create bot_data --size 1 --region bom
```

**5.** `fly.toml` me add karo:

```toml
[mounts]
  source = "bot_data"
  destination = "/app/data"

[env]
  DB_PATH = "/app/data/cheapapi_bot.db"
```

**6.** Secrets:

```bash
fly secrets set BOT_TOKEN=123456789:AA... \
  CHEAP_API_KEY=sk_live_... \
  ADMIN_IDS=5551234567 \
  UPI_ID=myshop@upi \
  SUPPORT_USERNAME=@mysupport
```

**7.** Deploy:

```bash
fly deploy
fly logs
```

### Stop the idle shutdown

Fly machines stop when idle **by default**. This is the single most important
step — without it your bot sleeps constantly.

Edit `fly.toml`:

```toml
app = "cheapapi-bot"
primary_region = "bom"

[build]

[[mounts]]
  source = "bot_data"
  destination = "/app/data"

[env]
  DB_PATH = "/app/data/cheapapi_bot.db"

# ── keep it awake ──
auto_stop_machines = false
min_machines_running = 1

[[vm]]
  memory = "512mb"
  cpu_kind = "shared"
  cpus = 1
```

Then:

```bash
fly deploy
fly scale count 1
fly status     # should show 1 machine "started"
```

**Remove the `[http_service]` block** if `fly launch` added one — this bot
doesn't need inbound HTTP.

### Tips

- `fly launch` repo ka `Dockerfile` use karega ✅
- `fly logs` se live output dekho
- Cost: ~$3/mo for 512 MB always-on

---

## 🟣 Heroku

🔗 **<https://heroku.com>** · no free dynos (~$5/mo Eco)

### Steps

**1.** Install CLI:

```bash
brew install heroku/brew/heroku     # mac
# or: https://devcenter.heroku.com/articles/heroku-cli
```

**2.** Login:

```bash
heroku login
```

**3.** Create app:

```bash
heroku create cheapapi-bot
```

**4.** Add a database-safe stack + buildpack:

```bash
heroku buildpacks:set heroku/python
```

**5.** Config vars:

```bash
heroku config:set BOT_TOKEN=123456789:AA...
heroku config:set CHEAP_API_KEY=sk_live_...
heroku config:set ADMIN_IDS=5551234567
heroku config:set UPI_ID=myshop@upi
heroku config:set SUPPORT_USERNAME=@mysupport
```

**6.** `Procfile` already hai (`worker: python bot.py`) — deploy:

```bash
git push heroku main
```

**7.** Scale the worker (not web):

```bash
heroku ps:scale web=0 worker=1
```

**8.** Logs:

```bash
heroku logs --tail
```

### Stop the 30-minute sleep

Eco dynos sleep after 30 min of no traffic. Fix:

**1.** `Procfile` change karo (`python run.py` instead of `bot.py`):

```
web: python run.py
```

**2.** Config var:

```bash
heroku config:set KEEPALIVE_URL=https://cheapapi-bot.herokuapp.com
```

**3.** Scale as a web dyno (not worker) so Heroku routes HTTP to it:

```bash
heroku ps:scale web=1 worker=0
```

**4.** Free pinger: <https://uptimerobot.com> → monitor
`https://cheapapi-bot.herokuapp.com/health` every **5 minutes**

> Even awake, Heroku's filesystem is **ephemeral** — DB resets on every restart.
> Add Heroku Postgres (bot is SQLite-only, so this needs code changes) or use
> another platform.

---

## 🏆 Oracle Cloud — Always Free VPS

🔗 **<https://www.oracle.com/cloud/free/>** · 4 ARM cores · 24 GB RAM · **free forever**

> The best genuinely-free option. Real VM, no sleep, no wipe, full root.
> Signup is strict (card for verification, never charged on Always Free).

### Steps

**1.** Sign up at <https://www.oracle.com/cloud/free/>

**2.** Region chuno: **Mumbai (ap-mumbai-1)** for lowest latency from India

**3.** **Create Instance**:
- Shape: **VM.Standard.A1.Flex** (Ampere ARM)
- OCPU: 1 · RAM: 6 GB (up to 4 cores / 24 GB allowed)
- Image: **Ubuntu 22.04**
- Boot volume: 50 GB
- SSH key upload karo

**4.** Instance ready → note the **public IP**

**5.** SSH:

```bash
ssh ubuntu@YOUR_IP
```

**6.** Setup:

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
mkdir -p /opt/cheapapi-bot && cd /opt/cheapapi-bot
```

**7.** Transfer files from your laptop:

```bash
scp bot.py requirements.txt ubuntu@YOUR_IP:/opt/cheapapi-bot/
```

**8.** Install:

```bash
cd /opt/cheapapi-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**9.** `.env`:

```bash
nano .env
```

```
BOT_TOKEN=123456789:AA...
CHEAP_API_KEY=sk_live_...
ADMIN_IDS=5551234567
UPI_ID=myshop@upi
SUPPORT_USERNAME=@mysupport
```

**10.** systemd service:

```bash
sudo tee /etc/systemd/system/cheapapi-bot.service > /dev/null <<'EOF'
[Unit]
Description=Cheap API Bot
After=network-online.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/cheapapi-bot
EnvironmentFile=/opt/cheapapi-bot/.env
ExecStart=/opt/cheapapi-bot/.venv/bin/python /opt/cheapapi-bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now cheapapi-bot
```

**11.** Logs:

```bash
sudo journalctl -u cheapapi-bot -f
```

### Tips

- Oracle free instances **reclaim** kar sakta hai if idle — bot chal raha hai so fine.
- Security list me port 22 open rakho; bot ke liye koi inbound port nahi chahiye.
- Nightly backup:

```bash
crontab -e
# add:
0 3 * * * cp /opt/cheapapi-bot/cheapapi_bot.db /opt/cheapapi-bot/backup-$(date +\%F).db
```

---

## 🐳 Any VPS (Hetzner, DigitalOcean, Contabo…)

Same as Oracle steps — bas SSH user `root` ya `debian` hoga.

| Provider | Link | Cheapest |
|---|---|---|
| **Hetzner** | [hetzner.com](https://www.hetzner.com/cloud) | €4.35/mo (2 GB) — best value |
| **DigitalOcean** | [digitalocean.com](https://www.digitalocean.com) | $4/mo |
| **Contabo** | [contabo.com](https://contabo.com) | €4.50/mo (8 GB!) |
| **LightNode** | [lightnode.com](https://www.lightnode.com) | $7/mo |
| **RackNerd** | [racknerd.com](https://www.racknerd.com) | $11/year |

Docker wala shortcut:

```bash
docker run -d --name cheap-api-bot --restart unless-stopped \
  -e BOT_TOKEN=... -e CHEAP_API_KEY=... -e ADMIN_IDS=... \
  -e UPI_ID=... -e SUPPORT_USERNAME=@mysupport \
  -v cheapapi_data:/app/data \
  $(docker build -q .)
```

Ya compose:

```bash
docker compose up -d
docker compose logs -f
```

---

## 😴 Stop the sleep — platform by platform

Free tiers sleep when nothing hits them. This bot **polls Telegram**, so if the
host sleeps the bot goes silent. Here's how to keep it awake on each platform.

Two tools you can use:

1. **`run.py`** (included in this repo) — a launcher that serves `/health` and
   pings its own public URL so the platform never marks it idle.
2. **External uptime pingers** — free services that hit your URL on a schedule.

---

### Option 1 — `run.py` (works on Render, Koyeb, Railway, Heroku)

Change the start command from `python bot.py` to:

```bash
python run.py
```

Then set one more env var:

```ini
KEEPALIVE_URL=https://your-app.onrender.com   # your public URL, no trailing slash
```

That's it. `run.py`:

- binds `$PORT` and answers `GET /health` with `{"status":"ok"}`
- pings `<KEEPALIVE_URL>/health` every 4 minutes
- runs `bot.main()` in a thread — **bot.py is never modified**
- keeps `/health` alive even if the bot itself fails to start (so you can debug)

Tune the interval if your platform allows it:

```ini
KEEPALIVE_INTERVAL=180    # seconds, default 240
```

> **Check it works:** open `https://your-app.onrender.com/health` in a browser.
> You should see `uptime_seconds` climbing every time you refresh.

---

### Option 2 — External pingers (zéro code, works anywhere)

Free services that hit a URL every N minutes:

| Service | Link | Free limit | Notes |
|---|---|---|---|
| **UptimeRobot** | [uptimerobot.com](https://uptimerobot.com) | 50 monitors · **5 min** interval | Most reliable, classic choice |
| **cron-job.org** | [cron-job.org](https://cron-job.org) | unlimited · **1 min** interval | Fastest free interval |
| **Better Stack** | [betterstack.com/uptime](https://betterstack.com/uptime) | 10 monitors · 3 min | Nice dashboards |
| **Freshping** | [freshworks.com/freshping](https://www.freshworks.com/freshping/) | 50 monitors · 1 min | Good for many bots |

**Setup (UptimeRobot — 2 minutes):**

1. Sign up free at <https://uptimerobot.com>
2. **Add New Monitor**
3. Monitor Type → **HTTP(s)**
4. Friendly Name → `cheap-api-bot`
5. URL → `https://your-app.onrender.com/health`
6. Monitoring Interval → **5 minutes**
7. **Create Monitor**

**Setup (cron-job.org — 1 minute, faster interval):**

1. Sign up at <https://cron-job.org>
2. **Create cronjob**
3. Title → `keepalive`
4. URL → `https://your-app.onrender.com/health`
5. Schedule → **every 1 minute**
6. **Create**

> ⚠️ Render free web services sleep after **15 min**, so a 5-minute pinger is
> enough. Koyeb sleeps after **1 hour**, so even hourly works.

---

### Option 3 — Platform-specific tricks

#### Render

Render's free **web service** sleeps after 15 minutes. Two ways out:

**A. Use `run.py` + a pinger (free)**

```
Start Command: python run.py
KEEPALIVE_URL: https://your-app.onrender.com
```

plus UptimeRobot hitting `/health` every 5 min. Free, works, but the service
still restarts occasionally and **the disk is wiped** — so keep DB backups.

**B. Upgrade to a paid Worker (no sleep, with disk)**

`render.yaml` in this repo already does this — `type: worker` + 1 GB disk.
Worker never sleeps because there is no "idle" concept for a background process.

```ini
DB_PATH=/var/data/cheapapi_bot.db
```

#### Koyeb

Free instance sleeps after **1 hour** without traffic.

**Fix:** deploy as **Web Service** with `run.py`, then:

```
Start Command: python run.py
KEEPALIVE_URL: https://your-app.koyeb.app
PORT: 8000
```

Koyeb gives `$PORT` automatically — `run.py` reads it. Add a UptimeRobot monitor
at 5-minute interval. Koyeb also has a **"Scale to zero"** toggle in service
settings — **turn it off**.

#### Railway

Railway doesn't sleep while you have credit, but free/trial projects can.
Turn off "Serverless" / app sleeping in service settings:

**Service → Settings → Deploy → uncheck "Serverless"**

If you're on the trial plan, add `run.py` + pinger as insurance.

#### Heroku

Eco dynos sleep after **30 minutes** of inactivity.

```bash
heroku ps:scale web=1 worker=0
```

Then set the start command to `python run.py` (via Procfile) and ping the
`*.herokuapp.com/health` URL with UptimeRobot every 5 min.

> Even awake, Heroku's filesystem is ephemeral — balance reset on every restart.
> Unless you add Postgres, prefer another platform.

#### Fly.io

Machines stop when idle by default. In `fly.toml`:

```toml
auto_stop_machines = false
min_machines_running = 1
```

Then:

```bash
fly deploy
```

Also remove any `[http_service]` block — this bot doesn't need one.

#### JustRunMy

No sleep at all — it's container-based and always-on. Nothing to do. ✅

#### Bot-Hosting.net · WispByte · Pella · Serv00 · VPS

No sleep. They run a real process, not a request-triggered service. ✅

> Bot-Hosting.net's free plan does require a **manual renewal every 4 days** —
> that's account renewal, not process sleep. Panel me reminder laga lo.

---

### Quick decision table

| Platform | Sleeps? | What to do |
|---|---|---|
| Bot-Hosting.net | ❌ | nothing (renew every 4 days) |
| WispByte | ❌ | nothing |
| Pella | ❌ | nothing |
| JustRunMy | ❌ | nothing |
| Serv00 | ❌ | use `tmux` (idle SSH gets killed, not the process) |
| Oracle / VPS | ❌ | nothing |
| **Render (free web)** | ✅ 15 min | `run.py` + pinger, or paid worker |
| **Koyeb** | ✅ 1 hour | `run.py` + pinger, disable scale-to-zero |
| **Railway (trial)** | ⚠️ | disable Serverless in settings |
| **Heroku Eco** | ✅ 30 min | `python run.py` + pinger |
| **Fly.io** | ✅ idle | `auto_stop_machines = false` |

---

## ☠️ Dead free tiers (honest list)

Roz "free hosting" articles purane ho jate hain. Ye **2026 me free nahi hain**:

| Platform | Status |
|---|---|
| **Heroku** | Free dynos killed Nov 2022. Eco = $5/mo |
| **Fly.io** | No free tier for new accounts. $1 trial, 7 days |
| **Koyeb** | Free instance sleeps after 1h; new accounts not accepted on free plan |
| **PythonAnywhere** | Free tier cut Jan 2026 (no always-on tasks) |
| **Render** | Free = web service only → sleeps 15 min + wipes disk |
| **Glitch / Cyclic / Deta** | Shut down |
| **Replit** | Free repls sleep; Deployments are paid |
| **Serverless (Vercel, Cloudflare Workers, Deno Deploy, Cloud Run)** | Mechanically impossible — this bot polls, it doesn't serve HTTP |

> If a blog says "free forever", assume it's outdated until you check the
> provider's own pricing page.

---

## 🔧 Troubleshooting

| Symptom | Fix |
|---|---|
| `No module named telegram` | `pip install -r requirements.txt` |
| `BOT_TOKEN missing` | Env var set karo, ya `bot.py` ke `SETTINGS` dict me bharo |
| Bot online but silent | Token galat, ya same token do jagah chal raha hai (polling conflict) |
| `Conflict: terminated by other getUpdates` | Purana process band karo — ek token, ek process |
| `No space left on device` | `__pycache__`, `*.db-journal` delete karo |
| Users' balance reset after deploy | Disk wipe hua — volume/disk attach karo (Railway `/data`, Render `/var/data`) |
| OOM / killed at startup | RAM kam hai — `Pillow`/`pyrogram` heavy hain; Pella Nano ya WispByte lo |
| `database is locked` | WAL mode on hai, phir bhi aaye to `DB_PATH` network drive pe na rakho |
| Bot dies every few days | Free plan renewal (Bot-Hosting: har 4 din) |

### Health check

```bash
# console me ye line aaye to bot up hai
✅ Bot is running! 100% premium button UI.
```

Telegram pe `/start` bhejo — reply aaya to sab theek.

### Backup (kabhi bhi, kahin bhi)

```bash
cp cheapapi_bot.db backup-$(date +%F).db
```

Ya bot ke andar: **Admin panel → Backup** button → Telegram pe file aa jayegi.

---

## 📁 Config files in this repo

| File | Kiske liye |
|---|---|
| `render.yaml` | Render blueprint (worker + 1 GB disk) |
| `railway.json` | Railway build/deploy |
| `Dockerfile` | Any Docker host + Fly.io |
| `docker-compose.yml` | Local / VPS with volume |
| `runtime.txt` | Python 3.12 pin (Nixpacks, Render) |
| `Procfile` | Heroku / buildpack hosts (`worker: python bot.py`) |
| `app.json` | One-click deploy metadata |
| `.dockerignore` | Secrets + DB image me na jaye |

---

<div align="center">

### 🏆 TL;DR

**Free & reliable** → [Bot-Hosting.net](https://bot-hosting.net) or [WispByte](https://wispbyte.com)
<br>
**Free & powerful** → [Oracle Cloud Always Free](https://www.oracle.com/cloud/free/)
<br>
**Paid & bulletproof** → [Railway](https://railway.com) or [Hetzner](https://www.hetzner.com/cloud)

<sub>Pick a host that keeps your disk. Your users' balances will thank you.</sub>

</div>
