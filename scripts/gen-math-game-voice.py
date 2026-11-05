#!/usr/bin/env python3
"""生成数学游戏的童声语音资源（c_child 参数：Tingting 升7半音）。

输出到 docs/public/math-games/audio/ 目录，供全部游戏 HTML 引用。
台词：
  right  = 你真棒！              （每答对一题）
  level  = 你真是太棒啦！我们继续下一关吧！ （每关通关）
  finish = 你真是太棒啦！全部关卡都完成啦！（全部通关）
"""
import sys, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "docs", "public", "math-games", "audio"))

VOICE = "Tingting"
RATE = 210
SEMITONES = 7
SPEED = 1.0
SR = 22050

LINES = {
    "right":  "你真棒！",
    "level":  "你真是太棒啦！我们继续下一关吧！",
    "finish": "你真是太棒啦！全部关卡都完成啦！",
}


def read_float_wav(path):
    raw = open(path, "rb").read()
    assert raw[:4] == b"RIFF" and raw[8:12] == b"WAVE", "not a wav"
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(raw):
        cid = raw[pos:pos + 4]
        csz = int.from_bytes(raw[pos + 4:pos + 8], "little")
        body = raw[pos + 8:pos + 8 + csz]
        if cid == b"fmt ":
            fmt = body
        elif cid == b"data":
            data = body
        pos += 8 + csz + (csz & 1)
    assert fmt and data is not None, "missing fmt/data chunk"
    tag = int.from_bytes(fmt[0:2], "little")
    ch = int.from_bytes(fmt[2:4], "little")
    sr = int.from_bytes(fmt[4:8], "little")
    bits = int.from_bytes(fmt[14:16], "little")
    if tag == 3 and bits == 32:
        arr = np.frombuffer(data, dtype="<f4").astype(np.float64)
    elif tag == 1 and bits == 16:
        arr = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768.0
    else:
        raise ValueError("unsupported wav tag=%d bits=%d" % (tag, bits))
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr, sr


def say_to_array(text):
    raw = os.path.join(HERE, "_tmp.wav")
    subprocess.run(["say", "-v", VOICE, "-r", str(RATE),
                    "--data-format=LEF32@%d" % SR, "-o", raw, text], check=True)
    arr, srf = read_float_wav(raw)
    os.remove(raw)
    return arr, srf


def pitch_shift(arr, semitones, speed=1.0):
    factor = (2.0 ** (semitones / 12.0)) * speed
    n_out = int(len(arr) / factor)
    xs = np.arange(n_out) * factor
    return np.interp(xs, np.arange(len(arr)), arr)


def fade_edges(a, ms=10):
    k = max(1, int(SR * ms / 1000))
    if len(a) < 2 * k:
        return a
    a = a.copy()
    a[:k] *= np.linspace(0, 1, k)
    a[-k:] *= np.linspace(1, 0, k)
    return a


def write_wav(path, a, peak=0.9):
    m = np.max(np.abs(a))
    if m > 0:
        a = a * (peak / m)
    a = fade_edges(a)
    pcm = (np.clip(a, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for name, text in LINES.items():
        arr, sr = say_to_array(text)
        out = pitch_shift(arr, SEMITONES, SPEED)
        path = os.path.join(OUT, name + ".wav")
        write_wav(path, out)
        ms = len(out) / sr * 1000
        size = os.path.getsize(path)
        total += size
        print("%-7s %5.0fms  %6.1f KB  %s" % (name, ms, size / 1024, text))
    print("--")
    print("输出目录: %s" % OUT)
    print("总计 %.1f KB（wav 未压缩）" % (total / 1024))


if __name__ == "__main__":
    main()
