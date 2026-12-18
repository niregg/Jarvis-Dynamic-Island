"""FastAPI & WebSocket Hub for Cyber Island (Hardware, WinRT Media, Clipboard, Shelf, Timers, Voice, AI)."""

from __future__ import annotations

import asyncio
import io
import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel

from audio_fft_service import AudioFFTService
from automation_plugin_service import AutomationEngineService, ContextualHudService, PluginManagerService
from clipboard_ai import ClipboardManager, JarvisAgent
from hardware_os_service import HardwareOSService
from media_service import MediaService
from memory_store import MemoryStore
from pet_service import PetProfileService
from productivity_service import (
    DropZoneActionService,
    FocusAnalyticsService,
    LanBridgeService,
    OmniSearchService,
    WindowOrchestratorService,
)
from security_service import TotpVaultService
from settings_service import SettingsService
from shelf_service import ShelfService
from system_service import SystemMonitor
from timer_service import TimerManager
from todo_service import TodoService
from vision_rag_service import LocalRagService, capture_screen_ocr
from voice_service import VoiceService
from desktop_skin_service import DesktopSkinService
from live_wallpaper_service import LiveWallpaperService
from native_taskbar_service import NativeTaskbarService
from tray_boost_service import TrayBoostService

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(__file__).resolve().parent / "data"
PLUGINS_DIR = ROOT_DIR / "plugins"
SKINS_DIR = ROOT_DIR / "skins"
WALLPAPERS_DIR = ROOT_DIR / "wallpapers"

tray_boost_svc = TrayBoostService(DATA_DIR)
system_mon = SystemMonitor(tray_boost_svc=tray_boost_svc)
media_svc = MediaService()
clipboard_mgr = ClipboardManager()
memory_store = MemoryStore(DATA_DIR)
timer_mgr = TimerManager()
shelf_svc = ShelfService(DATA_DIR)
pet_svc = PetProfileService(DATA_DIR)
todo_svc = TodoService(DATA_DIR)
settings_svc = SettingsService(DATA_DIR)
hardware_svc = HardwareOSService()
totp_svc = TotpVaultService(DATA_DIR)
fft_svc = AudioFFTService()
rag_svc = LocalRagService(DATA_DIR)
voice_svc = VoiceService(
    model_size=str(settings_svc.get_all().get("whisper_model") or "small")
)
omni_svc = OmniSearchService(DATA_DIR)
dropzone_svc = DropZoneActionService(DATA_DIR)
win_orch_svc = WindowOrchestratorService(DATA_DIR)
focus_svc = FocusAnalyticsService(DATA_DIR)
lan_bridge_svc = LanBridgeService(DATA_DIR, port=8765)
context_hud_svc = ContextualHudService([ROOT_DIR, ROOT_DIR.parent])
automation_svc = AutomationEngineService(DATA_DIR)
plugin_svc = PluginManagerService(PLUGINS_DIR, DATA_DIR)
desktop_skin_svc = DesktopSkinService(SKINS_DIR, DATA_DIR)
live_wallpaper_svc = LiveWallpaperService(WALLPAPERS_DIR, DATA_DIR)
ttb_svc = NativeTaskbarService(DATA_DIR, native_dir=ROOT_DIR / "native" / "taskbar_tap")

_main_loop: asyncio.AbstractEventLoop | None = None
_uvicorn_server: Any = None
_last_auto_eval_ts = 0.0
_pending_auto_events: list[dict[str, Any]] = []


def _sync_media_control(action: str) -> dict[str, Any]:
    if _main_loop is None:
        return {"ok": False, "error": "Event loop belum siap."}
    fut = asyncio.run_coroutine_threadsafe(media_svc.control(action), _main_loop)
    return fut.result(timeout=3.0)


def _execute_automation_action(action_type: str, action_value: Any) -> dict[str, Any]:
    atype = (action_type or "").strip().lower()
    if atype == "power_plan":
        return hardware_svc.set_power_plan(str(action_value or "balanced"))
    if atype == "presentation_mode":
        settings_svc.update({"presentation_mode": bool(action_value)})
        return {"ok": True, "presentation_mode": bool(action_value)}
    if atype == "media_control":
        return _sync_media_control(str(action_value or "play_pause"))
    if atype == "open_app":
        return {"ok": system_mon.open_app(str(action_value or ""))}
    if atype == "notify":
        _pending_auto_events.append(
            {"kind": "macro_notify", "title": "Cyber Island Macro", "sub": str(action_value or "")}
        )
        return {"ok": True}
    return {"ok": False, "error": f"Tipe aksi tidak dikenal: {atype}"}


jarvis_agent = JarvisAgent(
    memory=memory_store,
    system_mon=system_mon,
    timers=timer_mgr,
    media_control_cb=_sync_media_control,
    clipboard_mgr=clipboard_mgr,
    media_summary_cb=media_svc.get_cached_media_summary,
    todo_svc=todo_svc,
    rag_svc=rag_svc,
    settings_svc=settings_svc,
    hardware_svc=hardware_svc,
)


_ID_TITLE_WORDS = frozenset({
    "aku", "kamu", "kau", "kita", "kami", "dia", "mereka", "yang", "dan", "atau",
    "di", "ke", "dari", "untuk", "dengan", "tanpa", "pada", "dalam", "ini", "itu",
    "tak", "tidak", "bukan", "jangan", "sudah", "belum", "masih", "akan", "bisa",
    "cinta", "rindu", "hati", "jiwa", "rasa", "luka", "mimpi", "kenangan", "waktu",
    "malam", "pagi", "siang", "sore", "senja", "hujan", "angin", "langit", "bintang",
    "permainan", "komedi", "cerita", "kisah", "lagu", "nada", "suara", "kata",
    "pergi", "pulang", "datang", "tinggal", "hilang", "kembali", "berjalan", "menunggu",
    "bahagia", "sedih", "sepi", "sendiri", "bersama", "selalu", "selamanya", "karena",
    "semua", "satu", "dua", "tiga", "seperti", "bagai", "tentang", "antara", "jika",
})


