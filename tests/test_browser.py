#!/usr/bin/env python3
"""Real browser E2E (run on a machine with Playwright Chromium and FFmpeg).
No network/cloud TTS; fixture tone only. Tests both export buttons via downloads."""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
from playwright.sync_api import sync_playwright, expect

def check_tracks(path):
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
    tracks={x["codec_type"] for x in data["streams"]}
    assert {"video","audio"}<=tracks, tracks
    pcm=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-map","0:a:0","-ar","24000","-ac","1","-f","s16le","-"])
    import array
    a=array.array("h",pcm)
    if sys.byteorder!="little":a.byteswap()
    assert max(map(abs,a))>100, "Audio track is silent"

def main():
    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        raise SystemExit("Install FFmpeg/ffprobe first")
    s=server.create_server(0,"fixture")
    th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
    try:
        with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
            browser=pw.chromium.launch(headless=True,args=["--no-sandbox"])
            page=browser.new_page(accept_downloads=True,viewport={"width":1280,"height":900})
            errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{s.server_port}/")
            expect(page.locator("#ttsStatus")).to_contain_text("테스트 전용",timeout=10000)
            page.locator("#topic").fill("품질관리 퀴즈")
            page.locator("#script").fill("[퀴즈] 불량률이란?\n[정답] 불량품의 비율입니다.")
            page.locator("#duration").select_option("15")
            page.locator("#quizWait").fill("3")
            page.locator("#generateBtn").click()
            expect(page.locator("#ttsStatus")).to_contain_text("실제 내레이션 아님",timeout=20000)
            page.locator("details summary").click()
            with page.expect_download() as d:
                page.locator("#srtBtn").click()
            srt=Path(tmp)/"out.srt";d.value.save_as(srt)
            assert "불량률이란?" in srt.read_text(encoding="utf-8") and "[퀴즈]" not in srt.read_text(encoding="utf-8")
            with page.expect_download(timeout=180000) as d:
                page.locator("#fastMp4").click()
            path=Path(tmp)/"static.mp4";d.value.save_as(path);check_tracks(path)
            with page.expect_download(timeout=90000) as d:
                page.locator("#exportBtn").click()
            path=Path(tmp)/d.value.suggested_filename;d.value.save_as(path);check_tracks(path)
            # No attached file => cannot silently export in manual mode.
            page.locator("#audioMode").select_option("manual")
            page.locator("#generateBtn").click()
            expect(page.locator("#ttsStatus")).to_contain_text("음성 파일을 선택",timeout=10000)
            assert not errors,errors
            browser.close()
            print("PASS: UI generation, SRT, fast MP4, animated output with non-silent audio, manual fail-closed")
    finally:
        s.shutdown();s.server_close();th.join()
if __name__=="__main__":main()
