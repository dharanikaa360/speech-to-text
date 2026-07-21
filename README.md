# Offline Multilingual Speech-to-Text Transcription App

A Windows-based, fully offline transcription tool for Indian-language audio,
built on OpenAI Whisper. Runs entirely on CPU — no internet connection or
cloud API required at inference time.

---

## Key features

- **Fully offline, CPU-only** — runs on Windows 11 with no GPU dependency
- **11+ Indian languages** supported, including Tamil, Malayalam, Telugu,
  Hindi, and Kannada
- **Multiple output formats**: TXT, JSON, SRT, HTML
- **Per-segment language tagging** — HTML output wraps foreign-language
  words in `<span lang="xx">` tags using ISO 639-1 codes, with strict
  native-script-only output (a manager-added requirement)

---

## Architecture

- **ASR engine**: OpenAI Whisper (medium model)
- **Audio preprocessing**: FFmpeg
- **Language tagging**: a custom Unicode-range-based tagger,
  `add_language_tags()`, applied per transcribed segment to detect script
  and attach the correct language tag
- **Transliteration fallback**: `indic_transliteration` package, with a
  graceful `TRANSLITERATION_AVAILABLE` flag so the app degrades cleanly if
  the package isn't installed rather than crashing

---

## Notable engineering decisions

| Issue | Resolution |
|---|---|
| Whisper's default 6-temperature fallback loop caused a **~47x slowdown** | Capped to 3 temperatures: `temperature=(0.0, 0.2, 0.4)` |
| Missing/dropped audio segments in transcription | Tuned `no_speech_threshold`, `logprob_threshold`, and `compression_ratio_threshold` to recover them |
| `faster-whisper` (CTranslate2) vs. OpenAI Whisper | Tested both; chose OpenAI Whisper |
| `indic_transliteration` install blocked by corporate SSL policy | Worked around with an offline pip download; added the `TRANSLITERATION_AVAILABLE` fallback flag |
| Windows long-path errors during PyTorch install | Resolved by setting up a short-path virtual environment |

---

## Project history

1. **Started** as a FastAPI/Python backend for transcribing Indian-language
   audio, initially built on `speech_recognition` + the Google API —
   dropped because it couldn't auto-detect language.
2. **Moved** to `faster-whisper` with CTranslate2 for better performance.
3. **Switched** to OpenAI Whisper (medium model) after evaluating both
   against real audio.
4. **Solved** the temperature-fallback slowdown, threshold tuning, and SSL
   blocker described above.
5. **Added** manager-requested HTML language tagging with strict
   native-script output.

---

## Development environment

- Windows 11
- Python 3.10 / 3.11
- PowerShell
- VS Code

---

## Open decision

Currently weighing **staying with offline Whisper** vs. **switching to a
cloud API** (Azure Speech or ElevenLabs) for faster turnaround. Manager is
awaiting a tradeoff summary (speed vs. offline/privacy/cost) before a final
call is made.

---

## Suggested next steps

- [ ] Write up the offline-Whisper vs. cloud-API tradeoff summary for the
      manager decision
- [ ] Document exact FFmpeg preprocessing steps/flags used
- [ ] Add sample input/output pairs per supported language for regression
      testing
- [ ] Confirm final behavior of `TRANSLITERATION_AVAILABLE` fallback path
      end-to-end on a machine without the package installed
