#!/usr/bin/env python3
"""IssueKing local TTS server. No third-party Python dependencies."""
import argparse
import base64
import html
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import struct
import subprocess
import tempfile
import threading
import urllib.error
import urllib.request
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
SR = 24000
MAX_SECONDS = 180
MAX_CHARS = 1560
MAX_SCENES = 65
STATIC = {"/": ("IssueKing_Studio.html", "text/html; charset=utf-8"),
          "/IssueKing_Studio.html": ("IssueKing_Studio.html", "text/html; charset=utf-8"),
          "/studio-core.js": ("studio-core.js", "text/javascript; charset=utf-8")}


def wav_bytes(pcm):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", "not compressed"))
        w.writeframes(pcm)
    return b.getvalue()


def read_pcm(data):
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()) != (1, 2, SR, "NONE"):
                raise ValueError("음성 포맷이 24 kHz, mono, PCM16이 아닙니다.")
            pcm = w.readframes(w.getnframes())
            if not pcm or len(pcm) != w.getnframes() * 2 or not any(pcm):
                raise ValueError("음성 엔진이 비어 있거나 무음인 결과를 반환했습니다.")
            return pcm
    except (wave.Error, EOFError) as e:
        raise ValueError("음성 엔진이 올바른 WAV 파일을 반환하지 않았습니다.") from e


def validate(payload):
    if not isinstance(payload, dict):
        raise ValueError("요청 형식이 잘못되었습니다.")
    scenes = payload.get("scenes")
    if not isinstance(scenes, list) or not (1 <= len(scenes) <= MAX_SCENES):
        raise ValueError("장면은 1~65개여야 합니다.")
    cleaned = []
    for x in scenes:
        if not isinstance(x, dict) or not isinstance(x.get("text"), str) or not isinstance(x.get("quiz"), bool):
            raise ValueError("장면 데이터 형식이 잘못되었습니다.")
        s = x["text"].strip()
        if not s or len(s) > 160:
            raise ValueError("장면별 대본은 1~160자여야 합니다.")
        cleaned.append({"text": s, "quiz": x["quiz"]})
    if sum(len(x["text"]) for x in cleaned) > MAX_CHARS:
        raise ValueError("대본이 너무 깁니다.")
    def num(key, low, high):
        n = payload.get(key)
        if type(n) not in (int, float) or not math.isfinite(n) or not low <= n <= high:
            raise ValueError(f"{key}: {low}~{high} 범위를 확인하세요.")
        return float(n)
    return cleaned, num("target", 1, 120), num("wait", 0, 15), num("rate", .75, 1.15)


