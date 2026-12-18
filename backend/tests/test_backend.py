"""Automated verification tests for Cyber Island backend services and API."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from audio_fft_service import AudioFFTService  # noqa: E402
from automation_plugin_service import (  # noqa: E402
    AutomationEngineService,
    ContextualHudService,
    PluginManagerService,
)
from clipboard_ai import ClipboardManager, JarvisAgent, _strip_think_tags  # noqa: E402
from hardware_os_service import HardwareOSService  # noqa: E402
from productivity_service import (  # noqa: E402
    DropZoneActionService,
    FocusAnalyticsService,
    LanBridgeService,
    OmniSearchService,
)
from media_service import (  # noqa: E402
    MediaService,
    _classify_media_kind,
    _clean_track_query,
    _parse_lrc,
    _select_best_lrclib_hit,
    _to_romaji,
)
from memory_store import MemoryStore  # noqa: E402
from pet_service import PetProfileService  # noqa: E402
from security_service import TotpVaultService, is_sensitive_text, mask_secret  # noqa: E402
from settings_service import SettingsService  # noqa: E402
from shelf_service import ShelfService  # noqa: E402
from system_service import SystemMonitor  # noqa: E402
from timer_service import TimerManager  # noqa: E402
from todo_service import TodoService  # noqa: E402
from vision_rag_service import LocalRagService  # noqa: E402
import server  # noqa: E402


def test_memory_store_fts_and_sync(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path)
    try:
        r1 = store.save_memory("user_profile", "Nama adalah Raka", ["profil"])
        assert r1["created"] is True
        r2 = store.save_memory("user_profile", "nama adalah raka", ["duplikat"])
        assert r2["created"] is False

        store.save_memory("fact", "GPU laptop RTX 3050-6GB & C++", ["gpu"])
        hits = store.search_memories("RTX 3050-6GB C++?")
        assert len(hits) == 1
        assert "RTX 3050" in hits[0]["content"]
        assert "Nama adalah Raka" in (tmp_path / "USER.md").read_text(encoding="utf-8")
    finally:
        store.close()


def test_timer_and_shelf_and_clipboard(tmp_path: Path) -> None:
    timers = TimerManager()
    t = timers.start_timer("Pomodoro", 120)
    snap = timers.snapshot()
    assert len(snap["active"]) == 1
    assert snap["active"][0]["label"] == "Pomodoro"
    assert timers.cancel_timer(t["id"]) is True
    assert timers.snapshot()["active"] == []

    sample = tmp_path / "notes.txt"
    sample.write_text("hello shelf", encoding="utf-8")
    shelf = ShelfService(tmp_path)
    added = shelf.add_files([str(sample)])
    assert len(added) == 1
    assert added[0]["ext"] == "TXT"
    assert shelf.remove_item(added[0]["id"]) is True
    assert shelf.list_items() == []

    clip = ClipboardManager(max_history=3)
    clip.history = [
        {"id": "1", "text": "keep", "preview": "keep", "time": "10:00:00", "length": 4, "pinned": True},
        {"id": "2", "text": "drop1", "preview": "drop1", "time": "10:01:00", "length": 5, "pinned": False},
    ]
    assert clip.clear_unpinned() == 1
    assert [h["id"] for h in clip.get_history()] == ["1"]


def test_jarvis_local_fastpath_commands(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path)
    sys_mon = SystemMonitor()
    timers = TimerManager()
    try:
        jarvis = JarvisAgent(memory=store, system_mon=sys_mon, timers=timers)
        res_mem = jarvis.ask("ingat aku suka kopi hitam")
        assert res_mem["mode"] == "local_fastpath"
        assert store.stats()["memories"] == 1

        res_timer = jarvis.ask("timer 5 menit fokus")
        assert res_timer["mode"] == "local_fastpath"
        assert len(timers.snapshot()["active"]) == 1

        res_stat = jarvis.ask("status pc")
        assert res_stat["mode"] == "local_fastpath"
        assert "CPU" in res_stat["answer"]
    finally:
        sys_mon.shutdown()
        store.close()


def test_fastapi_endpoints() -> None:
    with TestClient(server.app) as client:
        r = client.get("/api/state")
        assert r.status_code == 200
        body = r.json()
        assert "system" in body
        assert "media" in body
        assert "timers" in body
        assert "shelf" in body
        assert "recent_apps" in body
        assert "ollama" in body


def test_ollama_auto_model_selection_and_think_strip(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path)
    sys_mon = SystemMonitor()
    timers = TimerManager()
    try:
        jarvis = JarvisAgent(memory=store, system_mon=sys_mon, timers=timers)
        assert jarvis._pick_best_model(["nomic-embed-text:latest", "bge-m3"]) is None
        assert jarvis._pick_best_model(["nomic-embed-text:latest", "gemma4:e4b", "qwen3:4b"]) == "qwen3:4b"
        assert jarvis._pick_best_model(["llama3.2:3b", "gemma4:e4b"]) == "gemma4:e4b"
        assert _strip_think_tags("<think>internal step</think>\nHalo Raka!") == "Halo Raka!"
        assert _strip_think_tags("Okay, thinking without opening tag.\n</think>\n\nHalo!") == "Halo!"
    finally:
        sys_mon.shutdown()
        store.close()


def test_audio_peak_and_lyric_singing_timing() -> None:
    sm = SystemMonitor()
    try:
        peak = sm.get_audio_peak()
        assert 0.0 <= peak <= 1.0
    finally:
        sm.shutdown()

    ms = MediaService()
    ms._has_synced_lyrics = True
    ms._cached_lyrics = [
        {"time": 10.0, "text": "会いたいんだ 今すぐその角から"},
        {"time": 14.0, "text": "飛び出してきてくれないか"},
    ]

    intro = ms._resolve_lyrics_window(5.0)
    assert intro["is_singing_line"] is False
    assert intro["lyric_progress"] == 0.0

    mid = ms._resolve_lyrics_window(12.0)
    assert mid["is_singing_line"] is True
    assert mid["current_lyric"] == "会いたいんだ 今すぐその角から"
    assert abs(mid["lyric_progress"] - 0.5) < 0.05


def test_clean_track_query_and_lrclib_ranking() -> None:
    title, artist = _clean_track_query(
        "YOASOBI - アイドル (Official Music Video) [4K] | Anime OP",
        "YOASOBI - Topic",
    )
    assert title == "YOASOBI - アイドル"
    assert artist == "YOASOBI"

    yt_title, yt_artist = _clean_track_query(
        "back number - 高嶺の花子さん (Official Audio)",
        "YouTube",
    )
    assert yt_title == "高嶺の花子さん"
    assert yt_artist == "back number"

    parsed = _parse_lrc("[00:12.50] First line\n[00:05.00] Intro line")
    assert [p["text"] for p in parsed] == ["Intro line", "First line"]

    hits = [
        {"trackName": "Song A", "artistName": "Artist B", "plainLyrics": "hello", "syncedLyrics": ""},
        {"trackName": "高嶺の花子さん", "artistName": "back number", "syncedLyrics": "[00:01.00] Hi"},
    ]
    best = _select_best_lrclib_hit(hits, yt_title, yt_artist)
    assert best is not None
    assert best["artistName"] == "back number"


def test_jarvis_routines_context_and_endpoints(tmp_path: Path) -> None:
    store = MemoryStore(tmp_path)
    sys_mon = SystemMonitor()
    timers = TimerManager()
    clip = ClipboardManager()
    clip.history = [
        {"id": "c1", "text": "TypeError: cannot read property 'x' of undefined", "preview": "TypeError...", "time": "12:00:00", "length": 48, "pinned": False}
    ]
    media_calls: list[str] = []
    try:
        jarvis = JarvisAgent(
            memory=store,
            system_mon=sys_mon,
            timers=timers,
            media_control_cb=lambda act: media_calls.append(act) or {"ok": True, "action": act},
            clipboard_mgr=clip,
            media_summary_cb=lambda: {"active": True, "title": "Test Song", "artist": "Tester", "is_playing": True, "current_lyric": "La"},
        )
        r_focus = jarvis.ask("mode fokus")
        assert r_focus["mode"] == "local_fastpath"
        assert len(timers.snapshot()["active"]) == 1

        r_clip = jarvis.ask("cek clipboard")
        assert r_clip["mode"] == "local_fastpath"
        assert "TypeError" in r_clip["answer"]

        r_chill = jarvis.ask("mode santai")
        assert r_chill["mode"] == "local_fastpath"
        assert timers.snapshot()["active"] == []
        assert "play" in media_calls

        r_meet = jarvis.ask("mode meeting")
        assert r_meet["mode"] == "local_fastpath"
        assert "pause" in media_calls

        ctx = jarvis._build_live_context()
        assert "TypeError" in ctx["clipboard_preview"]
        assert ctx["media"]["title"] == "Test Song"
    finally:
        sys_mon.shutdown()
        store.close()

    with TestClient(server.app) as client:
        act_resp = client.post("/api/system/action", json={"action": "unknown_cmd"})
        assert act_resp.status_code == 200
        assert act_resp.json()["ok"] is False

        seek_resp = client.post("/api/media/seek", json={"position_sec": 12.5})
        assert seek_resp.status_code == 200
        assert "ok" in seek_resp.json()


def test_pet_profile_xp_level_and_persistence(tmp_path: Path) -> None:
    svc = PetProfileService(tmp_path)
    p0 = svc.get_profile()
    assert p0["level"] == 1
    assert p0["skin"] == "cyber"

    # Locked accessory at Lv.1
    denied = svc.update_style(accessory="beanie")
    assert denied["ok"] is False

    # Accumulate 100 XP -> Level 2
    svc.add_xp(50, "a")
    up = svc.add_xp(50, "b")
    assert up["leveled_up"] is True
    assert up["profile"]["level"] == 2

    allowed = svc.update_style(skin="sakura", accessory="beanie")
    assert allowed["ok"] is True

    reloaded = PetProfileService(tmp_path).get_profile()
    assert reloaded["level"] == 2
    assert reloaded["skin"] == "sakura"
    assert reloaded["accessory"] == "beanie"


def test_todo_service_and_jarvis_todo_fastpath(tmp_path: Path) -> None:
    todos = TodoService(tmp_path)
    t1 = todos.add_item("Render video Blender")
    t2 = todos.add_item("Push update GitHub")
    assert len(todos.list_items()) == 2

    store = MemoryStore(tmp_path)
    sys_mon = SystemMonitor()
    timers = TimerManager()
    try:
        jarvis = JarvisAgent(memory=store, system_mon=sys_mon, timers=timers, todo_svc=todos)
        r_add = jarvis.ask("tambah tugas: Cek audio mixer")
        assert r_add["mode"] == "local_fastpath"
        assert len(todos.list_items()) == 3

        r_list = jarvis.ask("daftar tugas")
        assert "Render video Blender" in r_list["answer"]

        r_done = jarvis.ask("selesaikan tugas: Blender")
        assert "Render video Blender" in r_done["answer"]

        toggled = TodoService(tmp_path).toggle_item(t2["id"])
        assert toggled is not None and toggled["done"] is True
        assert TodoService(tmp_path).delete_item(t1["id"]) is True
    finally:
        sys_mon.shutdown()
        store.close()


def test_audio_sessions_and_streaming_and_crud_endpoints(tmp_path: Path) -> None:
    sm = SystemMonitor()
    try:
        sessions = sm.get_audio_sessions()
        assert isinstance(sessions, list)
        for s in sessions:
            assert {"process", "app_name", "level", "muted"}.issubset(s.keys())
    finally:
        sm.shutdown()

    orig_mem = server.jarvis_agent.memory
    temp_mem = MemoryStore(tmp_path)
    server.jarvis_agent.memory = temp_mem
    try:
        with TestClient(server.app) as client:
            app_vol = client.post(
                "/api/system/app-volume",
                json={"process": "__nonexistent_audio_proc__.exe", "level": 50},
            )
            assert app_vol.status_code == 200
            assert app_vol.json()["ok"] is False

            prof = client.get("/api/pet/profile")
            assert prof.status_code == 200
            assert "level" in prof.json()

            created = client.post("/api/todos", json={"text": "Pytest sample task"})
            assert created.status_code == 200
            tid = created.json()["item"]["id"]
            tog = client.post(f"/api/todos/{tid}/toggle")
            assert tog.status_code == 200 and tog.json()["item"]["done"] is True
            rm = client.delete(f"/api/todos/{tid}")
            assert rm.status_code == 200 and rm.json()["ok"] is True

            stream_resp = client.post("/api/ai/ask-stream", json={"prompt": "status pc"})
            assert stream_resp.status_code == 200
            lines = [ln for ln in stream_resp.text.splitlines() if ln.strip()]
            assert len(lines) >= 1
            import json as _json
            last_ev = _json.loads(lines[-1])
            assert last_ev["type"] == "done"
            assert "CPU" in last_ev["answer"]
    finally:
        server.jarvis_agent.memory = orig_mem
        temp_mem.close()


def test_classify_media_kind_music_vs_video() -> None:
    assert _classify_media_kind("Spotify.exe", "I Tried Something", "Artist", "", 1800) == "music"
    assert _classify_media_kind(
        "Chrome", "I Tried The World’s Best Restaurants", "Nick DiGiovanni", "", 1559.6
    ) == "video"
    assert _classify_media_kind(
        "Chrome", "YOASOBI - アイドル (Official Music Video)", "YOASOBI", "", 213.0
    ) == "music"
    assert _classify_media_kind("Chrome", "Song Title", "Artist", "Album Name", 700.0) == "music"
    assert _classify_media_kind("Chrome", "Any Track", "Channel - Topic", "", 210.0) == "music"
    assert _classify_media_kind("Chrome", "Tech Podcast Episode 12", "Host", "", 1200.0) == "video"


def test_settings_security_and_hardware_services(tmp_path: Path) -> None:
    cfg = SettingsService(tmp_path)
    assert cfg.get_all()["language"] == "id"
    upd = cfg.update({"language": "jp", "presentation_mode": True, "monitor_index": 1})
    assert upd["language"] == "jp"
    assert upd["presentation_mode"] is True
    assert SettingsService(tmp_path).get_all()["language"] == "jp"

    is_sec, lbl = is_sensitive_text("OPENAI_KEY=sk-proj-abcdefghijklmnopqrstuvwxyz123456")
    assert is_sec is True and lbl != ""
    assert lbl in mask_secret("sk-123", lbl)

    vault = TotpVaultService(tmp_path)
    added = vault.add_secret("GitHub", "JBSWY3DPEHPK3PXP")
    assert len(added["code"]) == 6 and added["code"].isdigit()
    reloaded_codes = TotpVaultService(tmp_path).list_codes()
    assert len(reloaded_codes) == 1 and reloaded_codes[0]["label"] == "GitHub"
    assert vault.delete_secret(added["id"]) is True

    hw = HardwareOSService(downloads_dir=tmp_path)
    disks = hw.get_disk_usage()
    assert any(d["drive"] == "C" for d in disks)
    priv = hw.get_privacy_indicators()
    assert isinstance(priv["mic_active"], bool) and isinstance(priv["cam_active"], bool)
    bat = hw.get_battery_status()
    assert "percent" in bat
    culprits = hw.get_top_culprits(limit=3)
    assert isinstance(culprits, list)
    diag = hw.get_self_diagnostics()
    assert diag["ram_mb"] > 0

    with TestClient(server.app) as client:
        s_res = client.get("/api/settings")
        assert s_res.status_code == 200
        assert "fullscreen_autohide" in s_res.json()
        dev_res = client.get("/api/hardware/audio-devices")
        assert dev_res.status_code == 200
        assert isinstance(dev_res.json()["devices"], list)
        totp_res = client.get("/api/security/totp")
        assert totp_res.status_code == 200
        assert isinstance(totp_res.json()["items"], list)


def test_fft_romaji_rag_and_briefing(tmp_path: Path) -> None:
    fft = AudioFFTService()
    spec = fft.get_spectrum(fallback_peak=0.45)
    assert len(spec["bands"]) == 16
    assert 0.0 <= spec["bass"] <= 1.0 and 0.0 <= spec["treble"] <= 1.0
    fft.stop()

    romaji = _to_romaji("会いたいんだ 今すぐ")
    assert "ai" in romaji.lower() or len(romaji) > 0

    doc = tmp_path / "skripsi_notes.md"
    doc.write_text(
        "# Metode Evaluasi\nLatency WebSocket diukur pada p95 dan p99 menggunakan FastAPI.",
        encoding="utf-8",
    )
    rag = LocalRagService(tmp_path)
    try:
        idx_res = rag.index_file(str(doc))
        assert idx_res["ok"] is True and idx_res["chunks"] >= 1
        hits = rag.search("FastAPI latency p95")
        assert len(hits) == 1 and "FastAPI" in hits[0]["snippet"]
        assert rag.delete_doc(idx_res["doc_id"]) is True
    finally:
        rag.close()

    store = MemoryStore(tmp_path)
    sys_mon = SystemMonitor()
    timers = TimerManager()
    todos = TodoService(tmp_path)
    todos.add_item("Cek p95 latency")
    cfg = SettingsService(tmp_path)
    cfg.update({"persona": "academic"})
    hw = HardwareOSService(downloads_dir=tmp_path)
    try:
        jarvis = JarvisAgent(
            memory=store,
            system_mon=sys_mon,
            timers=timers,
            todo_svc=todos,
            settings_svc=cfg,
            hardware_svc=hw,
        )
        brief = jarvis.build_briefing()
        assert brief["ok"] is True
        assert "Penyimpanan:" in brief["summary"]
        msgs = jarvis._build_messages("Evaluasi hasil")
        assert "Metodolog Riset Akademik" in msgs[0]["content"]
    finally:
        sys_mon.shutdown()
        store.close()

    orig_rag = server.rag_svc
    orig_jrag = server.jarvis_agent.rag_svc
    srv_rag = LocalRagService(tmp_path / "srv_rag")
    server.rag_svc = srv_rag
    server.jarvis_agent.rag_svc = srv_rag
    try:
        with TestClient(server.app) as client:
            r_docs = client.get("/api/rag/docs")
            assert r_docs.status_code == 200 and isinstance(r_docs.json()["items"], list)
            r_brief = client.get("/api/ai/briefing")
            assert r_brief.status_code == 200 and r_brief.json()["ok"] is True
            r_ocr = client.post("/api/vision/ocr")
            assert r_ocr.status_code == 200 and "ok" in r_ocr.json()
    finally:
        srv_rag.close()
        server.rag_svc = orig_rag
        server.jarvis_agent.rag_svc = orig_jrag


def test_fase5_productivity_and_bridge_guard(tmp_path: Path) -> None:
    import asyncio
    from PIL import Image

    sample_file = tmp_path / "skripsi_draft_final.txt"
    sample_file.write_text("hello", encoding="utf-8")

    omni = OmniSearchService(tmp_path, search_roots=[tmp_path])
    math_res = omni.search("sqrt(144) + 3 * 4")
    assert any(r["kind"] == "math" and r["copy_text"] == "24" for r in math_res["results"])

    conv_res = omni.search("10 km to mi")
    assert any(r["kind"] == "convert" and "mi" in r["title"] for r in conv_res["results"])

    fx_res = omni.search("10 usd to idr")
    assert any(r["kind"] == "currency" and "IDR" in r["title"] for r in fx_res["results"])

    file_res = omni.search("skripsi_draft")
    assert any(r["kind"] == "file" and r["title"] == "skripsi_draft_final.txt" for r in file_res["results"])

    sn = omni.add_snippet("halo", "Salam", "Halo dunia!")
    assert sn["ok"] is True
    assert omni.delete_snippet(sn["item"]["id"]) is True

    img_path = tmp_path / "pixel_test.png"
    Image.new("RGB", (64, 64), color=(56, 242, 254)).save(img_path)
    dz = DropZoneActionService(tmp_path)
    inspected = dz.inspect(file_path=str(img_path))
    assert inspected["category"] == "image"
    webp_out = asyncio.run(dz.execute("compress_webp", file_path=str(img_path)))
    assert webp_out["ok"] is True and Path(webp_out["output_path"]).exists()
    qr_out = asyncio.run(dz.execute("generate_qr", text="https://example.org"))
    assert qr_out["ok"] is True and qr_out["qr_data_uri"].startswith("data:image/png;base64,")

    focus = FocusAnalyticsService(tmp_path)
    try:
        assert focus.record_tick("Code.exe", "main.py", explicit_delta=600.0) is None
        brk = focus.record_tick("Code.exe", "main.py", explicit_delta=650.0)
        assert brk is not None and brk["kind"] == "break_20_20_20"
        focus.ack_break()
        cd = focus.add_countdown("Sidang Skripsi", "2099-01-01T09:00:00+07:00")
        assert cd["ok"] is True
        summary = focus.get_summary()
        assert summary["focus_score"] == 100 and summary["break_due"] is False
        assert len(summary["countdowns"]) == 1
        assert focus.delete_countdown(cd["id"]) is True
    finally:
        focus.close()

    orig_focus = server.focus_svc
    orig_omni = server.omni_svc
    orig_bridge = server.lan_bridge_svc
    tmp_focus = FocusAnalyticsService(tmp_path / "srv_focus")
    tmp_bridge = LanBridgeService(tmp_path / "srv_bridge", port=8765)
    server.focus_svc = tmp_focus
    server.omni_svc = omni
    server.lan_bridge_svc = tmp_bridge
    try:
        with TestClient(server.app) as client:
            r_omni = client.get("/api/omni/search", params={"q": "25*4"})
            assert r_omni.status_code == 200 and r_omni.json()["results"][0]["copy_text"] == "100"
            r_binfo = client.get("/api/bridge/info")
            assert r_binfo.status_code == 200 and r_binfo.json()["qr_data_uri"].startswith("data:image/png;base64,")
            tok = r_binfo.json()["token"]
            r_fsum = client.get("/api/focus/summary")
            assert r_fsum.status_code == 200 and "focus_score" in r_fsum.json()

        with TestClient(server.app, client=("192.168.1.55", 50123)) as lan_client:
            assert lan_client.get("/api/state").status_code == 403
            assert lan_client.get("/mobile", params={"token": "wrong"}).status_code == 403
            r_ok_mob = lan_client.get("/mobile", params={"token": tok})
            assert r_ok_mob.status_code == 200 and "CYBER ISLAND REMOTE" in r_ok_mob.text
    finally:
        tmp_focus.close()
        server.focus_svc = orig_focus
        server.omni_svc = orig_omni
        server.lan_bridge_svc = orig_bridge


def test_fase6_hud_automation_and_plugins(tmp_path: Path) -> None:
    hud = ContextualHudService([BACKEND_DIR.parent])
    code_hud, evt0 = hud.evaluate(
        "Code.exe",
        "server.py",
        {"gpu": {"load_percent": 5, "temp_c": 42}},
        {"mic_active": False},
        now_monotonic=1.0,
    )
    assert code_hud["mode"] == "coding" and evt0 is None

    game_hud, _ = hud.evaluate(
        "VALORANT.exe",
        "VALORANT",
        {"gpu": {"load_percent": 65, "temp_c": 68, "mem_used_mb": 3000, "mem_total_mb": 6000}},
        {"mic_active": False},
        now_monotonic=2.0,
    )
    assert game_hud["mode"] == "gaming" and game_hud["vram_pct"] == 50.0

    # Deterministic GPU Render Watcher state machine: >80% for >=6s -> <=5% for >=3s
    hud.evaluate("blender.exe", "Scene.blend", {"gpu": {"load_percent": 92}}, {}, now_monotonic=10.0)
    st_rendering, evt_r1 = hud.evaluate(
        "blender.exe", "Scene.blend", {"gpu": {"load_percent": 95}}, {}, now_monotonic=17.0
    )
    assert st_rendering["render_status"] == "rendering" and evt_r1 is None
    hud.evaluate("blender.exe", "Scene.blend", {"gpu": {"load_percent": 2}}, {}, now_monotonic=20.0)
    st_done, evt_done = hud.evaluate(
        "blender.exe", "Scene.blend", {"gpu": {"load_percent": 2}}, {}, now_monotonic=24.0
    )
    assert st_done["render_status"] == "idle"
    assert evt_done is not None and evt_done["kind"] == "render_complete"

    auto = AutomationEngineService(tmp_path)
    executed: list[tuple[str, object]] = []
    macro_res = auto.run_macro("macro_skripsi", lambda t, v: executed.append((t, v)) or {"ok": True})
    assert macro_res["ok"] is True and ("power_plan", "quiet") in executed

    created_rule = auto.add_rule("Code Quiet", "app_launch", "code", "notify", "Coding time")
    assert created_rule["ok"] is True
    fired1 = auto.evaluate(
        {"active_app": "Code.exe", "battery_pct": 85},
        lambda t, v: executed.append((t, v)) or {"ok": True},
        now_monotonic=100.0,
    )
    assert any("Code Quiet" in e["title"] for e in fired1)
    # Cooldown prevents immediate re-fire at t=110s
    fired2 = auto.evaluate(
        {"active_app": "Code.exe", "battery_pct": 85},
        lambda t, v: {"ok": True},
        now_monotonic=110.0,
    )
    assert len(fired2) == 0

    plugins_dir = BACKEND_DIR.parent / "plugins"
    pm = PluginManagerService(plugins_dir, tmp_path)
    items = pm.list_plugins()
    ids = {p["id"]: p for p in items}
    assert "world-clock" in ids and "deep-work-starter" in ids
    assert ids["world-clock"]["widget"]["type"] == "world_clock"
    toggled = pm.toggle_plugin("world-clock", False)
    assert toggled["ok"] is True and toggled["enabled"] is False
    assert PluginManagerService(plugins_dir, tmp_path).list_plugins()[0]["id"] in ids

    with TestClient(server.app) as client:
        r_auto = client.get("/api/automations")
        assert r_auto.status_code == 200 and "macros" in r_auto.json()
        r_plg = client.get("/api/plugins")
        assert r_plg.status_code == 200 and len(r_plg.json()["items"]) >= 2
        r_rel = client.post("/api/plugins/reload")
        assert r_rel.status_code == 200


def test_voice_whisper_preprocessing_and_settings(tmp_path: Path) -> None:
    import io
    import wave

    import numpy as np

    from settings_service import SettingsService
    from voice_service import VoiceService

    cfg = SettingsService(tmp_path)
    assert cfg.get_all()["whisper_model"] == "small"
    assert cfg.get_all()["whisper_language"] == "id"
    assert cfg.get_all()["voice_auto_stop"] is True

    updated = cfg.update({
        "whisper_model": "medium",
        "whisper_language": "auto",
        "mic_device_id": "mic-1",
        "voice_auto_stop": False,
    })
    assert updated["whisper_model"] == "medium"
    assert updated["whisper_language"] == "auto"
    assert updated["mic_device_id"] == "mic-1"
    assert updated["voice_auto_stop"] is False

    # Invalid enum coercion falls back to defaults
    coerced = cfg.update({"whisper_model": "invalid-model", "whisper_language": "zz"})
    assert coerced["whisper_model"] == "small"
    assert coerced["whisper_language"] == "id"

    vs = VoiceService(model_size="small")
    assert vs.status()["model"] == "small"
    vs.set_model_size("medium")
    assert vs.status()["model"] == "medium" and vs.status()["loaded"] is False
    vs.set_model_size("invalid")
    assert vs.status()["model"] == "medium"

    # Build synthetic quiet 16kHz mono WAV (0.6s): 400Hz speech-band + 40Hz rumble + DC offset
    sr = 16000
    t = np.linspace(0.0, 0.6, int(sr * 0.6), endpoint=False)
    sig = 0.012 * np.sin(2 * np.pi * 400.0 * t) + 0.015 * np.sin(2 * np.pi * 40.0 * t) + 0.08
    pcm16 = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    processed, rms_raw, dur = vs._decode_and_preprocess(buf.getvalue(), ".wav")
    assert processed is not None
    assert abs(dur - 0.6) < 0.02
    assert rms_raw > 0.002
    assert abs(float(np.mean(processed))) < 1e-3
    # Normalized RMS should be boosted significantly toward target ~0.095
    assert float(np.sqrt(np.mean(processed * processed))) > rms_raw * 3.0

    # Short WAV (<0.25s) returns graceful error without loading model weights
    short_pcm = np.zeros(int(sr * 0.1), dtype=np.int16)
    short_buf = io.BytesIO()
    with wave.open(short_buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(short_pcm.tobytes())

    with TestClient(server.app) as client:
        resp = client.post(
            "/api/voice/transcribe",
            files={"file": ("short.wav", short_buf.getvalue(), "audio/wav")},
            data={"language": "id"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is False and "singkat" in body["error"].lower()


def test_ui_theme_todo_edit_and_shelf_thumb(tmp_path: Path) -> None:
    from PIL import Image

    from settings_service import SettingsService
    from todo_service import TodoService

    cfg = SettingsService(tmp_path)
    up = cfg.update({
        "ui_theme": "oled",
        "ui_scale": "compact",
        "ui_opacity": 0.40,
        "default_accent": "rose",
        "ui_sounds": True,
    })
    assert up["ui_theme"] == "oled"
    assert up["ui_scale"] == "compact"
    assert up["ui_opacity"] == 0.70  # clamped min
    assert up["default_accent"] == "rose"
    assert up["ui_sounds"] is True

    ts = TodoService(tmp_path)
    it1 = ts.add_item("Draft awal")
    it2 = ts.add_item("Sudah beres")
    ts.toggle_item(it2["id"])
    edited = ts.update_item(it1["id"], "Revisi final")
    assert edited is not None and edited["text"] == "Revisi final"
    removed = ts.clear_completed()
    assert removed == 1
    assert [x["id"] for x in ts.list_items()] == [it1["id"]]

    img_path = tmp_path / "sample.png"
    Image.new("RGBA", (200, 120), (34, 211, 238, 255)).save(img_path, format="PNG")

    with TestClient(server.app) as client:
        add_todo = client.post("/api/todos", json={"text": "Cek API patch"})
        assert add_todo.status_code == 200
        tid = add_todo.json()["item"]["id"]
        patch_res = client.patch(f"/api/todos/{tid}", json={"text": "Updated via API"})
        assert patch_res.status_code == 200 and patch_res.json()["item"]["text"] == "Updated via API"
        client.post(f"/api/todos/{tid}/toggle")
        clr = client.post("/api/todos/clear-completed")
        assert clr.status_code == 200 and clr.json()["removed"] >= 1

        sh_add = client.post("/api/shelf/add", json={"paths": [str(img_path)]})
        assert sh_add.status_code == 200
        sid = sh_add.json()["added"][0]["id"]
        thumb = client.get(f"/api/shelf/thumb/{sid}")
        assert thumb.status_code == 200
        assert thumb.headers["content-type"] == "image/png"
        client.delete(f"/api/shelf/{sid}")


def test_git_hud_dismiss_and_reappear_on_change(tmp_path: Path) -> None:
    import subprocess

    repo = tmp_path / "demo_repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=str(repo), check=True, capture_output=True)
    (repo / "app.py").write_text("print('v1')\n", encoding="utf-8")

    hud = ContextualHudService([repo])
    h1, _ = hud.evaluate("Code.exe", "app.py", {"gpu": {"load_percent": 5}}, {"mic_active": False})
    assert h1["mode"] == "coding"
    assert any(a["id"] == "git_refresh" for a in h1["actions"])

    res = hud.run_action("git_refresh")
    assert res["ok"] is True and res["dismissed"] is True and res["git"]["dirty_count"] == 1

    # Same git state stays hidden
    h2, _ = hud.evaluate("Code.exe", "app.py", {"gpu": {"load_percent": 5}}, {"mic_active": False})
    assert h2["mode"] == "default" and h2["actions"] == []

    # Force cache expiration and introduce a new git change -> HUD reappears
    hud._git_cache = None
    (repo / "extra.py").write_text("print('v2')\n", encoding="utf-8")
    h3, _ = hud.evaluate("Code.exe", "app.py", {"gpu": {"load_percent": 5}}, {"mic_active": False})
    assert h3["mode"] == "coding"
    assert "(2 diubah)" in h3["badge"]
