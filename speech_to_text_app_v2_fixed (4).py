# ==========================================================
# SPEECH TO TEXT PROJECT V2.0
# OpenAI Whisper
# Automatic Language Detection
# Code Mixed Language Tagging
# ==========================================================

import os
import re
import json
import time
import html
import subprocess
import whisper

# ==========================================================
# CHANGE ONLY THIS
# ==========================================================

INPUT_AUDIO = r"c:\Users\dharanikaa.t\Desktop\audio\edc60376-b7a3-48a4-9698-ce5b38f665a0.mp3"

MODEL_NAME = "medium"

# ==========================================================
# OUTPUT PATHS
# ==========================================================

DOWNLOADS = os.path.join(
    os.path.expanduser("~"),
    "Downloads"
)

TEMP_AUDIO = os.path.join(
    DOWNLOADS,
    "temp_audio.wav"
)

TXT_OUTPUT = os.path.join(
    DOWNLOADS,
    "Speech_To_Text_Output.txt"
)

HTML_OUTPUT = os.path.join(
    DOWNLOADS,
    "Speech_To_Text_Output.html"
)

JSON_OUTPUT = os.path.join(
    DOWNLOADS,
    "Speech_To_Text_Output.json"
)

SRT_OUTPUT = os.path.join(
    DOWNLOADS,
    "Speech_To_Text_Output.srt"
)

# ==========================================================
# CHECK INPUT FILE
# ==========================================================

if not os.path.exists(INPUT_AUDIO):

    print("Audio file not found.")
    quit()

print("=" * 70)
print("OPENAI WHISPER SPEECH TO TEXT V2.0")
print("=" * 70)

print("\nInput Audio")
print(INPUT_AUDIO)

# ==========================================================
# CONVERT TO WAV
# ==========================================================

print("\nConverting Audio...")

command = [

    "ffmpeg",

    "-y",

    "-i",
    INPUT_AUDIO,

    "-ar",
    "16000",

    "-ac",
    "1",

    "-vn",

    TEMP_AUDIO

]

result = subprocess.run(

    command,

    stdout=subprocess.PIPE,

    stderr=subprocess.PIPE

)

if result.returncode != 0:

    print(result.stderr.decode())

    quit()

print("Audio Conversion Successful")

# ==========================================================
# LOAD MODEL
# ==========================================================

print("\nLoading Whisper Model...\n")

load_start = time.time()

model = whisper.load_model(MODEL_NAME)

load_end = time.time()

print("Model Loaded Successfully")

print(
    "Loading Time :",
    round(load_end - load_start, 2),
    "seconds"
)

print()
# ==========================================================
# TRANSCRIBE AUDIO
# ==========================================================

print("=" * 70)
print("TRANSCRIBING AUDIO")
print("=" * 70)

start_time = time.time()

# ==========================================================
# NATIVE-SCRIPT PROMPT (for fully monolingual output)
# ==========================================================
# Earlier we used a Tamil+English mixed prompt to keep English
# words in Latin script (for the manager's <span lang="en">
# tagging requirement -- see the HTML output path below).
#
# This prompt does the OPPOSITE: it shows Whisper ONLY native
# Tamil script, with no Latin letters at all. Whisper then tends
# to render foreign/borrowed words phonetically in Tamil script
# too (the way a human would casually spell "software" as
# சாஃப்ட்வேர்), instead of switching to Latin mid-output.
#
# This is more reliable than post-processing English words with
# a transliteration library -- tested that and the output was
# unusable (e.g. "MrBeast" -> "ம்ர்பேஅஸ்த்"). Whisper's own
# multilingual training handles this better than a rule-based
# letter mapper does.
#
# NOTE: this conflicts with the manager's tagging requirement --
# you can't tag English words as English if there are none left
# in the output. Use CODE_MIX_PROMPT (mixed-script) below for the
# HTML/manager output, and NATIVE_SCRIPT_PROMPT for a separate,
# fully-native TXT output for your own reading. Don't run both
# in the same transcribe() call.

NATIVE_SCRIPT_PROMPT = (
    "மக்கள் வாழ்வை படித்து மக்களுக்கே தன் வாழ்க்கையை கொடுத்த தலைவர். "
    "சாஃப்ட்வேர் மற்றும் ஆடியோ டிராக் பற்றி பேசுவோம். "
    "இது ரொம்ப நல்லா இருக்கு."
)

