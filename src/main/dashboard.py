# pyright: reportUnusedCallResult=false
# ^ ignore discarded variable call in pyright
from dataclasses import dataclass
from typing import Any
from nicegui import ui

from payloads import ZapPayload, send_payload

WEBHOOK_URL = "http://127.0.0.1:5000"  # local piServer for now, swap to pi ip later


@dataclass
class PlayerState:
    key: str
    name: str
    team: str
    engaged: bool
    zaps: int
    cooldown: int
    limit_per_min: int
    remaining_cooldown: int = 0


@dataclass
class QueueItem:
    id: int
    player: str
    intensity: str


class DashboardState:
    # holds all the live UI state in memory (resets on refresh, good enough for now)
    def __init__(self) -> None:
        self.queue_active: bool = True
        self.master_stop: bool = False
        self.selected_player: str = "Player 1"
        self.selected_intensity: str = "Low"
        self.feedback: str = f"Ready to send payload to {WEBHOOK_URL.removeprefix('http://')}"
        self._next_queue_id: int = 3
        self.queue: list[QueueItem] = [
            QueueItem(id=1, player="Player 1", intensity="Low"),
            QueueItem(id=2, player="Player 3", intensity="High"),
        ]
        self.players: list[PlayerState] = [
            # placeholder players / starting counts until we hook up actual config
            PlayerState("player-1", "Player 1", "Team 1", True, 12, 15, 3, 0),
            PlayerState("player-2", "Player 2", "Team 1", True, 8, 30, 2, 12),
            PlayerState("player-3", "Player 3", "Team 2", True, 5, 20, 3, 0),
            PlayerState("player-4", "Player 4", "Team 2", True, 9, 20, 3, 0),
            PlayerState("player-5", "Player 5", "Team 3", True, 6, 15, 4, 0),
            PlayerState("player-6", "Player 6", "Team 3", False, 4, 25, 2, 0),
        ]
        self.teams: list[dict[str, Any]] = [
            {"key": "A", "name": "Team 1", "score": 4, "bg": "#eff6ff", "border": "#bfdbfe", "color": "#1d4ed8"},
            {"key": "B", "name": "Team 2", "score": 3, "bg": "#fef2f2", "border": "#fecaca", "color": "#b91c1c"},
            {"key": "C", "name": "Team 3", "score": 5, "bg": "#ecfdf5", "border": "#a7f3d0", "color": "#047857"},
        ]

    def get_player(self, key: str) -> PlayerState | None:
        return next((p for p in self.players if p.key == key), None)


CUSTOM_CSS = """
/* quick overrides so it matches the mockup without fighting quasar too much */
body {
  background-color: #f4f6f9;
  color: #1e293b;
  font-family: 'Roboto', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
}
.zaps-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
}
.zaps-card-header {
  border-bottom: 1px solid #e2e8f0;
  padding: 14px 18px;
}
.zaps-chip {
  border-radius: 9999px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #334155;
  padding: 5px 12px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.12s ease;
}
.zaps-chip-active {
  background: #3874c8 !important;
  border-color: #3874c8 !important;
  color: #ffffff !important;
}
.zaps-chip-high-active {
  background: #dc2626 !important;
  border-color: #dc2626 !important;
  color: #ffffff !important;
}
.pill {
  display: inline-flex;
  align-items: center;
  border-radius: 9999px;
  padding: 2px 10px;
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}
.pill-blue { background: #dbeafe; color: #1d4ed8; }
.pill-green { background: #dcfce7; color: #15803d; }
.pill-amber { background: #fef3c7; color: #b45309; }
.pill-red { background: #fee2e2; color: #b91c1c; }
.pill-slate { background: #e2e8f0; color: #475569; }
.score-digits {
  font-size: 44px;
  font-weight: 700;
  line-height: 1;
  letter-spacing: 2px;
  font-variant-numeric: tabular-nums;
}
.stop-overlay {
  position: fixed;
  inset: 56px 0 0 0;
  background: rgba(185, 28, 28, 0.20);
  backdrop-filter: blur(2px);
  z-index: 1500;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}
.stop-banner {
  background: #b91c1c;
  color: #ffffff;
  border-radius: 14px;
  padding: 28px 48px;
  text-align: center;
  box-shadow: 0 20px 40px rgba(15, 23, 42, 0.3);
}
"""


