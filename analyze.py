"""Диагностика локального Space Club Mix. Ничего не записывает и не участвует в рендере."""

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import fft, signal

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from score import BPM, S, en, hz
from signalvoice import FIGURE

# Время в конкретном MP3 с учётом начального отступа и сдвига перед темой.
ORIGIN = 0.224
MEASURED_BPM = 139.975


def position(measure, beat=0):
    return ORIGIN + (4 * measure + beat + (0.5 if measure >= 55 else 0)) * 60 / MEASURED_BPM


def segment(x, start, length):
    i = round(start * S)
    return x[i : i + round(length * S)]


def spectrum(x, size):
    window = np.hanning(len(x))
    return np.abs(fft.rfft(x * window, n=size)) * 4 / len(x)


def peaks(x, low, high, limit=5):
    size = fft.next_fast_len(len(x) * 6)
    freq = fft.rfftfreq(size, 1 / S)
    magnitude = spectrum(x, size)
    indices = signal.find_peaks(magnitude)[0]
    indices = indices[(freq[indices] > low) & (freq[indices] < high)]
    for k in indices[np.argsort(magnitude[indices])[::-1][:limit]]:
        f = freq[k]
        note = round(69 + 12 * np.log2(f / 440))
        level = 20 * np.log10(max(magnitude[k], 1e-10))
        yield f"{f:6.1f} Гц ({en(note)}, {level:.0f} дБ)"


def measure_grid(x):
    """Ищем повторения стартовой бочки возле предполагаемых границ первых тактов."""
    ref = segment(x, ORIGIN, 0.155)
    points = []
    for index in range(32):
        t = ORIGIN + index * 4 * 60 / BPM - 0.060
        buf = segment(x, t, 0.28)
        corr = signal.correlate(buf, ref, mode="valid", method="fft")
        delay = corr.argmax()
        if corr[delay] > 0.35 * (ref @ ref):
            points.append((index, t + delay / S))
    if len(points) < 4:
        raise ValueError("Не удалось совместить первые удары с сеткой Space Club Mix")
    period, first = np.polyfit(*zip(*points), 1)
    print(f"По {len(points)} тактам · {240 / period:.3f} BPM, первая бочка около {first:.3f} с")


def voice_resonance(x):
    """В двух циклах сравниваем спектры на гармониках вручную подобранной ноты."""
    size = 8192
    bins = fft.rfftfreq(size, 1 / S)
    duration = 1440 / S
    print("Электронный голос около 04:35 · нота и номера выделяющихся гармоник по ходу ноты")
    for step, note, length in FIGURE:
        harmonics = np.arange(1, 21)
        freqs = hz(note) * harmonics
        trace = []
        for u in (0.11, 0.25, 0.5, 0.75, 0.9):
            beat = (step + length * u) / 4
            spectra = [
                spectrum(segment(x, position(m, beat) - duration / 2, duration), size) for m in (160, 136)
            ]
            power = []
            for v in spectra:
                power.append(np.array([max(v[abs(bins - f) < 23 + f * 0.006]) ** 2 for f in freqs]))
            difference = np.maximum(0, power[0] - 0.89**2 * power[1])
            # Снижаем влияние фона в зоне первых двух гармоник.
            difference[:2] *= [0.20, 0.63]
            trace.append(str(harmonics[difference.argmax()]) if difference.max() > 1e-4 else "·")
        print(f"  {en(note):4}  {'  '.join(trace)}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path, help="Полная запись Space Club Mix")
    cli.add_argument(
        "--at", type=float, default=position(64), help="Момент для спектрального анализа, секунды"
    )
    cli.add_argument("--seconds", type=float, default=0.108, help="Длина окна для поиска частот")
    cli.add_argument("--channel", choices=["mid", "side", "left", "right"], default="mid")
    args = cli.parse_args()
    audio, sr = sf.read(args.file, dtype="float32", always_2d=True)
    if sr != S or audio.shape[1] != 2 or len(audio) < position(161) * S:
        cli.error("Нужен Space Club Mix, стерео, 44 100 Гц")
    if not (0 <= args.at and 0.01 <= args.seconds <= 5 and args.at + args.seconds <= len(audio) / S):
        cli.error("Укажите окно от 0,01 до 5 с в пределах записи")
    mid = audio.mean(axis=1)
    measure_grid(mid)
    voice_resonance(mid)
    channels = {
        "mid": mid,
        "side": (audio[:, 0] - audio[:, 1]) * 0.5,
        "left": audio[:, 0],
        "right": audio[:, 1],
    }
    sample = segment(channels[args.channel], args.at, args.seconds)
    print(f"Спектральные пики · {args.channel}, {args.at:.3f} с, окно {args.seconds * 1000:.0f} мс")
    for value in peaks(sample, 30, 12000):
        print(" ", value)


if __name__ == "__main__":
    main()