def _detect_track_lang_hint(title: str, artist: str) -> str | None:
    text = f"{title} {artist}".strip()
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text):
        return "ja"
    words = set(re.findall(r"[a-z]+", title.lower()))
    if words & _ID_TITLE_WORDS:
        return "id"
    return None


async def _ai_live_lyrics_loop() -> None:
    """Real-time WASAPI loopback -> Whisper live lyrics with ID/JA/EN language locking."""
    lang_track_key: tuple[str, str] | None = None
    lang_votes: dict[str, float] = {"id": 0.0, "ja": 0.0, "en": 0.0}
    locked_lang: str | None = None
    while True:
        try:
            await asyncio.sleep(1.1)
            if not settings_svc.get_all().get("ai_live_lyrics", True):
                continue
            if not media_svc.needs_ai_live_lyrics():
                continue
            snap = media_svc.get_cached_media_summary()
            if not snap.get("is_playing"):
                continue
            track_key = (str(snap.get("title") or ""), str(snap.get("artist") or ""))
            if track_key != lang_track_key:
                lang_track_key = track_key
                pref_lang = str(settings_svc.get_all().get("whisper_language") or "id").lower()
                lang_votes = {"id": 0.65 if pref_lang == "id" else 0.0, "ja": 0.0, "en": 0.0}
                locked_lang = _detect_track_lang_hint(track_key[0], track_key[1])

            fft_svc.start()
            pcm16k, rms = fft_svc.get_recent_audio_16k(2.4)
            if pcm16k is None or rms < 0.012:
                continue
            pos_sec = float((media_svc._last_media_snapshot or {}).get("position_sec") or 0.0)
            text, det_lang, det_prob = await asyncio.to_thread(
                voice_svc.transcribe_pcm16k_with_lang, pcm16k, locked_lang
            )
            if locked_lang is None:
                norm_lang = "id" if det_lang == "ms" else det_lang
                min_prob = 0.30 if norm_lang == "id" else 0.72
                lock_thresh = 1.05 if norm_lang == "id" else 1.55
                if norm_lang in lang_votes and det_prob >= min_prob:
                    lang_votes[norm_lang] += det_prob
                    if lang_votes[norm_lang] >= lock_thresh:
                        locked_lang = norm_lang
            if text:
                media_svc.append_ai_live_lyric(max(0.0, pos_sec - 1.0), text)
        except asyncio.CancelledError:
            raise
        except Exception:
            await asyncio.sleep(1.5)


@asynccontextmanager
async def lifespan(_: FastAPI):
    global _main_loop
    _main_loop = asyncio.get_running_loop()
    live_lyrics_task: asyncio.Task[None] | None = None
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        await asyncio.to_thread(live_wallpaper_svc.on_boot)
        await asyncio.to_thread(ttb_svc.auto_boot)
    try:
        yield
    finally:
        if live_lyrics_task is not None and not live_lyrics_task.done():
            live_lyrics_task.cancel()
            try:
                await live_lyrics_task
            except asyncio.CancelledError:
                pass
        fft_svc.stop()
        live_wallpaper_svc.stop()
        ttb_svc.stop()
        rag_svc.close()
        focus_svc.close()
        system_mon.shutdown()
        memory_store.close()