def assemble(scenes, pcms, target, wait):
    """All times measured in PCM samples; quiz silence begins at speech end."""
    if len(scenes) != len(pcms):
        raise ValueError("장면 수와 음성 수가 일치하지 않습니다.")
    gaps = [round(SR * (wait if x["quiz"] else .18)) for x in scenes]
    lengths = [len(x)//2 for x in pcms]
    total = sum(lengths) + sum(gaps)
    final = max(total, round(target * SR))
    if final > MAX_SECONDS * SR:
        raise ValueError("음성+대기 시간이 180초를 넘습니다. 대본 또는 대기 시간을 줄이세요.")
    padding = final - total
    # Distribute non-quiz slack; exact quiz interval is preserved.
    ordinary = [i for i,x in enumerate(scenes) if not x["quiz"]]
    trailing = 0
    if ordinary:
        each, rem = divmod(padding, len(ordinary))
        for j,i in enumerate(ordinary):
            gaps[i] += each + int(j < rem)
    else:
        trailing = padding
    out = bytearray()
    timeline = []
    pos = 0
    for i, (scene, pcm, n, g) in enumerate(zip(scenes, pcms, lengths, gaps)):
        start = pos
        speech_end = start + n
        wait_end = speech_end + (g if scene["quiz"] else 0)
        pos = speech_end + g + (trailing if i == len(scenes)-1 else 0)
        out.extend(pcm)
        out.extend(b"\0\0" * (pos - speech_end))
        timeline.append({"text": scene["text"], "quiz": scene["quiz"],
             "start": start/SR, "speechEnd": speech_end/SR, "waitEnd": wait_end/SR, "end": pos/SR})
    assert len(out) == final * 2
    return wav_bytes(out), timeline, final/SR


POWERSHELL = r'''
$TextFile = $env:IK_TTS_INPUT
$OutFile = $env:IK_TTS_OUTPUT
$Rate = $env:IK_TTS_RATE
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
$s = [System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
  $v = @($s.GetInstalledVoices() | Where-Object {
    $_.Enabled -and $_.VoiceInfo.Culture.Name -eq "ko-KR" -and
    $_.VoiceInfo.Gender -eq [System.Speech.Synthesis.VoiceGender]::Female
  })
  if ($v.Count -eq 0) { throw "No Korean female SAPI voice installed. Install Korean speech language/voice." }
  $s.SelectVoice($v[0].VoiceInfo.Name)
  $s.Rate = [int]$Rate
  $fmt = [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(
    24000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono)
  $s.SetOutputToWaveFile($OutFile,$fmt)
  $s.Speak([IO.File]::ReadAllText($TextFile,[Text.Encoding]::UTF8))
} finally { $s.Dispose() }
'''


def run(args, **kw):
    try:
        return subprocess.run(args, check=True, capture_output=True, timeout=45, **kw)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        # No sensitive keys or user script data in logs.
        detail = getattr(e, "stderr", b"") or b""
        if isinstance(detail, bytes):
            detail = detail.decode("utf-8", "replace")
        if "No Korean female SAPI" in detail:
            raise ValueError("Windows 한국어 여성 음성(SAPI)을 설치해 주세요.") from e
        raise ValueError("로컬 음성 엔진 실행에 실패했습니다. 음성 설치와 실행 안내를 확인하세요.") from e


def native_wav(text, rate):
    system = platform.system()
    with tempfile.TemporaryDirectory(prefix="ik-tts-") as tmp:
        root = Path(tmp)
        dest = root / "out.wav"
        file = root / "text.txt"
        file.write_text(text, encoding="utf-8")
        if system == "Darwin":
            voice = os.environ.get("IK_MAC_VOICE", "Yuna")
            # Verify requested voice exists. Never silently fall back to another language.
            listing = run(["say", "-v", "?"]).stdout.decode("utf-8", "replace")
            if not any(re.match(r"^"+re.escape(voice)+r"\s+ko[_-]KR\b", line) for line in listing.splitlines()):
                raise ValueError("macOS 한국어 Yuna 음성을 설치하거나 IK_MAC_VOICE를 확인하세요.")
            aiff = root / "out.aiff"
            run(["say", "-v", voice, "-r", str(round(165*rate)), "-o", str(aiff), "-f", str(file)])
            run(["afconvert", "-f", "WAVE", "-d", "LEI16@24000", "-c", "1", str(aiff), str(dest)])
        elif system == "Windows":
            # Pass user text via file, not interpolated into a PowerShell command.
            env = dict(os.environ, IK_TTS_INPUT=str(file), IK_TTS_OUTPUT=str(dest),
                       IK_TTS_RATE=str(round((rate-1)*10)))
            run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", POWERSHELL], env=env)
        else:
            raise ValueError("이 OS는 기본 음성 엔진이 없습니다. 호환되는 로컬 명령 엔진을 설정하거나 Windows/macOS에서 실행하세요.")
        return dest.read_bytes()


def custom_wav(text, rate):
    """Optional local engine wrapper: no shell; wrapper writes 24 kHz mono PCM WAV."""
    exe = os.environ.get("IK_LOCAL_TTS")
    if not exe:
        raise ValueError("IK_LOCAL_TTS를 설정하세요.")
    with tempfile.TemporaryDirectory(prefix="ik-custom-") as tmp:
        path = Path(tmp)
        inp, out = path/"text.txt", path/"audio.wav"
        inp.write_text(text, encoding="utf-8")
        run([exe, str(inp), str(out), str(rate)])
        if not out.is_file():
            raise ValueError("로컬 래퍼가 WAV 파일을 생성하지 않았습니다.")
        return out.read_bytes()


def azure_wav(text, rate):
    """Optional official REST integration; disabled unless explicitly launched."""
    key, region = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION", "")
    if not key or not re.fullmatch(r"[a-z0-9]{2,30}", region):
        raise ValueError("Azure 키와 리전 환경변수를 확인하세요.")
    ssml = ('<speak version="1.0" xml:lang="ko-KR" xmlns="http://www.w3.org/2001/10/synthesis">'
            '<voice name="ko-KR-SunHiNeural"><prosody rate="%+d%%">%s</prosody></voice></speak>'
            % (round((rate-1)*100), html.escape(text)))
    request = urllib.request.Request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml.encode("utf-8"), method="POST", headers={
        "Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm", "User-Agent": "IssueKingStudio"})
    try:
        with urllib.request.urlopen(request, timeout=35) as r:
            return r.read(20*1024*1024)
    except (urllib.error.URLError, TimeoutError) as e:
        raise ValueError("Azure 요청 실패. 리전, 키, F0 할당량과 네트워크를 확인하세요.") from e