# Swap this for a native-script sentence in the relevant
# language if your base language isn't Tamil (Hindi, Malayalam,
# Telugu, Kannada, etc.) -- same idea, same effect.

# ==========================================================
# CODE-MIX PROMPT
# ==========================================================
# Whisper decides, once it locks onto a language, to phoneticize
# EVERYTHING into that language's script -- including English
# words -- instead of switching scripts mid-sentence. That's what
# turned real English words into things like "Boo t little" and
# "MIDIமிருந்து" in earlier runs.
#
# initial_prompt conditions Whisper's decoding STYLE (not the
# content -- it doesn't force these exact words into the output).
# Giving it a short example of Tamil+English code-mixing, with the
# English words left in Latin script, biases it to keep English
# words as English instead of trying to force them into Tamil script.
#
# If your audio's actual base language is different (Hindi,
# Malayalam, etc.), swap this prompt for one in that language --
# same idea, same effect.

CODE_MIX_PROMPT = (
    "Report ready பண்ணிட்டேன். Backup எடுக்க மறந்துட்டேன். "
    "Server down ஆயிடுச்சு. Meeting 3 PM-க்கு postpone ஆச்சு."
)

# ----------------------------------------------------------
# CHOOSE WHICH MODE TO RUN
# ----------------------------------------------------------
# "codemix" -> keeps English in Latin script + <span lang="en">
#              tags in HTML. Use this for your manager's output.
# "native"  -> forces everything into native script, phonetically
#              rendering foreign words. Use this for your own
#              fully-Tamil (or fully-Malayalam/Hindi/etc.) reading
#              copy. No English tagging happens in this mode
#              since there's no English left to tag.

OUTPUT_MODE = "tanglish_convert"     # "codemix" | "native" | "tanglish_convert"

STRICT_NO_ENGLISH = True
# When True: EVERY Latin-script word gets forced into the detected
# language's native script -- Tanglish AND real English words alike
# (YouTube, MrBeast, software, etc. all get phonetically converted,
# garbled or not). Only applies when OUTPUT_MODE == "tanglish_convert".
# When False: real English/brand words are protected (see
# BRAND_ALLOWLIST below) and left as-is.

# ==========================================================
# TANGLISH CONVERSION (romanized Tamil -> Tamil script)
# ==========================================================
# Different problem from "native" mode above. This is for when
# someone TYPES/SPEAKS Tamil using English letters (Tanglish),
# e.g. "eppadi irukkinga" meaning "எப்படி இருக்கீங்க". The goal
# is to auto-convert THAT into Tamil script, while leaving real
# English words (meeting, YouTube, subscribe) alone.
#
# Real English word detection uses an offline English dictionary
# (234k+ words, no internet needed at runtime) plus a small
# allowlist for common brand/tech words the dictionary doesn't
# know (YouTube, WhatsApp, MrBeast, etc.) -- add more to
# BRAND_ALLOWLIST as you hit them.
#
# HONEST LIMITATION: transliteration quality on genuine Tanglish
# is inconsistent. Simple words often come out right
# ("nalla irukku" -> "நல்ல இருக்கு"), but Tamil has dental vs
# retroflex consonant distinctions (த vs ட, ந vs ண) that plain
# lowercase English spelling doesn't preserve, so some words come
# out wrong ("vanakkam" -> "வநக்கம்" instead of "வணக்கம்"). This
# is a known ceiling of rule-based transliteration, not a bug to
# chase -- a fix would need a proper Tanglish-aware ML
# transliteration model, which is a bigger separate project.

try:

    if not STRICT_NO_ENGLISH:

        from english_words import get_english_words_set

        ENGLISH_WORDS = get_english_words_set(["web2"], lower=True)

    else:

        ENGLISH_WORDS = set()   # unused in strict mode, skip the import
                                # entirely so it can't fail/warn

except ImportError:

    ENGLISH_WORDS = set()

    print("WARNING: 'english_words' package not installed. "
          "Run: pip install english-words --break-system-packages")

BRAND_ALLOWLIST = {

    "youtube", "whatsapp", "facebook", "instagram", "google",
    "mrbeast", "mkv", "toolix", "subscribe", "software"

}

