# Security Policy

## Never commit these

| File / value | Why |
|---|---|
| `.env` | Contains `BOT_TOKEN`, `CHEAP_API_KEY`, UPI details |
| `*.db` | User data, wallet balances, orders |
| `*.session` | Pyrogram session = full account access |

## If a secret leaks

1. **`BOT_TOKEN`** → [@BotFather](https://t.me/BotFather) → `/mybots` → Revoke token
2. **`CHEAP_API_KEY`** → revoke it in the Cheap API console → Keys, then issue a new one
3. **UPI ID leaked** → not critical by itself, but change `PAYMENT_PREFIX` so old UTRs don't match
4. **`*.session` leaked** → that Telegram account is fully compromised. Terminate all sessions in Telegram → Settings → Devices.

Rotating is mandatory — deleting the file or the commit is **not** enough,
because the value stays in git history.

## Run it safely

- Bot ko **non-root** user se chalao
- Server pe firewall, sirf `22` aur needed ports khule rakho
- `.env` file ka permission: `chmod 600 .env`
- Logs me token/keys print mat karo
