"""Unit tests for TrayBoostService protection rules, persistence, and StartupApproved helpers."""

from pathlib import Path

from hardware_os_service import HardwareOSService
from tray_boost_service import TrayBoostService, evaluate_tray_protection


def test_protection_policy_rules() -> None:
    locked, prot, _ = evaluate_tray_protection("explorer", r"C:\Windows\explorer.exe", 999, False, current_pid=1)
    assert locked is True and prot is True

    locked, prot, _ = evaluate_tray_protection(
        "electron",
        r"D:\Project-Maker\cyber-island\frontend\node_modules\electron\dist\electron.exe",
        888,
        False,
        current_pid=1,
    )
    assert locked is True and prot is True

    locked, prot, _ = evaluate_tray_protection("chrome", r"C:\Program Files\Google\Chrome\chrome.exe", 777, True, current_pid=1)
    assert locked is False and prot is True

    locked, prot, _ = evaluate_tray_protection("discord", r"C:\Users\u\AppData\Local\Discord\Discord.exe", 666, False, current_pid=1)
    assert locked is False and prot is False


def test_tray_override_persistence_and_boost_dry(tmp_path: Path, monkeypatch) -> None:
    svc = TrayBoostService(tmp_path)
    sample_items = {
        "items": [
            {
                "key": r"c:\apps\bloat.exe",
                "pid": 4321,
                "process_name": "bloat",
                "display_name": "BloatApp",
                "exe_path": r"c:\apps\bloat.exe",
                "memory_mb": 128.5,
                "ram_pct": 100.0,
                "has_visible_window": False,
                "is_overflow_hidden": True,
                "is_system_locked": False,
                "is_protected": False,
                "can_close": True,
                "protection_reason": "Safe to close",
            }
        ],
        "total_count": 1,
        "safe_count": 1,
        "safe_ram_mb": 128.5,
    }
    monkeypatch.setattr(svc, "list_tray_apps", lambda: sample_items)
    res = svc.set_protected(r"C:\Apps\Bloat.exe", True)
    assert res["ok"] is True

    reloaded = TrayBoostService(tmp_path)
    assert reloaded._overrides[r"c:\apps\bloat.exe"] is True

    closed_calls: list[str] = []
    monkeypatch.setattr(svc, "_close_target_processes", lambda exe, name, refresh_ui=True: (closed_calls.append(name) or (True, 128.5, None)))
    monkeypatch.setattr(svc, "refresh_system_tray", lambda: None)
    boost = svc.run_boost()
    assert boost["ok"] is True
    assert boost["closed"] == 1
    assert boost["freed_mb"] == 128.5
    assert closed_calls == ["bloat"]


def test_startup_approved_byte_encoding() -> None:
    en_bytes = HardwareOSService._build_approved_bytes(True)
    dis_bytes = HardwareOSService._build_approved_bytes(False)
    assert len(en_bytes) == 12 and HardwareOSService._is_approved_enabled(en_bytes) is True
    assert len(dis_bytes) == 12 and HardwareOSService._is_approved_enabled(dis_bytes) is False
    assert HardwareOSService._is_approved_enabled(None) is True
    assert HardwareOSService._is_locked_startup("Cyber Island.lnk", r"D:\Project-Maker\cyber-island\frontend\node_modules\electron\dist\electron.exe")[0] is True
    assert HardwareOSService._is_locked_startup("Discord", r"C:\Users\u\AppData\Local\Discord\Update.exe")[0] is False
