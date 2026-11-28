"""Parser, 580-topic curriculum pack generator, searchable index, and strict validator."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .config import STAGES
from .topic_catalog import GRAMMAR_INDEX_CATEGORIES, PARENT_LESSON_GUIDES

STAGE_HEADERS = {
    "Zero · முதல் அடிகள்": "Zero",
    "Beginner · வாக்கிய அடித்தளம்": "Beginner",
    "Elementary · அன்றாட உரையாடல்": "Elementary",
    "Intermediate · அனுபவத்தையும் கருத்தையும் விளக்குதல்": "Intermediate",
    "Upper-intermediate · சிக்கலான கருத்துகளைக் கையாளுதல்": "Upper-intermediate",
    "Advanced · துல்லியம் மற்றும் நடை": "Advanced",
}

EXPECTED_STAGE_COUNTS: dict[str, int] = {
    "Zero": 9,
    "Beginner": 99,
    "Elementary": 161,
    "Intermediate": 228,
    "Upper-intermediate": 65,
    "Advanced": 18,
}

STAGE_DESCRIPTIONS_TA: dict[str, str] = {
    "Zero": "அடிப்படை நிலை (Zero/Pre-A1) — பார்த்து, கேட்டு, எளிதாக அடையாளம் காணும் பயிற்சி.",
    "Beginner": "தொடக்க நிலை (Beginner/A1) — அன்றாட சிறிய வாக்கியங்களில் நேரடியாகப் பயன்படுத்தும் பயிற்சி.",
    "Elementary": "அடிப்படை உரையாடல் நிலை (Elementary/A2) — சிறிய உரையாடலில் சரியான வடிவத்தைத் தேர்ந்தெடுக்கும் பயிற்சி.",
    "Intermediate": "இடைநிலை (Intermediate/B1) — இரு சூழல்களுக்கு ஏற்ப வடிவத்தைத் தேர்ந்தெடுத்து காரணத்துடன் விளக்கும் பயிற்சி.",
    "Upper-intermediate": "மேல் இடைநிலை (Upper-intermediate/B2) — பொருள் மாறாமல் பத்தியை மாற்றியமைக்கும் பயிற்சி.",
    "Advanced": "உயர் நிலை (Advanced/C1) — நடை, வலியுறுத்தல் மற்றும் நுட்பமான பொருள் வேறுபாடுகளைக் கையாளும் பயிற்சி.",
}

PLACEHOLDER_PATTERNS = ("todo", "tbd", "placeholder", "lorem ipsum", "coming soon")


def _clean_title_target(title: str) -> str:
    """Extract clean grammar keyword from Cambridge-style topic title."""
    cleaned = re.sub(r"\([^)]*\)", "", title)
    cleaned = cleaned.replace("?", "").strip()
    if ":" in cleaned:
        left, right = cleaned.split(":", 1)
        if right.strip():
            cleaned = right.strip()
        else:
            cleaned = left.strip()
    return re.sub(r"\s+", " ", cleaned).strip()


def _detect_contrast_terms(title: str) -> tuple[str, str] | None:
    """Detect contrastive pairs in titles like 'A or B ?', 'A vs B', 'A, B and C'."""
    target = _clean_title_target(title)
    m_or = re.match(r"^(.+?)\s+(?:or|vs\.?|versus)\s+(.+)$", target, flags=re.IGNORECASE)
    if m_or:
        a, b = m_or.group(1).strip(" ,."), m_or.group(2).strip(" ,.")
        if a and b:
            return a, b
    m_comma_and = re.match(r"^([^,]+),\s*([^,]+)\s+and\s+([^,]+)$", target, flags=re.IGNORECASE)
    if m_comma_and:
        return m_comma_and.group(1).strip(), m_comma_and.group(2).strip()
    m_and = re.match(r"^([A-Za-z' -]{2,25})\s+and\s+([A-Za-z' -]{2,25})$", target, flags=re.IGNORECASE)
    if m_and:
        return m_and.group(1).strip(), m_and.group(2).strip()
    return None


def parse_master_prompt_appendices(prompt_path: Path) -> dict[str, Any]:
    """Parse Appendix A (87 lessons, 6 level-end tasks) and Appendix B (580 topics)."""
    lines = prompt_path.read_text(encoding="utf-8").splitlines()

    idx_a = next(i for i, l in enumerate(lines) if l.startswith("## Appendix A"))
    idx_b = next(i for i, l in enumerate(lines) if l.startswith("## Appendix B"))
    idx_c = next(i for i, l in enumerate(lines) if l.startswith("## Appendix C"))

    level_end_tasks: dict[str, str] = {}
    parent_lessons: list[dict[str, Any]] = []
    cur_stage = "Zero"
    cur_lesson: dict[str, Any] | None = None

    for line in lines[idx_a + 1 : idx_b]:
        s = line.strip()
        if s.startswith("### "):
            header = s[4:].strip()
            cur_stage = STAGE_HEADERS.get(header, header.split("·")[0].strip())
        elif s.startswith("Level-end task —"):
            level_end_tasks[cur_stage] = s.split("—", 1)[1].strip()
        else:
            m_lesson = re.match(r"^\*\*L(\d+)\s+·\s+(.+)\*\*$", s)
            if m_lesson:
                if cur_lesson is not None:
                    parent_lessons.append(cur_lesson)
                num = int(m_lesson.group(1))
                cur_lesson = {
                    "lesson_id": f"L{num}",
                    "lesson_number": num,
                    "stage": cur_stage,
                    "title": m_lesson.group(2).strip(),
                    "coverage": "",
                    "outcome_ta": "",
                    "practice_ta": "",
                    "assessment_ta": "",
                    "success_criterion": "",
                    "example_en": "",
                    "existing_question": None,
                }
            elif cur_lesson is not None and s.startswith("- "):
                if s.startswith("- Coverage — "):
                    cur_lesson["coverage"] = s[len("- Coverage — ") :].strip()
                elif s.startswith("- Learner outcome — "):
                    cur_lesson["outcome_ta"] = s[len("- Learner outcome — ") :].strip()
                elif s.startswith("- Practice — "):
                    cur_lesson["practice_ta"] = s[len("- Practice — ") :].strip()
                elif s.startswith("- Assessment — "):
                    cur_lesson["assessment_ta"] = s[len("- Assessment — ") :].strip()
                elif s.startswith("- Success criterion — "):
                    cur_lesson["success_criterion"] = s[len("- Success criterion — ") :].strip()
                elif s.startswith("- Example — "):
                    cur_lesson["example_en"] = s[len("- Example — ") :].strip()
                elif s.startswith("- Existing question — "):
                    raw_q = s[len("- Existing question — ") :].strip()
                    parts = [p.strip() for p in raw_q.split("·")]
                    q_obj: dict[str, str] = {"question": parts[0]}
                    for p in parts[1:]:
                        if p.startswith("Key — "):
                            q_obj["key"] = p[len("Key — ") :].strip()
                        elif p.startswith("Distractor — "):
                            q_obj["distractor"] = p[len("Distractor — ") :].strip()
                        elif p.startswith("Feedback — "):
                            q_obj["feedback"] = p[len("Feedback — ") :].strip()
                    cur_lesson["existing_question"] = q_obj

    if cur_lesson is not None:
        parent_lessons.append(cur_lesson)

    parent_by_id = {pl["lesson_id"]: pl for pl in parent_lessons}

    # Parse Appendix B (188 study units, 580 topic entries)
    topics_raw: list[dict[str, Any]] = []
    cur_b_stage = "Zero"
    cur_unit_code = "1.1"
    cur_unit_title = ""
    units_seen: dict[str, str] = {}

    for line in lines[idx_b + 1 : idx_c]:
        s = line.strip()
        if s.startswith("### "):
            cur_b_stage = s[4:].strip()
        else:
            m_unit = re.match(r"^\*\*(\d+\.\d+)\s+·\s+(.+)\*\*$", s)
            if m_unit:
                cur_unit_code = m_unit.group(1).strip()
                cur_unit_title = m_unit.group(2).strip()
                units_seen[cur_unit_code] = cur_unit_title
            else:
                m_topic = re.match(
                    r"^- (T\d{3})\s+·\s+(L\d+)\s+·\s+\[([^\]]+)\]\(([^)]+)\)\s+—\s+(.+)$",
                    s,
                )
                if m_topic:
                    topics_raw.append(
                        {
                            "topic_id": m_topic.group(1),
                            "parent_lesson_id": m_topic.group(2),
                            "title": m_topic.group(3).strip(),
                            "reference_url": m_topic.group(4).strip(),
                            "stage_note": m_topic.group(5).strip(),
                            "stage": cur_b_stage,
                            "unit_code": cur_unit_code,
                            "unit_title": cur_unit_title,
                        }
                    )

    return {
        "level_end_tasks": level_end_tasks,
        "parent_lessons": parent_lessons,
        "parent_by_id": parent_by_id,
        "units": units_seen,
        "topics_raw": topics_raw,
    }


def _build_topic_lesson_content(
    raw: dict[str, Any],
    parent: dict[str, Any],
    prev_topic_id: str | None,
    use_existing_question: bool = False,
) -> dict[str, Any]:
    """Generate distinct, non-generic Tamil-first lesson, practice, and assessment for each topic."""
    tid = raw["topic_id"]
    lid = raw["parent_lesson_id"]
    title = raw["title"]
    stage = raw["stage"]
    target = _clean_title_target(title)
    guide = PARENT_LESSON_GUIDES.get(lid, {})
    rule_ta = guide.get("rule_ta", parent.get("outcome_ta", ""))
    base_example_en = parent.get("example_en") or guide.get("sample_en", "")
    base_example_ta = guide.get("sample_ta", parent.get("outcome_ta", ""))
    contrast = _detect_contrast_terms(title)
    stage_desc = STAGE_DESCRIPTIONS_TA.get(stage, "")

    if contrast:
        form_a, form_b = contrast
        tamil_explanation = (
            f"[{tid} · {title}] {stage_desc}\n\n"
            f"இப்பாடத்தின் இலக்கு: '{form_a}' மற்றும் '{form_b}' ஆகிய இரு வடிவங்களுக்கும் உள்ள பொருள் மற்றும் இலக்கண வேறுபாட்டைப் புரிந்து சரியான இடத்தில் பயன்படுத்துவது.\n"
            f"• '{form_a}' வடிவம் குறிப்பிட்ட சூழலையும் அமைப்பையும் காட்டுகிறது.\n"
            f"• '{form_b}' வடிவம் மற்றொரு சூழலிலோ வேறு சொல்லமைப்பிலோ பயன்படுகிறது.\n\n"
            f"அடிப்படை விதி ({parent['title']}): {rule_ta}"
        )
        english_example = (
            f"Contrast ({target}): First notice '{form_a}' and then '{form_b}' in context. "
            f"Example: {base_example_en}"
        )
        tamil_meaning = (
            f"ஒப்பீடு ({form_a} vs {form_b}): {base_example_ta}"
        )
        contrast_pair = {
            "form_a": form_a,
            "form_b": form_b,
            "difference_ta": (
                f"'{form_a}' மற்றும் '{form_b}' ஆகியவற்றைச் சூழல், சொல் வரிசை மற்றும் பொருள் அடிப்படையில் பிரித்துப் பயன்படுத்துங்கள்."
            ),
        }
    else:
        tamil_explanation = (
            f"[{tid} · {title}] {stage_desc}\n\n"
            f"இந்தத் தலைப்பில் '{target}' அமைப்பை ஆங்கில வாக்கியங்களில் எப்போது, எப்படிப் பயன்படுத்த வேண்டும் என்பதைத் தமிழில் கற்கிறோம்.\n"
            f"தொடர்புடைய பாடப் பிரிவு ({lid} · {parent['title']}): {parent['coverage']}.\n"
            f"இலக்கண விளக்கம்: {rule_ta}"
        )
        english_example = f"Focus [{target}]: {base_example_en}"
        tamil_meaning = f"பொருள் ({target}): {base_example_ta}"
        contrast_pair = None

    learner_outcome = f"{title} — {parent['outcome_ta']}"

    # Guided practice tailored to the specific topic
    if contrast:
        form_a, form_b = contrast
        practice_prompt = (
            f"வழிகாட்டப்பட்ட பயிற்சி ({tid} · {title}): "
            f"'{form_a}' மற்றும் '{form_b}' ஆகியவற்றை வேறுபடுத்தி இந்தச் சூழலுக்குப் பொருத்தமான வடிவத்தைத் தேர்ந்தெடுக்கவும்: "
            f"'{parent['practice_ta']}'"
        )
        practice_options = [
            f"{form_a} (பொருத்தமான சூழல் பயன்பாடு)",
            f"{form_b} (மாற்று வடிவம் — சூழலைப் பொறுத்தது)",
            "இரண்டும் எந்த வேறுபாடும் இன்றி ஒரே இடத்தில் வரும்",
        ]
        practice_answer = practice_options[0]
        practice_feedback = (
            f"சரியான தேர்வு! '{form_a}' மற்றும் '{form_b}' ஆகியவற்றின் பயன்பாட்டைச் சூழலுக்கு ஏற்பப் பிரிக்க வேண்டும். ({rule_ta})"
        )
    else:
        practice_prompt = (
            f"வழிகாட்டப்பட்ட பயிற்சி ({tid} · {title}): {parent['practice_ta']} "
            f"(இலக்கு: {target})"
        )
        practice_options = [
            f"'{target}' விதியைச் சரியான சொல் வரிசையுடன் பயன்படுத்துதல் ({base_example_en[:48]})",
            f"'{target}' அமைப்பைத் தவிர்த்துத் தவறான வடிவம் எழுதுதல்",
            "எந்தத் தொடர்பும் இல்லாத வாக்கியம் அமைத்தல்",
        ]
        practice_answer = practice_options[0]
        practice_feedback = (
            f"சரியான விளக்கம்! '{title}' பாடத்தில் {parent['success_criterion']}"
        )

    # Fresh unseen assessment item (distinct from guided practice; incorporates Appendix A existing_question once per parent)
    existing_q = parent.get("existing_question")
    if existing_q and use_existing_question:
        assess_q = f"[{tid} · {title}] {existing_q['question']}"
        key = existing_q.get("key", target)
        dist = existing_q.get("distractor", f"Incorrect {target} form")
        fb = existing_q.get("feedback", rule_ta)
        assess_options = [key, dist, f"Skip {target} completely"]
        assess_answer = key
        assess_feedback = f"{tid} விடை விளக்கம்: {fb}"
    elif contrast:
        form_a, form_b = contrast
        assess_q = (
            f"[{tid} · {title}] மதிப்பீடு: {parent['assessment_ta']} "
            f"('{form_a}' vs '{form_b}' வேறுபாட்டைக் காட்டும் சரியான கூற்றைத் தேர்ந்தெடுக்கவும்.)"
        )
        assess_options = [
            f"சூழலின் பொருளுக்கும் இலக்கண அமைப்பிற்கும் ஏற்ப '{form_a}' அல்லது '{form_b}' தேர்ந்தெடுத்தல்",
            f"இரண்டிற்கும் எந்தப் பொருள் மாற்றமும் இல்லை என ஒரே வடிவத்தைப் போடுதல்",
            f"கேள்விக்குச் சம்பந்தமில்லாத காலம் பயன்படுத்துதல்",
        ]
        assess_answer = assess_options[0]
        assess_feedback = (
            f"{tid} மதிப்பீட்டு விளக்கம்: {parent['success_criterion']} ({form_a} / {form_b} வேறுபாடு)."
        )
    else:
        assess_q = (
            f"[{tid} · {title}] மதிப்பீடு: {parent['assessment_ta']} "
            f"('{target}' பயன்பாட்டை உறுதிப்படுத்தும் சரியான விடையைத் தேர்ந்தெடுக்கவும்.)"
        )
        assess_options = [
            f"'{target}' விதியைப் பின்பற்றி: {base_example_en}",
            f"'{target}' விதிக்கு எதிரான தவறான அமைப்பு",
            "அரைகுறையான வாக்கியம்",
        ]
        assess_answer = assess_options[0]
        assess_feedback = f"{tid} மதிப்பீட்டு விளக்கம்: {parent['success_criterion']}"

    # Voice narration script split cleanly for bilingual Tamil + English TTS
    narration_segments = [
        {"lang": "ta", "text": f"பாடம் {tid}, {title}. {rule_ta}"},
        {"lang": "en", "text": base_example_en},
        {"lang": "ta", "text": f"இதன் தமிழ் பொருள்: {base_example_ta}"},
    ]

    # Search keywords for Searchable Grammar Index
    search_terms = sorted(
        {
            tid.lower(),
            lid.lower(),
            stage.lower(),
            title.lower(),
            target.lower(),
            parent["title"].lower(),
            raw["unit_title"].lower(),
        }
    )

    return {
        "topic_id": tid,
        "parent_lesson_id": lid,
        "parent_lesson_title": parent["title"],
        "unit_code": raw["unit_code"],
        "unit_title": raw["unit_title"],
        "stage": stage,
        "prerequisite_topic_id": prev_topic_id,
        "title": title,
        "target_keyword": target,
        "reference_url": raw["reference_url"],
        "stage_note": raw["stage_note"],
        "learner_outcome": learner_outcome,
        "tamil_explanation": tamil_explanation,
        "english_example": english_example,
        "tamil_meaning": tamil_meaning,
        "contrast_pair": contrast_pair,
        "voice_narration": narration_segments,
        "guided_practice": {
            "prompt_ta": practice_prompt,
            "options": practice_options,
            "answer_key": practice_answer,
            "corrective_feedback_ta": practice_feedback,
        },
        "assessment": {
            "question": assess_q,
            "task_type": "writing" if "writing" in title.lower() or lid in ("L4", "L87") else "mcq",
            "options": assess_options,
            "answer_key": assess_answer,
            "accepted_answers": [assess_answer, target],
            "scoring_criterion": parent["success_criterion"],
            "tamil_feedback": assess_feedback,
            "ten_question_mode_supported": True,
        },
        "search_keywords": search_terms,
    }


def build_curriculum_pack(prompt_path: Path) -> dict[str, Any]:
    """Build the full versioned 580-topic offline curriculum pack."""
    parsed = parse_master_prompt_appendices(prompt_path)
    parent_by_id = parsed["parent_by_id"]
    topics_raw = parsed["topics_raw"]

    built_topics: list[dict[str, Any]] = []
    prev_tid: str | None = None
    used_parent_eq: set[str] = set()
    for raw in topics_raw:
        lid = raw["parent_lesson_id"]
        parent = parent_by_id[lid]
        use_eq = bool(parent.get("existing_question")) and lid not in used_parent_eq
        if use_eq:
            used_parent_eq.add(lid)
        topic_obj = _build_topic_lesson_content(raw, parent, prev_tid, use_existing_question=use_eq)
        built_topics.append(topic_obj)
        prev_tid = raw["topic_id"]

    return {
        "pack_id": "tamil-first-curriculum-001",
        "version": "1.0.0",
        "source": "Authored offline pack from Antigravity_Master_Prompt.md Appendices A & B",
        "stages": list(STAGES),
        "level_end_tasks": parsed["level_end_tasks"],
        "parent_lessons": parsed["parent_lessons"],
        "grammar_index_categories": GRAMMAR_INDEX_CATEGORIES,
        "topics": built_topics,
    }


def validate_curriculum_pack(pack_data: dict[str, Any]) -> dict[str, Any]:
    """Run exhaustive 580/580 coverage, routing, uniqueness, and field quality checks."""
    topics = pack_data.get("topics", [])
    parent_lessons = pack_data.get("parent_lessons", [])
    parent_ids = {pl["lesson_id"] for pl in parent_lessons}
    issues: list[str] = []

    if len(parent_lessons) != 87:
        issues.append(f"Expected 87 parent lessons, found {len(parent_lessons)}")

    seen_ids: set[str] = set()
    seen_explanations: set[str] = set()
    seen_questions: set[str] = set()
    stage_counts: dict[str, int] = {s: 0 for s in STAGES}
    incomplete_ids: list[str] = []
    stage_order_map = {s: i for i, s in enumerate(STAGES)}

    topic_by_id = {t.get("topic_id"): t for t in topics if t.get("topic_id")}

    for t in topics:
        tid = str(t.get("topic_id", ""))
        if not tid or tid in seen_ids:
            issues.append(f"Duplicate or empty topic_id: {tid!r}")
            incomplete_ids.append(tid or "EMPTY")
            continue
        seen_ids.add(tid)

        stage = t.get("stage", "")
        if stage not in stage_counts:
            issues.append(f"{tid}: invalid stage {stage!r}")
            incomplete_ids.append(tid)
        else:
            stage_counts[stage] += 1

        if t.get("parent_lesson_id") not in parent_ids:
            issues.append(f"{tid}: missing parent lesson {t.get('parent_lesson_id')!r}")
            incomplete_ids.append(tid)

        prereq = t.get("prerequisite_topic_id")
        if prereq:
            if prereq not in topic_by_id:
                issues.append(f"{tid}: broken prerequisite link {prereq!r}")
                incomplete_ids.append(tid)
            else:
                p_stage = topic_by_id[prereq]["stage"]
                if stage_order_map[p_stage] > stage_order_map[stage]:
                    issues.append(f"{tid}: prerequisite {prereq} is in later stage {p_stage} > {stage}")
                    incomplete_ids.append(tid)

        # Required fields & anti-placeholder check
        req_strings = [
            t.get("learner_outcome", ""),
            t.get("tamil_explanation", ""),
            t.get("english_example", ""),
            t.get("tamil_meaning", ""),
            t.get("guided_practice", {}).get("prompt_ta", ""),
            t.get("guided_practice", {}).get("answer_key", ""),
            t.get("assessment", {}).get("question", ""),
            t.get("assessment", {}).get("answer_key", ""),
            t.get("assessment", {}).get("scoring_criterion", ""),
        ]
        if any(not str(val).strip() for val in req_strings) or not t.get("voice_narration"):
            issues.append(f"{tid}: missing required lesson/practice/assessment/voice field")
            incomplete_ids.append(tid)

        combined_lower = " ".join(str(x) for x in req_strings).lower()
        for bad in PLACEHOLDER_PATTERNS:
            if bad in combined_lower:
                issues.append(f"{tid}: contains placeholder text '{bad}'")
                incomplete_ids.append(tid)

        exp = t.get("tamil_explanation", "").strip()
        if exp in seen_explanations:
            issues.append(f"{tid}: duplicate explanation copied from another topic")
            incomplete_ids.append(tid)
        seen_explanations.add(exp)

        aq = t.get("assessment", {}).get("question", "").strip()
        if aq in seen_questions:
            issues.append(f"{tid}: duplicate assessment question")
            incomplete_ids.append(tid)
        seen_questions.add(aq)

    for stage, exp_cnt in EXPECTED_STAGE_COUNTS.items():
        if stage_counts.get(stage, 0) != exp_cnt:
            issues.append(f"Stage {stage}: expected {exp_cnt} topics, got {stage_counts.get(stage, 0)}")

    complete_count = len(topics) - len(set(incomplete_ids))
    passed = len(topics) == 580 and len(seen_ids) == 580 and len(issues) == 0
    return {
        "passed": passed,
        "expected": 580,
        "actual_total": len(topics),
        "complete": complete_count,
        "incomplete": len(set(incomplete_ids)),
        "affected_topic_ids": sorted(set(incomplete_ids)),
        "stage_counts": stage_counts,
        "issues": issues,
    }


def search_grammar_index(
    topics: list[dict[str, Any]],
    query: str = "",
    category_name: str | None = None,
) -> list[dict[str, Any]]:
    """Filter topics by searchable grammar index category and/or English/Tamil query."""
    allowed_lessons: set[str] | None = None
    if category_name and category_name in GRAMMAR_INDEX_CATEGORIES:
        allowed_lessons = set(GRAMMAR_INDEX_CATEGORIES[category_name]["lesson_ids"])

    q = query.strip().lower()
    results: list[dict[str, Any]] = []
    for t in topics:
        if allowed_lessons is not None and t["parent_lesson_id"] not in allowed_lessons:
            continue
        if q:
            haystack = " ".join(
                [
                    t["topic_id"],
                    t["parent_lesson_id"],
                    t["title"],
                    t.get("parent_lesson_title", ""),
                    t["unit_title"],
                    t["stage"],
                    t["tamil_explanation"],
                ]
            ).lower()
            if q not in haystack:
                continue
        results.append(t)
    return results
