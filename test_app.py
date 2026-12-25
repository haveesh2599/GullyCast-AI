import base64
import io
import os
import unittest
from unittest.mock import patch

from app import app
from scoring import score, suggest


class Cricket(unittest.TestCase):
    def test_extra_does_not_consume_ball(self):
        s = score(["6", "Wd", "Nb", "2"])
        self.assertEqual((s["runs"], s["left"], s["need"]), (10, 4, 2))

    def test_last_ball_win(self):
        self.assertEqual(score(["1","0","1","0","4","6"])["result"], "won")

    def test_tie(self):
        self.assertEqual(score(["1","0","0","0","4","6"])["result"], "tied")

    def test_two_wickets_end_chase(self):
        self.assertEqual(score(["W", "W"])["result"], "lost")

    def test_extra_can_win(self):
        self.assertEqual(score(["Wd"], 1)["result"], "won")

    def test_cannot_score_after_completion(self):
        for events in [["W","W","0"], ["6","6","Wd"], ["0"]*7]:
            with self.assertRaises(ValueError):
                score(events)

    def test_undo_by_replay(self):
        history = ["6","W","Wd"]
        self.assertEqual(score(history[:-1])["runs"], 6)
        self.assertEqual(score(history[:-1])["wickets"], 1)

    def test_mixed_and_native_calls(self):
        for call, expected in [("Haveesh six hodidane!", "6"), ("ನಾಲ್ಕು ರನ್", "4"),
                               ("छक्का!", "6"), ("ಆರು", "6"), ("ನೋ ಬಾಲ್", "Nb"),
                               ("ವೈಡ್", "Wd"), ("no-ball", "Nb"), ("२", "2")]:
            self.assertEqual(suggest(call), expected, call)

    def test_ambiguous(self):
        for text in ["no ball four", "four or six", "not out", "no run", "twelve needed", "wide 2"]:
            self.assertIsNone(suggest(text), text)

    def test_bad_states(self):
        for events in [["5"], [1], [None], ["4", {}], "6"]:
            with self.assertRaises(ValueError):
                score(events)
        for target in (True, -1, 0, 100, "6"):
            with self.assertRaises(ValueError):
                score([], target)


class API(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.headers = {"X-GullyCast": "scorer"}
        self.state = dict(balls=["6","Wd"], target=12, language="kn-IN")

    def post(self, route, **kwargs):
        return self.client.post("/api/" + route, headers=self.headers, **kwargs)

    def test_no_implicit_change(self):
        self.assertEqual(self.post("suggest", json={"text":"six"}).json, {"event":"6"})
        self.assertEqual(self.post("score", json=self.state).json["runs"], 7)

    def test_demo_chase(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"One-over chase", page.data)
        self.assertEqual(page.data.count(b"data-code="), 9)
        game = dict(balls=[], target=12, language="en-IN")
        for text, runs, left in [
            ("Haveesh six hodidane", 6, 5), ("wide", 7, 5),
            ("ನಾಲ್ಕು", 11, 4), ("single", 12, 3)
        ]:
            choice = self.post("suggest", json={"text": text}).json["event"]
            game["balls"].append(choice)
            current = self.post("score", json=game).json
            self.assertEqual((current["runs"], current["left"]), (runs, left))
        self.assertEqual(current["result"], "won")
        game["balls"].pop()
        self.assertEqual(self.post("score", json=game).json["need"], 1)

    def test_reject_untrusted_post(self):
        self.assertEqual(self.client.post("/api/speak", json=self.state).status_code, 403)

    @patch.dict(os.environ, {"SARVAM_API_KEY": ""})
    @patch("app.requests.post")
    def test_keyless(self, request):
        self.assertEqual(self.post("speak", json=self.state).status_code, 400)
        self.assertEqual(self.post("score", json=self.state).status_code, 200)
        request.assert_not_called()

    @patch.dict(os.environ, {"SARVAM_API_KEY": "test-only"})
    @patch("app.requests.post")
    def test_transcribe(self, request):
        request.return_value.json.return_value = {"transcript":"ಸಿಕ್ಸರ್"}
        response = self.post("transcribe", data={"file":(io.BytesIO(b"clip"), "a.webm","audio/webm")})
        self.assertEqual(response.json["event"], "6")
        self.assertEqual(request.call_args.args[0], "https://api.sarvam.ai/speech-to-text")
        self.assertEqual(request.call_args.kwargs["data"]["mode"], "codemix")

    @patch.dict(os.environ, {"SARVAM_API_KEY": "test-only"})
    @patch("app.requests.post")
    def test_speak(self, request):
        request.return_value.json.return_value = {"audios":[base64.b64encode(b"RIFFsample").decode()]}
        for language, fragment in [("kn-IN","ವೈಡ್"), ("hi-IN","वाइड"), ("en-IN","Wide")]:
            res = self.post("speak", json={**self.state, "language":language, "text":"untrusted"})
            self.assertEqual(res.data, b"RIFFsample")
            self.assertEqual(request.call_args.args[0], "https://api.sarvam.ai/text-to-speech")
            payload = request.call_args.kwargs["json"]
            self.assertIn(fragment, payload["text"])
            self.assertNotIn("untrusted", payload["text"])
            self.assertEqual(payload["language_code"], language)

    @patch.dict(os.environ, {"SARVAM_API_KEY": "test-only"})
    @patch("app.requests.post")
    def test_error_is_private(self, request):
        request.return_value.status_code = 403
        res = self.post("speak", json=self.state)
        self.assertEqual(res.status_code, 400)
        self.assertNotIn(b"test-only", res.data)
        self.assertNotIn(b"test-only", self.client.get("/").data)


if __name__ == "__main__":
    unittest.main()
