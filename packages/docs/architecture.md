# ForgeWatch Architecture

See `project_goal.md` in the repository root for the full specification.

## Component diagram

```
Moonraker WS  ──►  MoonrakerClient  ──►  PrinterStateStore
                                   └──►  EventBus
                                              │
                                         RuleRunner
                                              │
                                        NotificationRouter
                                         ├── TelegramBotAdapter
                                         └── WebSocket broadcast
```

## Data flow

1. `MoonrakerClient` maintains a persistent websocket per printer
2. On each `notify_status_update`, it calls `on_state_update(PrinterStateUpdate)`
3. `main.py` handler applies the update to `PrinterStateStore`
4. `RuleRunner.evaluate(state)` runs all rules
5. Firing rules produce `RuleResult` → `AlertDeduplicator` → `Alert`
6. `EventBus` publishes `alert.created`
7. `NotificationRouter` dispatches to Telegram + WebSocket subscribers

## Phase 1 rules

| Rule | Triggers on |
|------|------------|
| ConnectionLostRule | `connection_state == DISCONNECTED` |
| KlippyErrorRule | `klippy_state in (SHUTDOWN, ERROR)` |
| PrintPausedRule | `print_state == PAUSED and not paused_by_system` |
| PrintCancelledRule | `print_state == CANCELLED` |
| StalledProgressRule | No progress for N minutes while printing |
| TempDriftRule | Temp below target by threshold for duration |
