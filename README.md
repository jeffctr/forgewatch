# ForgeWatch

A local-network multi-printer monitoring and control platform for Moonraker/Klipper. Watches multiple printers simultaneously, fires Telegram alerts on events, and lets you control prints directly from your phone.

## Architecture

```
Moonraker (voron24)    Moonraker (voron02)
        |                       |
        └──────────┬────────────┘
                   ▼
          ForgeWatch Core          ← always-on Python service
          ├── Printer Connector Manager  (Moonraker WebSocket per printer)
          ├── Rule Engine               (alert rules evaluated on every state change)
          ├── Alert Deduplicator        (fingerprint + 300s cooldown)
          ├── Notification Router       (fans out to Telegram + WebSocket)
          ├── Telegram Bot              (polling model — no public URL required)
          └── REST + WebSocket API      (port 9092)
                   |
          ┌────────┴────────┐
          ▼                 ▼
  ForgeWatch Desktop    Telegram
  (Tauri + React)       alerts + commands
```

## Monorepo layout

```
apps/
  core/                Python FastAPI backend (Phase 1 — complete)
    forgewatch_core/
      api/             REST endpoints + WebSocket manager
      domain/          SQLModel DB models + schemas + services
      engine/          Rule engine, event bus, notification router
      integrations/    Moonraker client, Telegram bot, webcam
      persistence/     DB session, repositories, Alembic migrations
      config/          Settings (pydantic-settings) + structured logging
      shared/          Enums, errors, ID helpers
  desktop/             Tauri + React desktop client (Phase 2 — pending)
deploy/
  docker/
    Dockerfile.dev     Single-stage, hot-reload via volume mounts
    Dockerfile.prod    Multi-stage build, gunicorn
    compose.dev.yml    Postgres 16 + Redis 7 + core with hot-reload
    compose.prod.yml   Production compose
  systemd/             systemd unit for bare-metal installs
```

## Quick start (Docker dev)

**1. Copy and fill in env vars:**

```bash
cp .env.example .env
# Required: TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USER_IDS, API_SECRET_KEY
```

**2. Start the stack:**

```bash
make dev-up
```

API available at `http://localhost:9092`. Hot-reload is active — edits to `apps/core/forgewatch_core/` apply instantly.

**3. Register your printers:**

```bash
curl -X POST http://localhost:9092/api/v1/config/printers \
  -H "Content-Type: application/json" \
  -d '{
    "name": "voron24",
    "moonraker_url": "ws://192.168.XX.XX/websocket",
    "webcam_snapshot_url": "http://192.168.XX.XX/webcam/?action=snapshot",
    "webcam_stream_url": "http://192.168.XX.XX/webcam/?action=stream"
  }'
```

> **Note:** Use IP addresses, not `.local` hostnames — Docker bridge containers cannot resolve mDNS. Set DHCP reservations on your router for stable IPs.

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Yes | BotFather token |
| `TELEGRAM_ALLOWED_USER_IDS` | Yes | Comma-separated Telegram user IDs allowed to interact |
| `API_SECRET_KEY` | Yes | Secret for API auth |
| `DATABASE_URL` | Yes | PostgreSQL URL (dev compose sets this automatically) |
| `REDIS_URL` | No | Redis URL (optional, for future use) |
| `LOG_LEVEL` | No | `DEBUG` / `INFO` (default `INFO`) |
| `STALLED_PROGRESS_THRESHOLD_MINUTES` | No | Minutes without progress before alert (default 10) |
| `TEMP_DRIFT_THRESHOLD_CELSIUS` | No | °C below target before alert (default 5) |
| `TEMP_DRIFT_DURATION_SECONDS` | No | Seconds of sustained drift before alert (default 120) |

## Makefile commands

```bash
make dev-up          # Start dev stack (Postgres + Redis + core)
make dev-down        # Stop dev stack
make dev-build       # Rebuild dev image
make dev-restart     # Rebuild + restart core only
make dev-logs        # Follow core logs
make dev-shell       # Shell into core container
make dev-db-shell    # psql into Postgres

make migrate-dev     # Run alembic upgrade head (dev)
make makemigration MSG='your message'  # Generate new migration

make prod-up         # Start production stack
make prod-down       # Stop production stack
make prod-logs       # Follow production logs
```

