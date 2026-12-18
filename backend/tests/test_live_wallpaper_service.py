"""Unit tests for LiveWallpaperService media discovery, validation, and state persistence."""

from pathlib import Path

from live_wallpaper_service import LiveWallpaperService


def test_discovery_clamping_and_persistence(tmp_path: Path, monkeypatch) -> None:
    wp_dir = tmp_path / "wallpapers"
    wp_dir.mkdir()
    sample = wp_dir / "mylivewallpapers.com-Neon-City.mp4"
    sample.write_bytes(b"ftypmp42")
    extra = tmp_path / "custom-loop.webm"
    extra.write_bytes(b"webm")

    svc = LiveWallpaperService(wp_dir, tmp_path / "data")
    monkeypatch.setattr(svc, "_should_pause_unlocked", lambda: (False, ""))
    svc._state["active_path"] = ""
    svc._state["custom_paths"] = []

    st = svc.get_status()
    assert any(i["filename"] == "mylivewallpapers.com-Neon-City.mp4" for i in st["items"])

    res = svc.update({"speed": 3.5, "volume": 120, "dim": 95, "fit": "contain", "pos_x": -10, "pos_y": 80})
    assert res["ok"] is True
    assert res["status"]["speed"] == 2.0
    assert res["status"]["volume"] == 100
    assert res["status"]["dim"] == 80
    assert res["status"]["fit"] == "contain"
    assert res["status"]["pos_x"] == 0
    assert res["status"]["pos_y"] == 80

    add_res = svc.add_media(str(extra), activate=True)
    assert add_res["ok"] is True
    assert Path(add_res["status"]["active_path"]).resolve() == extra.resolve()

    rm_res = svc.remove_media(str(extra))
    assert rm_res["ok"] is True
    assert extra.exists()  # Never deletes user source files from disk

    reloaded = LiveWallpaperService(wp_dir, tmp_path / "data")
    assert reloaded.get_status()["fit"] == "contain"
    assert reloaded.get_runtime(hwnd=0)["attached"] is True
    assert reloaded._is_attached_to_workerw(0) is False