app = FastAPI(title="Cyber Island Core", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def lan_bridge_guard(request: Request, call_next):
    host = request.client.host if request.client else "127.0.0.1"
    if host not in ("127.0.0.1", "::1", "localhost", "testclient"):
        path = request.url.path
        remote_allowed = path == "/mobile" or path in {
            "/api/bridge/media",
            "/api/bridge/volume",
            "/api/bridge/clipboard",
            "/api/bridge/upload",
        }
        if not remote_allowed:
            return JSONResponse({"detail": "Akses jarak jauh dibatasi khusus Mobile Bridge"}, status_code=403)
        tok = request.query_params.get("token") or request.headers.get("X-Bridge-Token") or ""
        if not lan_bridge_svc.verify_token(tok):
            return JSONResponse({"detail": "Token LAN Bridge tidak valid"}, status_code=403)
    return await call_next(request)


class PromptRequest(BaseModel):
    prompt: str
    context: str = ""


class MediaControlRequest(BaseModel):
    action: str


class MediaSeekRequest(BaseModel):
    position_sec: float


class SystemActionRequest(BaseModel):
    action: str


class VolumeRequest(BaseModel):
    level: int | None = None
    mute_toggle: bool = False
    mute: bool | None = None


class FocusAppRequest(BaseModel):
    hwnd: int


class ClipboardActionRequest(BaseModel):
    id: str


class TimerCreateRequest(BaseModel):
    label: str = "Timer"
    seconds: int


class ShelfAddRequest(BaseModel):
    paths: list[str]


class ShelfItemRequest(BaseModel):
    id: str


class TtsRequest(BaseModel):
    text: str


class ModelSelectRequest(BaseModel):
    model: str


class AppVolumeRequest(BaseModel):
    process: str
    level: int | None = None
    mute_toggle: bool = False
    mute: bool | None = None


class PetStyleRequest(BaseModel):
    skin: str | None = None
    accessory: str | None = None


class PetXpRequest(BaseModel):
    amount: int
    reason: str = ""


class TodoCreateRequest(BaseModel):
    text: str


class SettingsUpdateRequest(BaseModel):
    patch: dict[str, Any]


class BrightnessRequest(BaseModel):
    level: int


class PowerPlanRequest(BaseModel):
    plan: str


class AudioDeviceRequest(BaseModel):
    device_id: str


class UsbEjectRequest(BaseModel):
    drive: str


class KillProcessRequest(BaseModel):
    pid: int


class StartupToggleRequest(BaseModel):
    name: str
    enabled: bool
    scope: str = ""
    command: str = ""


class StartupBatchToggleRequest(BaseModel):
    enabled: bool


class TrayProtectRequest(BaseModel):
    key: str
    protected: bool


class TrayCloseRequest(BaseModel):
    key: str
    exe_path: str = ""


class FilePathRequest(BaseModel):
    path: str


class TotpCreateRequest(BaseModel):
    label: str
    secret: str


class RagSearchRequest(BaseModel):
    query: str


class SnippetCreateRequest(BaseModel):
    trigger: str
    label: str = ""
    text: str


class DropZoneRequest(BaseModel):
    action: str = ""
    path: str = ""
    text: str = ""


class WindowPinRequest(BaseModel):
    hwnd: int
    pinned: bool


class WindowOpacityRequest(BaseModel):
    hwnd: int
    opacity: int


class LayoutNameRequest(BaseModel):
    name: str


class CountdownCreateRequest(BaseModel):
    title: str
    target_iso: str


class BridgeClipboardRequest(BaseModel):
    text: str


class HudActionRequest(BaseModel):
    action: str


class AutomationRuleCreateRequest(BaseModel):
    name: str
    trigger_type: str
    trigger_value: str
    action_type: str
    action_value: str


class AutomationRuleToggleRequest(BaseModel):
    id: str
    enabled: bool


class PluginToggleRequest(BaseModel):
    id: str
    enabled: bool


class SkinUpdateRequest(BaseModel):
    id: str
    patch: dict[str, Any]


class SkinGlobalStyleRequest(BaseModel):
    patch: dict[str, Any]


class SkinMovePresetRequest(BaseModel):
    id: str
    preset: str


class SkinPinHwndRequest(BaseModel):
    hwnd: int
    always_on_top: bool = False


class SkinPowerRequest(BaseModel):
    action: str


class TaskbarToggleRequest(BaseModel):
    enabled: bool


class TaskbarPatchRequest(BaseModel):
    patch: dict[str, Any]


class WallpaperPatchRequest(BaseModel):
    patch: dict[str, Any]


class WallpaperPathRequest(BaseModel):
    path: str
    activate: bool = True


class WallpaperAttachRequest(BaseModel):
    hwnd: int


async def _collect_slow_state(
    ui_open: bool = True,
    fullscreen: bool = False,
    prev_cache: dict[str, Any] | None = None,
) -> dict[str, Any]:
    await asyncio.to_thread(clipboard_mgr.check_clipboard)
    gpu_interval = 6.0 if fullscreen else (1.5 if ui_open else 4.0)
    metrics_task = asyncio.to_thread(system_mon.get_metrics, gpu_interval)
    apps_task = asyncio.to_thread(system_mon.get_recent_apps)
    vol_task = asyncio.to_thread(system_mon.get_volume)
    battery_task = asyncio.to_thread(hardware_svc.get_battery_status)
    privacy_task = asyncio.to_thread(hardware_svc.get_privacy_indicators)
    self_task = asyncio.to_thread(hardware_svc.get_self_diagnostics)
    cfg = settings_svc.get_all()
    weather_task = asyncio.to_thread(settings_svc.get_weather_summary, cfg.get("weather_city"))
    focus_task = asyncio.to_thread(focus_svc.get_summary)

    # Heavy panel-only queries run on-demand when Island UI is open (or on cold start)
    need_panel_details = ui_open or prev_cache is None
    if need_panel_details:
        sessions_task = asyncio.to_thread(system_mon.get_audio_sessions)
        disks_task = asyncio.to_thread(hardware_svc.get_disk_usage)
        usb_task = asyncio.to_thread(hardware_svc.get_usb_drives)
        power_task = asyncio.to_thread(hardware_svc.get_power_plans)
        bright_task = asyncio.to_thread(hardware_svc.get_brightness)
        culprits_task = asyncio.to_thread(hardware_svc.get_top_culprits, 3)
        ollama_task = asyncio.to_thread(jarvis_agent.ollama_status)
    else:
        async def _reuse(val: Any) -> Any:
            return val
        sessions_task = _reuse(prev_cache.get("audio_sessions") or [])
        disks_task = _reuse(prev_cache.get("disks") or [])
        usb_task = _reuse(prev_cache.get("usb_drives") or [])
        power_task = _reuse(prev_cache.get("power_plans") or {})
        bright_task = _reuse(prev_cache.get("brightness") or {})
        culprits_task = _reuse(prev_cache.get("top_culprits") or [])
        ollama_task = _reuse(prev_cache.get("ollama") or {"online": False, "active_model": "", "models": []})

    (
        metrics,
        apps,
        volume,
        audio_sessions,
        battery,
        privacy,
        disks,
        usb_drives,
        power_plans,
        brightness,
        top_culprits,
        self_stats,
        weather,
        ollama,
        focus_stats,
    ) = await asyncio.gather(
        metrics_task,
        apps_task,
        vol_task,
        sessions_task,
        battery_task,
        privacy_task,
        disks_task,
        usb_task,
        power_task,
        bright_task,
        culprits_task,
        self_task,
        weather_task,
        ollama_task,
        focus_task,
    )
    enriched_apps = [
        {**app_item, **win_orch_svc.get_window_flags(int(app_item.get("hwnd") or 0))}
        for app_item in apps
    ]
    return {
        "system": metrics,
        "recent_apps": enriched_apps,
        "volume": volume,
        "audio_sessions": audio_sessions,
        "clipboard": clipboard_mgr.get_history(),
        "shelf": shelf_svc.list_items(),
        "rag_docs": rag_svc.list_docs(),
        "pet_profile": pet_svc.get_profile(),
        "todos": todo_svc.list_items(),
        "settings": cfg,
        "battery": battery,
        "privacy": privacy,
        "disks": disks,
        "usb_drives": usb_drives,
        "power_plans": power_plans,
        "brightness": brightness,
        "top_culprits": top_culprits,
        "totp_codes": totp_svc.list_codes(),
        "self_stats": self_stats,
        "weather": weather,
        "memory_stats": memory_store.stats(),
        "voice": voice_svc.status(),
        "ollama": ollama,
        "focus_stats": focus_stats,
        "workspace_layouts": win_orch_svc.list_layouts(),
        "bridge_info": lan_bridge_svc.get_info(include_qr=False),
        "automations": automation_svc.get_all(),
        "plugins": plugin_svc.list_plugins(),
    }


async def _collect_state(slow_cache: dict[str, Any] | None = None) -> dict[str, Any]:
    global _last_auto_eval_ts
    slow = slow_cache if slow_cache is not None else await _collect_slow_state()
    cfg = slow.get("settings") or settings_svc.get_all()
    peak_task = asyncio.to_thread(system_mon.get_audio_peak)
    fs_task = asyncio.to_thread(system_mon.is_fullscreen_active)
    events_task = asyncio.to_thread(hardware_svc.poll_hardware_events)
    media_task = media_svc.get_current_media(
        preferred_app=str(cfg.get("preferred_media_app") or ""),
        lyric_offset_sec=float(cfg.get("lyric_offset_sec") or 0.0),
        kind_override=str(cfg.get("media_kind_override") or "auto"),
    )
    audio_peak, fullscreen, hw_events, media = await asyncio.gather(
        peak_task, fs_task, events_task, media_task
    )
    audio_fft = fft_svc.get_spectrum(fallback_peak=audio_peak)
    timers = timer_mgr.snapshot()
    if timers.get("just_finished"):
        pet_svc.add_xp(25, "timer_done")
        slow = {**slow, "pet_profile": pet_svc.get_profile()}

    recent_apps = slow.get("recent_apps") or []
    active_entry = next((a for a in recent_apps if a.get("is_active")), recent_apps[0] if recent_apps else {})
    active_app = str(active_entry.get("app_name") or "")
    active_title = str(active_entry.get("title") or "")

    break_evt = focus_svc.record_tick(active_app, active_title)
    if break_evt:
        hw_events.append(break_evt)

    context_hud, render_evt = context_hud_svc.evaluate(
        active_app=active_app,
        active_title=active_title,
        metrics=slow.get("system") or {},
        privacy=slow.get("privacy") or {},
    )
    if render_evt:
        hw_events.append(render_evt)

    now_mono = time.monotonic()
    if render_evt or (now_mono - _last_auto_eval_ts) >= 3.0:
        _last_auto_eval_ts = now_mono
        wifi_ssid = (
            await asyncio.to_thread(automation_svc.get_active_wifi_ssid)
            if automation_svc.has_enabled_trigger("wifi_ssid")
            else ""
        )
        bat_pct = (slow.get("battery") or {}).get("percent")
        auto_evts = await asyncio.to_thread(
            automation_svc.evaluate,
            {
                "active_app": active_app,
                "battery_pct": bat_pct,
                "wifi_ssid": wifi_ssid,
                "render_done": bool(render_evt),
            },
            _execute_automation_action,
        )
        hw_events.extend(auto_evts)

    if _pending_auto_events:
        hw_events.extend(_pending_auto_events)
        _pending_auto_events.clear()

    if cfg.get("presentation_mode"):
        hw_events = []
    return {
        **slow,
        "audio_peak": audio_peak,
        "audio_fft": audio_fft,
        "fullscreen": fullscreen,
        "hw_events": hw_events,
        "media": media,
        "timers": timers,
        "context_hud": context_hud,
    }


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    return {"ok": True}


@app.get("/api/state")
async def get_full_state() -> dict[str, Any]:
    return await _collect_state()


@app.post("/api/media/control")
async def media_control(req: MediaControlRequest) -> dict[str, Any]:
    return await media_svc.control(req.action)


@app.post("/api/media/seek")
async def media_seek(req: MediaSeekRequest) -> dict[str, Any]:
    return await media_svc.seek(req.position_sec)


@app.post("/api/media/lyrics/custom")
def media_save_custom_lyrics(req: TodoCreateRequest) -> dict[str, Any]:
    return media_svc.save_custom_lyrics(req.text)


@app.post("/api/system/action")
async def system_quick_action(req: SystemActionRequest) -> dict[str, Any]:
    return await asyncio.to_thread(system_mon.quick_action, req.action)


@app.get("/api/media/cover")
def media_cover() -> Response:
    data = media_svc.get_cover_bytes()
    if not data:
        raise HTTPException(status_code=404, detail="No cover art cached")
    return Response(
        content=data,
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store"},
    )


@app.post("/api/system/volume")
async def system_volume(req: VolumeRequest) -> dict[str, Any]:
    return await asyncio.to_thread(
        system_mon.set_volume, req.level, req.mute_toggle, req.mute
    )


@app.post("/api/system/app-volume")
async def system_app_volume(req: AppVolumeRequest) -> dict[str, Any]:
    return await asyncio.to_thread(
        system_mon.set_app_volume, req.process, req.level, req.mute_toggle, req.mute
    )


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    return settings_svc.get_all()


@app.post("/api/settings")
def update_settings(req: SettingsUpdateRequest) -> dict[str, Any]:
    updated = settings_svc.update(req.patch)
    if "whisper_model" in (req.patch or {}):
        voice_svc.set_model_size(str(updated.get("whisper_model") or "small"))
    return {"ok": True, "settings": updated}


@app.get("/api/diagnostics")
async def get_diagnostics() -> dict[str, Any]:
    self_stats = await asyncio.to_thread(hardware_svc.get_self_diagnostics)
    disks = await asyncio.to_thread(hardware_svc.get_disk_usage)
    return settings_svc.export_diagnostics({"self": self_stats, "disks": disks})


@app.get("/api/hardware/brightness")
async def get_brightness() -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.get_brightness)