# Add ISO-code -> sanscript target script here if you need
# Tanglish-style conversion for a language other than Tamil.

LANG_TO_SANSCRIPT_SCRIPT = None

if OUTPUT_MODE == "tanglish_convert":

    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate

    LANG_TO_SANSCRIPT_SCRIPT = {

        "ta": sanscript.TAMIL,
        "ml": sanscript.MALAYALAM,
        "te": sanscript.TELUGU,
        "kn": sanscript.KANNADA,
        "hi": sanscript.DEVANAGARI,
        "mr": sanscript.DEVANAGARI,
        "bn": sanscript.BENGALI,
        "gu": sanscript.GUJARATI,
        "pa": sanscript.GURMUKHI,
        "or": sanscript.ORIYA,

    }


def is_real_english_word(word):

    if STRICT_NO_ENGLISH:

        return False     # strict mode: nothing is protected, convert everything

    core = word.lower().strip(".,!?;:\"'()")

    return core in ENGLISH_WORDS or core in BRAND_ALLOWLIST


def convert_tanglish_word(word, target_script):

    if is_real_english_word(word):

        return word     # protect genuine English, don't mangle it

    match = re.match(r"^([^\w]*)(.*?)([^\w]*)$", word, re.UNICODE)

    if not match:

        return word

    lead, core, trail = match.groups()

    if not core:

        return word

    try:

        converted = transliterate(core.lower(), sanscript.ITRANS, target_script)

    except Exception:

        converted = core     # if conversion fails, keep original rather

                              # than losing the word

    return lead + converted + trail


def convert_tanglish_line(text, detected_lang):

    target_script = LANG_TO_SANSCRIPT_SCRIPT.get(detected_lang)

    if target_script is None:

        return text     # unsupported language script, leave untouched

    words = text.split()

    return " ".join(convert_tanglish_word(w, target_script) for w in words)


ACTIVE_PROMPT = {

    "codemix": CODE_MIX_PROMPT,
    "native": NATIVE_SCRIPT_PROMPT,
    "tanglish_convert": NATIVE_SCRIPT_PROMPT,   # transcribe normally, we
                                                 # convert Tanglish after,
                                                 # not during Whisper decode

}[OUTPUT_MODE]

result = model.transcribe(

    TEMP_AUDIO,

    language=None,            # Auto Detect

    task="transcribe",        # Never translate

    fp16=False,

    verbose=False,

    initial_prompt=ACTIVE_PROMPT,

    beam_size=5,                # back to real beam search. beam_size=1
                                 # (greedy) was the cause of the garbled
                                 # text ("கார்ப்புரோசா", "Boo t little",
                                 # "MIDIமிருந்து") in the last run. medium
                                 # model alone is still your speed win vs
                                 # large; don't also drop beam width.

    best_of=5,

    condition_on_previous_text=True,
                                 # back to default. With this off, Whisper
                                 # had no context between segments, which
                                 # made hallucination/skipping worse, not
                                 # better.

    logprob_threshold=-1.5,     # default is -1.0. Lower (more negative)
                                 # = Whisper accepts lower-confidence
                                 # decodes instead of giving up and
                                 # emitting nothing for that stretch.

    no_speech_threshold=0.3,    # default is 0.6. Lower = less likely to
                                 # decide a stretch is "silence" and skip
                                 # it -- this is almost certainly what
                                 # ate your 18s-48s chunk.

    compression_ratio_threshold=2.6
                                 # default is 2.4. Slightly higher =
                                 # tolerates a bit more repetition before
                                 # deciding a segment is a hallucination
                                 # loop and discarding it.

)

processing_time = round(

    time.time() - start_time,

    2

)

# ----------------------------------------------------------
# Real-time factor: tells you if the slowdown is the model
# or unusually long input audio. Compare PROCESSING_TIME to
# AUDIO_DURATION below on your next run.
# ----------------------------------------------------------

try:

    probe = subprocess.run(

        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", TEMP_AUDIO],

        stdout=subprocess.PIPE,

        stderr=subprocess.PIPE

    )

    audio_duration = round(float(probe.stdout.decode().strip()), 2)

    real_time_factor = round(processing_time / audio_duration, 2)

    print(f"Audio Duration    : {audio_duration} seconds")

    print(f"Real-Time Factor  : {real_time_factor}x "
          f"(processing_time / audio_duration)")

