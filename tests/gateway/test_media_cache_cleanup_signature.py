"""Every cache cleanup the gateway housekeeping loop iterates accepts the loop's call shape.

The loop calls each entry as ``fn(max_age_hours=24)``; a cleanup renamed to another kwarg
raised ``TypeError`` inside housekeeping on every tick (the terminal temp sweep did, once).
"""
import inspect


def test_every_housekeeping_cache_cleanup_accepts_max_age_hours(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    from terminal_backends.local import cleanup_terminal_temp_cache
    from bots.dm_delivery import cleanup_bot_dm_cache
    from bots.relay import cleanup_bot_relay_artifacts
    from tools.code_execution_tool import cleanup_exec_cache
    from tools.results import cleanup_spillover_cache
    from tools.web_result_cache import cleanup_web_cache
    from gateway.platforms.base import (
        cleanup_audio_cache, cleanup_document_cache, cleanup_image_cache,
        cleanup_screenshot_cache, cleanup_video_cache,
    )
    cleanups = (cleanup_image_cache, cleanup_document_cache, cleanup_audio_cache, cleanup_video_cache,
                cleanup_screenshot_cache, cleanup_spillover_cache, cleanup_terminal_temp_cache,
                cleanup_bot_dm_cache, cleanup_bot_relay_artifacts, cleanup_exec_cache, cleanup_web_cache)
    for fn in cleanups:
        inspect.signature(fn).bind(max_age_hours=24)
        assert isinstance(fn(max_age_hours=24), int), fn.__name__


def test_housekeeping_media_caches_sweeps_exec_and_web_with_7day_window(tmp_path, monkeypatch):
    import os
    import time
    from gateway.run_housekeeping_disk import housekeeping_media_caches

    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    exec_dir = tmp_path / "cache" / "exec"
    web_dir = tmp_path / "cache" / "web"
    exec_dir.mkdir(parents=True)
    web_dir.mkdir(parents=True)

    now = time.time()
    exec_recent, exec_old = exec_dir / "stdout-111111111111.txt", exec_dir / "stdout-222222222222.txt"
    web_recent, web_old = web_dir / "a-1111111111.md", web_dir / "b-2222222222.md"
    for p, age_days in ((exec_recent, 2), (exec_old, 8), (web_recent, 2), (web_old, 8)):
        p.write_text("payload", encoding="utf-8")
        ts = now - age_days * 86400
        os.utime(p, (ts, ts))

    housekeeping_media_caches()

    assert exec_recent.exists()
    assert not exec_old.exists()
    assert web_recent.exists()
    assert not web_old.exists()
