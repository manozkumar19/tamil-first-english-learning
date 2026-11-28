"""Runtime configuration, paths, and mandatory ₹0 policy constants."""

from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from . import APP_ID, APP_VERSION

STAGES: tuple[str, ...] = (
    "Zero",
    "Beginner",
    "Elementary",
    "Intermediate",
    "Upper-intermediate",
    "Advanced",
)

STAGE_LABELS_TA: dict[str, str] = {
    "Zero": "Zero · முதல் அடிகள் (Pre-A1)",
    "Beginner": "Beginner · வாக்கிய அடித்தளம் (A1)",
    "Elementary": "Elementary · அன்றாட உரையாடல் (A2)",
    "Intermediate": "Intermediate · அனுபவமும் கருத்தும் (B1)",
    "Upper-intermediate": "Upper-intermediate · சிக்கலான கருத்துகள் (B2)",
    "Advanced": "Advanced · துல்லியம் மற்றும் நடை (C1)",
}

DAILY_VOCAB_GOAL = 10
DAILY_VOCAB_MAX = None  # Explicitly unlimited per specification
TEN_QUESTION_PASS_SCORE = 8
TEN_QUESTION_TOTAL = 10

CLOUD_MODE_LOCAL_ONLY = "local_only"
CLOUD_MODE_FREE_PUBLIC = "free_cloud"


def get_bundle_root() -> Path:
    """Return the root folder containing bundled data, assets, and manifest."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def get_install_root() -> Path:
    """Return the directory where the executable or source repo resides."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def get_default_data_dir() -> Path:
    """Return the default learner-data directory (overridable via env or installer)."""
    override = os.environ.get("ENGLISH_LEARNING_DATA_DIR")
    if override:
        return Path(override)
    if os.name == "nt":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / APP_ID
    return Path.home() / f".{APP_ID}"


def get_default_assets_dir() -> Path:
    """Return the directory for downloaded models, voices, and optional packs."""
    override = os.environ.get("ENGLISH_LEARNING_ASSETS_DIR")
    if override:
        return Path(override)
    bootstrap_file = get_default_data_dir() / "paths.json"
    if bootstrap_file.exists():
        try:
            payload = json.loads(bootstrap_file.read_text(encoding="utf-8"))
            custom_assets = payload.get("assets_dir")
            if custom_assets:
                return Path(custom_assets)
        except Exception:
            pass
    return get_default_data_dir() / "downloaded_assets"


def get_disk_free_bytes(path: Path) -> int:
    """Return available free bytes on the filesystem containing `path`."""
    probe = path
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    if not probe.exists():
        probe = Path.cwd()
    usage = shutil.disk_usage(probe)
    return int(usage.free)


def get_directory_size_bytes(path: Path) -> int:
    """Return total byte size of files inside `path`."""
    if not path.exists():
        return 0
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            try:
                total += item.stat().st_size
            except OSError:
                pass
    return total


@dataclass(slots=True)
class AppPaths:
    bundle_root: Path
    install_root: Path
    data_dir: Path
    assets_dir: Path
    db_path: Path
    backups_dir: Path
    recordings_dir: Path
    curriculum_pack_path: Path
    vocabulary_pack_path: Path
    manifest_path: Path
    logo_png_path: Path
    icon_ico_path: Path

    @classmethod
    def resolve(
        cls,
        data_dir: Path | None = None,
        assets_dir: Path | None = None,
    ) -> "AppPaths":
        bundle = get_bundle_root()
        install = get_install_root()
        resolved_data = Path(data_dir) if data_dir else get_default_data_dir()
        resolved_assets = Path(assets_dir) if assets_dir else get_default_assets_dir()
        resolved_data.mkdir(parents=True, exist_ok=True)
        resolved_assets.mkdir(parents=True, exist_ok=True)
        backups_dir = resolved_data / "backups"
        backups_dir.mkdir(parents=True, exist_ok=True)
        recordings_dir = resolved_data / "recordings"

        vocab_path = bundle / "data" / "vocabulary_pack.json"
        if not vocab_path.exists():
            vocab_path = bundle / "English_Tamil_Vocabulary.json"

        logo_png = bundle / "assets" / "app_logo.png"
        if not logo_png.exists():
            logo_png = bundle / "Teal speech bubble open-book icon.png"

        return cls(
            bundle_root=bundle,
            install_root=install,
            data_dir=resolved_data,
            assets_dir=resolved_assets,
            db_path=resolved_data / "learning.db",
            backups_dir=backups_dir,
            recordings_dir=recordings_dir,
            curriculum_pack_path=bundle / "data" / "curriculum_pack.json",
            vocabulary_pack_path=vocab_path,
            manifest_path=bundle / "manifest.json",
            logo_png_path=logo_png,
            icon_ico_path=bundle / "assets" / "app_icon.ico",
        )

    def save_assets_dir_preference(self, new_assets_dir: Path) -> None:
        """Persist a custom assets folder (e.g., D:\\EnglishLearningAssets) cleanly."""
        self.assets_dir = Path(new_assets_dir)
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        paths_file = self.data_dir / "paths.json"
        paths_file.write_text(
            json.dumps({"assets_dir": str(self.assets_dir), "app_version": APP_VERSION}, indent=2),
            encoding="utf-8",
        )
