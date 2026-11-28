"""Automated test suite covering curriculum 580/580, vocab rules, AI teacher fallback, backup, and UI."""

from __future__ import annotations

import json
import os
import urllib.error
from pathlib import Path
from unittest import mock

import pytest

from english_learning.config import CLOUD_MODE_FREE_PUBLIC, CLOUD_MODE_LOCAL_ONLY, AppPaths
from english_learning.curriculum import search_grammar_index, validate_curriculum_pack
from english_learning.database import LearningDatabase
from english_learning.manifest import verify_manifest_integrity
from english_learning.speech import split_bilingual_segments
from english_learning.teacher import TeacherEngine, grade_mcq_or_text

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def temp_env(tmp_path: Path):
    data_dir = tmp_path / "data_dir"
    assets_dir = tmp_path / "assets_dir"
    paths = AppPaths.resolve(data_dir=data_dir, assets_dir=assets_dir)
    db = LearningDatabase(paths.db_path)
    c_pack = json.loads((ROOT / "data" / "curriculum_pack.json").read_text(encoding="utf-8"))
    v_pack = json.loads((ROOT / "data" / "vocabulary_pack.json").read_text(encoding="utf-8"))
    db.import_curriculum_pack(c_pack)
    db.import_vocabulary_pack(v_pack)
    return paths, db


def test_manifest_and_curriculum_coverage() -> None:
    m_res = verify_manifest_integrity(ROOT / "manifest.json")
    assert m_res.passed, m_res.errors
    c_pack = json.loads((ROOT / "data" / "curriculum_pack.json").read_text(encoding="utf-8"))
    rep = validate_curriculum_pack(c_pack)
    assert rep["passed"], rep["issues"]
    assert rep["complete"] == 580


def test_curriculum_unlock_preview_and_search_views(temp_env) -> None:
    _paths, db = temp_env
    db.apply_onboarding("Zero")
    assert db.get_topic("T001")["status"] == "available"
    assert db.get_topic("T015")["status"] == "locked"

    # Previewing a locked topic leaves its unlock status unchanged
    db.save_exercise_position("T015", exercise_index=1, practice_done=True, is_preview=True)
    assert db.get_topic("T015")["status"] == "locked"

    # Dual views return the exact same underlying topic ID
    all_topics = db.get_all_topics()
    found = search_grammar_index(all_topics, query="Present simple", category_name="Tenses · Present")
    assert any(t["topic_id"] == "T041" for t in found)

    # Complete practice + pass assessment on T001 unlocks T002; failure records to My Mistakes
    t1 = db.get_topic("T001")
    bad = grade_mcq_or_text("wrong choice", t1["assessment"]["answer_key"], topic_id="T001")
    assert not bad.passed
    db.record_assessment_attempt(
        "T001", 1, "mcq", t1["assessment"]["scoring_criterion"], "wrong choice", 0, 1, False, bad.tamil_feedback
    )
    assert len(db.get_mistakes()) == 1

    db.save_exercise_position("T001", 1, practice_done=True)
    res = db.record_assessment_attempt(
        "T001", 1, "mcq", t1["assessment"]["scoring_criterion"], t1["assessment"]["answer_key"], 1, 1, True, "OK"
    )
    assert res["unlocked_next"] == "T002"
    assert db.get_topic("T001")["status"] == "completed"
    assert db.get_topic("T002")["status"] == "available"

    # 10-question test requires 8/10
    t2 = db.get_topic("T002")
    db.save_exercise_position("T002", 1, practice_done=True)
    fail_7 = db.record_assessment_attempt("T002", 1, "mcq", "8/10", "resp", 7, 10, True, "7/10")
    assert fail_7["unlocked_next"] is None
    pass_8 = db.record_assessment_attempt("T002", 1, "mcq", "8/10", "resp", 8, 10, True, "8/10")
    assert pass_8["unlocked_next"] == "T003"


def test_vocabulary_daily_goal_10_unlimited_revision_and_dedup(temp_env) -> None:
    paths, db = temp_env
    day1 = "2026-11-28"
    day2 = "2026-11-29"

    # 1. Study 4 words then reopen DB (restart simulation) -> still 4/10
    for i in range(1, 5):
        vid = f"V{i:04d}"
        res = db.mark_word_finished(vid, day1)
        assert res["credited"] is True
    db_reopened = LearningDatabase(paths.db_path)
    stats = db_reopened.get_daily_vocab_stats(day1)
    assert stats.studied_today == 4
    assert stats.due_revision_count == 4

    # 2. Double tap V0001 -> no duplicate credit
    dup = db_reopened.mark_word_finished("V0001", day1)
    assert dup["credited"] is False
    assert db_reopened.get_daily_vocab_stats(day1).studied_today == 4

    # 3. Already know skips without daily credit
    db_reopened.mark_word_already_known("V0005")
    assert db_reopened.get_daily_vocab_stats(day1).studied_today == 4
    assert db_reopened.get_daily_vocab_stats(day1).total_known == 1

    # 4. Complete 10, 11, 25, and 100 in the same day (no daily cap!)
    for i in range(6, 102):
        db_reopened.mark_word_finished(f"V{i:04d}", day1)
    s100 = db_reopened.get_daily_vocab_stats(day1)
    assert s100.studied_today == 100

    # 5. Forgotten words sort first in revision
    db_reopened.record_revision_attempt("V0003", remembered=False, target_date=day1)
    rev_cards = db_reopened.get_revision_cards(due_only=True, as_of_date=day1)
    assert rev_cards[0]["id"] == "V0003"

    # 6. Midnight rollover resets today's count to 0 while keeping day1 revisions
    s_day2 = db_reopened.get_daily_vocab_stats(day2)
    assert s_day2.studied_today == 0
    assert len(db_reopened.get_revision_cards(study_date=day1)) == 100

    # 7. Duplicate pack import preserves progress & deduplicates by normalized word
    dup_pack = {
        "pack_id": "extra-test-pack",
        "version": 1,
        "entries": [
            {
                "id": "V9999",
                "stage": "Zero",
                "word": "I",  # Already exists as V0001
                "part_of_speech": "pronoun",
                "tamil_meaning": "நான்",
                "example_en": "I am here.",
                "example_ta": "நான் இங்கே இருக்கிறேன்.",
            }
        ],
    }
    imp = db_reopened.import_vocabulary_pack(dup_pack)
    assert imp["deduplicated"] == 1
    assert db_reopened.get_daily_vocab_stats(day1).studied_today == 100