## REST API

Base URL: `http://localhost:9092/api/v1`

| Method | Path | Description |
|---|---|---|
| `GET` | `/printers` | List all printers with live state |
| `GET` | `/printers/{id}` | Single printer with state |
| `PATCH` | `/printers/{id}` | Update printer (name, URL, etc.) — reconnects if URL changes |
| `DELETE` | `/printers/{id}` | Remove printer |
| `GET` | `/printers/{id}/state` | Live state only |
| `GET` | `/config/printers` | List configured printers (no state) |
| `POST` | `/config/printers` | Register a new printer (starts connector immediately) |
| `DELETE` | `/config/printers/{id}` | Unregister printer (stops connector) |
| `GET` | `/alerts` | List alerts |
| `POST` | `/alerts/{id}/ack` | Acknowledge an alert |
| `POST` | `/printers/{id}/pause` | Pause print |
| `POST` | `/printers/{id}/resume` | Resume print |
| `POST` | `/printers/{id}/cancel` | Cancel print |
| `GET` | `/health` | Health check |

Interactive docs: `http://localhost:9092/docs`

## Telegram commands

All commands accept the **printer name** (e.g. `voron24`) — case-insensitive. You can also pass the printer UUID.

| Command | Description |
|---|---|
| `/printers` | List all registered printers and their connection state |
| `/status` | Full status of all printers (temps, print state, progress) |
| `/status <name>` | Status of a specific printer |
| `/snapshot <name>` | Fetch and send a webcam snapshot |
| `/pause <name>` | Pause the current print |
| `/resume <name>` | Resume a paused print |
| `/cancel <name>` | Cancel the current print (asks for confirmation) |
| `/help` | Show command list |

### Telegram alerts

Alerts are sent automatically when the rule engine detects a state change. Each alert is deduplicated — the same alert won't fire again for 300 seconds.

| Emoji | Event |
|---|---|
| 🟢 | Printer reconnected |
| 🔴 | Printer disconnected |
| 🚨 | Klippy error |
| ⚫ | Klippy shutdown |
| ⚠️ | Print paused |
| ⚠️ | Print cancelled |
| 🚨 | Print progress stalled |
| 🚨 | Temperature drift (extruder or bed) |

## Alert rules

| Rule | Trigger |
|---|---|
| Connection lost | Printer enters `disconnected` or `reconnecting` state |
| Connection restored | Printer returns to `connected` — also clears the disconnect cooldown |
| Klippy error/shutdown | Klippy reports `error` or `shutdown` state |
| Print paused | Print enters `paused` state (non-system pause) |
| Print cancelled | Print enters `cancelled` state |
| Stalled progress | No progress change for N minutes while printing (configurable) |
| Temp drift | Actual temp is more than N°C below target for more than M seconds while printing |

## Key design decisions

- **Polling Telegram bot** — no public HTTPS endpoint required. Works entirely on LAN.
- **IP addresses for printers** — Docker bridge containers can't resolve `.local` mDNS hostnames. Use DHCP reservations on your router for stable IPs, then register with IP.
- **Runtime printer registration** — `POST /config/printers` starts the Moonraker WebSocket connector immediately without restarting the service. `PATCH` with a new URL reconnects automatically.
- **In-memory state + Postgres** — live printer state lives in `PrinterStateStore` (in-memory for speed). Alerts, command logs, and printer config are persisted to Postgres.
- **Alert deduplication** — fingerprint-based (`printer_id:alert_type`). When a reconnect alert fires, the disconnect fingerprint is cleared so the next disconnect alerts immediately.

## Milestones

| # | Milestone | Status |
|---|---|---|
| 1 | Core backend + Telegram alerts + webcam snapshots | ✅ Complete |
| 2 | Desktop app + native notifications (Tauri + React) | Pending |
| 3 | Vision heuristics — spaghetti / layer shift detection | Pending |
| 4 | Stronger control flows + audit log UI | Pending |
| 5 | ML-assisted anomaly detection | Pending |