@app.post("/api/hardware/brightness")
async def set_brightness(req: BrightnessRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.set_brightness, req.level)


@app.post("/api/hardware/power-plan")
async def set_power_plan(req: PowerPlanRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.set_power_plan, req.plan)


@app.get("/api/hardware/audio-devices")
async def list_audio_devices() -> dict[str, Any]:
    return {"devices": await asyncio.to_thread(hardware_svc.get_audio_devices)}


@app.post("/api/hardware/audio-device")
async def switch_audio_device(req: AudioDeviceRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.set_audio_device, req.device_id)


@app.post("/api/hardware/usb/eject")
async def eject_usb(req: UsbEjectRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.eject_usb_drive, req.drive)


@app.post("/api/hardware/clean-temp")
async def clean_temp() -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.clean_temp_files)


@app.get("/api/hardware/recycle-bin")
async def get_recycle_bin_status() -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.get_recycle_bin_status)


@app.post("/api/hardware/recycle-bin/empty")
async def empty_recycle_bin() -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.empty_recycle_bin)


@app.post("/api/hardware/kill-process")
async def kill_proc(req: KillProcessRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.kill_process, req.pid)


@app.get("/api/hardware/startup")
async def list_startup() -> dict[str, Any]:
    return {"items": await asyncio.to_thread(hardware_svc.get_startup_items)}