def fixture_wav(text, rate):
    """TEST ONLY: deterministic non-speech waveform, never marketed as TTS."""
    n = round(SR * min(1.6, max(.35, len(text)*.035)) / rate)
    pcm = bytearray()
    for i in range(n):
        envelope = min(1, i/240, (n-i)/240)
        pcm.extend(struct.pack("<h", int(1800*envelope*math.sin(2*math.pi*440*i/SR))))
    return wav_bytes(pcm)


def synthesize(payload, fn):
    scenes, target, wait, rate = validate(payload)
    data = {}
    pcms = []
    for scene in scenes:
        s = scene["text"]
        if s not in data:
            data[s] = read_pcm(fn(s, rate))
        pcms.append(data[s])
    wav, timeline, duration = assemble(scenes, pcms, target, wait)
    return {"audio": base64.b64encode(wav).decode("ascii"), "timeline": timeline,
            "duration": duration, "extended": duration > target + .001}


def render_mp4(payload):
    """Optional deterministic static-scene MP4; no third-party service."""
    if not isinstance(payload, dict):
        raise ValueError("MP4 요청 형식 오류")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("FFmpeg와 ffprobe를 설치하고 PATH에 추가하세요.")
    frames, duration, encoded = payload.get("frames"), payload.get("duration"), payload.get("audio")
    if type(duration) not in (int,float) or not math.isfinite(duration) or not .5 <= duration <= MAX_SECONDS:
        raise ValueError("MP4 길이 범위 오류")
    if not isinstance(frames,list) or not 1 <= len(frames) <= 250 or not isinstance(encoded,str):
        raise ValueError("MP4 프레임/음성 데이터 오류")
    try:
        wav=base64.b64decode(encoded,validate=True)
        pcm=read_pcm(wav)
    except (ValueError, TypeError) as e:
        raise ValueError("MP4용 WAV가 올바르지 않습니다.") from e
    if abs(len(pcm)/(2*SR)-duration)>.01:
        raise ValueError("음성과 영상 길이가 일치하지 않습니다.")
    with tempfile.TemporaryDirectory(prefix="ik-mp4-") as tmp:
        path=Path(tmp)
        (path/"voice.wav").write_bytes(wav)
        concat=["ffconcat version 1.0"]
        total=0.
        for i,f in enumerate(frames):
            if not isinstance(f,dict) or not isinstance(f.get("jpeg"),str):
                raise ValueError("JPEG 프레임 데이터 오류")
            d=f.get("seconds")
            if type(d) not in (int,float) or not math.isfinite(d) or not 0<d<=MAX_SECONDS:
                raise ValueError("프레임 시간 오류")
            try: img=base64.b64decode(f["jpeg"],validate=True)
            except ValueError as e:raise ValueError("JPEG 인코딩 오류") from e
            if not 32<=len(img)<=500000 or not img.startswith(b"\xff\xd8") or not img.endswith(b"\xff\xd9"):
                raise ValueError("JPEG 프레임 크기 또는 형식 오류")
            name=f"f{i:03}.jpg";(path/name).write_bytes(img)
            concat.extend([f"file '{name}'",f"duration {d:.9f}"])
            total+=d
        if abs(total-duration)>.01:raise ValueError("프레임 총 시간과 음성 길이가 불일치합니다.")
        concat.append(f"file '{name}'")
        (path/"frames.txt").write_text("\n".join(concat)+"\n",encoding="ascii")
        # Only exact generated internal paths; fixed FFmpeg arguments; no shell.
        try:
            command=["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y",
                "-f","concat","-safe","1","-i","frames.txt","-i","voice.wav",
                "-map","0:v:0","-map","1:a:0","-vf","fps=24,format=yuv420p",
                "-c:v","libx264","-threads","2","-preset","fast","-crf","21",
                "-c:a","aac","-b:a","128k","-t",f"{duration:.6f}",
                "-movflags","+faststart","out.mp4"]
            subprocess.run(command,cwd=path,check=True,capture_output=True,timeout=180)
            result=subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_type",
                "-of","json","out.mp4"],cwd=path,check=True,capture_output=True,timeout=15)
            tracks={x["codec_type"] for x in json.loads(result.stdout)["streams"]}
            if not {"audio","video"}<=tracks:raise ValueError("MP4 오디오 또는 영상 트랙이 없습니다.")
            return (path/"out.mp4").read_bytes()
        except (subprocess.SubprocessError,FileNotFoundError,KeyError) as e:
            raise ValueError("FFmpeg MP4 인코딩 실패. H.264/AAC 지원을 확인하세요.") from e