except Exception as e:

    print("Could not compute real-time factor :", e)

# ==========================================================
# DETECTED LANGUAGE
# ==========================================================

detected_language = result["language"]

print()

print("=" * 70)

print("LANGUAGE DETECTED")

print("=" * 70)

print(f"Language : {detected_language.upper()}")

print()

# ==========================================================
# COMPLETE TRANSCRIPT
# ==========================================================

complete_text = result["text"].strip()

print("=" * 70)

print("FULL TRANSCRIPT")

print("=" * 70)

print()

print(complete_text)

print()

# ==========================================================
# LANGUAGE TAGGING FUNCTIONS
# (defined BEFORE the segment loop so we can tag each
#  segment as we go, instead of tagging the whole flattened
#  transcript afterward)
# ==========================================================

# Unicode ranges

LANGUAGE_PATTERNS = {

    "en": r"[A-Za-z]",

    "ta": r"[\u0B80-\u0BFF]",

    "ml": r"[\u0D00-\u0D7F]",

    "te": r"[\u0C00-\u0C7F]",

    "kn": r"[\u0C80-\u0CFF]",

    "hi": r"[\u0900-\u097F]",

    "bn": r"[\u0980-\u09FF]",

    "gu": r"[\u0A80-\u0AFF]",

    "pa": r"[\u0A00-\u0A7F]",

    "mr": r"[\u0900-\u097F]",

    "or": r"[\u0B00-\u0B7F]",

    "ur": r"[\u0600-\u06FF]"

}


# ----------------------------------------------------------
# Detect script of a word
# ----------------------------------------------------------

def detect_language(word):

    for lang, pattern in LANGUAGE_PATTERNS.items():

        if re.search(pattern, word):

            return lang

    return "unknown"


# ----------------------------------------------------------
# Add span tags to ONE line/segment of text
# ----------------------------------------------------------

def add_language_tags(text):

    words = text.split()

    tagged = []

    current_lang = None

    buffer = []

    def flush():

        nonlocal buffer
        nonlocal current_lang

        if not buffer:
            return

        sentence = " ".join(buffer)

        if current_lang == detected_language:

            tagged.append(sentence)

        elif current_lang == "unknown":

            tagged.append(sentence)

        else:

            tagged.append(

                f'<span lang="{current_lang}">{sentence}</span>'

            )

        buffer = []


    for word in words:

        lang = detect_language(word)

        if current_lang is None:

            current_lang = lang

            buffer.append(word)

            continue

        if lang == current_lang:

            buffer.append(word)

        else:

            flush()

            current_lang = lang

            buffer.append(word)

    flush()

    return " ".join(tagged)


# ==========================================================
# EXTRACT SEGMENTS
# ==========================================================

segments = result["segments"]

all_text = ""

tagged_lines = []          # <-- NEW: tagged version, one entry per segment

json_output = []

srt_output = ""

index = 1

# ==========================================================
# TIME FORMAT
# ==========================================================

