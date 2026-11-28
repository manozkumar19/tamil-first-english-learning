"""SQLite persistence layer implementing curriculum, vocabulary, mistakes, and backups."""

from __future__ import annotations

import contextlib
import hashlib
import json
import sqlite3
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .config import (
    CLOUD_MODE_LOCAL_ONLY,
    DAILY_VOCAB_GOAL,
    STAGES,
    TEN_QUESTION_PASS_SCORE,
)

DEFAULT_AVATAR_CONFIG: dict[str, Any] = {
    "outfit": "Kurti",
    "color": "Deep Teal",
    "hairstyle": "Classic Bun",
    "glasses": "None",
    "accessory": "Minimal Studs",
    "display_mode": "normal",
}


def local_today_str() -> str:
    return date.today().isoformat()


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass(slots=True)
class VocabDailyStats:
    local_date: str
    studied_today: int
    daily_goal: int
    total_studied_all_time: int
    total_known: int
    total_bank: int
    remaining_unseen: int
    due_revision_count: int


class LearningDatabase:
    """Thread-safe SQLite store aligned with Section 11 Database Design."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=30.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS parent_lessons (
                    lesson_id TEXT PRIMARY KEY,
                    stage TEXT NOT NULL,
                    lesson_number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    coverage TEXT NOT NULL,
                    outcome_ta TEXT NOT NULL,
                    practice_ta TEXT NOT NULL,
                    assessment_ta TEXT NOT NULL,
                    success_criterion TEXT NOT NULL,
                    example_en TEXT,
                    existing_question_json TEXT,
                    level_end_task_ta TEXT
                );

                CREATE TABLE IF NOT EXISTS topics_and_lessons (
                    topic_id TEXT PRIMARY KEY,
                    topic_order INTEGER NOT NULL,
                    parent_lesson_id TEXT NOT NULL,
                    unit_code TEXT NOT NULL,
                    unit_title TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    stage_order INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    reference_url TEXT NOT NULL,
                    prerequisite_topic_id TEXT,
                    outcome_ta TEXT NOT NULL,
                    content_json TEXT NOT NULL,
                    pack_version TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS assessments_and_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_id TEXT NOT NULL,
                    question_index INTEGER NOT NULL,
                    task_type TEXT NOT NULL,
                    scoring_criterion TEXT NOT NULL,
                    user_response TEXT NOT NULL,
                    transcript_confirmed INTEGER NOT NULL DEFAULT 1,
                    score INTEGER NOT NULL,
                    max_score INTEGER NOT NULL,
                    passed INTEGER NOT NULL,
                    tamil_correction TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS lesson_progress (
                    topic_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL CHECK(status IN ('locked','available','in_progress','completed','revision_needed')),
                    stage TEXT NOT NULL,
                    last_exercise_index INTEGER NOT NULL DEFAULT 0,
                    practice_done INTEGER NOT NULL DEFAULT 0,
                    best_score INTEGER NOT NULL DEFAULT 0,
                    saved_state_json TEXT NOT NULL DEFAULT '{}',
                    completed_at TEXT,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS vocabulary (
                    id TEXT PRIMARY KEY,
                    normalized_word TEXT NOT NULL UNIQUE,
                    word TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    part_of_speech TEXT NOT NULL,
                    tamil_meaning TEXT NOT NULL,
                    example_en TEXT NOT NULL,
                    example_ta TEXT NOT NULL,
                    example_kind TEXT NOT NULL,
                    recall_en TEXT,
                    recall_answer_ta TEXT,
                    pronunciation_text TEXT NOT NULL,
                    source TEXT,
                    source_headword TEXT,
                    pack_id TEXT NOT NULL,
                    pack_version INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS first_study_and_reviews (
                    vocab_id TEXT PRIMARY KEY REFERENCES vocabulary(id) ON DELETE CASCADE,
                    first_study_date TEXT,
                    status TEXT NOT NULL CHECK(status IN ('studied','known')),
                    next_review_date TEXT,
                    review_count INTEGER NOT NULL DEFAULT 0,
                    forgotten_count INTEGER NOT NULL DEFAULT 0,
                    last_reviewed_at TEXT,
                    stage_at_study TEXT
                );

                CREATE TABLE IF NOT EXISTS mistakes_and_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_type TEXT NOT NULL CHECK(entry_type IN ('mistake','setting','avatar','recording')),
                    key TEXT NOT NULL,
                    topic_id TEXT,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE UNIQUE INDEX IF NOT EXISTS idx_settings_unique
                    ON mistakes_and_settings(entry_type, key)
                    WHERE entry_type IN ('setting', 'avatar');

                CREATE TABLE IF NOT EXISTS content_packs (
                    pack_id TEXT PRIMARY KEY,
                    pack_type TEXT NOT NULL,
                    version TEXT NOT NULL,
                    source TEXT NOT NULL,
                    item_count INTEGER NOT NULL,
                    installed_at TEXT NOT NULL,
                    checksum TEXT NOT NULL
                );
                """
            )

    # ------------------------------------------------------------------
    # Settings & Preferences
    # ------------------------------------------------------------------
    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM mistakes_and_settings WHERE entry_type = 'setting' AND key = ?",
                (key,),
            ).fetchone()
            if row is None:
                return default
            return json.loads(row["payload_json"]).get("value", default)

    def set_setting(self, key: str, value: Any) -> None:
        now = _now_iso()
        payload = json.dumps({"value": value}, ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO mistakes_and_settings (entry_type, key, topic_id, payload_json, created_at, updated_at)
                VALUES ('setting', ?, NULL, ?, ?, ?)
                ON CONFLICT(entry_type, key) WHERE entry_type IN ('setting', 'avatar')
                DO UPDATE SET payload_json = excluded.payload_json, updated_at = excluded.updated_at
                """,
                (key, payload, now, now),
            )

    def get_avatar_config(self) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM mistakes_and_settings WHERE entry_type = 'avatar' AND key = 'profile'"
            ).fetchone()
            if row is None:
                return dict(DEFAULT_AVATAR_CONFIG)
            saved = json.loads(row["payload_json"])
            merged = dict(DEFAULT_AVATAR_CONFIG)
            merged.update(saved)
            return merged

    def save_avatar_config(self, config: dict[str, Any]) -> None:
        now = _now_iso()
        merged = dict(DEFAULT_AVATAR_CONFIG)
        merged.update(config)
        payload = json.dumps(merged, ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO mistakes_and_settings (entry_type, key, topic_id, payload_json, created_at, updated_at)
                VALUES ('avatar', 'profile', NULL, ?, ?, ?)
                ON CONFLICT(entry_type, key) WHERE entry_type IN ('setting', 'avatar')
                DO UPDATE SET payload_json = excluded.payload_json, updated_at = excluded.updated_at
                """,
                (payload, now, now),
            )

    def get_cloud_mode(self) -> str:
        mode = self.get_setting("cloud_mode", CLOUD_MODE_LOCAL_ONLY)
        return str(mode)

    def set_cloud_mode(self, mode: str) -> None:
        self.set_setting("cloud_mode", mode)

    def get_recording_consent(self) -> bool:
        return bool(self.get_setting("recording_consent", False))

    def set_recording_consent(self, consent: bool) -> None:
        self.set_setting("recording_consent", bool(consent))

    # ------------------------------------------------------------------
    # Curriculum Import, Onboarding & Progress
    # ------------------------------------------------------------------
    def import_curriculum_pack(self, pack_data: dict[str, Any]) -> int:
        pack_id = str(pack_data["pack_id"])
        version = str(pack_data["version"])
        topics = pack_data["topics"]
        parent_lessons = pack_data["parent_lessons"]
        level_end_tasks = pack_data.get("level_end_tasks", {})
        checksum = hashlib.sha256(
            json.dumps(pack_data, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        now = _now_iso()

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            for pl in parent_lessons:
                conn.execute(
                    """
                    INSERT INTO parent_lessons (
                        lesson_id, stage, lesson_number, title, coverage,
                        outcome_ta, practice_ta, assessment_ta, success_criterion,
                        example_en, existing_question_json, level_end_task_ta
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(lesson_id) DO UPDATE SET
                        stage = excluded.stage,
                        lesson_number = excluded.lesson_number,
                        title = excluded.title,
                        coverage = excluded.coverage,
                        outcome_ta = excluded.outcome_ta,
                        practice_ta = excluded.practice_ta,
                        assessment_ta = excluded.assessment_ta,
                        success_criterion = excluded.success_criterion,
                        example_en = excluded.example_en,
                        existing_question_json = excluded.existing_question_json,
                        level_end_task_ta = excluded.level_end_task_ta
                    """,
                    (
                        pl["lesson_id"],
                        pl["stage"],
                        int(pl["lesson_number"]),
                        pl["title"],
                        pl["coverage"],
                        pl["outcome_ta"],
                        pl["practice_ta"],
                        pl["assessment_ta"],
                        pl["success_criterion"],
                        pl.get("example_en"),
                        json.dumps(pl.get("existing_question"), ensure_ascii=False)
                        if pl.get("existing_question")
                        else None,
                        level_end_tasks.get(pl["stage"], ""),
                    ),
                )

            for idx, topic in enumerate(topics):
                tid = topic["topic_id"]
                stage = topic["stage"]
                stage_order = STAGES.index(stage) if stage in STAGES else 0
                conn.execute(
                    """
                    INSERT INTO topics_and_lessons (
                        topic_id, topic_order, parent_lesson_id, unit_code, unit_title,
                        stage, stage_order, title, reference_url, prerequisite_topic_id,
                        outcome_ta, content_json, pack_version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(topic_id) DO UPDATE SET
                        topic_order = excluded.topic_order,
                        parent_lesson_id = excluded.parent_lesson_id,
                        unit_code = excluded.unit_code,
                        unit_title = excluded.unit_title,
                        stage = excluded.stage,
                        stage_order = excluded.stage_order,
                        title = excluded.title,
                        reference_url = excluded.reference_url,
                        prerequisite_topic_id = excluded.prerequisite_topic_id,
                        outcome_ta = excluded.outcome_ta,
                        content_json = excluded.content_json,
                        pack_version = excluded.pack_version
                    """,
                    (
                        tid,
                        idx + 1,
                        topic["parent_lesson_id"],
                        topic["unit_code"],
                        topic["unit_title"],
                        stage,
                        stage_order,
                        topic["title"],
                        topic["reference_url"],
                        topic.get("prerequisite_topic_id"),
                        topic["learner_outcome"],
                        json.dumps(topic, ensure_ascii=False),
                        version,
                    ),
                )

                default_status = "available" if idx == 0 else "locked"
                conn.execute(
                    """
                    INSERT OR IGNORE INTO lesson_progress (
                        topic_id, status, stage, last_exercise_index, practice_done,
                        best_score, saved_state_json, completed_at, updated_at
                    ) VALUES (?, ?, ?, 0, 0, 0, '{}', NULL, ?)
                    """,
                    (tid, default_status, stage, now),
                )

            conn.execute(
                """
                INSERT INTO content_packs (pack_id, pack_type, version, source, item_count, installed_at, checksum)
                VALUES (?, 'curriculum', ?, ?, ?, ?, ?)
                ON CONFLICT(pack_id) DO UPDATE SET
                    version = excluded.version,
                    source = excluded.source,
                    item_count = excluded.item_count,
                    installed_at = excluded.installed_at,
                    checksum = excluded.checksum
                """,
                (pack_id, version, pack_data.get("source", "bundled"), len(topics), now, checksum),
            )
            conn.execute("COMMIT")
        return len(topics)

    def apply_onboarding(self, start_stage: str, placement_score: int | None = None) -> str:
        """Set initial stage from Start-from-Zero or optional placement test."""
        if start_stage not in STAGES:
            start_stage = "Zero"
        target_order = STAGES.index(start_stage)
        now = _now_iso()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            rows = conn.execute(
                "SELECT topic_id, stage_order FROM topics_and_lessons ORDER BY topic_order ASC"
            ).fetchall()
            first_target_topic = rows[0]["topic_id"] if rows else "T001"
            assigned = False
            for r in rows:
                tid = r["topic_id"]
                s_order = int(r["stage_order"])
                existing = conn.execute(
                    "SELECT status FROM lesson_progress WHERE topic_id = ?", (tid,)
                ).fetchone()
                cur_status = existing["status"] if existing else "locked"
                if s_order < target_order:
                    # Earlier material stays available for revision
                    new_status = "completed" if cur_status == "completed" else "revision_needed"
                elif s_order == target_order and not assigned:
                    first_target_topic = tid
                    assigned = True
                    new_status = "completed" if cur_status == "completed" else "available"
                else:
                    new_status = cur_status
                conn.execute(
                    "UPDATE lesson_progress SET status = ?, updated_at = ? WHERE topic_id = ?",
                    (new_status, now, tid),
                )
            conn.execute("COMMIT")
        self.set_setting("onboarded", True)
        self.set_setting("onboarding_stage", start_stage)
        if placement_score is not None:
            self.set_setting("placement_score", placement_score)
        self.set_setting("current_topic_id", first_target_topic)
        return first_target_topic

    def get_all_topics(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT t.*, lp.status, lp.last_exercise_index, lp.practice_done, lp.best_score, lp.completed_at
                FROM topics_and_lessons t
                LEFT JOIN lesson_progress lp ON lp.topic_id = t.topic_id
                ORDER BY t.topic_order ASC
                """
            ).fetchall()
        result: list[dict[str, Any]] = []
        for r in rows:
            content = json.loads(r["content_json"])
            content["status"] = r["status"] or "locked"
            content["last_exercise_index"] = int(r["last_exercise_index"] or 0)
            content["practice_done"] = bool(r["practice_done"])
            content["best_score"] = int(r["best_score"] or 0)
            content["completed_at"] = r["completed_at"]
            result.append(content)
        return result

    def get_topic(self, topic_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            r = conn.execute(
                """
                SELECT t.*, lp.status, lp.last_exercise_index, lp.practice_done, lp.best_score,
                       lp.saved_state_json, lp.completed_at
                FROM topics_and_lessons t
                LEFT JOIN lesson_progress lp ON lp.topic_id = t.topic_id
                WHERE t.topic_id = ?
                """,
                (topic_id,),
            ).fetchone()
        if r is None:
            return None
        content = json.loads(r["content_json"])
        content["status"] = r["status"] or "locked"
        content["last_exercise_index"] = int(r["last_exercise_index"] or 0)
        content["practice_done"] = bool(r["practice_done"])
        content["best_score"] = int(r["best_score"] or 0)
        content["saved_state"] = json.loads(r["saved_state_json"] or "{}")
        content["completed_at"] = r["completed_at"]
        return content

    def get_parent_lessons(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM parent_lessons ORDER BY lesson_number ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_current_topic_id(self) -> str:
        saved = self.get_setting("current_topic_id")
        if saved:
            return str(saved)
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT t.topic_id FROM topics_and_lessons t
                JOIN lesson_progress lp ON lp.topic_id = t.topic_id
                WHERE lp.status IN ('in_progress', 'available')
                ORDER BY t.topic_order ASC LIMIT 1
                """
            ).fetchone()
        return row["topic_id"] if row else "T001"

    def save_exercise_position(
        self,
        topic_id: str,
        exercise_index: int,
        practice_done: bool | None = None,
        state: dict[str, Any] | None = None,
        is_preview: bool = False,
    ) -> None:
        """Save exercise position for active topics; previews on locked topics leave status intact."""
        now = _now_iso()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status, practice_done, saved_state_json FROM lesson_progress WHERE topic_id = ?",
                (topic_id,),
            ).fetchone()
            if row is None:
                return
            cur_status = row["status"]
            if is_preview and cur_status == "locked":
                return
            new_status = "in_progress" if cur_status == "available" else cur_status
            new_practice = int(bool(practice_done)) if practice_done is not None else int(row["practice_done"])
            merged_state = json.loads(row["saved_state_json"] or "{}")
            if state:
                merged_state.update(state)
            conn.execute(
                """
                UPDATE lesson_progress
                SET status = ?, last_exercise_index = ?, practice_done = ?,
                    saved_state_json = ?, updated_at = ?
                WHERE topic_id = ?
                """,
                (new_status, exercise_index, new_practice, json.dumps(merged_state), now, topic_id),
            )
        if cur_status != "locked":
            self.set_setting("current_topic_id", topic_id)

    def record_assessment_attempt(
        self,
        topic_id: str,
        question_index: int,
        task_type: str,
        scoring_criterion: str,
        user_response: str,
        score: int,
        max_score: int,
        passed: bool,
        tamil_correction: str = "",
        transcript_confirmed: bool = True,
    ) -> dict[str, Any]:
        """Record attempt, enforce unlock rules, and log failed responses to My Mistakes."""
        now = _now_iso()
        unlocked_next: str | None = None
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO assessments_and_attempts (
                    topic_id, question_index, task_type, scoring_criterion,
                    user_response, transcript_confirmed, score, max_score,
                    passed, tamil_correction, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic_id,
                    question_index,
                    task_type,
                    scoring_criterion,
                    user_response,
                    int(transcript_confirmed),
                    score,
                    max_score,
                    int(passed),
                    tamil_correction,
                    now,
                ),
            )

            if not passed:
                mistake_payload = json.dumps(
                    {
                        "topic_id": topic_id,
                        "question_index": question_index,
                        "task_type": task_type,
                        "user_response": user_response,
                        "tamil_correction": tamil_correction,
                    },
                    ensure_ascii=False,
                )
                conn.execute(
                    """
                    INSERT INTO mistakes_and_settings (entry_type, key, topic_id, payload_json, created_at, updated_at)
                    VALUES ('mistake', ?, ?, ?, ?, ?)
                    """,
                    (f"{topic_id}:{now}", topic_id, mistake_payload, now, now),
                )

            lp = conn.execute(
                "SELECT status, best_score, practice_done FROM lesson_progress WHERE topic_id = ?",
                (topic_id,),
            ).fetchone()
            if lp is not None and lp["status"] != "locked":
                new_best = max(int(lp["best_score"]), int(score))
                meets_ten_rule = True if max_score != 10 else (score >= TEN_QUESTION_PASS_SCORE)
                if passed and meets_ten_rule and bool(lp["practice_done"]):
                    conn.execute(
                        """
                        UPDATE lesson_progress
                        SET status = 'completed', best_score = ?, completed_at = COALESCE(completed_at, ?), updated_at = ?
                        WHERE topic_id = ?
                        """,
                        (new_best, now, now, topic_id),
                    )
                    cur_row = conn.execute(
                        "SELECT topic_order FROM topics_and_lessons WHERE topic_id = ?",
                        (topic_id,),
                    ).fetchone()
                    if cur_row:
                        nxt = conn.execute(
                            "SELECT topic_id FROM topics_and_lessons WHERE topic_order > ? ORDER BY topic_order ASC LIMIT 1",
                            (cur_row["topic_order"],),
                        ).fetchone()
                        if nxt:
                            nxt_id = nxt["topic_id"]
                            conn.execute(
                                """
                                UPDATE lesson_progress
                                SET status = CASE WHEN status = 'locked' THEN 'available' ELSE status END,
                                    updated_at = ?
                                WHERE topic_id = ?
                                """,
                                (now, nxt_id),
                            )
                            unlocked_next = nxt_id
                else:
                    conn.execute(
                        "UPDATE lesson_progress SET best_score = ?, updated_at = ? WHERE topic_id = ?",
                        (new_best, now, topic_id),
                    )
            conn.execute("COMMIT")

        if unlocked_next:
            self.set_setting("current_topic_id", unlocked_next)
        return {"passed": passed, "unlocked_next": unlocked_next}

    def get_mistakes(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT m.id, m.topic_id, m.payload_json, m.created_at, t.title AS topic_title
                FROM mistakes_and_settings m
                LEFT JOIN topics_and_lessons t ON t.topic_id = m.topic_id
                WHERE m.entry_type = 'mistake'
                ORDER BY m.id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        out = []
        for r in rows:
            p = json.loads(r["payload_json"])
            p["id"] = r["id"]
            p["topic_title"] = r["topic_title"] or p.get("topic_id", "")
            p["created_at"] = r["created_at"]
            out.append(p)
        return out

    def get_curriculum_progress_summary(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM topics_and_lessons").fetchone()[0]
            completed = conn.execute(
                "SELECT COUNT(*) FROM lesson_progress WHERE status = 'completed'"
            ).fetchone()[0]
            stage_rows = conn.execute(
                """
                SELECT t.stage,
                       COUNT(*) AS total,
                       SUM(CASE WHEN lp.status = 'completed' THEN 1 ELSE 0 END) AS completed
                FROM topics_and_lessons t
                LEFT JOIN lesson_progress lp ON lp.topic_id = t.topic_id
                GROUP BY t.stage
                ORDER BY MIN(t.stage_order)
                """
            ).fetchall()
        return {
            "total": int(total),
            "completed": int(completed),
            "stages": [dict(r) for r in stage_rows],
        }

    # ------------------------------------------------------------------
    # Vocabulary Bank, Daily Goal (10, unlimited max), & Revision
    # ------------------------------------------------------------------
    def import_vocabulary_pack(self, pack_data: dict[str, Any]) -> dict[str, int]:
        """Import or replenish vocabulary while preserving existing progress and deduplicating."""
        pack_id = str(pack_data.get("pack_id", "custom-pack"))
        pack_version = int(pack_data.get("version", 1))
        entries = pack_data.get("entries", [])
        checksum = hashlib.sha256(
            json.dumps(pack_data, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        now = _now_iso()
        inserted = 0
        updated = 0
        dedup_skipped = 0

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            for e in entries:
                vid = str(e["id"]).strip()
                word = str(e["word"]).strip()
                norm = word.lower()
                existing_by_id = conn.execute(
                    "SELECT id FROM vocabulary WHERE id = ?", (vid,)
                ).fetchone()
                existing_by_word = conn.execute(
                    "SELECT id FROM vocabulary WHERE normalized_word = ?", (norm,)
                ).fetchone()

                if existing_by_word and existing_by_word["id"] != vid:
                    dedup_skipped += 1
                    continue

                params = (
                    vid,
                    norm,
                    word,
                    str(e.get("stage", "Zero")),
                    str(e.get("part_of_speech", "noun")),
                    str(e["tamil_meaning"]),
                    str(e.get("example_en", "")),
                    str(e.get("example_ta", "")),
                    str(e.get("example_kind", "authored")),
                    e.get("recall_en"),
                    e.get("recall_answer_ta"),
                    str(e.get("pronunciation_text", word)),
                    e.get("source"),
                    e.get("source_headword"),
                    pack_id,
                    pack_version,
                )
                if existing_by_id:
                    conn.execute(
                        """
                        UPDATE vocabulary SET
                            normalized_word=?, word=?, stage=?, part_of_speech=?,
                            tamil_meaning=?, example_en=?, example_ta=?, example_kind=?,
                            recall_en=?, recall_answer_ta=?, pronunciation_text=?,
                            source=?, source_headword=?, pack_id=?, pack_version=?
                        WHERE id=?
                        """,
                        params[1:] + (vid,),
                    )
                    updated += 1
                else:
                    conn.execute(
                        """
                        INSERT INTO vocabulary (
                            id, normalized_word, word, stage, part_of_speech,
                            tamil_meaning, example_en, example_ta, example_kind,
                            recall_en, recall_answer_ta, pronunciation_text,
                            source, source_headword, pack_id, pack_version
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        params,
                    )
                    inserted += 1

            conn.execute(
                """
                INSERT INTO content_packs (pack_id, pack_type, version, source, item_count, installed_at, checksum)
                VALUES (?, 'vocabulary', ?, ?, ?, ?, ?)
                ON CONFLICT(pack_id) DO UPDATE SET
                    version = excluded.version,
                    source = excluded.source,
                    item_count = excluded.item_count,
                    installed_at = excluded.installed_at,
                    checksum = excluded.checksum
                """,
                (pack_id, str(pack_version), str(pack_data.get("source", "bundled")), len(entries), now, checksum),
            )
            conn.execute("COMMIT")

        return {"inserted": inserted, "updated": updated, "deduplicated": dedup_skipped}

    def get_daily_vocab_stats(self, target_date: str | None = None) -> VocabDailyStats:
        today = target_date or local_today_str()
        with self._connect() as conn:
            studied_today = conn.execute(
                "SELECT COUNT(*) FROM first_study_and_reviews WHERE status = 'studied' AND first_study_date = ?",
                (today,),
            ).fetchone()[0]
            total_studied = conn.execute(
                "SELECT COUNT(*) FROM first_study_and_reviews WHERE status = 'studied'"
            ).fetchone()[0]
            total_known = conn.execute(
                "SELECT COUNT(*) FROM first_study_and_reviews WHERE status = 'known'"
            ).fetchone()[0]
            total_bank = conn.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
            due_rev = conn.execute(
                """
                SELECT COUNT(*) FROM first_study_and_reviews
                WHERE status = 'studied' AND next_review_date <= ?
                """,
                (today,),
            ).fetchone()[0]
        remaining = max(0, int(total_bank) - int(total_studied) - int(total_known))
        return VocabDailyStats(
            local_date=today,
            studied_today=int(studied_today),
            daily_goal=DAILY_VOCAB_GOAL,
            total_studied_all_time=int(total_studied),
            total_known=int(total_known),
            total_bank=int(total_bank),
            remaining_unseen=remaining,
            due_revision_count=int(due_rev),
        )

    def get_next_vocab_card(
        self,
        preferred_stage: str | None = None,
        allow_other_stages: bool = False,
    ) -> dict[str, Any]:
        """Return the next unseen card or an accurate stage/bank exhaustion status."""
        with self._connect() as conn:
            if preferred_stage:
                row = conn.execute(
                    """
                    SELECT v.* FROM vocabulary v
                    LEFT JOIN first_study_and_reviews f ON f.vocab_id = v.id
                    WHERE f.vocab_id IS NULL AND v.stage = ?
                    ORDER BY v.id ASC LIMIT 1
                    """,
                    (preferred_stage,),
                ).fetchone()
                if row is not None:
                    return {"status": "ok", "card": dict(row)}

                if not allow_other_stages:
                    other = conn.execute(
                        """
                        SELECT v.stage, COUNT(*) AS cnt FROM vocabulary v
                        LEFT JOIN first_study_and_reviews f ON f.vocab_id = v.id
                        WHERE f.vocab_id IS NULL
                        GROUP BY v.stage
                        """
                    ).fetchall()
                    if other:
                        return {
                            "status": "stage_exhausted",
                            "exhausted_stage": preferred_stage,
                            "available_stages": [dict(o) for o in other],
                        }
                    return {"status": "bank_exhausted"}

            any_row = conn.execute(
                """
                SELECT v.* FROM vocabulary v
                LEFT JOIN first_study_and_reviews f ON f.vocab_id = v.id
                WHERE f.vocab_id IS NULL
                ORDER BY
                    CASE v.stage
                        WHEN 'Zero' THEN 0
                        WHEN 'Beginner' THEN 1
                        WHEN 'Elementary' THEN 2
                        WHEN 'Intermediate' THEN 3
                        WHEN 'Upper-intermediate' THEN 4
                        WHEN 'Advanced' THEN 5
                        ELSE 6
                    END,
                    v.id ASC
                LIMIT 1
                """
            ).fetchone()
            if any_row is not None:
                return {"status": "ok", "card": dict(any_row)}
        return {"status": "bank_exhausted"}

    def mark_word_finished(self, vocab_id: str, target_date: str | None = None) -> dict[str, Any]:
        """Atomically credit first-study once and add the word to revision immediately."""
        today = target_date or local_today_str()
        now = _now_iso()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            word_row = conn.execute(
                "SELECT stage FROM vocabulary WHERE id = ?", (vocab_id,)
            ).fetchone()
            if word_row is None:
                conn.execute("ROLLBACK")
                raise ValueError(f"Unknown vocab_id: {vocab_id}")

            existing = conn.execute(
                "SELECT status, first_study_date FROM first_study_and_reviews WHERE vocab_id = ?",
                (vocab_id,),
            ).fetchone()
            credited = False
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO first_study_and_reviews (
                        vocab_id, first_study_date, status, next_review_date,
                        review_count, forgotten_count, last_reviewed_at, stage_at_study
                    ) VALUES (?, ?, 'studied', ?, 0, 0, ?, ?)
                    """,
                    (vocab_id, today, today, now, word_row["stage"]),
                )
                credited = True
            conn.execute("COMMIT")
        return {"credited": credited, "stats": self.get_daily_vocab_stats(today)}

    def mark_word_already_known(self, vocab_id: str) -> None:
        """Skip a known word without earning new-word credit and keep it in known list."""
        now = _now_iso()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT OR IGNORE INTO first_study_and_reviews (
                    vocab_id, first_study_date, status, next_review_date,
                    review_count, forgotten_count, last_reviewed_at, stage_at_study
                ) VALUES (?, NULL, 'known', NULL, 0, 0, ?, NULL)
                """,
                (vocab_id, now),
            )
            conn.execute("COMMIT")

    def get_revision_cards(
        self,
        study_date: str | None = None,
        due_only: bool = False,
        as_of_date: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return studied cards prioritizing forgotten words first."""
        today = as_of_date or local_today_str()
        clauses = ["f.status = 'studied'"]
        params: list[Any] = []
        if study_date:
            clauses.append("f.first_study_date = ?")
            params.append(study_date)
        if due_only:
            clauses.append("f.next_review_date <= ?")
            params.append(today)
        sql = f"""
            SELECT v.*, f.first_study_date, f.next_review_date, f.review_count,
                   f.forgotten_count, f.last_reviewed_at
            FROM first_study_and_reviews f
            JOIN vocabulary v ON v.id = f.vocab_id
            WHERE {' AND '.join(clauses)}
            ORDER BY f.forgotten_count DESC, f.next_review_date ASC, f.first_study_date DESC, v.id ASC
        """
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_revision_dates(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT first_study_date AS study_date,
                       COUNT(*) AS word_count,
                       SUM(CASE WHEN forgotten_count > 0 THEN 1 ELSE 0 END) AS forgotten_count
                FROM first_study_and_reviews
                WHERE status = 'studied' AND first_study_date IS NOT NULL
                GROUP BY first_study_date
                ORDER BY first_study_date DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def record_revision_attempt(
        self,
        vocab_id: str,
        remembered: bool,
        target_date: str | None = None,
    ) -> dict[str, Any]:
        today_str = target_date or local_today_str()
        today_dt = date.fromisoformat(today_str)
        now = _now_iso()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT review_count, forgotten_count FROM first_study_and_reviews WHERE vocab_id = ?",
                (vocab_id,),
            ).fetchone()
            if row is None:
                conn.execute("ROLLBACK")
                raise ValueError(f"Word not in revision: {vocab_id}")
            rev_count = int(row["review_count"])
            forg_count = int(row["forgotten_count"])
            if remembered:
                rev_count += 1
                intervals = (1, 3, 7, 14, 30)
                days = intervals[min(rev_count - 1, len(intervals) - 1)]
                next_dt = (today_dt + timedelta(days=days)).isoformat()
            else:
                forg_count += 1
                next_dt = today_str
            conn.execute(
                """
                UPDATE first_study_and_reviews
                SET review_count = ?, forgotten_count = ?, next_review_date = ?, last_reviewed_at = ?
                WHERE vocab_id = ?
                """,
                (rev_count, forg_count, next_dt, now, vocab_id),
            )
            conn.execute("COMMIT")
        return {"review_count": rev_count, "forgotten_count": forg_count, "next_review_date": next_dt}

    def get_content_packs(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM content_packs ORDER BY pack_type, pack_id").fetchall()
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Backup Export & Restore (Portable across reinstalls / 2nd PC)
    # ------------------------------------------------------------------
    def export_backup(self, dest_zip_path: Path) -> Path:
        dest_zip = Path(dest_zip_path)
        dest_zip.parent.mkdir(parents=True, exist_ok=True)
        temp_db = dest_zip.parent / f".backup_tmp_{self.db_path.name}"
        if temp_db.exists():
            temp_db.unlink()
        try:
            with contextlib.closing(sqlite3.connect(self.db_path)) as src, contextlib.closing(
                sqlite3.connect(temp_db)
            ) as dst:
                src.backup(dst)
            db_bytes = temp_db.read_bytes()
            sha256 = hashlib.sha256(db_bytes).hexdigest()
            meta = {
                "format_version": 1,
                "created_at": _now_iso(),
                "db_sha256": sha256,
            }
            with zipfile.ZipFile(dest_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("learning.db", db_bytes)
                zf.writestr("backup_meta.json", json.dumps(meta, indent=2))
        finally:
            if temp_db.exists():
                temp_db.unlink()
        return dest_zip

    def restore_backup(self, src_zip_path: Path) -> None:
        src_zip = Path(src_zip_path)
        if not src_zip.exists():
            raise FileNotFoundError(f"Backup archive not found: {src_zip}")
        with zipfile.ZipFile(src_zip, "r") as zf:
            meta = json.loads(zf.read("backup_meta.json").decode("utf-8"))
            db_bytes = zf.read("learning.db")
        actual_sha = hashlib.sha256(db_bytes).hexdigest()
        if actual_sha != meta.get("db_sha256"):
            raise ValueError("Backup checksum verification failed; archive may be corrupted.")

        temp_db = self.db_path.parent / f".restore_tmp_{self.db_path.name}"
        try:
            temp_db.write_bytes(db_bytes)
            with contextlib.closing(sqlite3.connect(temp_db)) as check_conn:
                tables = {
                    r[0]
                    for r in check_conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
            required = {"topics_and_lessons", "lesson_progress", "vocabulary", "first_study_and_reviews"}
            if not required.issubset(tables):
                raise ValueError(f"Backup database missing required tables: {required - tables}")
            with contextlib.closing(sqlite3.connect(temp_db)) as src, contextlib.closing(
                sqlite3.connect(self.db_path)
            ) as dst:
                src.backup(dst)
        finally:
            if temp_db.exists():
                temp_db.unlink()
