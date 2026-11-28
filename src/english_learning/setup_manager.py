"""First-run ₹0 asset/model pack downloader with size detection, resume, and retry."""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from .config import AppPaths, get_directory_size_bytes, get_disk_free_bytes
from .manifest import get_allowed_download_hosts, load_manifest


@dataclass(slots=True)
class DownloadableAsset:
    asset_id: str
    title: str
    category: str
    url: str
    relative_path: str
    estimated_mb: int
    license_name: str
    is_archive: bool = False
    companion_url: str | None = None
    companion_rel_path: str | None = None


CATALOG_ASSETS: list[DownloadableAsset] = [
    DownloadableAsset(
        asset_id="tts-piper-engine",
        title="Piper Neural TTS Engine (Windows CPU)",
        category="tts_engine",
        url="https://api.github.com/repos/rhasspy/piper/releases/latest",
        relative_path="engines/piper/piper.exe",
        estimated_mb=25,
        license_name="MIT",
        is_archive=True,
    ),
    DownloadableAsset(
        asset_id="tts-voice-en-amy",
        title="English Calm Female Voice (en_US-amy-medium)",
        category="voice_pack",
        url="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx",
        relative_path="voices/en_US-amy-medium.onnx",
        estimated_mb=63,
        license_name="MIT",
        companion_url="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json",
        companion_rel_path="voices/en_US-amy-medium.onnx.json",
    ),
    DownloadableAsset(
        asset_id="tts-voice-ta-rasa",
        title="Tamil Female Voice (ta_IN-rasa_female-medium)",
        category="voice_pack",
        url="https://huggingface.co/tinisoft/piper-ta_IN-rasa_female-medium/resolve/main/ta_IN-rasa_female-medium.onnx",
        relative_path="voices/ta_IN-rasa_female-medium.onnx",
        estimated_mb=64,
        license_name="Open / Personal Local Use",
        companion_url="https://huggingface.co/tinisoft/piper-ta_IN-rasa_female-medium/resolve/main/ta_IN-rasa_female-medium.onnx.json",
        companion_rel_path="voices/ta_IN-rasa_female-medium.onnx.json",
    ),
    DownloadableAsset(
        asset_id="stt-whisper-cpp-engine",
        title="Whisper.cpp Offline Speech Engine (Windows CPU)",
        category="stt_engine",
        url="https://api.github.com/repos/ggml-org/whisper.cpp/releases/latest",
        relative_path="engines/whisper/whisper-cli.exe",
        estimated_mb=12,
        license_name="MIT",
        is_archive=True,
    ),
    DownloadableAsset(
        asset_id="stt-whisper-base-model",
        title="Whisper Multilingual Base Model (Tamil + English)",
        category="stt_model",
        url="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin",
        relative_path="models/stt/ggml-base.bin",
        estimated_mb=148,
        license_name="MIT",
    ),
    DownloadableAsset(
        asset_id="llm-llama-cpp-engine",
        title="Llama.cpp Offline CPU Engine (Windows x64)",
        category="llm_engine",
        url="https://api.github.com/repos/ggml-org/llama.cpp/releases/latest",
        relative_path="engines/llama/llama-cli.exe",
        estimated_mb=22,
        license_name="MIT",
        is_archive=True,
    ),
    DownloadableAsset(
        asset_id="llm-qwen25-1.5b-gguf",
        title="Qwen2.5-1.5B-Instruct Q4_K_M Local Teacher",
        category="llm_model",
        url="https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        relative_path="models/llm/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        estimated_mb=1020,
        license_name="Apache-2.0",
    ),
]


def _validate_host(url: str, allowed_hosts: set[str]) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Only HTTPS downloads are permitted: {url}")
    host = (parsed.hostname or "").lower()
    if allowed_hosts and host not in allowed_hosts:
        raise ValueError(f"Download host '{host}' is not listed in manifest free_cloud_services.")


