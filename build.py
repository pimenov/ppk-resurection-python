"""PPK — ResuRection. Build the audio and video from scratch by default."""

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
sys.path.insert(0, str(SRC))


def compare(out):
    """Compare the same six bars at about −12.5 LUFS with the default synth settings."""
    from score import DROP, S, bar

    parts = []
    for start, measured in [(1, -10.29), (DROP, -9.18)]:
        x, sr = sf.read(out / "Film.wav", start=bar(start), frames=bar(6))
        assert sr == S
        x[:147] *= np.linspace(0, 1, 147)[:, None]
        x[-1400:] *= np.linspace(1, 0, 1400)[:, None]
        parts.append(x * 10 ** ((-12.5 - measured) / 20))
    sf.write(out / "PPK-AB.wav", np.vstack(parts), S, subtype="PCM_24")


def solo(out):
    """Export the short synth part from chapter 14 with its effect tail."""
    from score import CODA, TIT, S, bar

    x, sr = sf.read(out / "tracks" / "10-Signal.flac", start=bar(CODA - TIT), frames=bar(7))
    assert sr == S
    sf.write(out / "PPK-Voice-Solo.wav", x * 0.72 / np.max(np.abs(x)), S, subtype="PCM_24")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--audio-only", action="store_true", help="Skip video rendering and export audio and MIDI")
    inputs = cli.add_mutually_exclusive_group()
    inputs.add_argument("--mp3", type=Path, help="Use a local Space Club Mix MP3 for the 12-second intro")
    inputs.add_argument("--intro", type=Path, help="Use a prepared 12-second Intro.flac")
    inputs.add_argument("--no-intro", action="store_true", help="Leave the first 12 seconds silent")
    cli.add_argument("--out", type=Path, default=HERE / "render", help="Output directory (default: render)")
    args = cli.parse_args()
    source = args.mp3 or args.intro
    intro = ["--no-intro"] if args.no_intro else []
    if source:
        suffix = ".mp3" if args.mp3 else ".flac"
        if source.suffix.lower() != suffix or not source.is_file():
            cli.error(f"Select an existing {suffix} file for the intro")
        intro = ["--mp3" if args.mp3 else "--intro", source.resolve()]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, SRC / "music.py", *intro, "--out", out, "--stems"], check=True)
    solo(out)
    if source:
        compare(out)
    if not args.audio_only:
        subprocess.run([sys.executable, SRC / "render.py", out, out / "PPK-ResuRection.mp4"], check=True)
    print("Output directory", out)


if __name__ == "__main__":
    main()
