"""
FFmpeg Helper
=============
Wraps all FFmpeg operations needed for video voice changing.

Uses imageio-ffmpeg which ships a pre-built ffmpeg binary —
NO manual ffmpeg installation needed on Windows.

FIX (v2): get_video_info() now parses ffmpeg stderr directly.
imageio-ffmpeg only bundles ffmpeg, NOT ffprobe — so the old
ffprobe approach silently failed and has_audio was always False.
Running  ffmpeg -i <file>  with no output always exits code=1
but prints full stream info to stderr, which we parse with regex.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from typing import Optional


# ---------------------------------------------------------------------------
# FFmpeg binary
# ---------------------------------------------------------------------------

def get_ffmpeg() -> str:
    """
    Return path to the ffmpeg binary.
    Priority:
      1. System PATH  (if user already has ffmpeg)
      2. imageio-ffmpeg bundled binary (auto-downloaded on first use)
    """
    # 1. Try system ffmpeg
    try:
        r = subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=5)
        if r.returncode == 0:
            return "ffmpeg"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # 2. imageio-ffmpeg bundled binary
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise RuntimeError(
            "ffmpeg not found.\n"
            "Run install.bat to install imageio-ffmpeg automatically.\n"
            "Or install ffmpeg manually: https://ffmpeg.org/download.html"
        )


def check_ffmpeg() -> tuple[bool, str]:
    """Safe wrapper — returns (True, path) or (False, error_message)."""
    try:
        return True, get_ffmpeg()
    except RuntimeError as e:
        return False, str(e)


# ---------------------------------------------------------------------------
# VideoInfo
# ---------------------------------------------------------------------------

class VideoInfo:
    def __init__(self, path: str):
        self.path              = path
        self.width             = 0
        self.height            = 0
        self.fps               = 0.0
        self.duration_s        = 0.0
        self.has_audio         = False
        self.audio_codec       = ""
        self.audio_channels    = 2
        self.audio_sample_rate = 44100
        self.size_mb           = 0.0
        self.error: Optional[str] = None

    @property
    def duration_str(self) -> str:
        s = int(self.duration_s)
        m, sec = divmod(s, 60)
        h, m   = divmod(m, 60)
        if h:
            return f"{h}h {m:02d}m {sec:02d}s"
        return f"{m}m {sec:02d}s"

    @property
    def resolution_str(self) -> str:
        if self.width and self.height:
            return f"{self.width}×{self.height}"
        return "—"

    def __repr__(self) -> str:
        return (f"<VideoInfo {os.path.basename(self.path)!r} "
                f"{self.resolution_str} {self.duration_str} "
                f"audio={self.has_audio}>")


# ---------------------------------------------------------------------------
# get_video_info  (KEY FIX — parses ffmpeg stderr, no ffprobe needed)
# ---------------------------------------------------------------------------

def get_video_info(path: str) -> VideoInfo:
    """
    Extract video metadata by parsing  ffmpeg -i <path>  stderr output.

    ffmpeg always prints stream/format details to stderr when given an
    input but no output file (exits with code 1 — we ignore that).
    This works with ONLY the ffmpeg binary — no ffprobe needed.

    Example stderr lines we parse:
      Duration: 00:01:23.45, start: 0.000000, bitrate: 2048 kb/s
      Stream #0:0: Video: h264, yuv420p, 1920x1080, 30 fps
      Stream #0:1: Audio: aac, 44100 Hz, stereo, fltp, 128 kb/s
    """
    info = VideoInfo(path)

    try:
        info.size_mb = os.path.getsize(path) / 1_048_576
    except OSError:
        pass

    ffmpeg_exe = get_ffmpeg()

    # Run ffmpeg -i <path>  — intentionally no output file
    # ffmpeg exits code=1 but stderr contains full stream info
    result = subprocess.run(
        [ffmpeg_exe, "-i", path],
        capture_output=True,
        text=True,
        timeout=20,
    )
    stderr = result.stderr

    # ── Duration ────────────────────────────────────────────────────────
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", stderr)
    if dur_match:
        h, m, s = dur_match.groups()
        info.duration_s = int(h) * 3600 + int(m) * 60 + float(s)

    # ── Video stream ────────────────────────────────────────────────────
    # e.g. "Stream #0:0(und): Video: h264 ..., 1920x1080, 30 fps"
    vid_match = re.search(
        r"Stream #\d+:\d+[^:]*: Video: ([^,]+).*?(\d{2,5})x(\d{2,5}).*?(\d+(?:\.\d+)?) fps",
        stderr
    )
    if vid_match:
        info.width  = int(vid_match.group(2))
        info.height = int(vid_match.group(3))
        try:
            info.fps = float(vid_match.group(4))
        except ValueError:
            pass

    # Alternative resolution pattern (some encoders report differently)
    if not info.width:
        res_match = re.search(r"(\d{2,5})x(\d{2,5})", stderr)
        if res_match:
            info.width  = int(res_match.group(1))
            info.height = int(res_match.group(2))

    # ── Audio stream ────────────────────────────────────────────────────
    # e.g. "Stream #0:1(und): Audio: aac, 44100 Hz, stereo, fltp"
    #      "Stream #0:1: Audio: mp3, 48000 Hz, 2 channels"
    aud_match = re.search(
        r"Stream #\d+:\d+[^:]*: Audio: ([^,\s]+).*?(\d{4,6}) Hz",
        stderr
    )
    if aud_match:
        info.has_audio         = True
        info.audio_codec       = aud_match.group(1).strip()
        info.audio_sample_rate = int(aud_match.group(2))

        # Channels: "stereo" → 2, "mono" → 1, "5.1" → 6, or digits
        ch_part = stderr[aud_match.end():][:60]
        if "stereo" in ch_part:
            info.audio_channels = 2
        elif "mono" in ch_part:
            info.audio_channels = 1
        elif "5.1" in ch_part:
            info.audio_channels = 6
        else:
            ch_num = re.search(r"(\d+) channels?", ch_part)
            if ch_num:
                info.audio_channels = int(ch_num.group(1))

    # ── Fallback: if nothing detected, try probing by attempting extraction ──
    if not info.has_audio and not info.error:
        info.has_audio = _probe_audio_by_extraction(path, ffmpeg_exe)
        if info.has_audio:
            info.audio_sample_rate = 44100
            info.audio_channels    = 2

    return info


def _probe_audio_by_extraction(video_path: str, ffmpeg_exe: str) -> bool:
    """
    Last-resort check: try to extract 0.1 seconds of audio.
    Returns True if audio was found and extracted successfully.
    """
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            test_wav = os.path.join(tmpdir, "probe.wav")
            r = subprocess.run(
                [
                    ffmpeg_exe, "-y",
                    "-i", video_path,
                    "-t", "0.1",        # only 0.1 seconds
                    "-vn",
                    "-acodec", "pcm_s16le",
                    "-ar", "44100",
                    "-ac", "1",
                    test_wav,
                ],
                capture_output=True,
                timeout=10,
            )
            return r.returncode == 0 and os.path.getsize(test_wav) > 100
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Audio extraction
# ---------------------------------------------------------------------------

def extract_audio(video_path: str, audio_wav_path: str,
                  sample_rate: int = 44100) -> None:
    """
    Extract ALL audio from the video to a 32-bit float PCM WAV file.
    Stereo output — pedalboard handles stereo natively.
    """
    ffmpeg = get_ffmpeg()
    _run([
        ffmpeg, "-y",
        "-i", video_path,
        "-vn",                    # strip video
        "-acodec", "pcm_f32le",  # 32-bit float PCM (highest quality for processing)
        "-ar", str(sample_rate),
        "-ac", "2",               # stereo
        audio_wav_path,
    ], label="audio extraction")


# ---------------------------------------------------------------------------
# Mux video + processed audio → output MP4
# ---------------------------------------------------------------------------

def mux_audio_video(video_path: str, audio_wav_path: str,
                    output_path: str) -> None:
    """
    Combine original video (bit-exact copy) with the processed audio.
    Outputs H.264 + AAC inside MP4 — required by Instagram & YouTube.
    """
    ffmpeg = get_ffmpeg()
    _run([
        ffmpeg, "-y",
        "-i", video_path,         # source: original video + original audio
        "-i", audio_wav_path,     # source: processed audio WAV
        "-c:v", "copy",           # video: no re-encode (preserves quality)
        "-c:a", "aac",            # audio: AAC (MP4 standard)
        "-b:a", "192k",
        "-map", "0:v:0",          # take video from input 0
        "-map", "1:a:0",          # take audio from input 1 (processed)
        "-movflags", "+faststart", # put moov atom at start (streaming-friendly)
        "-shortest",
        output_path,
    ], label="muxing")


# ---------------------------------------------------------------------------
# Thumbnail
# ---------------------------------------------------------------------------

def extract_thumbnail(video_path: str, output_jpg: str,
                      time_s: float = 0.5, max_size: int = 320) -> bool:
    """Extract one video frame as JPEG. Returns True on success."""
    try:
        ffmpeg = get_ffmpeg()
        r = subprocess.run(
            [
                ffmpeg, "-y",
                "-ss", str(time_s),
                "-i", video_path,
                "-frames:v", "1",
                "-vf", f"scale={max_size}:-1",
                "-q:v", "5",
                output_jpg,
            ],
            capture_output=True, timeout=15,
        )
        return r.returncode == 0 and os.path.exists(output_jpg)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _run(cmd: list, label: str = "ffmpeg", check: bool = True
         ) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if check and result.returncode != 0:
            raise RuntimeError(
                f"FFmpeg {label} failed (exit {result.returncode}):\n"
                f"{result.stderr[-1000:]}"
            )
        return result
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"FFmpeg {label} timed out (>10 min).")
