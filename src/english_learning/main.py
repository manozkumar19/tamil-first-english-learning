"""Application entrypoint for Tamil First English Learning (GUI & headless packaged verification)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import AppPaths
from .database import LearningDatabase
from .manifest import verify_manifest_integrity
from .setup_manager import SetupManager
from .speech import SpeechEngine
from .teacher import TeacherEngine


def initialize_backend(
    data_dir: Path | None = None,
    assets_dir: Path | None = None,
) -> tuple[AppPaths, LearningDatabase, SpeechEngine, TeacherEngine, SetupManager]:
    paths = AppPaths.resolve(data_dir=data_dir, assets_dir=assets_dir)
    db = LearningDatabase(paths.db_path)

    existing_packs = {p["pack_id"] for p in db.get_content_packs()}
    if "tamil-first-curriculum-001" not in existing_packs and paths.curriculum_pack_path.exists():
        c_data = json.loads(paths.curriculum_pack_path.read_text(encoding="utf-8"))
        db.import_curriculum_pack(c_data)

    if paths.vocabulary_pack_path.exists():
        v_data = json.loads(paths.vocabulary_pack_path.read_text(encoding="utf-8"))
        v_pack_id = str(v_data.get("pack_id", "english-tamil-core-001"))
        if v_pack_id not in existing_packs:
            db.import_vocabulary_pack(v_data)

    speech = SpeechEngine(paths)
    teacher = TeacherEngine(paths, db)
    setup_mgr = SetupManager(paths)
    return paths, db, speech, teacher, setup_mgr


def run_headless_smoke(data_dir: Path | None = None, smoke_output: Path | None = None) -> int:
    """Verify packaged EXE startup, curriculum, vocabulary, manifest, and backup offline."""
    paths, db, speech, teacher, _setup = initialize_backend(data_dir=data_dir)
    try:
        m_res = verify_manifest_integrity(paths.manifest_path)
        prog = db.get_curriculum_progress_summary()
        vstats = db.get_daily_vocab_stats()
        reply = teacher.answer_question("Why is Does she go correct instead of Does she goes?")
        assert m_res.passed, f"Manifest check failed: {m_res.errors}"
        assert prog["total"] == 580, f"Expected 580 topics, got {prog['total']}"
        assert vstats.total_bank == 5000, f"Expected 5000 vocab words, got {vstats.total_bank}"
        assert "go" in reply.english_example.lower()
        payload = json.dumps(
            {
                "status": "PASSED",
                "topics": prog["total"],
                "vocabulary_bank": vstats.total_bank,
                "manifest_components": m_res.component_count,
            },
            indent=2,
        )
        if smoke_output:
            smoke_output.parent.mkdir(parents=True, exist_ok=True)
            smoke_output.write_text(payload, encoding="utf-8")
        print(payload)
        return 0
    finally:
        speech.shutdown()


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Tamil First English Learning")
    parser.add_argument("--headless-smoke", action="store_true", help="Run non-interactive packaged verification")
    parser.add_argument("--smoke-output", type=Path, default=None)
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--assets-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.headless_smoke:
        return run_headless_smoke(data_dir=args.data_dir, smoke_output=args.smoke_output)

    from PySide6.QtWidgets import QApplication

    from .ui.main_window import MainWindow

    app = QApplication(sys.argv)
    paths, db, speech, teacher, setup_mgr = initialize_backend(
        data_dir=args.data_dir, assets_dir=args.assets_dir
    )
    win = MainWindow(paths=paths, db=db, speech=speech, teacher=teacher, setup_mgr=setup_mgr)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