def test_teacher_local_fallback_and_cloud_privacy(temp_env) -> None:
    paths, db = temp_env
    teacher = TeacherEngine(paths, db)
    assert db.get_cloud_mode() == CLOUD_MODE_LOCAL_ONLY

    # Local mode answers grammar question without network
    r1 = teacher.answer_question("Why is Does she go right instead of Does she goes?")
    assert r1.mode_used == "local_rules"
    assert "Does she go" in r1.english_example

    # Free cloud mode sends ONLY current question; HTTP 429 triggers local fallback
    db.set_cloud_mode(CLOUD_MODE_FREE_PUBLIC)
    db.set_setting("free_cloud_endpoint", "https://example.invalid/free-tutor")

    captured_payloads = []

    def _mock_urlopen(req, timeout=8):  # noqa: ARG001
        captured_payloads.append(json.loads(req.data.decode("utf-8")))
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)

    with mock.patch("urllib.request.urlopen", side_effect=_mock_urlopen):
        r2 = teacher.answer_question("Does she goes?", active_topic=db.get_topic("T041"))
    assert captured_payloads == [{"question": "Does she goes?"}]
    assert r2.mode_used == "local_rules"
    assert r2.fallback_notice is not None

    # Follow-up needing prior turns routes straight to local teacher without hitting cloud
    with mock.patch("urllib.request.urlopen") as m_net:
        r3 = teacher.answer_question("What about my previous answer?", needs_prior_turns=True)
    m_net.assert_not_called()
    assert r3.mode_used == "local_rules"


def test_backup_export_and_restore_round_trip(temp_env, tmp_path: Path) -> None:
    paths, db = temp_env
    db.apply_onboarding("Beginner")
    db.mark_word_finished("V0001", "2026-11-28")
    db.save_avatar_config({"outfit": "Saree", "color": "Emerald", "glasses": "Round Gold"})

    backup_zip = tmp_path / "test_backup.zip"
    db.export_backup(backup_zip)
    assert backup_zip.exists()

    # Restore into fresh DB
    fresh_db = LearningDatabase(tmp_path / "fresh" / "learning.db")
    fresh_db.restore_backup(backup_zip)
    assert fresh_db.get_setting("onboarding_stage") == "Beginner"
    assert fresh_db.get_avatar_config()["outfit"] == "Saree"
    assert fresh_db.get_daily_vocab_stats("2026-11-28").total_studied_all_time == 1


def test_bilingual_tts_segmentation() -> None:
    segs = split_bilingual_segments("இங்கே பாருங்கள்: She goes to college. சரியான அமைப்பு.")
    langs = [s[0] for s in segs]
    assert langs == ["ta", "en", "ta"]


def test_ui_offscreen_smoke_and_spec_rules(temp_env) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QLineEdit, QTextEdit

    from english_learning.setup_manager import SetupManager
    from english_learning.speech import SpeechEngine
    from english_learning.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    paths, db = temp_env
    speech = SpeechEngine(paths)
    teacher = TeacherEngine(paths, db)
    setup_mgr = SetupManager(paths)
    win = MainWindow(paths, db, speech, teacher, setup_mgr)
    try:
        # Teacher chat page must omit keyboard text input box for chat
        t_page = win.pages["teacher"]
        assert len(t_page.findChildren(QLineEdit)) == 0
        for te in t_page.findChildren(QTextEdit):
            assert te.isReadOnly() is True

        # Omit 'teacher speaking' / 'teacher listening' text labels
        all_text = " ".join(lbl.text().lower() for lbl in win.findChildren(type(win.home_stage_lbl)))
        assert "teacher speaking" not in all_text
        assert "teacher listening" not in all_text

        # Avatar normal and lightweight render without errors
        win.avatar_widget.set_avatar_config({"outfit": "Blazer", "display_mode": "lightweight"})
        win.avatar_widget.repaint()
    finally:
        win.close()
        app.processEvents()
