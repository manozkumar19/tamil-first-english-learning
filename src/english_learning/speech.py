"""Offline microphone capture, Whisper.cpp STT, bilingual Piper/SAPI5 TTS, and lip-sync."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import threading
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from .config import AppPaths

TAMIL_SEGMENT_RE = re.compile(r"([\u0B80-\u0BFF][\u0B80-\u0BFF\s.,!?·0-9\-–—'\"()]+)")


@dataclass(slots=True)
class SpeechTranscript:
    text: str
    engine: str
    saved_audio_path: Path | None = None
    error: str | None = None


def split_bilingual_segments(text: str) -> list[tuple[str, str]]:
    """Split mixed Tamil/English text into ('ta' | 'en', text) segments."""
    segments: list[tuple[str, str]] = []
    pos = 0
    for m in TAMIL_SEGMENT_RE.finditer(text):
        if m.start() > pos:
            en_chunk = text[pos : m.start()].strip()
            if en_chunk:
                segments.append(("en", en_chunk))
        ta_chunk = m.group(1).strip()
        if ta_chunk:
            segments.append(("ta", ta_chunk))
        pos = m.end()
    if pos < len(text):
        tail = text[pos:].strip()
        if tail:
            segments.append(("en", tail))
    return segments or [("en", text.strip())]


def compute_lip_envelope(wav_path: Path, frame_ms: int = 40) -> list[float]:
    """Compute normalized [0.0..1.0] lip aperture frames from a WAV file."""
    if not wav_path.exists():
        return []
    try:
        with wave.open(str(wav_path), "rb") as wf:
            rate = wf.getframerate()
            channels = wf.getnchannels()
            width = wf.getsampwidth()
            raw = wf.readframes(wf.getnframes())
    except Exception:
        return []

    if not raw or width != 2:
        return []
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)
    step = max(1, int(rate * frame_ms / 1000))
    frames: list[float] = []
    for i in range(0, len(samples), step):
        rms = float(np.sqrt(np.mean(samples[i : i + step] ** 2)))
        frames.append(min(1.0, rms * 4.5))
    return frames


class SpeechEngine:
    """Manages local microphone, offline STT, and interruptible bilingual TTS."""

    def __init__(self, paths: AppPaths) -> None:
        self.paths = paths
        self._mic_stream = None
        self._mic_frames: list[np.ndarray] = []
        self._mic_lock = threading.Lock()
        self._is_speaking = False
        self._stop_requested = threading.Event()
        self._active_proc: subprocess.Popen | None = None
        self._last_wav: Path | None = None

    # ------------------------------------------------------------------
    # Engine & Device Discovery
    # ------------------------------------------------------------------
    def has_microphone(self) -> bool:
        try:
            import sounddevice as sd

            devices = sd.query_devices()
            return any(int(d.get("max_input_channels", 0)) > 0 for d in devices)
        except Exception:
            return False

    def _find_binary(self, subdir: str, name: str) -> Path | None:
        base = self.paths.assets_dir / "engines" / subdir
        direct = base / name
        if direct.exists():
            return direct
        if base.exists():
            found = list(base.rglob(name))
            if found:
                return found[0]
        on_path = shutil.which(name)
        return Path(on_path) if on_path else None

    def _find_whisper_model(self) -> Path | None:
        models_dir = self.paths.assets_dir / "models" / "stt"
        for fname in ("ggml-base.bin", "ggml-tiny.bin"):
            p = models_dir / fname
            if p.exists():
                return p
        return None

    def _find_piper_voice(self, lang: str) -> Path | None:
        vdir = self.paths.assets_dir / "voices"
        if lang == "ta":
            p = vdir / "ta_IN-rasa_female-medium.onnx"
            return p if p.exists() else None
        p = vdir / "en_US-amy-medium.onnx"
        return p if p.exists() else None

    # ------------------------------------------------------------------
    # Microphone Recording (100% local; never saved unless consented)
    # ------------------------------------------------------------------
    def start_recording(self, level_cb: Callable[[float], None] | None = None) -> bool:
        try:
            import sounddevice as sd
        except Exception:
            return False

        self.release_microphone()
        with self._mic_lock:
            self._mic_frames = []

        def _callback(indata, frames, time_info, status):  # noqa: ARG001
            with self._mic_lock:
                self._mic_frames.append(indata.copy())
            if level_cb is not None:
                rms = float(np.sqrt(np.mean(indata.astype(np.float32) ** 2)))
                level_cb(min(1.0, rms * 5.0))

        try:
            self._mic_stream = sd.InputStream(
                samplerate=16000, channels=1, dtype="int16", callback=_callback
            )
            self._mic_stream.start()
            return True
        except Exception:
            self._mic_stream = None
            return False

    def stop_recording_and_transcribe(
        self,
        save_recording: bool = False,
        session_tag: str = "utterance",
    ) -> SpeechTranscript:
        stream = self._mic_stream
        self._mic_stream = None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass

        with self._mic_lock:
            frames = list(self._mic_frames)
            self._mic_frames = []

        if not frames:
            return SpeechTranscript(text="", engine="none", error="No microphone audio captured.")

        audio = np.concatenate(frames, axis=0)
        tmp_wav = Path(tempfile.mkdtemp(prefix="el_mic_")) / "capture.wav"
        with wave.open(str(tmp_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(audio.tobytes())

        saved_path: Path | None = None
        if save_recording:
            self.paths.recordings_dir.mkdir(parents=True, exist_ok=True)
            saved_path = self.paths.recordings_dir / f"{session_tag}.wav"
            shutil.copy2(tmp_wav, saved_path)

        try:
            return self.transcribe_wav(tmp_wav, saved_path=saved_path)
        finally:
            try:
                shutil.rmtree(tmp_wav.parent, ignore_errors=True)
            except Exception:
                pass

    def release_microphone(self) -> None:
        if self._mic_stream is not None:
            try:
                self._mic_stream.stop()
                self._mic_stream.close()
            except Exception:
                pass
            self._mic_stream = None

    def transcribe_wav(self, wav_path: Path, saved_path: Path | None = None) -> SpeechTranscript:
        whisper_bin = self._find_binary("whisper", "whisper-cli.exe")
        model_path = self._find_whisper_model()
        if whisper_bin and model_path:
            cmd = [
                str(whisper_bin),
                "-m",
                str(model_path),
                "-f",
                str(wav_path),
                "-l",
                "auto",
                "--no-timestamps",
                "-nt",
            ]
            try:
                res = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=45,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                transcript = " ".join(
                    ln.strip() for ln in res.stdout.splitlines() if ln.strip()
                )
                return SpeechTranscript(
                    text=transcript,
                    engine="whisper.cpp",
                    saved_audio_path=saved_path,
                )
            except Exception as exc:
                return SpeechTranscript(
                    text="",
                    engine="whisper.cpp",
                    saved_audio_path=saved_path,
                    error=str(exc),
                )

        return SpeechTranscript(
            text="",
            engine="unavailable",
            saved_audio_path=saved_path,
            error="Offline Whisper model not downloaded yet. Open Setup & Models to download (~160 MB).",
        )

    # ------------------------------------------------------------------
    # Bilingual Calm Female TTS + Instant Interruption & Lip Sync
    # ------------------------------------------------------------------
    def stop_speaking(self) -> None:
        """Immediately halt queued speech, active subprocess, and playback."""
        self._stop_requested.set()
        self._is_speaking = False
        if self._active_proc is not None:
            try:
                self._active_proc.terminate()
            except Exception:
                pass
            self._active_proc = None
        if os.name == "nt":
            try:
                import winsound

                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def _synthesize_segment(self, text: str, lang: str, out_wav: Path, slow: bool) -> bool:
        piper_bin = self._find_binary("piper", "piper.exe")
        voice_onnx = self._find_piper_voice(lang)
        if piper_bin and voice_onnx:
            length_scale = "1.28" if slow else "1.02"
            cmd = [
                str(piper_bin),
                "--model",
                str(voice_onnx),
                "--length_scale",
                length_scale,
                "--output_file",
                str(out_wav),
            ]
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._active_proc = proc
                proc.communicate(input=text.encode("utf-8"), timeout=30)
                self._active_proc = None
                return out_wav.exists() and out_wav.stat().st_size > 44
            except Exception:
                self._active_proc = None

        # Built-in Windows 11 offline SAPI5 calm female voice fallback
        if os.name == "nt":
            rate = -3 if slow else -1
            escaped = text.replace("'", "''")
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$female = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Gender -eq 'Female' } | Select-Object -First 1; "
                "if ($female) { $s.SelectVoice($female.VoiceInfo.Name) }; "
                f"$s.Rate = {rate}; "
                f"$s.SetOutputToWaveFile('{str(out_wav)}'); "
                f"$s.Speak('{escaped}'); "
                "$s.Dispose();"
            )
            try:
                proc = subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command", ps_script],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._active_proc = proc
                proc.wait(timeout=25)
                self._active_proc = None
                return out_wav.exists() and out_wav.stat().st_size > 44
            except Exception:
                self._active_proc = None
        return False

    def speak_async(
        self,
        segments: list[tuple[str, str]] | str,
        slow: bool = False,
        lip_cb: Callable[[float], None] | None = None,
        done_cb: Callable[[], None] | None = None,
    ) -> None:
        self.stop_speaking()
        self._stop_requested.clear()
        self._is_speaking = True
        seg_list = split_bilingual_segments(segments) if isinstance(segments, str) else segments

        def _worker() -> None:
            tmp_dir = Path(tempfile.mkdtemp(prefix="el_tts_"))
            try:
                for idx, (lang, chunk) in enumerate(seg_list):
                    if self._stop_requested.is_set() or not chunk.strip():
                        break
                    wav_file = tmp_dir / f"seg_{idx}.wav"
                    ok = self._synthesize_segment(chunk, lang, wav_file, slow=slow)
                    if self._stop_requested.is_set():
                        break
                    if ok:
                        self._last_wav = wav_file
                        self._play_wav_with_lip_sync(wav_file, lip_cb)
                    else:
                        # Silent rhythmic cadence in headless CI / non-Windows environments
                        words = max(1, len(chunk.split()))
                        for _ in range(min(20, words * 3)):
                            if self._stop_requested.is_set():
                                break
                            if lip_cb:
                                lip_cb(0.55)
                            self._stop_requested.wait(0.06)
                    if lip_cb:
                        lip_cb(0.0)
            finally:
                self._is_speaking = False
                if lip_cb:
                    lip_cb(0.0)
                if done_cb:
                    done_cb()
                shutil.rmtree(tmp_dir, ignore_errors=True)

        threading.Thread(target=_worker, daemon=True).start()

    def _play_wav_with_lip_sync(self, wav_path: Path, lip_cb: Callable[[float], None] | None) -> None:
        envelope = compute_lip_envelope(wav_path, frame_ms=40)
        if os.name == "nt":
            try:
                import winsound

                winsound.PlaySound(
                    str(wav_path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC,
                )
            except Exception:
                pass
        for amp in envelope:
            if self._stop_requested.is_set():
                if os.name == "nt":
                    try:
                        import winsound

                        winsound.PlaySound(None, winsound.SND_PURGE)
                    except Exception:
                        pass
                break
            if lip_cb:
                lip_cb(amp)
            self._stop_requested.wait(0.04)

    def shutdown(self) -> None:
        self.stop_speaking()
        self.release_microphone()
