import base64
import io
import json
import os
import sys
import threading
import urllib.error
import urllib.request
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server

SCENES=[{"text":"안녕하세요","quiz":False},{"text":"정답은 무엇일까요?","quiz":True},{"text":"정답입니다","quiz":False}]
def payload(target=6,wait=3,rate=.9):
    return {"scenes":SCENES,"target":target,"wait":wait,"rate":rate}
class Timeline(unittest.TestCase):
    def test_exact_audio_and_quiz_gap(self):
        r=server.synthesize(payload(),server.fixture_wav)
        raw=base64.b64decode(r["audio"])
        with wave.open(io.BytesIO(raw),"rb") as w:
            self.assertEqual(w.getframerate(), server.SR)
            self.assertEqual(w.getnframes()/server.SR,r["duration"])
            pcm=w.readframes(w.getnframes())
        q=r["timeline"][1]
        a,b=[round(q[x]*server.SR)*2 for x in ["speechEnd","waitEnd"]]
        self.assertEqual(b-a,3*server.SR*2)
        self.assertFalse(any(pcm[a:b]))
        self.assertTrue(any(pcm[round(q["start"]*server.SR)*2:a]))
        self.assertEqual(q["end"],r["timeline"][2]["start"])
        self.assertTrue(any(pcm[b:b+1000]))
    def test_extension(self):
        r=server.synthesize(payload(target=1,wait=5),server.fixture_wav)
        self.assertTrue(r["extended"]);self.assertGreater(r["duration"],5)
    def test_target_padding(self):
        r=server.synthesize(payload(target=15),server.fixture_wav)
        self.assertEqual(r["duration"],15)
        self.assertFalse(r["extended"])
    def test_zero_wait(self):
        r=server.synthesize(payload(wait=0),server.fixture_wav)
        q=r["timeline"][1];self.assertEqual(q["waitEnd"],q["speechEnd"])
    def test_all_quiz_pad(self):
        q={"text":"질문","quiz":True}
        r=server.synthesize({"scenes":[q],"target":10,"wait":2,"rate":1},server.fixture_wav)
        self.assertEqual(r["duration"],10)
        self.assertAlmostEqual(r["timeline"][0]["waitEnd"]-r["timeline"][0]["speechEnd"],2)
    def test_no_audio_no_success(self):
        for bad in [b"",server.wav_bytes(b"\0\0"*100)]:
            with self.subTest(bad=bad[:4]):
                with self.assertRaises(ValueError):server.synthesize(payload(),lambda t,r:bad)
    def test_validation(self):
        for args in [payload(wait=-1),payload(wait=16),payload(rate=float("nan")),payload(target=0),{"scenes":[]}]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):server.validate(args)
    def test_duplicate_speech_cached(self):
        calls=[]
        q={"text":"반복","quiz":False}
        server.synthesize({"scenes":[q,q],"target":3,"wait":0,"rate":1},
                          lambda text,rate:(calls.append(text) or server.fixture_wav(text,rate)))
        self.assertEqual(calls,["반복"])
    def test_duration_limit(self):
        r=payload(wait=15);r["scenes"]=[{"text":str(i),"quiz":True} for i in range(15)]
        with self.assertRaises(ValueError):server.synthesize(r,server.fixture_wav)
    def test_azure_escaped_and_key_not_in_body(self):
        class R:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return b"fixture"
        with patch.dict(os.environ,{"AZURE_SPEECH_KEY":"FAKE_TEST_KEY","AZURE_SPEECH_REGION":"koreacentral"}):
            with patch("server.urllib.request.urlopen", return_value=R()) as f:
                self.assertEqual(server.azure_wav("A&B <비교>",.9),b"fixture")
                req=f.call_args.args[0]
                self.assertIn(b"A&amp;B &lt;",req.data)
                self.assertNotIn(b"FAKE_TEST_KEY",req.data)
                self.assertIn(b"ko-KR-SunHiNeural",req.data);self.assertIn(b"-10%",req.data)
                self.assertTrue(req.full_url.startswith("https://koreacentral."))
class API(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=server.create_server(0,"fixture");cls.u=f"http://127.0.0.1:{cls.s.server_port}"
        cls.th=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.th.start()
    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown();cls.s.server_close();cls.th.join()
    def call(self,path,p=None,headers=None):
        h=headers or {}
        req=urllib.request.Request(self.u+path,data=json.dumps(p).encode() if p is not None else None,headers=h)
        try:
            with urllib.request.urlopen(req,timeout=8) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    def test_static(self):
        self.assertIn(b"studio-core.js",self.call("/")[1])
        self.assertEqual(self.call("/studio-core.js")[0],200)
        self.assertEqual(self.call("/server.py")[0],404)
    def test_status_and_synthesis(self):
        code,data=self.call("/api/status");s=json.loads(data)
        self.assertEqual(code,200);self.assertEqual(s["engine"],"fixture")
        code,data=self.call("/api/synthesize",payload(),{"Content-Type":"application/json","X-IssueKing":s["token"]})
        self.assertEqual(code,200);r=json.loads(data);self.assertEqual(r["engine"],"fixture")
        self.assertTrue(base64.b64decode(r["audio"]).startswith(b"RIFF"))
    def test_origin_and_token(self):
        self.assertEqual(self.call("/api/status",headers={"Origin":"https://other.invalid"})[0],403)
        self.assertEqual(self.call("/api/synthesize",payload(),{"Content-Type":"application/json"})[0],403)
        self.assertEqual(self.call("/api/synthesize",payload(),{"Origin":"https://other.invalid","Content-Type":"application/json","X-IssueKing":self.s.token})[0],403)
    def test_malformed_request(self):
        self.assertEqual(self.call("/api/synthesize",payload(wait=99),{"Content-Type":"application/json","X-IssueKing":self.s.token})[0],422)

if __name__=="__main__":unittest.main(verbosity=2)