@app.post("/api/hardware/startup/toggle")
async def toggle_startup(req: StartupToggleRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.toggle_startup_item, req.name, req.enabled, req.scope, req.command)


@app.post("/api/hardware/startup/toggle-all")
async def toggle_all_startup(req: StartupBatchToggleRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.toggle_all_user_startup, req.enabled)


@app.get("/api/tray/apps")
async def list_tray_apps() -> dict[str, Any]:
    return await asyncio.to_thread(tray_boost_svc.list_tray_apps)


@app.post("/api/tray/protect")
async def set_tray_protect(req: TrayProtectRequest) -> dict[str, Any]:
    return await asyncio.to_thread(tray_boost_svc.set_protected, req.key, req.protected)


@app.post("/api/tray/close")
async def close_tray_app(req: TrayCloseRequest) -> dict[str, Any]:
    return await asyncio.to_thread(tray_boost_svc.close_tray_app, req.key, req.exe_path)


@app.post("/api/tray/boost")
async def run_tray_boost_endpoint() -> dict[str, Any]:
    return await asyncio.to_thread(tray_boost_svc.run_boost)


@app.post("/api/hardware/downloads/extract")
async def extract_download(req: FilePathRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.extract_download_zip, req.path)


@app.post("/api/hardware/downloads/delete")
async def delete_download(req: FilePathRequest) -> dict[str, Any]:
    return await asyncio.to_thread(hardware_svc.delete_download_file, req.path)


@app.get("/api/skins")
async def list_desktop_skins() -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.list_skins)


@app.post("/api/skins/update")
async def update_desktop_skin(req: SkinUpdateRequest) -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.update_skin, req.id, req.patch)


@app.post("/api/skins/global")
async def update_desktop_skins_global(req: SkinGlobalStyleRequest) -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.apply_global_style, req.patch)


@app.post("/api/skins/move-preset")
async def move_desktop_skin_preset(req: SkinMovePresetRequest) -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.move_skin_preset, req.id, req.preset)


@app.post("/api/skins/pin-hwnd")
async def pin_desktop_skin_hwnd(req: SkinPinHwndRequest) -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.pin_window_layer, req.hwnd, req.always_on_top)


@app.post("/api/skins/open-folder")
async def open_desktop_skins_folder() -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.open_skins_folder)


@app.post("/api/skins/open-bin")
async def open_desktop_recycle_bin() -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.open_recycle_bin)


@app.post("/api/skins/power")
async def execute_skin_power_action(req: SkinPowerRequest) -> dict[str, Any]:
    return await asyncio.to_thread(desktop_skin_svc.run_power_action, req.action)


@app.get("/api/taskbar/status")
async def get_taskbar_status() -> dict[str, Any]:
    return await asyncio.to_thread(ttb_svc.get_status)


@app.post("/api/taskbar/running")
async def set_taskbar_running(req: TaskbarToggleRequest) -> dict[str, Any]:
    return await asyncio.to_thread(ttb_svc.set_running, req.enabled)


@app.post("/api/taskbar/startup")
async def set_taskbar_startup(req: TaskbarToggleRequest) -> dict[str, Any]:
    return await asyncio.to_thread(ttb_svc.set_startup_enabled, req.enabled)


@app.post("/api/taskbar/update")
async def update_taskbar_settings(req: TaskbarPatchRequest) -> dict[str, Any]:
    return await asyncio.to_thread(ttb_svc.update_settings, req.patch)


@app.get("/api/wallpaper/status")
async def get_wallpaper_status() -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.get_status)


@app.get("/api/wallpaper/runtime")
async def get_wallpaper_runtime(hwnd: int = 0) -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.get_runtime, hwnd)


@app.post("/api/wallpaper/update")
async def update_wallpaper(req: WallpaperPatchRequest) -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.update, req.patch)


@app.post("/api/wallpaper/add")
async def add_wallpaper_media(req: WallpaperPathRequest) -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.add_media, req.path, req.activate)


@app.post("/api/wallpaper/remove")
async def remove_wallpaper_media(req: WallpaperPathRequest) -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.remove_media, req.path)


@app.post("/api/wallpaper/attach")
async def attach_wallpaper_hwnd(req: WallpaperAttachRequest) -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.attach_hwnd, req.hwnd)


@app.post("/api/wallpaper/refresh-desktop")
async def refresh_desktop_wallpaper() -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.refresh_desktop_wallpaper)


@app.post("/api/wallpaper/open-folder")
async def open_wallpapers_folder() -> dict[str, Any]:
    return await asyncio.to_thread(live_wallpaper_svc.open_wallpapers_folder)


@app.get("/api/security/totp")
def list_totp() -> dict[str, Any]:
    return {"items": totp_svc.list_codes()}


@app.post("/api/security/totp")
def add_totp(req: TotpCreateRequest) -> dict[str, Any]:
    try:
        item = totp_svc.add_secret(req.label, req.secret)
        return {"ok": True, "item": item, "items": totp_svc.list_codes()}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Secret TOTP tidak valid: {exc}") from exc


@app.delete("/api/security/totp/{item_id}")
def delete_totp(item_id: str) -> dict[str, Any]:
    return {"ok": totp_svc.delete_secret(item_id), "items": totp_svc.list_codes()}


@app.get("/api/pet/profile")
def get_pet_profile() -> dict[str, Any]:
    return pet_svc.get_profile()


