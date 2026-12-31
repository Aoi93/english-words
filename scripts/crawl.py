"""Build words.json from the Academic Word List (Coxhead) headwords.
IPA, English definition, example, audio: dictionaryapi.dev (Wiktionary-based).
Vietnamese meaning: MyMemory machine translation (may be imprecise)."""
import json, re, subprocess, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor

def get(url):
    for _ in range(3):
        r = subprocess.run(["curl", "-s", "-m", "20", "-A", "english-words/1.0", url], capture_output=True, text=True)
        try:
            return json.loads(r.stdout)
        except Exception:
            time.sleep(1.5)
    return None

# headwords from sublists 3-10
heads, sub = [], 0
for line in open("scripts/AWL.txt", encoding="utf-8"):
    m = re.match(r"Sublist (\d+)", line)
    if m: sub = int(m.group(1)); continue
    if line.strip() and not line[0].isspace() and sub >= 3:
        heads.append(line.strip())

old = json.load(open("words.json", encoding="utf-8"))
have = {w["word"] for w in old}
def build(w):
    d = get("https://api.dictionaryapi.dev/api/v2/entries/en/" + urllib.parse.quote(w))
    if not d or not isinstance(d, list): return None
    e = d[0]
    ipa = e.get("phonetic") or next((p["text"] for p in e.get("phonetics", []) if p.get("text")), "")
    audio = next((p["audio"] for p in e.get("phonetics", []) if p.get("audio") and "-us" in p["audio"]), "") \
         or next((p["audio"] for p in e.get("phonetics", []) if p.get("audio")), "")
    defn = example = pos = ""
    for mng in e.get("meanings", []):
        for df in mng.get("definitions", []):
            if not defn: defn, pos = df["definition"], mng.get("partOfSpeech", "")
            if df.get("example") and not example: example = df["example"]
    t = get("https://api.mymemory.translated.net/get?q=%s&langpair=en|vi" % urllib.parse.quote(w))
    vi = ((t or {}).get("responseData") or {}).get("translatedText", "")
    if not ipa or not defn or not vi or "MYMEMORY" in vi.upper(): return None
    return {"word": w, "ipa": ipa, "pos": pos, "meaning": vi.lower(), "definition": defn,
            "example": example or defn, "audio": audio}

todo = [w for w in heads if w not in have]
with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(build, todo))
out = list(old) + [r for r in res if r]
json.dump(out, open("words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total", len(out), "added", len(out) - len(old), "of", len(todo))
