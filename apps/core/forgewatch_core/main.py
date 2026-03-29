"""
ForgeWatch Core — FastAPI application factory.
"""

from contextlib import asynccontextmanager
from typing import Optional

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from forgewatch_core.api.router import api_router, ws_manager
from forgewatch_core.api.ws.events import WSEventType
from forgewatch_core.config.logging import configure_logging
from forgewatch_core.config.settings import get_settings
from forgewatch_core.domain.alerts.models import Alert
from forgewatch_core.domain.commands.service import CommandService
from forgewatch_core.domain.printers.service import PrinterStateStore
from forgewatch_core.engine.event_bus import EventBus, Topics
from forgewatch_core.engine.notifications.cooldowns import CooldownManager
from forgewatch_core.engine.notifications.dedupe import AlertDeduplicator
from forgewatch_core.engine.notifications.router import NotificationRouter
from forgewatch_core.engine.rule_runner import RuleRunner, build_default_rules
from forgewatch_core.integrations.moonraker.connector_manager import (
    PrinterConnectorManager,
)
from forgewatch_core.persistence.db import create_db_and_tables, engine
from forgewatch_core.persistence.repositories.printers import PrinterRepository

log = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    log.info("ForgeWatch Core starting up")

    # ── Database ──
    create_db_and_tables()

    # ── Core services ──
    event_bus = EventBus()
    state_store = PrinterStateStore()
    cooldowns = CooldownManager()
    deduplicator = AlertDeduplicator(cooldown_seconds=300)
    rule_runner = RuleRunner(
        rules=build_default_rules(
            stalled_minutes=settings.stalled_progress_threshold_minutes,
            temp_threshold=settings.temp_drift_threshold_celsius,
            temp_duration=settings.temp_drift_duration_seconds,
        ),
        deduplicator=deduplicator,
        event_bus=event_bus,
    )

    # ── Notification router ──
    notification_router = NotificationRouter(cooldowns)

    # ── Alert event handler ──
    async def on_alert_created(alert: Alert):
        await notification_router.dispatch(alert)
        await ws_manager.broadcast(
            WSEventType.ALERT_CREATED,
            {
                "id": alert.id,
                "printer_id": alert.printer_id,
                "type": alert.type,
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.message,
            },
        )

    event_bus.subscribe(Topics.ALERT_CREATED, on_alert_created)

    # ── Printer connector manager (owns all Moonraker WS + command clients) ──
    connector_manager = PrinterConnectorManager(
        state_store=state_store,
        rule_runner=rule_runner,
        event_bus=event_bus,
        ws_broadcast=ws_manager,
    )

    # ── Command service ──
    command_service = CommandService(
        connector_manager=connector_manager,
        state_store=state_store,
        db_engine=engine,
        event_bus=event_bus,
    )

    # ── Expose on app.state for route handlers ──
    app.state.printer_state_store = state_store
    app.state.command_service = command_service
    app.state.connector_manager = connector_manager
    app.state.event_bus = event_bus
    app.state.cooldowns = cooldowns

    # ── Connect printers already in DB ──
    with Session(engine) as session:
        printers = PrinterRepository(session).list_all(enabled_only=True)

    for printer in printers:
        await connector_manager.connect_printer(printer)

    # ── Telegram bot ──
    telegram_adapter = None
    if settings.telegram_enabled:
        from forgewatch_core.integrations.telegram.bot import TelegramBotAdapter
        from forgewatch_core.integrations.telegram.handlers import TelegramHandlers

        tg_handlers = TelegramHandlers(
            allowed_ids=settings.telegram_allowed_user_ids_list,
            state_store=state_store,
            command_service=command_service,
            db_engine=engine,
        )
        telegram_adapter = TelegramBotAdapter(
            token=settings.telegram_bot_token,
            allowed_user_ids=settings.telegram_allowed_user_ids_list,
            handlers=tg_handlers,
            chat_ids=settings.telegram_allowed_user_ids_list,
        )
        notification_router.register_channel(telegram_adapter.send_alert)
        await telegram_adapter.start_polling()
        log.info("Telegram bot started")

    log.info("ForgeWatch Core ready", printers=len(printers))
    yield

    # ── Shutdown ──
    log.info("ForgeWatch Core shutting down")
    await connector_manager.stop_all()
    if telegram_adapter:
        await telegram_adapter.stop()
    log.info("Shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="ForgeWatch Core",
        version="0.1.0",
        description="Multi-printer Moonraker monitoring service",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


app = create_app()