def root() -> None:
    ui.add_head_html(f"<style>{CUSTOM_CSS}</style>")
    state = DashboardState()

    @ui.refreshable
    def header_controls() -> None:
        # top bar: title, queue status dot, pause & master stop
        with ui.row().classes("items-center gap-3"):
            ui.icon("bolt", size="22px").classes("text-white")
            ui.label("Zaps Dashboard").classes("text-lg font-medium text-white")
            if state.master_stop:
                badge_text, dot_color = "STOPPED", "#ef4444"
            elif state.queue_active:
                badge_text, dot_color = "Queue Active", "#22c55e"
            else:
                badge_text, dot_color = "Queue Paused", "#f59e0b"
            with ui.row().classes(
                "items-center gap-2 px-3 py-1 rounded-full"
            ).style("background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.28);"):
                ui.element("span").style(
                    f"width:8px;height:8px;border-radius:50%;background:{dot_color};display:inline-block;"
                )
                ui.label(badge_text).classes("text-xs font-medium text-white")

        with ui.row().classes("items-center gap-2"):
            pause_label = "Resume Queue" if not state.queue_active else "Pause Queue"

            def toggle_pause() -> None:
                if state.master_stop:
                    return
                state.queue_active = not state.queue_active
                header_controls.refresh()

            ui.button(pause_label, on_click=toggle_pause).props(
                "flat color=white no-caps"
            ).style("background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.3);")

            def toggle_master_stop() -> None:
                # kill switch: pauses queue and flips everyone off
                state.master_stop = not state.master_stop
                if state.master_stop:
                    state.queue_active = False
                    for p in state.players:
                        p.engaged = False
                else:
                    state.queue_active = True
                header_controls.refresh()
                stop_overlay.refresh()
                players_card.refresh()

            if state.master_stop:
                ui.button("Master Go", icon="play_arrow", on_click=toggle_master_stop).props(
                    "no-caps color=positive unelevated"
                )
            else:
                ui.button("Master Stop", icon="stop", on_click=toggle_master_stop).props(
                    "no-caps color=negative unelevated"
                )

    @ui.refreshable
    def stop_overlay() -> None:
        # big red STOP banner over the page when master stop is hit
        if state.master_stop:
            with ui.element("div").classes("stop-overlay"):
                with ui.element("div").classes("stop-banner"):
                    ui.label("STOP").classes("text-5xl font-bold tracking-widest")
                    ui.label("All players disabled & queue paused. Click Master Go to resume.").classes(
                        "text-sm mt-2 opacity-90"
                    )

    @ui.refreshable
    def manual_zap_card() -> None:
        # manual zap trigger + pending queue management
        with ui.element("section").classes("zaps-card w-full"):
            with ui.row().classes("zaps-card-header w-full items-center justify-between"):
                with ui.column().classes("gap-0"):
                    ui.label("Manual Zaps & Queue").classes("text-base font-semibold text-slate-900")
                    ui.label("Trigger immediate payloads or manage pending zaps").classes("text-xs text-slate-500")
                with ui.row().classes("items-center gap-2"):
                    count = len(state.queue)
                    ui.html(f'<span class="pill pill-blue">{count} in queue</span>')

                    def open_clear_queue() -> None:
                        if not state.queue:
                            return
                        with ui.dialog() as dialog, ui.card().classes("w-96"):
                            with ui.row().classes("w-full items-center justify-between"):
                                ui.label("Clear Zap Queue").classes("text-base font-semibold")
                                ui.html(f'<span class="pill pill-amber">{len(state.queue)} items</span>')
                            ui.label("Are you sure you want to remove all pending zaps from the queue?").classes(
                                "text-sm text-slate-600"
                            )
                            with ui.row().classes("w-full justify-end gap-2 mt-2"):
                                ui.button("Cancel", on_click=dialog.close).props("outline no-caps color=grey")

                                def do_clear() -> None:
                                    state.queue.clear()
                                    dialog.close()
                                    manual_zap_card.refresh()

                                ui.button("Clear Queue", on_click=do_clear).props("no-caps color=warning unelevated")
                        dialog.open()

                    ui.button("Clear Queue", on_click=open_clear_queue).props(
                        "outline dense no-caps size=sm"
                    ).style("border-color:#cbd5e1;color:#334155;")

            with ui.column().classes("w-full gap-4 p-4"):
                # Target player selection
                with ui.column().classes("w-full gap-1"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Target Player (6 Contestants · 3 Teams)").classes(
                            "text-xs font-medium text-slate-600 uppercase tracking-wide"
                        )

                        def clear_sel() -> None:
                            state.selected_player = ""
                            manual_zap_card.refresh()

                        ui.button("Clear selection", on_click=clear_sel).props(
                            "flat dense no-caps size=xs"
                        ).style("color:#2f6fc4;")

                    with ui.row().classes("flex-wrap gap-2"):
                        options = [p.name for p in state.players] + ["All Players"]
                        for opt in options:
                            is_active = state.selected_player == opt

                            def select_player(target: str = opt) -> None:
                                state.selected_player = target
                                manual_zap_card.refresh()

                            cls = "zaps-chip zaps-chip-active" if is_active else "zaps-chip"
                            ui.button(opt, on_click=select_player).props("flat no-caps dense").classes(cls)

                # Intensity selection
                with ui.column().classes("w-full gap-1"):
                    ui.label("Intensity").classes("text-xs font-medium text-slate-600 uppercase tracking-wide")
                    with ui.row().classes("gap-2"):
                        for level in ("Low", "High"):
                            is_active = state.selected_intensity == level

                            def select_intensity(val: str = level) -> None:
                                state.selected_intensity = val
                                manual_zap_card.refresh()

                            if is_active and level == "High":
                                cls = "zaps-chip zaps-chip-high-active"
                            elif is_active:
                                cls = "zaps-chip zaps-chip-active"
                            else:
                                cls = "zaps-chip"
                            ui.button(f"{level} Intensity", on_click=select_intensity).props(
                                "flat no-caps dense"
                            ).classes(cls)

                # Action buttons
                with ui.row().classes("items-center gap-3 flex-wrap"):
                    def open_zap_confirm() -> None:
                        if state.master_stop:
                            ui.notify("Master Stop is active. Click Master Go to resume.", type="negative")
                            return
                        if not state.selected_player:
                            ui.notify("Please select a target player first.", type="warning")
                            return
                        is_high = state.selected_intensity == "High"
                        pill_cls = "pill-red" if is_high else "pill-blue"
                        with ui.dialog() as dialog, ui.card().classes("w-96"):
                            with ui.row().classes("w-full items-center justify-between"):
                                ui.label("Confirm Manual Zap").classes("text-base font-semibold")
                                ui.html(f'<span class="pill {pill_cls}">{state.selected_intensity} Intensity</span>')
                            ui.label("Are you sure you want to send this zap payload now?").classes(
                                "text-sm text-slate-600"
                            )
                            ui.label(
                                f"Target: {state.selected_player} · {state.selected_intensity} Intensity"
                            ).classes("text-sm font-medium bg-slate-100 rounded px-3 py-2 w-full")

                            def do_zap() -> None:
                                target = state.selected_player
                                targets = (
                                    state.players
                                    if target == "All Players"
                                    else [p for p in state.players if p.name == target]
                                )
                                for p in targets:
                                    if p.engaged:
                                        p.zaps += 1
                                        p.remaining_cooldown = p.cooldown
                                payload = ZapPayload(target, 1, is_high)
                                try:
                                    send_payload(WEBHOOK_URL, payload)
                                    state.feedback = f"Sent {state.selected_intensity} zap to {target}"
                                    ui.notify(state.feedback, type="positive")
                                except Exception as exc:
                                    # dont crash the whole dashboard if piServer isnt running yet
                                    state.feedback = f"Webhook unreachable ({exc.__class__.__name__})"
                                    ui.notify(f"Logged locally — {state.feedback}", type="warning")
                                dialog.close()
                                manual_zap_card.refresh()
                                players_card.refresh()

                            with ui.row().classes("w-full justify-end gap-2 mt-2"):
                                ui.button("Cancel", on_click=dialog.close).props("outline no-caps color=grey")
                                ui.button(
                                    "Confirm Zap",
                                    on_click=do_zap,
                                ).props(f"no-caps unelevated color={'negative' if is_high else 'primary'}")
                        dialog.open()

                    def add_to_queue() -> None:
                        if not state.selected_player:
                            ui.notify("Select a player before adding to the queue.", type="warning")
                            return
                        state.queue.append(
                            QueueItem(
                                id=state._next_queue_id,
                                player=state.selected_player,
                                intensity=state.selected_intensity,
                            )
                        )
                        state._next_queue_id += 1
                        state.feedback = f"Queued {state.selected_intensity} zap for {state.selected_player}"
                        manual_zap_card.refresh()

                    ui.button("Zap!", icon="bolt", on_click=open_zap_confirm).props("no-caps unelevated").style(
                        "background:#3874c8;color:white;"
                    )
                    ui.button("Add to Queue", on_click=add_to_queue).props("outline no-caps").style(
                        "border-color:#cbd5e1;color:#334155;"
                    )
                    ui.label(state.feedback).classes("text-xs text-slate-600")

                # Queue list
                with ui.column().classes("w-full gap-2 pt-2 border-t border-slate-200"):
                    if not state.queue:
                        ui.label("No pending zaps in queue.").classes("text-xs text-slate-400 italic py-2")
                    else:
                        for item in state.queue:
                            pill_cls = "pill-red" if item.intensity == "High" else "pill-blue"
                            with ui.row().classes(
                                "w-full items-center justify-between px-3 py-2 rounded-lg border border-slate-200 bg-slate-50"
                            ):
                                with ui.row().classes("items-center gap-2"):
                                    ui.label(item.player).classes("text-sm font-medium text-slate-800")
                                    ui.html(f'<span class="pill {pill_cls}">{item.intensity} Intensity</span>')

                                def remove_item(q_item: QueueItem = item) -> None:
                                    with ui.dialog() as dialog, ui.card().classes("w-96"):
                                        with ui.row().classes("w-full items-center justify-between"):
                                            ui.label("Remove Queued Zap").classes("text-base font-semibold")
                                            ui.html('<span class="pill pill-amber">Queue Item</span>')
                                        ui.label("Are you sure you want to remove this zap from the queue?").classes(
                                            "text-sm text-slate-600"
                                        )
                                        ui.label(f"{q_item.player} · {q_item.intensity} Intensity").classes(
                                            "text-sm font-medium bg-slate-100 rounded px-3 py-2 w-full"
                                        )

                                        def do_remove() -> None:
                                            state.queue = [q for q in state.queue if q.id != q_item.id]
                                            dialog.close()
                                            manual_zap_card.refresh()

                                        with ui.row().classes("w-full justify-end gap-2 mt-2"):
                                            ui.button("Cancel", on_click=dialog.close).props(
                                                "outline no-caps color=grey"
                                            )
                                            ui.button("Remove Zap", on_click=do_remove).props(
                                                "no-caps color=warning unelevated"
                                            )
                                    dialog.open()

                                ui.button("Remove", on_click=remove_item).props("flat dense no-caps size=xs").style(
                                    "color:#dc2626;"
                                )

    @ui.refreshable
    def players_card() -> None:
        # per-player toggles, limits and live cooldown timers
        with ui.element("section").classes("zaps-card w-full"):
            with ui.column().classes("zaps-card-header w-full gap-0"):
                ui.label("Per-Player Timeouts & Limits").classes("text-base font-semibold text-slate-900")
                ui.label("Cooldown timers, per-minute caps, and safety overrides").classes("text-xs text-slate-500")

            with ui.column().classes("w-full p-3 gap-0 overflow-x-auto"):
                with ui.grid(columns="1.3fr 1.1fr 0.6fr 1fr 1fr 1.2fr 1.1fr").classes(
                    "w-full items-center gap-2 px-2 py-2 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase"
                ):
                    ui.label("Player")
                    ui.label("State")
                    ui.label("Zaps")
                    ui.label("Cooldown (s)")
                    ui.label("Zap /min")
                    ui.label("Status")
                    ui.label("Action")

                for p in state.players:
                    with ui.grid(columns="1.3fr 1.1fr 0.6fr 1fr 1fr 1.2fr 1.1fr").classes(
                        "w-full items-center gap-2 px-2 py-2 border-b border-slate-100 text-sm"
                    ):
                        with ui.column().classes("gap-0"):
                            ui.label(p.name).classes("font-semibold text-slate-800 leading-tight")
                            ui.label(p.team).classes("text-xs text-slate-400")

                        def on_toggle(e: Any, player: PlayerState = p) -> None:
                            player.engaged = bool(e.value)
                            players_card.refresh()

                        sw = ui.switch(
                            "Engaged" if p.engaged else "Disabled",
                            value=p.engaged,
                            on_change=on_toggle,
                        ).props("dense color=positive")
                        if state.master_stop:
                            sw.disable()

                        ui.label(str(p.zaps)).classes("font-medium text-slate-700")

                        def on_cooldown(e: Any, player: PlayerState = p) -> None:
                            if e.value is not None:
                                player.cooldown = max(0, int(e.value))

                        ui.number(value=p.cooldown, min=0, on_change=on_cooldown).props(
                            "outlined dense"
                        ).classes("w-20")

                        def on_limit(e: Any, player: PlayerState = p) -> None:
                            if e.value is not None:
                                player.limit_per_min = max(1, int(e.value))

                        ui.number(value=p.limit_per_min, min=1, on_change=on_limit).props(
                            "outlined dense"
                        ).classes("w-20")

                        if not p.engaged:
                            ui.html('<span class="pill pill-slate">Disabled</span>')
                        elif p.remaining_cooldown > 0:
                            ui.html(f'<span class="pill pill-amber">Cooldown {p.remaining_cooldown}s</span>')
                        else:
                            ui.html('<span class="pill pill-green">Ready</span>')

                        def trigger_timeout(player: PlayerState = p) -> None:
                            player.remaining_cooldown = 30
                            players_card.refresh()

                        ui.button("Timeout 30s", on_click=trigger_timeout).props(
                            "outline dense no-caps size=xs"
                        ).style("border-color:#cbd5e1;color:#334155;")

    @ui.refreshable
    def scoreboard_card() -> None:
        # side panel scoreboard, team names are editable inline
        with ui.element("section").classes("zaps-card w-full"):
            with ui.row().classes("zaps-card-header w-full items-center justify-between"):
                with ui.column().classes("gap-0"):
                    ui.label("Digital Scoreboard").classes("text-base font-semibold text-slate-900")
                    ui.label("Edit 3 team names and adjust live match scores").classes("text-xs text-slate-500")

                def reset_scores() -> None:
                    for t in state.teams:
                        t["score"] = 0
                    scoreboard_card.refresh()

                ui.button("Reset", on_click=reset_scores).props("outline dense no-caps size=sm").style(
                    "border-color:#cbd5e1;color:#334155;"
                )

            with ui.column().classes("w-full gap-3 p-4"):
                for t in state.teams:
                    with ui.column().classes("w-full items-center gap-2 p-4 rounded-xl").style(
                        f"background:{t['bg']};border:1px solid {t['border']};"
                    ):
                        def on_name(e: Any, team: dict[str, Any] = t) -> None:
                            team["name"] = str(e.value)

                        ui.input(value=t["name"], on_change=on_name).props(
                            "borderless dense input-class=text-center"
                        ).classes("w-full font-semibold text-slate-700")
                        ui.label(f"{t['score']:02d}").classes("score-digits").style(f"color:{t['color']};")
                        with ui.row().classes("gap-2"):
                            def dec(team: dict[str, Any] = t) -> None:
                                team["score"] = max(0, team["score"] - 1)
                                scoreboard_card.refresh()

                            def inc(team: dict[str, Any] = t) -> None:
                                team["score"] += 1
                                scoreboard_card.refresh()

                            ui.button("-1", on_click=dec).props("outline dense no-caps").style(
                                f"border-color:{t['border']};color:{t['color']};min-width:48px;"
                            )
                            ui.button("+1", on_click=inc).props("outline dense no-caps").style(
                                f"border-color:{t['border']};color:{t['color']};min-width:48px;"
                            )

    def tick_cooldowns() -> None:
        # runs every sec to count down active player cooldowns
        changed = False
        for p in state.players:
            if p.remaining_cooldown > 0:
                p.remaining_cooldown -= 1
                changed = True
        if changed:
            players_card.refresh()

    ui.timer(1.0, tick_cooldowns)

    with ui.header(elevated=True).style("background-color: #3874c8").classes(
        "items-center justify-between px-6 py-2"
    ):
        header_controls()

    stop_overlay()

    with ui.page_sticky(position="bottom-left", x_offset=20, y_offset=20):
        ui.button("Return to Home", on_click=lambda: ui.navigate.to("/")).props("no-caps unelevated").style(
            "background:#3874c8;color:white;"
        )

    def index() -> None:
        with ui.row().classes("w-full max-w-7xl mx-auto p-6 gap-5 items-start no-wrap flex-col lg:flex-row"):
            with ui.column().classes("flex-1 w-full gap-5"):
                manual_zap_card()
                players_card()
            with ui.column().classes("w-full lg:w-80 shrink-0 gap-5"):
                scoreboard_card()

    def admin() -> None:
        with ui.column().classes("w-full max-w-2xl mx-auto p-6"):
            ui.label("You shouldn't be here..").classes("text-lg text-slate-700")

    ui.sub_pages({
        "/": index,
        "/admin": admin,
    })


ui.run(root)
