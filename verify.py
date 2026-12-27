"""Verify a finished build without external programs or the source recording."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from attribution import COMPOSER, CREDITS
from music import NAMES
from score import BPM, DROP, DUR, FPS, SECTIONS, TIT, B, N, S, bar


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def pcm(path, start=0):
    x, rate = sf.read(path, start=start, dtype="int32", always_2d=True)
    check(rate == S and x.shape[1] == 2, f"{path.name} · expected {S} Hz stereo audio")
    return x


def check_midi(path, seconds):
    song = mido.MidiFile(path)
    check(abs(song.length - seconds) < 0.002, f"{path.name} · incorrect duration")
    tempo = [e.tempo for t in song.tracks for e in t if e.type == "set_tempo"]
    check(tempo == [mido.bpm2tempo(BPM)], f"{path.name} · incorrect tempo")
    for t in song.tracks:
        active = set()
        for msg in t:
            if msg.type not in ("note_on", "note_off"):
                continue
            key = (msg.channel, msg.note)
            if msg.type == "note_on" and msg.velocity:
                check(key not in active, f"{t.name} · duplicate note-on for {key}")
                active.add(key)
            else:
                check(key in active, f"{t.name} · missing note-on for {key}")
                active.remove(key)
        check(not active, f"{t.name} · missing note-off events")


def check_sound(root, mode, other):
    master = pcm(root / "Film.wav")
    head = bar(TIT)
    check(len(master) == N, "Unexpected Film.wav length")
    check(np.any(master[:head]) == (mode != "silent"), "Intro audio does not match the selected mode")
    if mode == "synth":
        # Both ends of the intro have short fades.
        start = bar(DROP - 1)
        check(
            np.array_equal(master[147 : head - 1400], master[start + 147 : start + head - 1400]),
            "Expected the synthesized theme in the intro",
        )
    check(np.array_equal(master[bar(DROP) :], pcm(root / "PPK-Synth.wav")), "The finale differs from the master")
    check_midi(root / "Film.mid", DUR)
    check_midi(root / "PPK-Synth.mid", (N - bar(DROP)) / S)
    check(len(pcm(root / "PPK-Voice-Solo.wav")) == bar(7), "Unexpected solo length")
    if mode == "original":
        check(len(pcm(root / "PPK-AB.wav")) == bar(12), "Unexpected A/B comparison length")
    tracks = [Path("tracks") / f"{i:02}-{name}.flac" for i, name in enumerate(NAMES[1:], 1)]
    for path in tracks:
        with sf.SoundFile(root / path) as tr:
            check(
                (len(tr), tr.channels, tr.samplerate, tr.subtype) == (N - head, 2, S, "PCM_24"), str(path)
            )
            check(any(np.any(chunk) for chunk in tr.blocks(blocksize=S)), f"{path} · silent track")
    print(f"Audio · {DUR} s, {len(tracks)} tracks, both MIDI files verified")
    if other:
        check(
            np.array_equal(master[head:], pcm(other / "Film.wav", head)), "Audio differs after the intro"
        )
        for path in tracks + ["PPK-Synth.wav", "Film.mid", "PPK-Synth.mid", "events.json"]:
            check(digest(root / path) == digest(other / path), f"File mismatch for {path}")
        print(
            f"Matched {N - head:,} samples per channel after 00:12. Tracks, finale and score are identical."
        )
    return master.astype("float32") / 2**31


def check_video(movie, master, mode):
    import av

    with av.open(str(movie)) as container:
        check(container.metadata.get("composer") == COMPOSER, "Missing composer credit")
        check(container.metadata.get("comment", "").startswith(CREDITS + "\n\n"), "Missing music credits")
        video = container.streams.video[0]
        ctx = video.codec_context
        ctx.thread_type = "AUTO"
        check((ctx.width, ctx.height, video.average_rate) == (1920, 1080, FPS), "Unexpected video format")
        chapters = container.chapters()
        first = {"synth": "Синтез", "silent": "Пауза", "original": "Оригинал"}[mode]
        titles = [c["metadata"]["title"] for c in chapters]
        check(titles == [first] + [s[2] for s in SECTIONS[1:]], "Chapter titles differ")
        cuts = {round(a * B * FPS) for a, _, _ in SECTIONS}
        actual = {round(c["start"] * float(c["time_base"]) * FPS) for c in chapters}
        check(actual == cuts, "Incorrect chapter timing")
        count = 0
        for frame in container.decode(video):
            check(abs(frame.time - count / FPS) < 0.0001, f"Incorrect frame timing at {count}")
            if count in cuts:
                check(frame.key_frame, f"Chapter starting at frame {count} must begin with a keyframe")
            y = frame.planes[0]
            luma = np.frombuffer(y, dtype="uint8").reshape(-1, y.line_size)[: ctx.height, : ctx.width]
            check(luma[::12, ::12].mean() > 48, f"Blank frame {count}")
            count += 1
        check(count == DUR * FPS, "Unexpected frame count")
    with av.open(str(movie)) as container:
        audio = container.streams.audio[0]
        check(audio.codec_context.sample_rate == S, "Unexpected audio sample rate")
        parts = []
        total = 0
        for frame in container.decode(audio):
            check(abs(frame.time - total / S) < 0.0001, "Discontinuity in MP4 audio")
            parts.append(frame.to_ndarray().T)
            total += frame.samples
        decoded = np.vstack(parts)[:N]
    check(decoded.shape == master.shape, "MP4 audio length mismatch")
    # Compare AAC against the uncompressed master, skipping silent bars in --no-intro mode.
    windows = 0
    for i in range(0, DUR - 1, 3):
        a, b = [x[i * S : (i + 2) * S, 0] for x in (master, decoded)]
        if not np.any(a):
            check(np.max(np.abs(b)) < 0.001, f"Expected silence at {i} s")
            continue
        delay = signal.correlate(a, b, method="fft").argmax() - len(b) + 1
        check(abs(delay) <= 1 and np.corrcoef(a, b)[0, 1] > 0.98, f"Audio mismatch at {i} s")
        windows += 1
    print(f"Video · {count} frames, {len(titles)} chapters. Audio in sync at {windows} checkpoints.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, nargs="?", default=Path("render"))
    cli.add_argument("--against", type=Path, help="Compare with another build directory after 00:12")
    cli.add_argument("--audio-only", action="store_true", help="Check only audio and MIDI")
    args = cli.parse_args()
    kind = json.loads((args.folder / "intro.json").read_text(encoding="utf-8"))["mode"]
    sound = check_sound(args.folder, kind, args.against)
    if not args.audio_only:
        check_video(args.folder / "PPK-ResuRection.mp4", sound, kind)