@app.post("/api/pet/style")
def update_pet_style(req: PetStyleRequest) -> dict[str, Any]:
    return pet_svc.update_style(skin=req.skin, accessory=req.accessory)


@app.post("/api/pet/xp")
def add_pet_xp(req: PetXpRequest) -> dict[str, Any]:
    return pet_svc.add_xp(req.amount, req.reason)


@app.get("/api/todos")
def list_todos() -> dict[str, Any]:
    return {"items": todo_svc.list_items()}


@app.post("/api/todos")
def create_todo(req: TodoCreateRequest) -> dict[str, Any]:
    try:
        item = todo_svc.add_item(req.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "item": item, "items": todo_svc.list_items()}


@app.post("/api/todos/{item_id}/toggle")
def toggle_todo(item_id: str) -> dict[str, Any]:
    item = todo_svc.toggle_item(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Todo tidak ditemukan")
    return {"ok": True, "item": item, "items": todo_svc.list_items()}


@app.delete("/api/todos/{item_id}")
def delete_todo(item_id: str) -> dict[str, Any]:
    return {"ok": todo_svc.delete_item(item_id), "items": todo_svc.list_items()}


@app.patch("/api/todos/{item_id}")
def update_todo(item_id: str, req: TodoCreateRequest) -> dict[str, Any]:
    try:
        item = todo_svc.update_item(item_id, req.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Todo tidak ditemukan")
    return {"ok": True, "item": item, "items": todo_svc.list_items()}


@app.post("/api/todos/clear-completed")
def clear_completed_todos() -> dict[str, Any]:
    removed = todo_svc.clear_completed()
    return {"ok": True, "removed": removed, "items": todo_svc.list_items()}


@app.post("/api/apps/focus")
async def apps_focus(req: FocusAppRequest) -> dict[str, Any]:
    ok = await asyncio.to_thread(system_mon.focus_window, req.hwnd)
    return {"ok": ok}


@app.post("/api/clipboard/copy")
def clipboard_copy(req: ClipboardActionRequest) -> dict[str, Any]:
    return {"ok": clipboard_mgr.copy_back(req.id)}


@app.post("/api/clipboard/pin")
def clipboard_pin(req: ClipboardActionRequest) -> dict[str, Any]:
    return {"ok": clipboard_mgr.toggle_pin(req.id)}


@app.delete("/api/clipboard/{item_id}")
def clipboard_delete(item_id: str) -> dict[str, Any]:
    return {"ok": clipboard_mgr.delete(item_id)}


@app.post("/api/timers")
def create_timer(req: TimerCreateRequest) -> dict[str, Any]:
    return {"ok": True, "timer": timer_mgr.start_timer(req.label, req.seconds)}


@app.delete("/api/timers/{timer_id}")
def delete_timer(timer_id: str) -> dict[str, Any]:
    return {"ok": timer_mgr.cancel_timer(timer_id)}


@app.get("/api/shelf")
def get_shelf() -> dict[str, Any]:
    return {"items": shelf_svc.list_items()}


@app.post("/api/shelf/add")
def add_shelf(req: ShelfAddRequest) -> dict[str, Any]:
    added = shelf_svc.add_files(req.paths)
    return {"ok": True, "added": added, "items": shelf_svc.list_items()}


@app.delete("/api/shelf/{item_id}")
def delete_shelf_item(item_id: str) -> dict[str, Any]:
    return {"ok": shelf_svc.remove_item(item_id)}


@app.post("/api/shelf/open")
def open_shelf_item(req: ShelfItemRequest) -> dict[str, Any]:
    return {"ok": shelf_svc.open_item(req.id)}


@app.post("/api/shelf/reveal")
def reveal_shelf_item(req: ShelfItemRequest) -> dict[str, Any]:
    return {"ok": shelf_svc.reveal_item(req.id)}


@app.get("/api/shelf/thumb/{item_id}")
def get_shelf_thumbnail(item_id: str) -> Response:
    target = next((it for it in shelf_svc.list_items() if it.get("id") == item_id), None)
    if not target or not target.get("exists"):
        raise HTTPException(status_code=404, detail="File tidak ditemukan")
    fpath = Path(str(target.get("path") or ""))
    if fpath.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}:
        raise HTTPException(status_code=404, detail="Bukan file gambar")
    try:
        from PIL import Image, ImageOps

        with Image.open(fpath) as img:
            img = ImageOps.exif_transpose(img).convert("RGBA")
            img.thumbnail((96, 96), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            return Response(
                content=buf.getvalue(),
                media_type="image/png",
                headers={"Cache-Control": "public, max-age=300"},
            )
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"Gagal memuat thumbnail: {exc}") from exc


@app.get("/api/memory")
def list_memories() -> dict[str, Any]:
    return {"items": memory_store.list_memories(limit=50)}


@app.delete("/api/memory/{memory_id}")
def delete_memory(memory_id: int) -> dict[str, Any]:
    return {"ok": memory_store.delete_memory(memory_id)}


@app.post("/api/ai/ask")
async def ask_ai(req: PromptRequest) -> dict[str, Any]:
    return await asyncio.to_thread(jarvis_agent.ask, req.prompt, req.context)


@app.post("/api/ai/ask-stream")
def ask_ai_stream(req: PromptRequest) -> StreamingResponse:
    def _gen():
        for event in jarvis_agent.ask_stream(req.prompt, req.context):
            yield (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")

    return StreamingResponse(_gen(), media_type="application/x-ndjson")


@app.post("/api/ai/model")
async def select_ai_model(req: ModelSelectRequest) -> dict[str, Any]:
    cleaned = req.model.strip()
    if cleaned:
        jarvis_agent.model = cleaned
        jarvis_agent._status_cache = None
    return await asyncio.to_thread(jarvis_agent.ollama_status, True)


@app.post("/api/voice/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    language: str | None = Form(None),
) -> dict[str, Any]:
    audio_bytes = await file.read()
    suffix = Path(file.filename or "voice.webm").suffix or ".webm"
    cfg_lang = str(settings_svc.get_all().get("whisper_language") or "id")
    target_lang = (language or cfg_lang).strip().lower()
    try:
        return await asyncio.to_thread(
            voice_svc.transcribe, audio_bytes, suffix, language=target_lang
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/ai/briefing")
def ai_briefing() -> dict[str, Any]:
    return jarvis_agent.build_briefing()


@app.post("/api/vision/ocr")
async def vision_ocr() -> dict[str, Any]:
    return await capture_screen_ocr()


@app.get("/api/rag/docs")
def list_rag_docs() -> dict[str, Any]:
    return {"items": rag_svc.list_docs()}


@app.post("/api/rag/index")
async def index_rag_doc(req: FilePathRequest) -> dict[str, Any]:
    return await asyncio.to_thread(rag_svc.index_file, req.path)


@app.delete("/api/rag/docs/{doc_id}")
def delete_rag_doc(doc_id: str) -> dict[str, Any]:
    return {"ok": rag_svc.delete_doc(doc_id), "items": rag_svc.list_docs()}


@app.post("/api/rag/search")
def search_rag_docs(req: RagSearchRequest) -> dict[str, Any]:
    return {"results": rag_svc.search(req.query, limit=4)}


@app.post("/api/voice/tts")
async def voice_tts(req: TtsRequest) -> Response:
    try:
        cfg = settings_svc.get_all()
        audio_bytes, mime = await voice_svc.synthesize_audio(
            req.text,
            engine=str(cfg.get("tts_engine") or "edge"),
            lang=str(cfg.get("language") or "id"),
        )
        return Response(content=audio_bytes, media_type=mime)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/omni/search")
async def omni_search(q: str = Query("")) -> dict[str, Any]:
    return await asyncio.to_thread(omni_svc.search, q)


@app.get("/api/omni/snippets")
def list_omni_snippets() -> dict[str, Any]:
    return {"items": omni_svc.list_snippets()}


@app.post("/api/omni/snippets")
def add_omni_snippet(req: SnippetCreateRequest) -> dict[str, Any]:
    return omni_svc.add_snippet(req.trigger, req.label, req.text)


@app.delete("/api/omni/snippets/{snippet_id}")
def delete_omni_snippet(snippet_id: str) -> dict[str, Any]:
    return {"ok": omni_svc.delete_snippet(snippet_id), "items": omni_svc.list_snippets()}


@app.post("/api/omni/eyedropper")
async def omni_eyedropper() -> dict[str, Any]:
    return await asyncio.to_thread(omni_svc.pick_screen_color)


@app.post("/api/dropzone/inspect")
def dropzone_inspect(req: DropZoneRequest) -> dict[str, Any]:
    return dropzone_svc.inspect(req.path, req.text)


@app.post("/api/dropzone/execute")
async def dropzone_execute(req: DropZoneRequest) -> dict[str, Any]:
    res = await dropzone_svc.execute(req.action, req.path, req.text, rag_svc=rag_svc, voice_svc=voice_svc)
    if res.get("ok") and res.get("output_path"):
        shelf_svc.add_files([res["output_path"]])
    return res


@app.post("/api/apps/pin")
async def apps_pin(req: WindowPinRequest) -> dict[str, Any]:
    return await asyncio.to_thread(win_orch_svc.set_always_on_top, req.hwnd, req.pinned)


@app.post("/api/apps/opacity")
async def apps_opacity(req: WindowOpacityRequest) -> dict[str, Any]:
    return await asyncio.to_thread(win_orch_svc.set_window_opacity, req.hwnd, req.opacity)


@app.get("/api/apps/layouts")
def list_workspace_layouts() -> dict[str, Any]:
    return {"items": win_orch_svc.list_layouts()}


@app.post("/api/apps/layouts/save")
async def save_workspace_layout(req: LayoutNameRequest) -> dict[str, Any]:
    apps = await asyncio.to_thread(system_mon.get_recent_apps)
    res = await asyncio.to_thread(win_orch_svc.save_layout, req.name, apps)
    return {**res, "items": win_orch_svc.list_layouts()}


@app.post("/api/apps/layouts/restore")
async def restore_workspace_layout(req: LayoutNameRequest) -> dict[str, Any]:
    apps = await asyncio.to_thread(system_mon.get_recent_apps)
    return await asyncio.to_thread(win_orch_svc.restore_layout, req.name, apps)


@app.delete("/api/apps/layouts/{name}")
def delete_workspace_layout(name: str) -> dict[str, Any]:
    return {"ok": win_orch_svc.delete_layout(name), "items": win_orch_svc.list_layouts()}


@app.get("/api/focus/summary")
def focus_summary() -> dict[str, Any]:
    return focus_svc.get_summary()


@app.post("/api/focus/break-ack")
def focus_break_ack() -> dict[str, Any]:
    return focus_svc.ack_break()


@app.post("/api/focus/countdowns")
def add_countdown(req: CountdownCreateRequest) -> dict[str, Any]:
    res = focus_svc.add_countdown(req.title, req.target_iso)
    return {**res, "summary": focus_svc.get_summary()}


@app.delete("/api/focus/countdowns/{cid}")
def delete_countdown(cid: str) -> dict[str, Any]:
    return {"ok": focus_svc.delete_countdown(cid), "summary": focus_svc.get_summary()}


@app.get("/api/bridge/info")
async def bridge_info() -> dict[str, Any]:
    return await asyncio.to_thread(lan_bridge_svc.get_info, True)


@app.post("/api/bridge/rotate")
async def bridge_rotate() -> dict[str, Any]:
    await asyncio.to_thread(lan_bridge_svc.rotate_token)
    return await asyncio.to_thread(lan_bridge_svc.get_info, True)


@app.get("/mobile", response_class=HTMLResponse)
def bridge_mobile_page(token: str = Query("")) -> HTMLResponse:
    if not lan_bridge_svc.verify_token(token):
        raise HTTPException(status_code=403, detail="Token pairing tidak valid")
    return HTMLResponse(content=lan_bridge_svc.render_mobile_html(token))


@app.post("/api/bridge/media")
async def bridge_media(req: MediaControlRequest) -> dict[str, Any]:
    return await media_svc.control(req.action)


@app.post("/api/bridge/volume")
async def bridge_volume(req: VolumeRequest) -> dict[str, Any]:
    return await asyncio.to_thread(system_mon.set_volume, req.level, req.mute_toggle, req.mute)


@app.get("/api/bridge/clipboard")
def bridge_get_clipboard() -> dict[str, Any]:
    hist = clipboard_mgr.get_history()
    latest = hist[0]["preview"] if hist else ""
    return {"text": latest}


@app.post("/api/bridge/clipboard")
async def bridge_set_clipboard(req: BridgeClipboardRequest) -> dict[str, Any]:
    ok = await asyncio.to_thread(clipboard_mgr.set_clipboard_text, req.text)
    return {"ok": ok}


@app.post("/api/bridge/upload")
async def bridge_upload_file(file: UploadFile = File(...)) -> dict[str, Any]:
    dest_dir = DATA_DIR / "bridge_uploads"
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or f"upload_{int(time.time())}.bin").name
    target = dest_dir / safe_name
    content = await file.read()
    target.write_bytes(content)
    added = shelf_svc.add_files([str(target)])
    item = added[0] if added else {"name": safe_name, "path": str(target)}
    _pending_auto_events.append({"kind": "bridge_upload", "title": "File dari HP", "sub": safe_name})
    return {"ok": True, "item": item}


@app.post("/api/context-hud/action")
async def context_hud_action(req: HudActionRequest) -> dict[str, Any]:
    return await asyncio.to_thread(context_hud_svc.run_action, req.action, system_mon, hardware_svc)


@app.get("/api/automations")
def list_automations() -> dict[str, Any]:
    return automation_svc.get_all()


@app.post("/api/automations/rules")
def create_automation_rule(req: AutomationRuleCreateRequest) -> dict[str, Any]:
    res = automation_svc.add_rule(req.name, req.trigger_type, req.trigger_value, req.action_type, req.action_value)
    return {**res, "automations": automation_svc.get_all()}


@app.post("/api/automations/rules/toggle")
def toggle_automation_rule(req: AutomationRuleToggleRequest) -> dict[str, Any]:
    res = automation_svc.toggle_rule(req.id, req.enabled)
    return {**res, "automations": automation_svc.get_all()}


@app.delete("/api/automations/rules/{rule_id}")
def delete_automation_rule(rule_id: str) -> dict[str, Any]:
    return {"ok": automation_svc.delete_rule(rule_id), "automations": automation_svc.get_all()}


@app.post("/api/automations/macros/{macro_id}/run")
async def run_automation_macro(macro_id: str) -> dict[str, Any]:
    return await asyncio.to_thread(automation_svc.run_macro, macro_id, _execute_automation_action)


@app.get("/api/plugins")
def list_plugins() -> dict[str, Any]:
    return {"items": plugin_svc.list_plugins()}


@app.post("/api/plugins/toggle")
def toggle_plugin(req: PluginToggleRequest) -> dict[str, Any]:
    return plugin_svc.toggle_plugin(req.id, req.enabled)


@app.post("/api/plugins/reload")
def reload_plugins() -> dict[str, Any]:
    return {"items": plugin_svc.reload()}


@app.post("/api/shutdown")
async def shutdown_server() -> dict[str, Any]:
    if _uvicorn_server is not None:
        _uvicorn_server.should_exit = True
    return {"ok": True}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()
    slow_cache: dict[str, Any] | None = None
    last_slow_ts = 0.0
    last_unload_check_ts = 0.0
    ui_state = {"mode": "bar", "tab": "tab-music"}
    prev_ui_open = False

    async def _recv_ui_hints() -> None:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
                if isinstance(msg, dict) and msg.get("type") == "ui_state":
                    ui_state["mode"] = str(msg.get("mode") or "bar")
                    ui_state["tab"] = str(msg.get("tab") or "tab-music")
            except (ValueError, TypeError):
                continue

    recv_task = asyncio.create_task(_recv_ui_hints())
    try:
        while True:
            now = time.monotonic()
            ui_open = ui_state["mode"] == "open"
            is_fs = bool(slow_cache and prev_ui_open is False and system_mon.is_fullscreen_active()) if slow_cache else False
            slow_ttl = 6.0 if is_fs else (0.95 if ui_open else 3.0)
            if slow_cache is None or (ui_open and not prev_ui_open) or (now - last_slow_ts) >= slow_ttl:
                slow_cache = await _collect_slow_state(
                    ui_open=ui_open,
                    fullscreen=is_fs,
                    prev_cache=slow_cache,
                )
                last_slow_ts = now
                prev_ui_open = ui_open
                if (now - last_unload_check_ts) >= 20.0:
                    last_unload_check_ts = now
                    voice_svc.maybe_unload_idle()

            state = await _collect_state(slow_cache=slow_cache)
            await websocket.send_json(state)

            media_playing = bool((state.get("media") or {}).get("is_playing"))
            if state.get("fullscreen") and not ui_open:
                sleep_sec = 0.80
            elif ui_open:
                sleep_sec = 0.16
            elif media_playing or ui_state["mode"] in ("lyric", "peek"):
                sleep_sec = 0.22
            else:
                sleep_sec = 0.60
            await asyncio.sleep(sleep_sec)
    except WebSocketDisconnect:
        pass
    finally:
        recv_task.cancel()
        try:
            await recv_task
        except (asyncio.CancelledError, Exception):
            pass


if __name__ == "__main__":
    import sys
    import uvicorn

    cfg_kwargs: dict[str, Any] = {"host": "0.0.0.0", "port": 8765, "log_level": "warning"}
    if sys.stderr is None or sys.stdout is None:
        cfg_kwargs["log_config"] = None
    config = uvicorn.Config(app, **cfg_kwargs)
    _uvicorn_server = uvicorn.Server(config)
    _uvicorn_server.run()