def format_time(seconds):

    hrs = int(seconds // 3600)

    mins = int((seconds % 3600) // 60)

    secs = int(seconds % 60)

    ms = int((seconds - int(seconds)) * 1000)

    return f"{hrs:02}:{mins:02}:{secs:02},{ms:03}"

print("=" * 70)

print("SEGMENTS")

print("=" * 70)

for segment in segments:

    start = segment["start"]

    end = segment["end"]

    text = segment["text"].strip()

    if text == "":

        continue

    if OUTPUT_MODE == "tanglish_convert":

        text = convert_tanglish_line(text, detected_language)

    print(f"[{start:.2f} --> {end:.2f}] {text}")

    all_text += text + "\n"

    # Tag THIS segment right now, while it's still its own
    # sentence, instead of tagging the whole flattened
    # transcript later (that was collapsing every segment
    # into one line and losing line breaks).
    tagged_lines.append(add_language_tags(text))

    json_output.append({

        "start": round(start, 2),

        "end": round(end, 2),

        "text": text

    })

    srt_output += (

        f"{index}\n"

        f"{format_time(start)} --> {format_time(end)}\n"

        f"{text}\n\n"

    )

    index += 1

print()

print("Transcription Completed.")

print()

# ==========================================================
# BUILD FULL TAGGED TRANSCRIPT
# ==========================================================

print("=" * 70)
print("ADDING LANGUAGE TAGS")
print("=" * 70)

tagged_text = "\n".join(tagged_lines)

print()

print("=" * 70)

print("TAGGED TRANSCRIPT")

print("=" * 70)

print()

print(tagged_text)

print()
# ==========================================================
# SAVE TXT FILE
# ==========================================================

print("=" * 70)
print("SAVING FILES")
print("=" * 70)

with open(TXT_OUTPUT, "w", encoding="utf-8") as f:

    f.write("=" * 70 + "\n")
    f.write("OPENAI WHISPER SPEECH TO TEXT REPORT\n")
    f.write("=" * 70 + "\n\n")

    f.write(f"Detected Language : {detected_language.upper()}\n")
    f.write(f"Processing Time   : {processing_time} seconds\n\n")

    f.write("=" * 70 + "\n")
    f.write("TRANSCRIPTION\n")
    f.write("=" * 70 + "\n\n")

    f.write(all_text)

print("TXT File Saved")

# ==========================================================
# SAVE HTML FILE (LANGUAGE TAGS)
# ==========================================================

# One <p> per segment, so each sentence/segment stays on its
# own line in the HTML instead of running together.
html_paragraphs = "\n".join(

    f"<p>{line}</p>" for line in tagged_lines

)

html_output = f"""<!DOCTYPE html>
<html lang="{detected_language}">
<head>

<meta charset="UTF-8">

<title>Speech To Text</title>

<style>

body {{

font-family: Arial;

font-size:20px;

margin:40px;

line-height:2;

}}

span{{

font-weight:bold;

color:blue;

}}

</style>

</head>

<body>

<h2>Speech To Text Report</h2>

<p><b>Detected Language :</b> {detected_language.upper()}</p>

<p><b>Processing Time :</b> {processing_time} seconds</p>

<hr>

{html_paragraphs}

</body>

</html>
"""

with open(HTML_OUTPUT, "w", encoding="utf-8") as f:

    f.write(html_output)

print("HTML File Saved")

# ==========================================================
# SAVE JSON
# ==========================================================

with open(JSON_OUTPUT, "w", encoding="utf-8") as f:

    json.dump(

        json_output,

        f,

        ensure_ascii=False,

        indent=4

    )

print("JSON File Saved")

# ==========================================================
# SAVE SRT
# ==========================================================

with open(SRT_OUTPUT, "w", encoding="utf-8") as f:

    f.write(srt_output)

print("SRT File Saved")

print()

print("All Output Files Saved Successfully.")
# ==========================================================
# CLEANUP
# ==========================================================

print()
print("=" * 70)
print("CLEANING TEMP FILES")
print("=" * 70)

try:

    if os.path.exists(TEMP_AUDIO):

        os.remove(TEMP_AUDIO)

        print("Temporary audio deleted.")

except Exception as e:

    print("Cleanup Error :", e)

# ==========================================================
# FINAL SUMMARY
# ==========================================================

print()

print("=" * 70)
print("PROCESS COMPLETED SUCCESSFULLY")
print("=" * 70)

print(f"Detected Language : {detected_language.upper()}")

print(f"Model             : {MODEL_NAME}")

print(f"Processing Time   : {processing_time} seconds")

print()

print("=" * 70)
print("OUTPUT FILES")
print("=" * 70)

print()

print("TXT  :")

print(TXT_OUTPUT)

print()

print("HTML :")

print(HTML_OUTPUT)

print()

print("JSON :")

print(JSON_OUTPUT)

print()

print("SRT  :")

print(SRT_OUTPUT)

print()

print("=" * 70)
print("FEATURES COMPLETED")
print("=" * 70)

print("✓ Automatic Language Detection")

print("✓ Original Language Transcription")

print("✓ Multi-language Support")

print("✓ Code Mixed Language Tagging")

print("✓ HTML Output")

print("✓ TXT Output")

print("✓ JSON Output")

print("✓ SRT Subtitle Output")

print("✓ UTF-8 Encoding")

print("✓ Timestamp Extraction")

print("✓ Automatic Audio Conversion")

print()

print("=" * 70)
print("THANK YOU")
print("=" * 70)

print("Speech-to-Text Project Finished Successfully.")
