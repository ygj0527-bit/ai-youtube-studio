#!/usr/bin/env python3
"""Actual MP4 API output test. Requires FFmpeg and ffprobe. Uses generated test JPEGs and tone, not human speech."""
import base64
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
import wave
import array

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

def image(color):
    return base64.b64encode(subprocess.check_output(["ffmpeg","-hide_banner","-loglevel","error",
        "-f","lavfi","-i",f"color=c={color}:s=640x360","-frames:v","1","-threads","1","-c:v","mjpeg","-f","image2pipe","-"])).decode()

def verify(path,timeline,duration):
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)]))
    streams={s["codec_type"]:s for s in probe["streams"]}
    assert streams["audio"]["codec_name"]=="aac"
    assert streams["video"]["codec_name"]=="h264"
    assert abs(float(probe["format"]["duration"])-duration)<.15
    pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-map","0:a:0","-f","s16le","-ac","1","-ar",str(server.SR),"-"])
    samples=array.array("h",pcm)
    if sys.byteorder!="little":samples.byteswap()
    q=timeline[1]
    a,b=[round((q[x]+v)*server.SR) for x,v in [("speechEnd",.25),("waitEnd",-.25)]]
    silent=max(abs(x) for x in samples[a:b])
    audible=max(abs(x) for x in samples[round(q["start"]*server.SR):round(q["speechEnd"]*server.SR)])
    assert audible>500, audible
    assert silent<100, silent
    return {"video":streams["video"]["codec_name"],"audio":streams["audio"]["codec_name"],
            "duration":float(probe["format"]["duration"]),"expected":duration,
            "question_signal_peak_pcm16":audible,"quiz_pause_middle_peak_pcm16":silent,
            "quiz_wait_seconds":q["waitEnd"]-q["speechEnd"]}

def main():
    assert shutil.which("ffmpeg") and shutil.which("ffprobe"),"Install FFmpeg and ffprobe"
    s=server.create_server(0,"fixture")
    th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
    url=f"http://127.0.0.1:{s.server_port}"
    def post(path,data):
        req=urllib.request.Request(url+path,data=json.dumps(data).encode(),
            headers={"Content-Type":"application/json","X-IssueKing":s.token})
        with urllib.request.urlopen(req,timeout=60) as r:return r.read()
    try:
        result=json.loads(post("/api/synthesize",{"scenes":[{"text":"첫 장면","quiz":False},
             {"text":"퀴즈 질문입니다","quiz":True},{"text":"정답입니다","quiz":False}],
             "target":5,"wait":3,"rate":.9}))
        colors=["0x392165","0xFF5949","0x146A76"]
        frames=[{"jpeg":image(c),"seconds":scene["end"]-scene["start"]} for c,scene in zip(colors,result["timeline"])]
        mp4=post("/api/render-mp4",{"frames":frames,"duration":result["duration"],"audio":result["audio"]})
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.mp4"
            path.write_bytes(mp4)
            print(json.dumps(verify(path,result["timeline"],result["duration"]),indent=2))
        print("PASS: actual MP4 API / H.264+AAC / non-silent signal and 3-second quiz wait")
    finally:
        s.shutdown();s.server_close();th.join()

if __name__=="__main__":main()
