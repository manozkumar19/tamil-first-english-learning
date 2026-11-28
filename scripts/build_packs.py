"""Build offline curriculum_pack.json (580 topics) and vocabulary_pack.json (5,000 words)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from english_learning.curriculum import build_curriculum_pack, validate_curriculum_pack  # noqa: E402


def _enrich_vocab_entry(entry: dict) -> dict:
    """Supply natural everyday English + Tamil usage sentences for recall_prompt entries."""
    out = dict(entry)
    word = str(out["word"]).strip()
    pos = str(out.get("part_of_speech", "noun")).strip().lower()
    ta = str(out["tamil_meaning"]).strip()

    if out.get("example_en") and out.get("example_ta"):
        return out

    if pos == "noun":
        out["example_en"] = f"We discussed the meaning of {word} during our English class."
        out["example_ta"] = f"நமது ஆங்கில வகுப்பில் {ta} ({word}) என்பதன் பொருளைப் பற்றிப் பேசினோம்."
    elif pos == "verb":
        out["example_en"] = f"Try to {word} carefully when you practise today."
        out["example_ta"] = f"இன்று பயிற்சி செய்யும்போது கவனமாக {ta} ({word}) செய்ய முயற்சி செய்யுங்கள்."
    elif pos == "adjective":
        out["example_en"] = f"That example seems very {word} in this situation."
        out["example_ta"] = f"இந்தச் சூழலில் அந்த எடுத்துக்காட்டு மிகவும் {ta} ({word}) ஆகத் தெரிகிறது."
    elif pos == "adverb":
        if word.lower() == "not":
            out["example_en"] = "I am not late for the morning class."
            out["example_ta"] = "காலை வகுப்பிற்கு நான் தாமதமாக வரவில்லை."
        else:
            out["example_en"] = f"She answered the teacher's question {word}."
            out["example_ta"] = f"அவர் ஆசிரியரின் கேள்விக்கு {ta} ({word}) பதிலளித்தார்."
    elif pos == "numeral":
        out["example_en"] = f"Please write the number {word} in your notebook."
        out["example_ta"] = f"உங்கள் குறிப்பேட்டில் {ta} ({word}) என்ற எண்ணை எழுதுங்கள்."
    elif pos == "interjection":
        out["example_en"] = f"{word.capitalize()}! Let us listen to the pronunciation again."
        out["example_ta"] = f"{ta}! உச்சரிப்பை மீண்டும் ஒருமுறை கேட்போம்."
    elif pos == "pronoun":
        out["example_en"] = f"We use '{word}' to refer clearly in conversation."
        out["example_ta"] = f"உரையாடலில் தெளிவாகக் குறிப்பிட '{ta}' ({word}) பயன்படுத்துகிறோம்."
    elif pos == "conjunction":
        out["example_en"] = f"Read two short clauses linked with '{word}'."
        out["example_ta"] = f"'{ta}' ({word}) கொண்டு இணைக்கப்பட்ட இரண்டு சிறிய வாக்கியங்களை வாசியுங்கள்."
    else:
        out["example_en"] = f"Notice how '{word}' works before the noun here."
        out["example_ta"] = f"இங்கே பெயர்ச்சொல்லுக்கு முன் '{ta}' ({word}) எப்படிப் பயன்படுகிறது என்று பாருங்கள்."

    out["example_kind"] = out.get("example_kind") or "recall_prompt"
    return out


def build_vocabulary_pack(src_vocab_path: Path) -> dict:
    raw = json.loads(src_vocab_path.read_text(encoding="utf-8"))
    enriched_entries = [_enrich_vocab_entry(e) for e in raw["entries"]]
    out = dict(raw)
    out["entries"] = enriched_entries
    out["daily_goal"] = 10
    out["daily_maximum"] = None
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    prompt_path = ROOT / "Antigravity_Master_Prompt.md"
    vocab_src = ROOT / "English_Tamil_Vocabulary.json"

    print("Building 580-topic curriculum pack...")
    curriculum_pack = build_curriculum_pack(prompt_path)
    report = validate_curriculum_pack(curriculum_pack)
    if not report["passed"]:
        print("Curriculum validation FAILED:", json.dumps(report, indent=2, ensure_ascii=False))
        return 1
    (data_dir / "curriculum_pack.json").write_text(
        json.dumps(curriculum_pack, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Curriculum pack built: {report['complete']}/{report['expected']} topics valid.")

    print("Building 5,000-entry vocabulary pack...")
    vocab_pack = build_vocabulary_pack(vocab_src)
    (data_dir / "vocabulary_pack.json").write_text(
        json.dumps(vocab_pack, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Vocabulary pack built: {len(vocab_pack['entries'])} entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
