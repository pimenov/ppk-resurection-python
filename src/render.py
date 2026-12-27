"""Encode video and audio on a shared timeline with exact frame and sample counts."""

import argparse
import time
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
import skia as sk
import soundfile as sf

from attribution import COMPOSER, CREDITS
from film import Film
from score import DUR, FPS, SECTIONS, B, S


def render(folder, out, scale=1, fps=FPS, t0=0, t1=DUR, preset="medium", crf=16, chapters=True):
    w, h = round(1920 * scale), round(1080 * scale)
    assert w % 2 == 0 and h % 2 == 0 and 0 <= t0 < t1 <= DUR
    n = round(fps * (t1 - t0))
    start = round(t0 * fps)
    assert n * S % fps == 0
    ft = Fraction(1, fps)
    at = Fraction(1, S)
    d = Path(folder)
    audio, sr = sf.read(
        d / "Film.wav", dtype="float32", always_2d=True, start=round(start * S / fps), frames=n * S // fps
    )
    assert sr == S and len(audio) == n * S // fps
    audio = np.ascontiguousarray(audio.T)
    mov = Film(d)
    begin = time.monotonic()
    pix = np.empty((h, w, 4), dtype="uint8")
    surface = sk.Surface(
        pix, colorType=sk.ColorType.kRGBA_8888_ColorType, alphaType=sk.AlphaType.kPremul_AlphaType
    )
    ref = av.video.reformatter.VideoReformatter()
    secs = [(round(a * B * fps) - start, round(b * B * fps) - start, k) for a, b, k in SECTIONS]
    secs[0] = (*secs[0][:2], mov.intro_label)
    comment = {
        "original": "The first 12 seconds use excerpts from Space Club Mix. Python synthesizes everything that follows.",
        "synth": "Python synthesizes every part, including the intro. The visuals follow all 24 bars of the main theme.",
        "silent": "The intro is silent. The Python synthesis starts at 00:12.",
    }[mov.intro]
    opts = {
        "movflags": "+faststart+write_colr",
        "video_track_timescale": "60000",
        "movie_timescale": "60000",
    }
    with av.open(str(out), mode="w", format="mp4", options=opts) as writer:
        writer.metadata.update(
            title="PPK — ResuRection (Space Club Mix)",
            artist="PPK",
            composer=COMPOSER,
            comment=f"{CREDITS}\n\n{comment}",
        )
        v = writer.add_stream("libx264", rate=fps)
        v.codec_context.width = w
        v.codec_context.height = h
        v.codec_context.pix_fmt = "yuv420p"
        v.time_base = ft
        v.codec_context.time_base = ft
        v.codec_context.colorspace = 1
        v.codec_context.color_trc = 1
        v.codec_context.color_primaries = 1
        v.codec_context.color_range = 1
        v.codec_context.thread_count = 7
        v.codec_context.options = {
            "preset": preset,
            "crf": str(crf),
            "tune": "animation",
            "profile": "high",
            "x264-params": f"keyint={fps * 2}:min-keyint={max(2, fps // 3)}:scenecut=45:aq-mode=3:aq-strength=0.68:deblock=-1,-1:colorprim=bt709:transfer=bt709:colormatrix=bt709",
        }
        a = writer.add_stream("aac", rate=S)
        a.codec_context.layout = "stereo"
        a.codec_context.bit_rate = 320000
        a.time_base = at
        a.metadata["language"] = "rus"
        if chapters and t0 == 0 and t1 == DUR:
            writer.set_chapters(
                [
                    {"id": i, "start": x, "end": y, "time_base": ft, "metadata": {"title": k}}
                    for i, (x, y, k) in enumerate(secs)
                ]
            )
        audio_pos = 0
        keyframes = {q0 for q0, _, _ in secs}
        for i in range(n):
            t = (i + start) / fps
            mov.draw(t + 0.5 / fps, scale, surface)
            frame = av.VideoFrame.from_ndarray(pix, format="rgba")
            yuv = ref.reformat(frame, format="yuv420p", dst_colorspace="ITU709", dst_color_range="MPEG")
            yuv.pts = i
            yuv.time_base = ft
            if i in keyframes:
                yuv.pict_type = av.video.frame.PictureType.I
            for packet in v.encode(yuv):
                writer.mux(packet)
            while audio_pos < audio.shape[1] and (audio_pos < (i + 1) * S / fps or i + 1 == n):
                block = np.ascontiguousarray(audio[:, audio_pos : audio_pos + 1024])
                au = av.AudioFrame.from_ndarray(block, format="fltp", layout="stereo")
                au.sample_rate = S
                au.time_base = at
                au.pts = audio_pos
                for packet in a.encode(au):
                    writer.mux(packet)
                audio_pos += block.shape[1]
            if i % (8 * fps) == 0 or i == n - 1:
                dt = time.monotonic() - begin
                print(f"{i + 1:5}/{n}   {t:6.2f} s    {(i + 1) / max(0.001, dt):4.0f} fps", flush=True)
        assert audio_pos == audio.shape[1]
        for packet in v.encode():
            writer.mux(packet)
        for packet in a.encode():
            writer.mux(packet)
    print(
        "Rendered", Path(out).name, Path(out).stat().st_size, "bytes in", round(time.monotonic() - begin, 1), "s"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--t0", type=float, default=0.0)
    p.add_argument("--t1", type=float, default=DUR)
    p.add_argument("--fps", type=int, default=FPS)
    p.add_argument("--scale", type=float, default=1)
    p.add_argument("--crf", type=float, default=16.0)
    p.add_argument("--preset", default="medium")
    p.add_argument("--no-chapters", action="store_true")
    a = p.parse_args()
    render(a.folder, a.dest, a.scale, a.fps, a.t0, a.t1, a.preset, a.crf, not a.no_chapters)
