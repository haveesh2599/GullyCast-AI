"""Replay the scorer's confirmed events. Transcription never writes the score."""
import re
import unicodedata

# Code, runs, legal ball, wicket, English, Kannada, Hindi
EVENTS = {
    "0": (0, 1, 0, "Dot ball.", "ರನ್ ಇಲ್ಲ.", "खाली गेंद।"),
    "1": (1, 1, 0, "One run.", "ಒಂದು ರನ್.", "एक रन।"),
    "2": (2, 1, 0, "They get two.", "ಎರಡು ರನ್.", "दो रन।"),
    "3": (3, 1, 0, "They run three!", "ಮೂರು ರನ್!", "तीन रन!"),
    "4": (4, 1, 0, "Four! That’s a boundary.", "ಚೆಂಡು ಬೌಂಡರಿ ದಾಟಿದೆ! ನಾಲ್ಕು ರನ್.", "चौका! गेंद सीमा रेखा के पार।"),
    "6": (6, 1, 0, "Six! Over the ropes!", "ಭರ್ಜರಿ ಸಿಕ್ಸರ್! ಆರು ರನ್.", "ज़बरदस्त छक्का!"),
    "W": (0, 1, 1, "Wicket! The pressure is on.", "ವಿಕೆಟ್ ಬಿದ್ದಿದೆ!", "विकेट गिरा!"),
    "Wd": (1, 0, 0, "Wide! An extra run. Bowl that one again.", "ವೈಡ್! ಒಂದು ಹೆಚ್ಚುವರಿ ರನ್. ಇನ್ನೊಂದು ಎಸೆತ.", "वाइड! एक अतिरिक्त रन और एक और गेंद।"),
    "Nb": (1, 0, 0, "No ball! A run added. The ball won’t count.", "ನೋ ಬಾಲ್! ಒಂದು ಹೆಚ್ಚುವರಿ ರನ್. ಇನ್ನೊಂದು ಎಸೆತ.", "नो बॉल! एक अतिरिक्त रन और एक और गेंद।"),
}
LANGS = {"en-IN": 3, "kn-IN": 4, "hi-IN": 5}
WORDS = {
    "0": "0 dot zero ಶೂನ್ಯ ಡಾಟ್ डॉट शून्य",
    "1": "1 single one ondu ಒಂದು ಒನ್ ಸಿಂಗಲ್ एक सिंगल",
    "2": "2 two double eradu ಎರಡು ಡಬಲ್ ಟೂ दो डबल",
    "3": "3 three mooru ಮೂರು ತ್ರೀ तीन",
    "4": "4 four boundary naalku ನಾಲ್ಕು ಫೋರ್ ಬೌಂಡರಿ चार चौका",
    "6": "6 six sixer aaru ಆರು ಸಿಕ್ಸ್ ಸಿಕ್ಸರ್ छह छः छक्का सिक्स",
    "W": "w out wicket ಔಟ್ ವಿಕೆಟ್ आउट विकेट",
    "Wd": "wd wide ವೈಡ್ वाइड",
    "Nb": "nb noball ನೋಬಾಲ್ नोबॉल",
}
LOOKUP = {w: code for code, words in WORDS.items() for w in words.split()}


def suggest(text):
    """Return one unambiguous proposal or ask for manual review."""
    text = unicodedata.normalize("NFC", text.lower())
    text = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else
                   " " if unicodedata.category(c)[0] in "PS" else c for c in text)
    text = " ".join(text.split())
    for phrase in ("no ball", "ನೋ ಬಾಲ್", "नो बॉल"):
        text = text.replace(phrase, "noball")
    words = text.split()
    if set(words) & {"not", "no", "isn't", "isn", "cancel", "undo", "ಇಲ್ಲ", "ಅಲ್ಲ", "नहीं"}:
        return None
    if any(w.isdecimal() and w not in LOOKUP for w in words):
        return None
    if "noball" in words and "W" in [LOOKUP.get(w) for w in words]:
        return None
    hits = {LOOKUP[w] for w in words if w in LOOKUP}
    return hits.pop() if len(hits) == 1 else None


def score(balls, target=12, language="en-IN"):
    if type(target) is not int or not 1 <= target <= 99:
        raise ValueError("Use a target between 1 and 99.")
    if not isinstance(balls, list) or not isinstance(language, str) or language not in LANGS:
        raise ValueError("Check the delivery list and language.")
    runs = legal = wickets = 0
    for code in balls:
        if not isinstance(code, str) or code not in EVENTS:
            raise ValueError("Unknown delivery.")
        if legal == 6 or wickets == 2 or runs >= target:
            raise ValueError("The chase has already ended.")
        r, b, w = EVENTS[code][:3]
        runs, legal, wickets = runs + r, legal + b, wickets + w
    need, left = max(0, target - runs), 6 - legal
    result = "playing"
    if need == 0:
        result = "won"
    elif left == 0 or wickets == 2:
        result = "tied" if need == 1 else "lost"
    en = f"{need} run{'s' if need != 1 else ''} needed from {left} ball{'s' if left != 1 else ''}."
    lines = {
        "playing": (en, f"ಗೆಲ್ಲಲು {left} ಎಸೆತಗಳಲ್ಲಿ {need} ರನ್ ಬೇಕು.", f"जीत के लिए {left} गेंदों में {need} रन चाहिए।"),
        "won": ("Target reached! The batting team wins.", "ಗುರಿ ತಲುಪಿದೆ! ಬ್ಯಾಟಿಂಗ್ ತಂಡಕ್ಕೆ ಜಯ.", "लक्ष्य पूरा! बल्लेबाज़ी करने वाली टीम जीत गई।"),
        "lost": ("The bowling team wins!", "ಬೌಲಿಂಗ್ ತಂಡಕ್ಕೆ ಜಯ!", "गेंदबाज़ी करने वाली टीम जीत गई!"),
        "tied": ("Scores level. It’s a tie!", "ಸ್ಕೋರ್ ಸಮ! ಪಂದ್ಯ ಟೈ.", "स्कोर बराबर! मैच टाई।"),
    }
    index = LANGS[language]
    prefix = EVENTS[balls[-1]][index] if balls else ("The chase is on.", "ಚೇಸ್ ಆರಂಭ.", "लक्ष्य का पीछा शुरू।")[index - 3]
    return dict(runs=runs, wickets=wickets, legal=legal, left=left, need=need,
                result=result, summary=lines[result][0],
                commentary=prefix + " " + lines[result][index - 3])
