"""Unit tests for NativeTaskbarService normalization, serialization, and ABGR encoding."""

from pathlib import Path

from native_taskbar_service import NativeTaskbarService, _parse_legacy_hex, _to_abgr


def test_color_and_abgr_encoding() -> None:
    assert _to_abgr("#ff8800", 100) == 0xFF0088FF
    assert _to_abgr("#ff8800", 0) == 0x000088FF
    assert _to_abgr("#112233", 50) == (128 << 24) | 0x332211
    assert _parse_legacy_hex("#FF8800FF") == ("#ff8800", 100)
    assert _parse_legacy_hex("#00000000") == ("#000000", 0)


def test_state_persistence_and_rule_updates(tmp_path: Path, monkeypatch) -> None:
    fake_native = tmp_path / "native"
    fake_native.mkdir()
    (fake_native / "CyberTaskbarTAP.dll").write_bytes(b"mz")
    (fake_native / "CyberTaskbarInject.exe").write_bytes(b"mz")

    svc = NativeTaskbarService(tmp_path / "data", native_dir=fake_native)
    monkeypatch.setattr(svc, "_is_tap_alive", lambda: True)
    monkeypatch.setattr(svc, "_get_explorer_pid", lambda: 1234)
    pushed: list[tuple[bool, str, int, bool]] = []
    monkeypatch.setattr(
        svc,
        "_write_registry_config",
        lambda enabled, app: pushed.append((enabled, app["accent"], app["alpha"], app["show_line"])) or (1, 2, 0, 0),
    )

    res = svc.update_settings({
        "desktop": {"accent": "acrylic", "rgb": "#123456", "alpha": 64, "show_line": True},
        "rules": {"maximized_window_appearance": {"enabled": True, "accent": "opaque"}},
    })
    assert res["ok"] is True
    assert res["status"]["installed"] is True
    assert res["status"]["desktop"]["accent"] == "acrylic"
    assert res["status"]["desktop"]["alpha"] == 64
    assert res["status"]["rules"]["maximized_window_appearance"]["enabled"] is True

    reloaded = NativeTaskbarService(tmp_path / "data", native_dir=fake_native)
    st = reloaded.get_status()
    assert st["desktop"]["rgb"] == "#123456"
    assert st["desktop"]["show_line"] is True
    assert st["rules"]["maximized_window_appearance"]["accent"] == "opaque"
