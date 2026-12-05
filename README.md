# VoxLocal

**Offline-first Windows desktop voice dictation, local grammar refinement, and cross-application text insertion prototype.**

![Platform](https://img.shields.io/badge/Platform-Windows%20x64-0078D6?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-Transformers.js%203.8.1-339933?logo=nodedotjs&logoColor=white)
![Runtime](https://img.shields.io/badge/ASR-Whisper%20Small%20EN%20(ONNX%20q8)-FF6F00)
![LLM](https://img.shields.io/badge/Grammar-Qwen2.5%201.5B%20(Ollama)-111111)
![Privacy](https://img.shields.io/badge/Network-Offline%20Runtime-2E7D32)

VoxLocal is a privacy-focused desktop voice workspace for Windows x64. It captures microphone audio locally, transcribes English speech using a persistent on-device quantized Whisper ONNX worker, applies deterministic spoken-correction cleanup and optional local LLM copyediting via Ollama, and inserts reviewed text into external applications with global hotkeys.

---

## Table of Contents

- [Key Features](#key-features)
- [Architecture](#architecture)
- [Offline & Privacy Guarantees](#offline--privacy-guarantees)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
  - [Desktop Workspace & Floating Recorder](#desktop-workspace--floating-recorder)
  - [Global Keyboard Shortcuts](#global-keyboard-shortcuts)
  - [Voice Actions](#voice-actions)
  - [Standalone Utilities & CLI Scripts](#standalone-utilities--cli-scripts)
- [Observed Benchmarks & Verification](#observed-benchmarks--verification)
- [Project Structure](#project-structure)
- [Configuration & Environment Variables](#configuration--environment-variables)
- [Current Limitations](#current-limitations)
- [Third-Party Components](#third-party-components)

---

## Key Features

- **100% Local Speech-to-Text**: Runs `Xenova/whisper-small.en` (`q8` quantized ONNX on CPU) through `@huggingface/transformers` in a persistent Node.js background worker (`tools/local-asr/speech_service.mjs`), eliminating model reload overhead across consecutive dictations.
- **High-Quality Audio Pipeline**: Captures mono 16-bit PCM WAV audio via `sounddevice`, waits `0.75 s` to stabilize stream startup before signaling readiness, computes live RMS levels for the floating waveform, and resamples to `16 kHz` with `soxr`.
- **Optional Local Grammar Copyediting**: Sends transcripts to a local Ollama instance (`127.0.0.1:11434`) running `qwen2.5:1.5b` (`temperature: 0`, `30 s` timeout) to fix punctuation and grammar while preserving names, numbers, dates, and negations. Automatically falls back to the cleaned transcript if Ollama is unavailable.
- **Spoken Weekday Self-Correction**: Resolves explicit mid-sentence day corrections such as `"Monday, sorry, Tuesday"` to `"Tuesday"` before grammar processing (`weekday_cleanup.py`).
- **Workspace + Floating Recorder Bar**:
  - Clean Tkinter workspace with **Dictation**, **History**, **Apps**, and **Settings** views (`desktop_shell.py`).
  - Always-on-top transparent floating pill (`FloatingBar`) with live microphone RMS waveform, recording timer, animated processing indicator, drag-to-reposition, and right-click context menu.
  - Automatically hides the floating pill when the main editor has focus and is idle.
- **Targeted Editing & History**:
  - **Redo selection**: Highlight any span in the transcript and dictate only its replacement.
  - **Restore original**: Revert automatic or manual grammar edits back to Whisper's raw output.
  - **SQLite History**: Automatically stores original and final transcripts in `history.sqlite3` (up to the latest 100 entries browsable in the UI).
- **Global Hotkeys & Cross-App Insertion**:
  - `Ctrl+Alt+R` starts/stops recording from any window.
  - `Ctrl+Alt+V` waits for modifier keys to release and pastes reviewed text into the active foreground application via Win32 `SendInput`.
- **Constrained Voice Actions**: Supports an allowlisted set of local Windows launch commands (`open Notepad`, `open Calculator`, `open Paint`, `open File Explorer`) with an explicit confirmation prompt before execution.

---

## Architecture

```mermaid
flowchart TD
    Mic["Microphone Input<br/>(sounddevice, 16-bit Mono PCM)"] --> Wav["Local WAV Capture<br/>(recordings/*.wav + live RMS)"]
    Wav --> Resample["Resample to 16 kHz float32<br/>(soxr + numpy)"]
    Resample --> Worker["Persistent Node.js ASR Worker<br/>(speech_service.mjs | Whisper Small EN ONNX q8)"]
    Worker --> Mode{"Workspace Mode"}

    Mode -->|Voice actions| ActionParser["Fixed Command Parser<br/>(voice_actions.py)"]
    ActionParser --> Confirm["User Confirmation Dialog"]
    Confirm --> WinApp["Launch Local Windows App"]

    Mode -->|Dictation| Weekday["Weekday Correction<br/>(weekday_cleanup.py)"]
    Weekday --> Grammar{"Automatic grammar<br/>enabled?"}
    Grammar -->|Yes| Ollama["Local Ollama API<br/>(127.0.0.1:11434 | qwen2.5:1.5b)"]
    Grammar -->|No / Fallback| Preview["Editable Tkinter Workspace<br/>(voice_preview.py)"]
    Ollama --> Preview
    Preview --> History["SQLite History<br/>(history.sqlite3)"]
    Preview --> Output["Copy / Save UTF-8 .txt /<br/>Ctrl+Alt+V SendInput Paste"]
```

### Runtime Lifecycle

1. `Start VoxLocal.cmd` launches `launch_voxlocal.py` inside `.venv`.
2. `launch_voxlocal.py` verifies `node` and the local Whisper ONNX model files, then starts a background thread to probe `127.0.0.1:11434/api/tags` (starting `ollama serve` if Ollama is installed and not yet running).
3. The Tkinter UI (`Preview` in `voice_preview.py`) opens immediately, initializes `history.sqlite3`, spawns the floating bar (`FloatingBar`), and registers global Windows hotkeys (`AppInsertion`).
4. On the first dictation, `SpeechRuntime` (`speech_runtime.py`) spawns `node tools/local-asr/speech_service.mjs`, which stays alive over `stdin`/`stdout` JSON lines until the app exits.

---

## Offline & Privacy Guarantees

- **No Runtime Model Downloads**: `tools/local-asr/speech_service.mjs` sets `env.allowRemoteModels = false` and `local_files_only: true`, reading weights strictly from `models/`.
- **Loopback-Only Grammar Requests**: `local_grammar.py` and `launch_voxlocal.py` communicate exclusively with `127.0.0.1:11434`.
- **Local Data Storage**: Recorded clips (`recordings/`), transcript history (`history.sqlite3`), user preferences (`preferences.json`), and speech worker logs (`speech-errors.log`) remain on the local machine and are excluded by `.gitignore`.
- **Offline Verification**: Internet access is only required during initial setup (`SETUP.ps1`) to install Python/Node dependencies and download model weights. After setup, VoxLocal operates with Wi-Fi and Ethernet disconnected.

---

## Prerequisites

- **OS**: Windows 10 / 11 (`x64`)
- **Python**: Python `3.14` (64-bit, including **Tkinter** support and the `py` launcher)
- **Node.js**: Node.js with `npm.cmd` on `PATH`
- **Ollama** *(optional, for automatic/manual grammar refinement)*: [Ollama for Windows](https://ollama.com/) with `qwen2.5:1.5b`

---

## Installation

1. **Clone the repository**:
   ```powershell
   git clone https://github.com/bhuvaneshwarann-ma/VoxLocal.git
   cd VoxLocal
   ```

2. **Run the online setup script once**:
   ```powershell
   .\SETUP.ps1
   ```
   `SETUP.ps1` performs the following steps:
   - Creates a virtual environment at `.venv` using `py -3.14 -m venv .venv`.
   - Installs Python dependencies from `requirements.txt` (`sounddevice==0.5.6`, `numpy==2.5.5`, `soxr==1.1.0`).
   - Installs Node.js dependencies in `tools/local-asr` (`@huggingface/transformers@3.8.1`) with `ONNXRUNTIME_NODE_INSTALL_CUDA=skip`.
   - Downloads quantized `Xenova/whisper-small.en` ONNX files (pinned to revision `fa16a75f5d91e83ecb6a2ccb690f14d91ef00ca4`) into `models/whisper-small.en/`.
   - If `ollama` is installed, runs `ollama pull qwen2.5:1.5b`.

> [!NOTE]
> The setup script (`SETUP.ps1`) was authored for repeatable Windows x64 deployment and has not yet been independently verified on a second clean machine.

---

## Usage

### Desktop Workspace & Floating Recorder

Double-click **`Start VoxLocal.cmd`** or run from PowerShell:

```powershell
.\.venv\Scripts\python.exe .\launch_voxlocal.py
```

Inside the workspace:
1. Select **Dictation** mode (optionally toggle **Automatic grammar**).
2. Click **Record** (or press `Ctrl+Alt+R`), wait for **"Speak now"**, speak your sentence, and click **Stop** (or press `Ctrl+Alt+R`).
3. Review or edit the transcript in the editor card:
   - **Redo selection**: Highlight specific words and dictate a replacement in a confirmation dialog.
   - **Improve grammar**: Run on-demand local `qwen2.5:1.5b` copyediting.
   - **Restore original**: Revert back to the raw Whisper transcript.
   - **Copy text** / **Save**: Copy to clipboard or export as UTF-8 `.txt`.
4. Click **Float recorder ↘** (or close the main window) to minimize to the floating microphone bar while working in other apps. Right-click the floating bar for **Open VoxLocal** or **Quit VoxLocal**.
5. Use **Settings → Quit VoxLocal** to fully exit the application and unregister global hotkeys.

### Global Keyboard Shortcuts

| Shortcut | Scope | Action |
| :--- | :--- | :--- |
| `Ctrl + Alt + R` | Global (any app) | Start or stop microphone recording |
| `Ctrl + Alt + V` | External text field | Copy reviewed transcript to clipboard and paste via Win32 `SendInput` |

> [!TIP]
> You can test cross-application paste offline using the **Apps → Open Browser** button, which opens `app_input_test.html` containing single-line `<input>`, multi-line `<textarea>`, and `contenteditable` fields.

### Voice Actions

Switch the mode dropdown from **Dictation** to **Voice actions**, record one of the supported phrases, review the parsed action, and click **Run action** (requires confirmation):

- `"open Notepad"` → `notepad.exe`
- `"open Calculator"` → `calc.exe`
- `"open Paint"` → `mspaint.exe`
- `"open File Explorer"` → `explorer.exe`

Unrecognized or unsupported commands (such as deleting files, closing apps, or sending messages) are rejected with no mapped actions.

### Standalone Utilities & CLI Scripts

| File / Launcher | Purpose |
| :--- | :--- |
| `Start VoxLocal.cmd` | Launches the full VoxLocal desktop workspace and floating bar (`launch_voxlocal.py`) |
| `Notepad Dictation.cmd` | Standalone background listener (`notepad_dictation.py`) using `Ctrl+Alt+R` to dictate and insert directly into an active Notepad window via `EM_REPLACESEL` |
| `Record a clip.cmd` | Terminal WAV recorder (`record_mic.py`) with immediate playback |
| `record_shortcut.py` | Standalone `Ctrl+Alt+R` recording daemon |
| `transcribe_english.py` | CLI transcription of the latest WAV (or a given file path) using the persistent Node.js Whisper worker |
| `transcribe.py` | Alternative CLI transcription script using `pywhispercpp` (`models/ggml-base-q5_1.bin`, supports `--language en\|ta\|auto`) |
| `transcribe_windows.ps1` | Windows `System.Speech` baseline transcription test script |
| `show_context.py` | Prints the active foreground Windows process executable name on focus changes |

---

## Observed Benchmarks & Verification

Measured on the development Windows x64 laptop (individual runs; excludes recording duration):

| Operation | Measured Result | Notes |
| :--- | :--- | :--- |
| Persistent Whisper Small EN (1st run) | `5.45 s` | Test clip: `"I have meetings on Monday and Tuesday at 10."` (includes initial worker load) |
| Persistent Whisper Small EN (2nd run) | `2.25 s` | Same clip with warm persistent Node.js worker |
| Qwen2.5 1.5B Grammar Refinement | `6.06 s` | `"She have a meeting on Tuesday at 10"` → `"She has a meeting on Tuesday at 10"` |

**Compatibility Checks**:
- **Notepad**: Live insertion verified (both via `Ctrl+Alt+V` clipboard insertion and `notepad_dictation.py`).
- **UI Flows**: Simulated checks verified transcript display, original restoration, error recovery, unsupported action rejection, and action cancellation.
- **Word / Browser / Teams**: Quick-launch identifiers are configured in `app_support.py`; live end-to-end field insertion checks remain pending.
- **WhatsApp**: Quick-launch configured in `app_support.py`; live testing skipped by request.

---

## Project Structure

```text
VoxLocal/
├── .vscode/
│   └── tasks.json                  # VS Code tasks for recording, transcribing, and launching
├── tools/
│   └── local-asr/
│       ├── package.json            # @huggingface/transformers (3.8.1)
│       ├── package-lock.json
│       ├── recognize_local.mjs     # One-shot Node.js Whisper recognition script
│       └── speech_service.mjs      # Persistent stdin/stdout JSON-line ASR worker
├── Start VoxLocal.cmd              # Primary Windows launcher
├── Notepad Dictation.cmd           # Direct Notepad dictation launcher
├── Record a clip.cmd               # CLI WAV recorder launcher
├── SETUP.ps1                       # Online dependency & model setup script
├── requirements.txt                # Python dependencies (sounddevice, numpy, soxr)
├── launch_voxlocal.py              # Entry point, Ollama probe, and Tk mainloop
├── voice_preview.py                # Main application state, worker threading, and actions
├── desktop_shell.py                # Tkinter workspace UI, FloatingBar, and SQLite History
├── app_insertion.py                # Global hotkeys (Ctrl+Alt+R / Ctrl+Alt+V) & SendInput paste
├── app_support.py                  # Quick-launch registry for Word, Browser, WhatsApp, Teams
├── app_input_test.html             # Local offline HTML test page for browser field insertion
├── record_mic.py                   # 16-bit mono PCM WAV recorder with RMS metering
├── record_shortcut.py              # Standalone global recording hotkey utility
├── speech_runtime.py               # Python-to-Node subprocess manager for persistent ASR
├── transcribe_english.py           # Audio preparation, 16 kHz resampling, and ASR bridge
├── local_grammar.py                # Local Ollama HTTP client for Qwen2.5 1.5B copyediting
├── weekday_cleanup.py              # Spoken weekday self-correction regex cleaner
├── voice_actions.py                # Allowlisted local Windows command parser & executor
├── notepad_dictation.py            # Direct Win32 EM_REPLACESEL Notepad dictation listener
├── show_context.py                 # Foreground Windows process monitor
├── transcribe.py                   # Optional pywhispercpp CLI script
├── transcribe_windows.ps1          # Windows System.Speech CLI comparison script
├── README.txt                      # Original developer notes & demo checklist
└── DEMO-GUIDE.txt                  # 3-minute presentation script & offline check guide
```

---

## Configuration & Environment Variables

| Variable / File | Description |
| :--- | :--- |
| `VOXLOCAL_MODEL=medium` | Switches `transcribe_english.py` and `speech_service.mjs` from `whisper-small.en` to `whisper-medium.en` (requires corresponding ONNX files in `models/whisper-medium.en/`). |
| `preferences.json` | Stores UI state (`{"auto_grammar": true}`) next to the application root. |
| `history.sqlite3` | Local SQLite database storing `(id, created, original, final)` transcripts. |
| `recordings/` | Directory where captured `voxlocal-YYYYMMDD-HHMMSS-*.wav` files are saved. |

---

## Current Limitations

- **Prototype Status**: Distributed as a source-based Python/Node.js desktop prototype rather than a packaged standalone `.exe`.
- **English Only**: The primary pipeline targets English (`whisper-small.en`); recognition quality depends on microphone clarity and ambient noise.
- **Grammar Latency & Accuracy**: Local `qwen2.5:1.5b` copyediting has a `30 s` timeout and may occasionally alter intent, names, dates, or numbers—always review before pasting.
- **Target Window Restrictions**: `Ctrl+Alt+V` relies on standard Windows clipboard paste (`Ctrl+V` via `SendInput`); elevated (Administrator) or protected windows may reject synthetic input from a standard user process.
- **No Auto-Cleanup of Audio**: Captured `.wav` files in `recordings/` are kept locally until manually deleted.

---

## Third-Party Components

VoxLocal integrates pre-trained open-weight models without custom fine-tuning:

- **Speech Recognition**: [`Xenova/whisper-small.en`](https://huggingface.co/Xenova/whisper-small.en) via [`@huggingface/transformers`](https://github.com/huggingface/transformers.js)
- **Grammar Refinement**: [`qwen2.5:1.5b`](https://ollama.com/library/qwen2.5) served locally via [Ollama](https://ollama.com/)
- **Python Audio & Resampling**: [`sounddevice`](https://python-sounddevice.readthedocs.io/), [`numpy`](https://numpy.org/), [`soxr`](https://github.com/dofuuz/python-soxr)

Please review the upstream model cards and package licenses before redistributing models or bundled binaries.