class Handler(BaseHTTPRequestHandler):
    server_version = "IssueKingLocal/2.0"
    def trusted(self):
        host = f"127.0.0.1:{self.server.server_port}"
        origin = self.headers.get("Origin")
        return self.headers.get("Host") == host and (not origin or origin == "http://"+host)
    def write(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass
    def js(self, status, obj):
        self.write(status, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")
    def do_GET(self):
        if not self.trusted():
            return self.js(403, {"error":"로컬 주소로 실행하세요."})
        if self.path == "/api/status":
            return self.js(200, {"engine":self.server.engine, "token":self.server.token,
                                 "available":self.server.available, "label":self.server.label, "ffmpeg":bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))})
        if self.path in STATIC:
            filename, ctype = STATIC[self.path]
            return self.write(200, (ROOT/filename).read_bytes(), ctype)
        return self.js(404, {"error":"경로를 찾을 수 없습니다."})
    def do_POST(self):
        if not self.trusted() or self.headers.get("X-IssueKing") != self.server.token:
            return self.js(403, {"error":"로컬 요청만 허용됩니다."})
        if self.path not in ("/api/synthesize","/api/render-mp4"):
            return self.js(404, {"error":"경로를 찾을 수 없습니다."})
        if self.path == "/api/synthesize" and not self.server.available:
            return self.js(503, {"error":self.server.label})
        if self.headers.get("Content-Type","").split(";")[0] != "application/json":
            return self.js(415, {"error":"JSON 요청만 지원합니다."})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 1 <= n <= (50*1024*1024 if self.path=="/api/render-mp4" else 40000):
                raise ValueError("요청 크기가 잘못되었습니다.")
            payload = json.loads(self.rfile.read(n))
        except (ValueError, UnicodeError):
            return self.js(400, {"error":"요청 데이터가 올바르지 않습니다."})
        if not self.server.lock.acquire(blocking=False):
            return self.js(409, {"error":"음성을 만드는 중입니다. 잠시 후 다시 시도하세요."})
        try:
            if self.path=="/api/render-mp4":
                return self.write(200,render_mp4(payload),"video/mp4")
            result = synthesize(payload, self.server.fn)
            result["engine"] = self.server.engine
            return self.js(200, result)
        except ValueError as e:
            return self.js(422, {"error":str(e)})
        except Exception:
            return self.js(500, {"error":"음성 생성 실패. 실행 환경을 확인하세요."})
        finally:
            self.server.lock.release()
    def log_message(self, fmt, *args):
        # Do not log script contents or credentials.
        print(fmt % args, flush=True)


def create_server(port, engine):
    s = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    s.engine, s.token, s.lock = engine, secrets.token_urlsafe(32), threading.Lock()
    if engine == "native":
        s.fn = native_wav
        s.available = platform.system() in ("Darwin", "Windows")
        s.label = ("로컬 한국어 여성 음성 · 설치 필요 시 OS 설정 확인" if s.available else
                   "현재 OS에서 기본 엔진을 지원하지 않습니다. Windows/macOS 또는 custom 엔진 필요")
    elif engine == "custom":
        s.fn, s.available = custom_wav, bool(os.environ.get("IK_LOCAL_TTS"))
        s.label = "사용자 지정 로컬 음성 엔진"
    elif engine == "azure":
        s.fn, s.available = azure_wav, bool(os.environ.get("AZURE_SPEECH_KEY") and os.environ.get("AZURE_SPEECH_REGION"))
        s.label = "Azure SunHiNeural · 대본 외부 전송 / 사용량 과금 가능"
    elif engine == "fixture":
        s.fn, s.available, s.label = fixture_wav, True, "테스트 전용 신호음 (실제 음성 아님)"
    else:
        raise ValueError("Unknown engine")
    return s


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--engine", choices=("native","custom","azure"), default="native")
    p.add_argument("--allow-azure", action="store_true", help="Explicit user opt-in; service may charge.")
    p.add_argument("--test-fixture", action="store_true", help="Test-only signal, not speech.")
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args()
    if a.engine == "azure" and not a.allow_azure:
        p.error("Azure는 사용자가 요금과 대본 외부 전송을 승인한 경우에만 --allow-azure로 실행하세요.")
    if a.test_fixture and a.engine != "native":
        p.error("--test-fixture는 다른 엔진과 함께 사용하지 않습니다.")
    s = create_server(a.port, "fixture" if a.test_fixture else a.engine)
    url = f"http://127.0.0.1:{s.server_port}/"
    print(f"IssueKing Studio: {url}\n{s.label}\nCtrl+C로 종료", flush=True)
    if not a.no_browser:
        threading.Timer(.4, lambda:webbrowser.open(url)).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()

if __name__ == "__main__":
    main()
