APPS PAGE
Word, Browser, WhatsApp and Teams have launch buttons.
Paste uses the same local clipboard shortcut in all editable destinations.
No account connection is required by VoxLocal.
Notepad insertion was verified. Word/browser/Teams field checks remain pending.
WhatsApp testing was skipped at the user's request.
Open Browser launches app_input_test.html, a local page with three input types.
The launch identifiers are configured for the installed apps on this laptop.

INTERFACE UPDATE
The workspace has Dictation, History and Settings pages.
Closing the main window hides it and leaves the floating recorder running.
Click Float recorder to work in another app. Drag the middle of the floating
bar to reposition it. Use its microphone/stop control to toggle recording.
Its arrow reopens the workspace. Right-click it for Open and Quit.
Settings > Quit VoxLocal exits the whole app and releases its shortcuts.
The idle bar hides while the main editor has focus to avoid covering buttons.
During recording its waveform uses measured microphone RMS levels.
Speak after Listening appears. Processing is shown with animated dots.
Completed dictations save original and edited text locally in history.sqlite3.
History shows the latest 100 entries. Open a selected entry to review or restore.
The source archive excludes saved audio, personal history and preferences.

VoxLocal - Windows offline voice dictation prototype

RUN ON THIS LAPTOP
Close the older preview and recording tasks first.
Double-click Start VoxLocal.cmd. Antigravity can also run launch_voxlocal.py.
The local grammar service starts in the background if Ollama is installed.
The application opens immediately while grammar availability is checked.

DICTATE
Choose Dictation. Click Record or press Ctrl+Alt+R from another app.
Wait for Speak now and its tone, speak, then Stop or Ctrl+Alt+R.
The transcript appears, followed by optional automatic grammar cleanup.
Uncheck Automatic grammar for faster raw dictation.
Restore transcript brings back the recognizer's original words.
Highlight text and click Redo selection to dictate only its replacement.
Copy uses the clipboard. Save text exports a UTF-8 text document.
Click a destination text field and release Ctrl+Alt+V to paste reviewed text, including multiple lines.
Insertion requires the destination application to accept clipboard paste.
Some protected or elevated applications may reject insertion. Check the field
before repeating a failed insertion. Live compatibility varies by application.

VOICE ACTIONS
Choose Voice actions before recording.
Supported phrases: open Notepad, open Calculator, open Paint,
open File Explorer.
Recognized commands appear for review. Click Run action and confirm.
Commands are mapped to a fixed local list of Windows applications.
Closing apps, sending messages, deleting files and arbitrary commands have
no action mappings.

OFFLINE BEHAVIOR
Speech models load only from the project's models folder.
Transformers.js remote model downloads are disabled at runtime.
Qwen requests go only to 127.0.0.1:11434 on this laptop.
Setup and model downloads need internet access.
Verify the final release after disconnecting Wi-Fi/Ethernet and restarting.
Recordings are saved locally in recordings. Preferences and a speech error
log are stored next to the source files. There is no automatic recording deletion.

ARCHITECTURE
sounddevice microphone -> PCM WAV -> soxr 16 kHz conversion ->
Whisper Small English via Transformers.js and ONNX CPU runtime ->
explicit weekday correction -> optional local Qwen2.5 1.5B ->
editable Tkinter preview -> user-requested clipboard insertion.
The insertion shortcut replaces clipboard text with your reviewed transcript.
Live Notepad insertion was verified with the exact test sentence.
The Node speech worker stays alive while the Python application is running.
Voice actions use the raw transcript and a fixed command parser.
The app recognizes speech using pretrained models. Model weights have not
been trained or fine-tuned for this project.

CHECKS ON THIS LAPTOP
Saved sentence: I have meetings on Monday and Tuesday at 10.
First persistent-worker transcription: 5.45 seconds.
Second transcription of the same clip: 2.25 seconds.
These exclude recording time and grammar cleanup and are individual runs.
Qwen corrected She have a meeting on Tuesday at 10 to
She has a meeting on Tuesday at 10 in 6.06 seconds.
Simulated UI checks covered result display, restore, error recovery,
unsupported commands, and cancelling an action.
These checks do not establish general accuracy or compatibility with every app.

INSTALL ON ANOTHER WINDOWS X64 LAPTOP
Install Python 3.14 including Tkinter, Node.js, and optionally Ollama.
Run SETUP.ps1 once while online. Then launch Start VoxLocal.cmd.
The source archive excludes models, environment folders and personal audio.
This setup recipe has not been verified on a second laptop.
Third-party components and model licenses apply to redistribution.
See the upstream packages and model cards for license terms.

CURRENT LIMITS
English recognition. Word accuracy depends on the recording.
Grammar edits can change meaning; review important names, dates and numbers.
Automatic grammar can fall back to the original after a 30-second timeout.
This release is a source-based desktop prototype, not a standalone EXE.
The original PS-AI-01 specification was not available during final integration.
Check its mandatory requirements before claiming full problem-statement compliance.

THREE-MINUTE PRESENTATION
1. Explain the offline dictation goal and show the disconnected network.
2. Record a sentence and show raw versus cleaned text.
3. Correct a selected word, restore original text and copy or save it.
4. Insert a reviewed sentence in a blank external text field.
5. Choose Voice actions, say open Calculator and confirm.
6. Explain the two local models and the current English/compatibility limits.

