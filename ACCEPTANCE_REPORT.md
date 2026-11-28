# Acceptance Report — Tamil First English Learning v1.0.0

- **Target Device:** Dell 15 DC15255 (Windows 11)
- **Repository Folder:** `d:\EnglishLearningApp`
- **Build Route:** GitHub Actions (`windows-latest`) via `.github/workflows/build-windows.yml` (preserves laptop storage; zero heavy build tools installed locally)

## Current Verification Status (Before Cloud CI Run)

| Check | Status | Environment & Evidence | Remaining Action / Blocker |
| --- | --- | --- | --- |
| Source files, 87 lessons, 188 units, 580 topics parsed | Passed | PowerShell inspection of `Antigravity_Master_Prompt.md` (`Lessons=87 Units=188 Topics=580`) | None |
| 5,000-entry English–Tamil bank uniqueness | Passed | PowerShell validation of `English_Tamil_Vocabulary.json` (5,000 unique IDs, 5,000 unique words, 0 missing meanings) | None |
| ₹0 Component Manifest & JSON syntax | Pending CI Execution | `manifest.json` authored & checked for JSON syntax; no paid keys/APIs | Run `python scripts/verify_release.py` in GitHub Actions / Codespaces (Python not installed locally) |
| Transparent PNG + Multi-res ICO (`16..256`) | Pending CI Execution | `scripts/build_icons.py` authored from `Teal speech bubble open-book icon.png` | Run in GitHub Actions `windows-latest` |
| 580/580 Curriculum & 5,000-Entry Pack Build + `pytest` | Pending CI Execution | `scripts/build_packs.py` & `tests/test_app_core.py` authored | Run in GitHub Actions `windows-latest` / Codespaces |
| `EnglishLearning.exe` & `EnglishLearning-Setup.exe` Build | Pending CI Execution | `EnglishLearning.spec`, `installer/EnglishLearning.iss`, `.github/workflows/build-windows.yml` authored | Upload repo to GitHub to produce `dist/installer/EnglishLearning-Setup.exe` artifact |
| Packaged App Headless Smoke & Keep/Purge Uninstall | Pending CI Execution | Automated verification scripted in `.github/workflows/build-windows.yml` | Executes automatically on `windows-latest` |
| Real Microphone Tamil/Tanglish/English STT | Pending Laptop Test | Requires physical Dell 15 DC15255 microphone + Whisper `ggml-base.bin` download | Test after installing `EnglishLearning-Setup.exe` on Dell 15 DC15255 |
| Bilingual Tamil/English Calm Voice Listening | Pending Laptop Test | Requires human Tamil speaker listening check + Piper voices / Windows 11 SAPI5 | Listen to mixed Tamil + English lesson on laptop |
| Interactive 3D Avatar, Start Menu & Installed Apps Uninstall | Pending Laptop Test | Requires interactive Windows 11 desktop profile | Double-click `EnglishLearning-Setup.exe`, install to `D:`, test & uninstall via Settings → Apps → Installed apps |
| Dell 15 DC15255 Latency & Peak Memory Benchmark | Pending Laptop Test | Target hardware unavailable during source authoring | Record Windows version, RAM, CPU, startup time, response latency & peak RAM |