def _resolve_github_release_zip(api_url: str, asset_id: str, allowed_hosts: set[str]) -> str:
    _validate_host(api_url, allowed_hosts)
    req = urllib.request.Request(api_url, headers={"User-Agent": "TamilFirstEnglishLearning/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    assets = data.get("assets", [])
    if asset_id == "tts-piper-engine":
        patterns = ("piper_windows_amd64.zip",)
    elif asset_id == "stt-whisper-cpp-engine":
        patterns = ("whisper-bin-x64.zip", "bin-x64.zip")
    else:
        patterns = ("bin-win-cpu-x64.zip", "bin-win-avx2-x64.zip")

    for pat in patterns:
        for item in assets:
            if pat in str(item.get("name", "")).lower():
                return str(item["browser_download_url"])
    raise RuntimeError(f"No matching Windows x64 archive found in release {api_url}")


def download_resumable(
    url: str,
    dest_path: Path,
    allowed_hosts: set[str],
    progress_cb: Callable[[int, int], None] | None = None,
) -> Path:
    """Download file anonymously over HTTPS with HTTP Range resume support."""
    _validate_host(url, allowed_hosts)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")
    existing = part_path.stat().st_size if part_path.exists() else 0

    headers = {"User-Agent": "TamilFirstEnglishLearning/1.0"}
    if existing > 0:
        headers["Range"] = f"bytes={existing}-"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status = getattr(resp, "status", 200)
            content_len = int(resp.headers.get("Content-Length", "0") or 0)
            if status == 206 and existing > 0:
                total = existing + content_len
                mode = "ab"
                downloaded = existing
            else:
                total = content_len
                mode = "wb"
                downloaded = 0

            with part_path.open(mode) as out_f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        progress_cb(downloaded, total)
    except urllib.error.HTTPError as exc:
        if exc.code == 416 and part_path.exists():
            pass
        else:
            raise

    part_path.replace(dest_path)
    return dest_path


class SetupManager:
    """Manage storage checks, installed pack status, and resumable ₹0 downloads."""

    def __init__(self, paths: AppPaths) -> None:
        self.paths = paths
        self.manifest = load_manifest(paths.manifest_path) if paths.manifest_path.exists() else {}
        self.allowed_hosts = get_allowed_download_hosts(self.manifest)

    def get_storage_report(self) -> dict[str, float | str]:
        free_bytes = get_disk_free_bytes(self.paths.assets_dir)
        used_bytes = get_directory_size_bytes(self.paths.assets_dir)
        return {
            "assets_dir": str(self.paths.assets_dir),
            "data_dir": str(self.paths.data_dir),
            "free_mb": round(free_bytes / (1024 * 1024), 1),
            "free_gb": round(free_bytes / (1024 * 1024 * 1024), 2),
            "installed_assets_mb": round(used_bytes / (1024 * 1024), 1),
        }

    def list_assets_status(self) -> list[dict]:
        rows = []
        for asset in CATALOG_ASSETS:
            target = self.paths.assets_dir / asset.relative_path
            installed = target.exists()
            actual_mb = round(target.stat().st_size / (1024 * 1024), 1) if installed else 0.0
            rows.append(
                {
                    "asset_id": asset.asset_id,
                    "title": asset.title,
                    "category": asset.category,
                    "estimated_mb": asset.estimated_mb,
                    "installed": installed,
                    "actual_mb": actual_mb,
                    "license": asset.license_name,
                    "path": str(target),
                }
            )
        return rows

    def install_asset(
        self,
        asset_id: str,
        progress_cb: Callable[[int, int], None] | None = None,
    ) -> Path:
        asset = next((a for a in CATALOG_ASSETS if a.asset_id == asset_id), None)
        if asset is None:
            raise ValueError(f"Unknown asset_id: {asset_id}")

        free_mb = get_disk_free_bytes(self.paths.assets_dir) / (1024 * 1024)
        if free_mb < asset.estimated_mb + 50:
            raise OSError(
                f"Insufficient space on {self.paths.assets_dir}: "
                f"{free_mb:.1f} MB free, need ~{asset.estimated_mb + 50} MB."
            )

        url = asset.url
        if asset.is_archive and "api.github.com" in url:
            url = _resolve_github_release_zip(url, asset.asset_id, self.allowed_hosts)

        target = self.paths.assets_dir / asset.relative_path
        if asset.is_archive:
            zip_dest = self.paths.assets_dir / "tmp" / f"{asset.asset_id}.zip"
            download_resumable(url, zip_dest, self.allowed_hosts, progress_cb)
            extract_dir = target.parent
            extract_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zip_dest, "r") as zf:
                zf.extractall(extract_dir)
            zip_dest.unlink(missing_ok=True)
            # Locate binary inside extracted subfolders if nested
            if not target.exists():
                candidates = list(extract_dir.rglob(target.name))
                if candidates:
                    return candidates[0]
            return target

        download_resumable(url, target, self.allowed_hosts, progress_cb)
        if asset.companion_url and asset.companion_rel_path:
            comp_dest = self.paths.assets_dir / asset.companion_rel_path
            download_resumable(asset.companion_url, comp_dest, self.allowed_hosts)
        return target

    def fetch_free_learning_pack(self, pack_url: str, dest_file: Path) -> dict:
        """Fetch an anonymous learning/vocabulary pack from a verified free HTTPS source."""
        download_resumable(pack_url, dest_file, self.allowed_hosts)
        data = json.loads(dest_file.read_text(encoding="utf-8"))
        sha = hashlib.sha256(dest_file.read_bytes()).hexdigest()
        return {"pack": data, "sha256": sha, "bytes": dest_file.stat().st_size}
