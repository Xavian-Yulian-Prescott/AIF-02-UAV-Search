"""Generate 16-shot Chinese narration WAVs via SiliconFlow FunAudioLLM/CosyVoice2-0.5B.

Pure Python standard library (zero third-party dependencies).
Reads SILICONFLOW_API_KEY from environment variable; never logs or writes secrets.

Usage:
  1) Preview 3 documentary voices on S01 first:
     python -X utf8 generate_vo_siliconflow.py --preview-voices
  2) Generate all 16 shot WAVs + vo_manifest.json (default voice: alex):
     python -X utf8 generate_vo_siliconflow.py --voice alex --speed 0.98
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
import wave

ENDPOINT = "https://api.siliconflow.cn/v1/audio/speech"
MODEL_ID = "FunAudioLLM/CosyVoice2-0.5B"
PRESET_VOICES = ("alex", "benjamin", "charles", "david", "anna", "bella", "claire", "diana")

# 16 shots aligned 1:1 with M6_v3_音画同步口播词与全案设计稿.md (S01-S16; S17 is music-only credits)
SHOTS: list[dict[str, object]] = [
    {"id": "S01", "act": 1, "pre_pad": 2.5, "post_pad": 0.8, "text": "百米高空往下看，一辆汽车在整张航拍图里，其实只有几十个像素大。"},
    {"id": "S02", "act": 1, "pre_pad": 0.3, "post_pad": 1.2, "text": "现在，我们要让 AI 在满屏相似目标里，精准找出：在弯曲道路上行驶的白色汽车。如果算力只允许它放大多看一眼，它该看最像的，还是最拿不准的？"},
    {"id": "S03", "act": 2, "pre_pad": 0.3, "post_pad": 0.6, "text": "回答之前，先亮一张很多人会藏起来的底牌。我们用两百三十三张互不重复的真实航拍图搭了独立考场，两百道单目标题，加上三十三道图里根本没有目标的陷阱题。"},
    {"id": "S04", "act": 2, "pre_pad": 0.3, "post_pad": 1.0, "text": "前端检测器先在不看答案的前提下画候选框。残酷的现实立刻出现了：只有百分之六十六点五的题被框住了真值；剩下三分之一，在大模型开口前就已经丢了。"},
    {"id": "S05", "act": 3, "pre_pad": 0.3, "post_pad": 0.8, "text": "回到第一道弯道白车。直接靠直觉猜容易撞大运，所以我们把指令拆成三条证据：白色、行驶中、在弯道上。可如果三项等权打分，前五辆车全平手，系统只能按顺序误选了一号。"},
    {"id": "S06", "act": 3, "pre_pad": 0.3, "post_pad": 1.2, "text": "仔细看证据矩阵：几乎所有车都在弯道上，这条线索拉不开差距；真正分胜负的，是颜色和状态。加上区分度权重，再算进模型对每一项的把握度，零额外调用，二号直接反超升到第一！"},
    {"id": "S07", "act": 3, "pre_pad": 0.3, "post_pad": 2.2, "text": "现在进入核心对决：两种复查策略，严格只准多看一张同样大小的高清局部图。左边固定查第一名二号；右边专查最没把握的一号。放大后一号分涨了，仍没追上。揭晓真值，二号命中！"},
    {"id": "S08", "act": 4, "pre_pad": 0.4, "post_pad": 0.8, "text": "只多看一眼，真能绝境改命吗？看这道二十个候选框的密集考题：找道路上行驶的黄色公交车。直接选号和长提示，竟然把十三号行人当成了公交车；结构化初判全标未知，干脆放弃。"},
    {"id": "S09", "act": 4, "pre_pad": 0.3, "post_pad": 1.5, "text": "直到把一号局部拉到高清，三条未知瞬间全转确认符合！零点九六交并比，硬生生把正确答案救了回来。"},
    {"id": "S10", "act": 4, "pre_pad": 0.3, "post_pad": 1.2, "text": "放大不仅能救未知，还能给假冠军打假。这道住宅区红车题，初判原本锁定了六号；放大一眼拆穿它根本不是红车，当场否决，顺位推举七号精准命中。"},
    {"id": "S11", "act": 4, "pre_pad": 0.8, "post_pad": 1.8, "text": "但好研究从不只讲好消息。看这道题：找画面偏右上的公交车。看整图时，四种方法全都答对了。可一裁剪成局部特写，周围边界消失，全局方位感荡然无存，模型竟亲手把正确答案否决了！"},
    {"id": "S12", "act": 5, "pre_pad": 0.4, "post_pad": 0.8, "text": "回到两百道单目标留出题的总账，第一个反直觉现象来了：为什么直接猜的 A 反而拿到最高的百分之五十三，结构化初判却降到百分之三十五点五？因为面对二十个框，一次性填完整矩阵让三十二 B 模型明显过载，十一题格式崩坏，还有七题真值被硬否决误杀。"},
    {"id": "S13", "act": 5, "pre_pad": 0.3, "post_pad": 1.0, "text": "第二个反直觉更惊人：选择性复查和固定复查，竟然命中了完全相同的七十二题，改对零、改错零。不是挑着看没用，而是三十二 B 模型初判太自信，极少承认未知，超过九成样本退回了同一个区域。"},
    {"id": "S14", "act": 5, "pre_pad": 0.3, "post_pad": 1.2, "text": "真正的转折，藏在那三十三道根本没有目标的图里。单目标最高的直接选号，竟有百分之七十二点七都在睁眼瞎编；引入结构化核验与复查后，误报率硬生生压低了二十一点二个百分点！"},
    {"id": "S15", "act": 5, "pre_pad": 0.3, "post_pad": 1.5, "text": "多看一眼从不是万能药，知道何时放大看细节、何时保住全局、何时坦诚说没有，才是让无人机视觉真正可靠的第一步。"},
    {"id": "S16", "act": 6, "pre_pad": 0.5, "post_pad": 0.8, "text": "对了，你刚刚看完的这三分半钟，从数据、实验、动画渲染，到此刻的配乐和我的声音，幕后站着一个特别的制作委员会。"},
]


def synth_wav(api_key: str, text: str, voice_short: str, speed: float, out_path: pathlib.Path) -> float:
    payload = {
        "model": MODEL_ID,
        "input": text,
        "voice": f"{MODEL_ID}:{voice_short}",
        "response_format": "wav",
        "speed": speed,
        "gain": 0.0,
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            audio_bytes = resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {exc.code} from SiliconFlow TTS: {body}") from exc

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(audio_bytes)
    with wave.open(str(out_path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate M6 v3 Chinese voiceover WAVs via SiliconFlow CosyVoice2.")
    parser.add_argument("--voice", default="alex", choices=PRESET_VOICES, help="CosyVoice2 preset voice (default: alex)")
    parser.add_argument("--speed", type=float, default=0.98, help="Speech speed multiplier (default: 0.98)")
    parser.add_argument("--out-dir", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parent / "v3_audio" / "vo")
    parser.add_argument("--preview-voices", action="store_true", help="Generate S01 preview with alex/charles/anna only")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing WAV files")
    args = parser.parse_args()

    api_key = os.environ.get("SILICONFLOW_API_KEY", "").strip()
    if not api_key:
        print("ERROR: SILICONFLOW_API_KEY environment variable is not set.", file=sys.stderr)
        print("PowerShell: $env:SILICONFLOW_API_KEY = 'sk-...' ; python -X utf8 generate_vo_siliconflow.py", file=sys.stderr)
        return 2

    if args.preview_voices:
        preview_dir = args.out_dir / "preview"
        sample_text = str(SHOTS[0]["text"]) + " " + str(SHOTS[1]["text"])
        for v in ("alex", "charles", "anna"):
            out = preview_dir / f"preview_{v}.wav"
            dur = synth_wav(api_key, sample_text, v, args.speed, out)
            print(f"[PREVIEW] {v:8s} -> {out} ({dur:.2f}s)")
        return 0

    manifest_shots = []
    cursor_s = 0.0
    for idx, shot in enumerate(SHOTS, start=1):
        wav_name = f"vo_{idx:02d}.wav"
        wav_path = args.out_dir / wav_name
        if wav_path.exists() and not args.overwrite:
            with wave.open(str(wav_path), "rb") as wf:
                dur = wf.getnframes() / float(wf.getframerate())
            status = "cached"
        else:
            dur = synth_wav(api_key, str(shot["text"]), args.voice, args.speed, wav_path)
            status = "generated"

        pre_pad = float(shot["pre_pad"])
        post_pad = float(shot["post_pad"])
        raw_total = pre_pad + dur + post_pad
        # Snap shot duration up to nearest 0.5s (120 BPM half-beat)
        snapped_dur = int(raw_total * 2.0 + 0.999999) / 2.0
        manifest_shots.append({
            "id": shot["id"],
            "act": shot["act"],
            "file": wav_name,
            "voice": f"{MODEL_ID}:{args.voice}",
            "speed": args.speed,
            "speech_sec": round(dur, 3),
            "pre_pad_sec": pre_pad,
            "post_pad_sec": round(snapped_dur - pre_pad - dur, 3),
            "slot_start_sec": round(cursor_s, 3),
            "slot_end_sec": round(cursor_s + snapped_dur, 3),
            "vo_cue_ms": round((cursor_s + pre_pad) * 1000),
            "text": shot["text"],
        })
        cursor_s += snapped_dur
        print(f"[{status:9s}] {shot['id']} {wav_name}: speech={dur:5.2f}s | slot={snapped_dur:5.1f}s | end={cursor_s:6.1f}s")

    # Reserve 14.0s for S17 music-only credits roll
    credits_sec = 14.0
    manifest = {
        "schema_version": 1,
        "model": MODEL_ID,
        "voice": f"{MODEL_ID}:{args.voice}",
        "speed": args.speed,
        "bpm": 120,
        "speech_total_sec": round(sum(s["speech_sec"] for s in manifest_shots), 3),
        "credits_slot_sec": credits_sec,
        "recommended_total_sec": round(cursor_s + credits_sec, 1),
        "shots": manifest_shots,
    }
    manifest_path = args.out_dir / "vo_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE -> {manifest_path} | total_with_credits={manifest['recommended_total_sec']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
