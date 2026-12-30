#!/usr/bin/env python3
"""Rolex installer / health bootstrapper (non-fatal optional packages).

Run once:
    python install_rolex.py              # core deps + checks
    python install_rolex.py --with-vosk  # also install vosk + download model
                                         # (~37 MB, Indian-English small)
    python install_rolex.py --with-sphinx  # also install offline pocketsphinx
    python install_rolex.py --check      # just print the health table, install nothing

Safe to re-run. Everything optional is reported, never fatal.
"""
import os
import sys
import subprocess
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIREMENTS = os.path.join(HERE, "requirements.txt")
VOSK_URL = "https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip"
VOSK_DIR = os.path.join(HERE, "vosk-model-small-en-in-0.4")

CORE = [
    "numpy", "Pillow", "SpeechRecognition", "sounddevice",
    "pyautogui", "pyttsx3", "requests", "psutil",
]
WIN_ONLY = ["pywin32"]          # required for SAPI voice
OPT_ONLY = ["winocr"]           # optional OCR, failure must not abort
OPTIONAL = ["pocketsphinx", "vosk", "redis"]

MOD_MAP = {
    "SpeechRecognition": "speech_recognition",
    "Pillow": "PIL",
}
PIP_NAMES = {
    "speech_recognition": "SpeechRecognition",
    "PIL": "Pillow",
    "win32com.client": "pywin32",
    "win32api": "pywin32",
}


def pip_install(*pkgs):
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", *pkgs]
    print(f"  [*] pip install {' '.join(pkgs)}")
    try:
        result = subprocess.run(cmd, check=False, timeout=600)
        if result.returncode != 0:
            print(f"  [!] pip exited with code {result.returncode}")
        return result.returncode == 0
    except Exception as e:
        print(f"  [!] pip failed: {e}")
        return False


def importable(mod):
    try:
        __import__(mod)
        return True
    except Exception:
        return False


def probe(label, mod, pip_name=None):
    ok = importable(mod)
    if ok:
        print(f"  [  ok  ] {label}")
    else:
        print(f"  [MISSING] {label:44s} -> pip install {pip_name or PIP_NAMES.get(mod, mod)}")
    return ok


def install_core():
    print("\n  === Installing core dependencies ===")
    missing = [p for p in CORE if not importable(MOD_MAP.get(p, p))]
    if missing:
        pip_install(*missing)
    else:
        print("  [  ok  ] All core packages already installed")
    if sys.platform == "win32":
        if not importable("win32com.client"):
            pip_install(*WIN_ONLY)
        if not importable("winocr"):
            pip_install(*OPT_ONLY)      # non-fatal: OCR is optional


def install_stt(kind="sphinx"):
    if kind == "sphinx":
        pip_install("pocketsphinx")
    elif kind == "vosk":
        install_vosk()


def install_vosk():
    print("\n  === Offline Vosk STT (Indian-English small model) ===")
    if not probe("vosk", "vosk"):
        pip_install("vosk")
        probe("vosk", "vosk")
    if os.path.isdir(VOSK_DIR):
        print(f"  [  ok  ] Vosk model already present: {VOSK_DIR}")
        return
    zip_path = os.path.join(HERE, "vosk-model-small-en-in-0.4.zip")
    try:
        def progress(blocks, block_size, total):
            if total > 0 and blocks % 100 == 0:
                print(f"\r  downloading... {min(100, blocks * block_size * 100 // total)}%", end="")
        urllib.request.urlretrieve(VOSK_URL, zip_path, progress)
        print()
        print("  extracting...")
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(HERE)
        os.remove(zip_path)
        print(f"  [  ok  ] Vosk model ready: {VOSK_DIR}")
        print("           Rolex now transcribes offline (auto mode: Google, Vosk, pocketsphinx).")
    except Exception as e:
        print(f"  [!] Vosk model download failed: {e}")
        print("  [!] You can fetch it manually from https://alphacephei.com/vosk/models")
        print(f"  [!] and unzip to: {VOSK_DIR}")


def check_only():
    print("\n  === Rolex dependency check ===")
    rows = [
        ("numpy", "numpy"),
        ("Pillow", "PIL"),
        ("SpeechRecognition", "speech_recognition"),
        ("sounddevice (mic)", "sounddevice"),
        ("pyautogui", "pyautogui"),
        ("pyttsx3 (SAPI voice)", "pyttsx3"),
        ("requests (Ollama LLM)", "requests"),
        ("psutil (window/process names)", "psutil"),
    ]
    bad = []
    for label, mod in rows:
        if not probe(label, mod):
            bad.append(PIP_NAMES.get(mod, mod))
    if sys.platform == "win32":
        if not probe("pywin32 (SAPI voice)", "win32com.client"):
            bad.append("pywin32")
    probe("winocr (optional OCR)", "winocr")
    probe("pocketsphinx (offline STT)", "pocketsphinx")
    probe("vosk (offline STT)", "vosk")
    probe("redis (cache)", "redis")
    try:
        urllib.request.urlopen("https://www.google.com", timeout=3)
        print("  [  ok  ] internet")
    except Exception:
        print("  [MISSING] internet - voice needs it unless Vosk model is set up")
    model_ok = os.path.isdir(VOSK_DIR)
    print(f"  [{'  ok  ' if model_ok else 'MISSING'}] Vosk model at {VOSK_DIR}")
    print(f"\n  {'All core packages installed.' if not bad else 'Missing core: ' + ', '.join(bad)}\n")
    return not bad


check = check_only


def main():
    print("\n  ===== Rolex installer =====")
    if sys.platform != "win32":
        print("  [!] This is tuned for Windows 10/11. Continuing anyway...")

    args = sys.argv[1:]
    if "--check" in args:
        check_only()
        return

    install_core()

    if "--with-optional" in args or "--all" in args:
        print("\n  === Optional dependencies ===")
        for pkg in OPTIONAL:
            pip_install(pkg)

    if "--with-sphinx" in args:
        install_stt("sphinx")

    if "--with-vosk" in args or "--all" in args:
        install_stt("vosk")

    print("\n  [i] Settings: environment variables ROLEX_STT_LANGUAGE and ROLEX_STT_ENGINE")

    check_only()

    print("  Next steps:")
    print("    1.  python astra_mini.py --listen     # mic + STT diagnostic")
    print("    2.  python astra_mini.py --check      # full health table")
    print("    3.  python astra_mini.py              # run Rolex")
    if sys.platform == "win32":
        print("\n  Windows tips:")
        print("    - sounddevice/PortAudio: bundled with the pip wheel - no separate install")
        print("    - if STT keeps failing: Settings > Time & Language > Speech,")
        print("      make sure English (India) speech pack is available")
        print("    - for click-on-text: pip install winocr (+ English OCR language pack)")


if __name__ == "__main__":
    main()
