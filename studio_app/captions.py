import json
import re
from pathlib import Path

def _ass_time(seconds):
    centiseconds=max(0,round(seconds*100))
    hours,rem=divmod(centiseconds,360000)
    minutes,rem=divmod(rem,6000)
    secs,cs=divmod(rem,100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"

def _safe_word(value):
    return str(value).replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", " ")

def build_word_captions(scenes, output: Path):
    """Build a compact ASS subtitle track using speech-service word timings."""
    events=[]
    offset=0.0
    for scene in scenes:
        if getattr(scene, 'title_overlay', '').strip():
            title_text=_safe_word(scene.title_overlay.strip())
            title_end=max(0.25,float(scene.duration)-0.15)
            events.append(f"Dialogue: 1,{_ass_time(offset)},{_ass_time(offset+title_end)},Title,,0,0,0,,{{\\fad(220,180)}}{title_text}")
        timing_path=scene.narration_words_path
        if timing_path:
            words=json.loads(Path(timing_path).read_text(encoding="utf-8"))
            words=[w for w in words if isinstance(w.get("text"),str) and float(w.get("end",0))>float(w.get("start",0))]
            for pos in range(0,len(words),5):
                group=words[pos:pos+5]
                start=max(0.0,float(group[0]["start"]))
                end=max(start+0.08,float(group[-1]["end"]))
                parts=[]
                previous=start
                for word in group:
                    word_start=max(start,float(word["start"]))
                    word_end=max(word_start+0.01,float(word["end"]))
                    duration=max(1,round((word_end-word_start)*100))
                    parts.append(f"{{\\k{duration}}}{_safe_word(word['text'])}")
                    previous=word_end
                events.append(f"Dialogue: 0,{_ass_time(offset+start)},{_ass_time(offset+end)},Default,,0,0,0,,{' '.join(parts)}")
        offset += float(scene.duration)
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,64,&H00FFFFFF,&H0000D7FF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,4,1,2,90,90,220,1
Style: Title,Arial,78,&H00FFFFFF,&H0000D7FF,&H00101010,&H90000000,-1,0,0,0,100,100,1,0,3,2,2,8,100,100,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(header+"\n".join(events)+"\n",encoding="utf-8")
    return len(events)
