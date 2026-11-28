"""Repeatable release verification command enforcing ₹0 rules, curriculum 580/580, and vocab 5,000/5,000."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from english_learning.curriculum import validate_curriculum_pack  # noqa: E402
from english_learning.manifest import verify_manifest_integrity  # noqa: E402

BANNED_CREDENTIAL_MARKERS = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "api.openai.com",
    "api.anthropic.com",
    "generativelanguage.googleapis.com",
)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    errors: list[str] = []

    # 1. Manifest & ₹0 verification
    m_res = verify_manifest_integrity(ROOT / "manifest.json")
    if not m_res.passed:
        errors.extend([f"MANIFEST: {e}" for e in m_res.errors])

    # 2. Source scan for credential / paid billing leaks
    for py_file in (ROOT / "src").rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        for marker in BANNED_CREDENTIAL_MARKERS:
            if marker in content:
                errors.append(f"CREDENTIAL_SCAN: Found '{marker}' in {py_file}")

    # 3. Curriculum 580/580 coverage check
    c_path = ROOT / "data" / "curriculum_pack.json"
    if not c_path.exists():
        errors.append("Missing data/curriculum_pack.json (run scripts/build_packs.py first)")
    else:
        c_data = json.loads(c_path.read_text(encoding="utf-8"))
        c_rep = validate_curriculum_pack(c_data)
        if not c_rep["passed"]:
            errors.extend([f"CURRICULUM: {i}" for i in c_rep["issues"][:20]])

    # 4. Vocabulary 5,000/5,000 check
    v_path = ROOT / "data" / "vocabulary_pack.json"
    if not v_path.exists():
        errors.append("Missing data/vocabulary_pack.json (run scripts/build_packs.py first)")
    else:
        v_data = json.loads(v_path.read_text(encoding="utf-8"))
        entries = v_data.get("entries", [])
        if len(entries) != 5000:
            errors.append(f"VOCAB: Expected 5000 entries, found {len(entries)}")
        ids = {e["id"] for e in entries}
        words = {e["word"].strip().lower() for e in entries}
        if len(ids) != 5000 or len(words) != 5000:
            errors.append(f"VOCAB: Duplicate IDs ({len(ids)}) or normalized words ({len(words)})")
        missing_ex = [e["id"] for e in entries if not e.get("example_en") or not e.get("example_ta") or not e.get("tamil_meaning")]
        if missing_ex:
            errors.append(f"VOCAB: {len(missing_ex)} entries missing meanings or bilingual examples")
        if v_data.get("daily_goal") != 10 or v_data.get("daily_maximum") is not None:
            errors.append("VOCAB: daily_goal must be 10 and daily_maximum must be null")

    # 5. Icon assets check
    logo_png = ROOT / "assets" / "app_logo.png"
    icon_ico = ROOT / "assets" / "app_icon.ico"
    if not logo_png.exists() or not icon_ico.exists():
        errors.append("ICONS: Missing assets/app_logo.png or assets/app_icon.ico (run scripts/build_icons.py)")
    else:
        ico = Image.open(icon_ico)
        ico_sizes = set(ico.info.get("sizes", []))
        required_sizes = {(16, 16), (32, 32), (48, 48), (256, 256)}
        if not required_sizes.issubset(ico_sizes):
            errors.append(f"ICONS: Missing required ICO sizes {required_sizes - ico_sizes}")

    if errors:
        print("RELEASE VERIFICATION FAILED:")
        for e in errors:
            print(" -", e)
        return 1

    print("RELEASE VERIFICATION PASSED: Manifest INR 0 (Zero-Fee), Curriculum 580/580, Vocabulary 5000/5000, Icons OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
