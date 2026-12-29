# GullyCast AI

**Every cricket match deserves a commentary box.**

Sarvam Year-End Hackathon 2026 · Open Initiative · Solo project by [Haveesh B A](https://github.com/haveesh2599)

At a college cricket match, the person keeping score often has to answer “How many do we need?” while watching the next delivery. GullyCast turns a short call from the scorer into a proposed result. After the scorer checks it, the app updates the chase and can read the situation aloud in Kannada, Hindi or English.

[Try the scoreboard](https://gullycast-ai.vercel.app/) · [Watch the 89-second demo](https://gullycast-ai-demo.vercel.app/) · [Replay the example chase](https://gullycast-ai.vercel.app/replay)

## One over, two wickets

Try a chase of 12 from six balls. Type **Haveesh six hodidane** and choose **Check**. The keypad highlights six. The score stays at 0/0 until you confirm.

| Confirmed call | Score | Overs | Match situation |
| --- | --- | --- | --- |
| Six | 6/0 | 0.1 | 6 needed from 5 |
| Wide | 7/0 | 0.1 | 5 needed from 5 |
| Four | 11/0 | 0.2 | 1 needed from 4 |
| Single | 12/0 | 0.3 | Target reached |

For faster scoring, turn on **Quick score**, type **wide**, **ನಾಲ್ಕು** (four) and **single** one at a time, and press **Score** after each. A single clear typed result goes straight onto the board. Recorded calls, longer phrases and keypad choices still require review.

Switch the commentary language at any time. Choose **Undo** to remove the most recent confirmed event. Try a conflicting call such as “four or six” to see how review works. Use **New chase** to change team names or the target.

## Share the over

Open **View replay** and choose **Copy link**. Spectators can play the over, step through each call, follow the runs graph or switch between English, Kannada and Hindi. Each replay is a snapshot. Make a fresh link to share later deliveries. The URL includes team names, target and scored outcomes, so use names you are happy to share. Microphone clips and transcripts are omitted.

The [captioned video](https://gullycast-ai-demo.vercel.app/demo.mp4) uses the app’s replay graphics and a simplified keypad to walk through a real run of the scoring engine. It demonstrates typed input. To try recording and spoken commentary when the public site shows text and keypad mode, follow the local voice setup below.

## Run locally

Use Python 3.10 or newer. The prototype was tested with Python 3.13.

```sh
git clone https://github.com/haveesh2599/GullyCast-AI.git
cd GullyCast-AI
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in PowerShell, `.venv\Scripts\activate.bat` in Windows Command Prompt, or `source .venv/bin/activate` in macOS or Linux.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [the scoreboard](http://127.0.0.1:5086). Manual scoring, typed calls and text commentary work without an API key. The latest chase is saved in this browser. Stop the server with Ctrl+C.

### Enable Sarvam voice

1. Create a key in [Sarvam Indus](https://indus.sarvam.ai/key-management).
2. Run `python app.py --voice` and enter the key at the hidden terminal prompt. An existing `SARVAM_API_KEY` environment variable also works. On Windows, `Start-GullyCast.cmd` launches this mode after you install the dependencies.
3. Reload the scoreboard. Choose **Record a call**, allow microphone access and say one result. Tap **Stop & check call** or wait for the eight-second limit. Check the transcript and confirm the suggested result or correct it with the keypad.
4. Choose a commentary language and press play to hear the current match situation.

The key stays in the server process. Recording sends the clip to Sarvam. Playback sends the commentary text to Sarvam. These requests use API credits. The application does not write recordings to disk. Avoid recording anyone without permission.

## How scoring works

| Stage | Implementation |
| --- | --- |
| Hear the call | [Saaras](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/rest-api) transcribes short clips using the speech-to-text REST API in code-mixed mode. |
| Review one outcome | A small multilingual vocabulary suggests an event. The scorer can override it. A typed call or the keypad works on a noisy ground. |
| Update the score | Python replays confirmed events to calculate runs, legal balls, wickets and the result. Undo removes the latest event and replays the rest. |
| Speak the situation | Score-based templates produce the text. [Bulbul](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/rest-api) reads it in the selected language. |

The app uses Flask, HTML, CSS and browser JavaScript. Voice requests go through Flask. Scoring stays deterministic. The voice model transcribes the call and the scorer decides whether to accept it.

## Scope and testing

Each chase lasts up to one over. A wide or no-ball adds one run without consuming a legal ball. A wicket counts as a legal ball with no runs. The chase ends on reaching the target, losing two wickets or facing six legal balls. Finishing one short of the target is a tie.

The prototype handles a single outcome per call. It does not track player identities, combined extras, byes, free hits or a full innings. Keep the Flask development server local. On Vercel the server reads `SARVAM_API_KEY` from the deployment environment. Use a dedicated key and monitor usage. Voice requests have a per-instance limit of 12 per client and 36 total per minute. These limits do not provide a hard spending cap across instances.

```sh
python -m unittest -v
```

Tests cover scoring, corrections, mixed-language vocabulary, replay validation, voice request limits and Sarvam request handling. The automated tests simulate Sarvam responses and consume no credits. Live microphone and speech quality still need on-device validation.

## Next steps

- Test calls at a cricket ground, including background noise and Kannada-English speech.
- Add multiple overs, strike rotation and individual player statistics.
- Evaluate Sarvam 105B for match summaries grounded in the confirmed ball log.
