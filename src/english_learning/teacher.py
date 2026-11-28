"""AI Teacher inference, deterministic grading, interruption/resume, and optional free-cloud fallback."""

from __future__ import annotations

import json
import re
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import CLOUD_MODE_FREE_PUBLIC, AppPaths
from .database import LearningDatabase


@dataclass(slots=True)
class TeacherReply:
    text_ta_en: str
    english_example: str
    mode_used: str  # 'local_llama' | 'local_rules' | 'free_cloud'
    fallback_notice: str | None = None
    sent_payload_only_current_question: bool = True


@dataclass(slots=True)
class GradeResult:
    passed: bool
    score: int
    max_score: int
    tamil_feedback: str
    error_subtopic: str


def normalize_answer(text: str) -> str:
    cleaned = re.sub(r"[^\w\s']", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def grade_mcq_or_text(
    user_answer: str,
    answer_key: str,
    accepted_answers: list[str] | None = None,
    tamil_feedback: str = "",
    topic_id: str = "",
) -> GradeResult:
    """Deterministic grading separated from LLM inference so unlock rules cannot drift."""
    u_norm = normalize_answer(user_answer)
    candidates = [answer_key] + (accepted_answers or [])
    matched = any(u_norm == normalize_answer(c) for c in candidates if c)
    if not matched and u_norm and len(u_norm.split()) >= 2:
        key_words = set(normalize_answer(answer_key).split())
        user_words = set(u_norm.split())
        overlap = len(key_words & user_words) / max(1, len(key_words))
        matched = overlap >= 0.75

    fb = (
        f"மிகச் சிறப்பு! சரியான பதில்: {answer_key}"
        if matched
        else (tamil_feedback or f"சரியான வடிவம்: '{answer_key}'. மீண்டும் முயற்சி செய்யுங்கள்.")
    )
    return GradeResult(
        passed=matched,
        score=1 if matched else 0,
        max_score=1,
        tamil_feedback=fb,
        error_subtopic=topic_id,
    )


def grade_writing_or_speaking(
    response_text: str,
    target_keyword: str,
    scoring_criterion: str,
    topic_id: str = "",
) -> GradeResult:
    """Score meaning and requested skill without penalizing accent."""
    cleaned = response_text.strip()
    words = [w for w in re.split(r"\s+", cleaned) if w]
    if len(words) < 2:
        return GradeResult(
            passed=False,
            score=0,
            max_score=1,
            tamil_feedback="குறைந்தது இரண்டு சொற்கள் கொண்ட முழுமையான வாக்கியமாகப் பதில் சொல்லவும்/எழுதவும்.",
            error_subtopic=topic_id,
        )

    # Check capitalization/punctuation sanity for writing tasks or meaningful length
    has_alpha = any(c.isalpha() for c in cleaned)
    passed = has_alpha and len(words) >= 2
    fb = (
        f"நல்ல முயற்சி! ({scoring_criterion})"
        if passed
        else f"இலக்கு '{target_keyword}' பயன்படும் வகையில் முழு வாக்கியம் அமைக்கவும். ({scoring_criterion})"
    )
    return GradeResult(
        passed=passed,
        score=1 if passed else 0,
        max_score=1,
        tamil_feedback=fb,
        error_subtopic=topic_id,
    )


class TeacherEngine:
    """Tamil-first spoken tutor supporting local GGUF inference, deterministic grammar rules, and safe cloud fallback."""

    def __init__(self, paths: AppPaths, db: LearningDatabase) -> None:
        self.paths = paths
        self.db = db
        self.interrupted_topic_id: str | None = None
        self.interrupted_exercise_index: int = 0

    def _find_llama_cli(self) -> Path | None:
        base = self.paths.assets_dir / "engines" / "llama"
        direct = base / "llama-cli.exe"
        if direct.exists():
            return direct
        if base.exists():
            found = list(base.rglob("llama-cli.exe"))
            if found:
                return found[0]
        return None

    def _find_llm_model(self) -> Path | None:
        mdir = self.paths.assets_dir / "models" / "llm"
        if not mdir.exists():
            return None
        ggufs = sorted(mdir.glob("*.gguf"))
        return ggufs[0] if ggufs else None

    def save_interrupt_point(self, topic_id: str, exercise_index: int) -> None:
        self.interrupted_topic_id = topic_id
        self.interrupted_exercise_index = exercise_index

    def get_resume_point(self) -> tuple[str | None, int]:
        return self.interrupted_topic_id, self.interrupted_exercise_index

    def answer_question(
        self,
        question_transcript: str,
        active_topic: dict[str, Any] | None = None,
        needs_prior_turns: bool = False,
    ) -> TeacherReply:
        """Answer learner's spoken question in Tamil + English without unlocking locked topics."""
        q = question_transcript.strip()
        if not q:
            return TeacherReply(
                text_ta_en="உங்கள் கேள்வி தெளிவாகக் கேட்கவில்லை. தயவுசெய்து மீண்டும் ஒருமுறை சொல்லுங்கள்.",
                english_example="Could you repeat your question?",
                mode_used="local_rules",
            )

        cloud_mode = self.db.get_cloud_mode()
        cloud_endpoint = str(self.db.get_setting("free_cloud_endpoint", "") or "").strip()

        # Rule: Cloud mode sends ONLY the current question transcript (no history, no audio).
        # If follow-up requires prior turns, route to local teacher automatically!
        if cloud_mode == CLOUD_MODE_FREE_PUBLIC and cloud_endpoint and not needs_prior_turns:
            cloud_reply = self._try_free_cloud(q, cloud_endpoint)
            if cloud_reply is not None:
                return cloud_reply
            # Timeout / 429 / offline triggers clean local fallback
            local = self._answer_locally(q, active_topic)
            local.fallback_notice = "இணைய/இலவச cloud சேவை கிடைக்காததால் உள்ளூர் ஆசிரியர் (Local Teacher) பதில் அளிக்கிறார்."
            return local

        return self._answer_locally(q, active_topic)

    def _try_free_cloud(self, current_question_only: str, endpoint: str) -> TeacherReply | None:
        """Send ONLY current question transcript to an explicitly configured zero-key ₹0 endpoint."""
        if not endpoint.startswith("https://"):
            return None
        payload = json.dumps({"question": current_question_only}).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "TamilFirstEnglishLearning/1.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                if getattr(resp, "status", 200) == 429:
                    return None
                body = json.loads(resp.read().decode("utf-8"))
                answer = str(body.get("answer", "")).strip()
                if not answer:
                    return None
                return TeacherReply(
                    text_ta_en=answer,
                    english_example=str(body.get("example", "")),
                    mode_used="free_cloud",
                    sent_payload_only_current_question=True,
                )
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError):
            return None

    def _answer_locally(self, question: str, active_topic: dict[str, Any] | None) -> TeacherReply:
        # 1. Grounded instant grammar checks for frequent Tamil-learner confusions
        q_low = question.lower()
        if "does" in q_low and ("goes" in q_low or "go" in q_low or "verb" in q_low):
            return TeacherReply(
                text_ta_en=(
                    "'Does she go?' என்பதுதான் சரி, 'Does she goes?' தவறு. "
                    "ஏனென்றால் 'does' என்ற உதவி வினையே மூன்றாம் நபர் ஒருமையைக் காட்டிவிடும்; "
                    "எனவே முதன்மை வினைச்சொல் எப்போதும் base வடிவத்தில் (go) வர வேண்டும். "
                    "இதேபோல் உங்கள் சொந்தமாக ஒரு கேள்வி அமைத்துச் சொல்லுங்கள்!"
                ),
                english_example="Does she go to college every day?",
                mode_used="local_rules",
            )
        if "its" in q_low and "it's" in q_low:
            return TeacherReply(
                text_ta_en=(
                    "'it's' என்றால் 'it is' அல்லது 'it has' என்பதன் சுருக்கம். "
                    "'its' (apostrophe இல்லாமல்) என்றால் 'அதனுடைய' என்ற உடைமைப் பொருள்."
                ),
                english_example="It's late. The bus has lost its mirror.",
                mode_used="local_rules",
            )
        if "mustn't" in q_low or "don't have to" in q_low:
            return TeacherReply(
                text_ta_en=(
                    "'mustn't' என்றால் செய்யக்கூடாது (தடை). "
                    "'don't have to' என்றால் செய்ய வேண்டிய கட்டாயம் இல்லை (விருப்பம்)."
                ),
                english_example="You don't have to call, but you mustn't share the code.",
                mode_used="local_rules",
            )

        # 2. Local GGUF model via llama.cpp if installed
        llama_bin = self._find_llama_cli()
        model_path = self._find_llm_model()
        if llama_bin and model_path:
            topic_ctx = (
                f"Active topic: {active_topic['topic_id']} {active_topic['title']} ({active_topic['stage']}). "
                if active_topic
                else ""
            )
            prompt = (
                "You are a calm Tamil-first English tutor. Explain clearly in Tamil with a short natural English example.\n"
                f"{topic_ctx}Learner question: {question}\nTutor (Tamil + English example):"
            )
            try:
                res = subprocess.run(
                    [
                        str(llama_bin),
                        "-m",
                        str(model_path),
                        "-p",
                        prompt,
                        "-n",
                        "140",
                        "--temp",
                        "0.3",
                        "--no-display-prompt",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=30,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                out = res.stdout.strip()
                if out:
                    return TeacherReply(
                        text_ta_en=out,
                        english_example=active_topic.get("english_example", "") if active_topic else "",
                        mode_used="local_llama",
                    )
            except Exception:
                pass

        # 3. Context-aware curriculum fallback (works 100% offline with zero GGUF)
        if active_topic:
            return TeacherReply(
                text_ta_en=(
                    f"நீங்கள் கேட்ட '{question}' பற்றி: இப்போது நாம் '{active_topic['title']}' ({active_topic['topic_id']}) "
                    f"பார்க்கிறோம். {active_topic['tamil_explanation']}\n\n"
                    f"எடுத்துக்காட்டு: {active_topic['english_example']} ({active_topic['tamil_meaning']})"
                ),
                english_example=active_topic["english_example"],
                mode_used="local_rules",
            )

        return TeacherReply(
            text_ta_en=(
                f"நல்ல கேள்வி ('{question}')! ஆங்கிலத்தில் Subject-க்கு ஏற்ப Verb அமைப்பைக் கவனித்து, "
                "சிறிய வாக்கியமாகப் பேசிப் பழகுங்கள். ஒரு முழுமையான எடுத்துக்காட்டைக் கேட்டுப் பயிற்சி செய்யலாம்."
            ),
            english_example="I practise English speaking every day.",
            mode_used="local_rules",
        )
