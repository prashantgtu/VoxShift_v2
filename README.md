# 🎬 VoxShift Video — Voice Changer for Instagram & YouTube

> **Free · Open-Source · No API Keys · Works 100% Offline**

Record your video normally, run VoxShift Video, get a new video with your
voice changed — ready to upload to Instagram Reels, YouTube Shorts, or anywhere.

---

## How It Works

```
Your video (MP4/MOV/AVI)
        │
        ▼
  Extract audio ──► Apply voice effect ──► Merge back with video
        │                                         │
        │   [pedalboard DSP engine]               │
        │   PitchShift / Reverb / Chorus          │
        │   Distortion / Compressor               │
        ▼                                         ▼
                                    Output video (MP4)
                                    Ready to upload!
```

**The video quality is preserved 100%** — only the audio track is changed.
Hindi speech works perfectly (effects are language-agnostic).

---

## Quick Start

### Step 1 — Install Python 3.11
Download: **https://python.org/downloads/**
> ✅ Check **"Add Python to PATH"** during install

### Step 2 — Run the installer
```
install.bat
```
Installs all packages automatically including ffmpeg (no manual download needed).

### Step 3 — Launch
```
run.bat
```

---

## How to Use

1. **Click "Browse Video File"** — pick your recorded MP4/MOV/AVI
2. **Choose a Voice Preset** (see table below)
3. **Adjust Fine Tuning** (optional):
   - **Extra Pitch** — shift pitch more up or down
   - **Reverb Mix** — add room echo / reverb
   - **Output Volume** — make voice louder or quieter
4. **Click "▶ Preview (5 sec)"** — hear how it sounds before processing
5. **Click "⚡ Process Full Video"** — wait for progress bar
6. Output file is saved **next to your original video**
7. **Upload to Instagram / YouTube!**

---

## Voice Presets

| Preset | Effect | Pitch Shift | Best For |
|---|---|---|---|
| 🎙️ Original | No change | 0 | Testing / passthrough |
| 🎭 Deep Male | Lower + compressed | −4 st | Educational, commentary |
| 🎤 Soft Male | Lower + warm reverb | −2 st | Vlogs, storytelling |
| 👩 Female | Higher + shimmer | +4 st | Character voices, skits |
| 🤖 Robot | Distortion + metallic | 0 | Sci-fi, funny videos |
| 🌸 Anime | Very high + sparkle | +7 st | Cute anime-style content |
| 📻 Radio/Phone | Bandpass + grit | 0 | Retro, dramatic scenes |
| 😈 Villain/Dark | Very low + wide reverb | −6 st | Horror, dramatic intros |

---

## Supported Video Formats

Input: **MP4, MOV, AVI, MKV, WebM, FLV, WMV, M4V** — any format ffmpeg supports
Output: **MP4** (H.264 video + AAC audio) — universally compatible

---

## File Structure

```
voxshift_video/
├── main.py                  # Entry point
├── requirements.txt         # Python dependencies
├── install.bat              # One-click installer
├── run.bat                  # Launch script
├── build.bat                # Build standalone .exe
├── README.md
└── src/
    ├── ffmpeg_helper.py     # FFmpeg extract / mux / thumbnail
    ├── processor.py         # Chunked audio processing pipeline
    ├── presets.py           # 8 voice preset definitions
    ├── settings.py          # Settings persistence
    └── gui/
        └── app.py           # Full CustomTkinter UI
```

---

## Build Standalone .exe

```
build.bat
```
Output: `dist\VoxShift Video\VoxShift Video.exe`
No Python needed on the target PC — zip and share the folder.

---

## Troubleshooting

**"ffmpeg not found"**
→ Run `install.bat` — it installs imageio-ffmpeg which bundles ffmpeg automatically.

**"No audio track"**
→ Your video was recorded silently. Add audio first (even a screen recording with mic).

**Voice sounds unnatural / metallic artifacts**
→ Try a smaller Extra Pitch value. Shifts beyond ±6 semitones can artifact on fast speech.

**Output video has no sound in Instagram**
→ Already fixed — VoxShift outputs AAC audio which Instagram and YouTube require.

**Preview doesn't play**
→ sounddevice might not be installed. Run: `pip install sounddevice`
Processing still works fine without preview.

**App crashes on open**
→ Run `python main.py` from terminal to see the error message, then run `install.bat`.

---

## Licenses

| Component | License |
|---|---|
| Python | PSF |
| pedalboard (Spotify) | GPL v3 |
| imageio-ffmpeg | BSD |
| ffmpeg (bundled) | LGPL / GPL |
| numpy | BSD |
| customtkinter | MIT |
| Pillow | HPND |

All components are free for personal use.
