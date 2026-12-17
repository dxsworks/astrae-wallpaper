"""Download every character illustration (SUD) Spine set listed by the Astrae viewer into sources/<label>/.

    python tools/fetch_sud.py        -> sources/CHxxxxx_SUD/{skeleton.atlas, skeleton.skel, *.png}, sources/sud_list.json
"""
import json
import os
import re
import urllib.request

BASE = "https://astrae-studio.pages.dev/viewer/"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "sources")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    man = json.loads(get(BASE + "manifest.json"))
    names = {}
    try:
        db = json.loads(get(BASE + "character_database.json"))
        names = {c["id"]: c.get("names", {}).get("kr") or c.get("name") for c in db["characters"]}
    except Exception:
        pass
    out = []
    for it in man["spine"]:
        if not it["label"].endswith("_SUD"):
            continue
        d = os.path.join(SRC, it["label"])
        os.makedirs(d, exist_ok=True)
        base = BASE + os.path.dirname(it["skeleton"]) + "/"
        files = ["skeleton.atlas", "skeleton.skel"]
        for f in files:
            p = os.path.join(d, f)
            if not os.path.exists(p):
                open(p, "wb").write(get(base + f))
        atlas = open(os.path.join(d, "skeleton.atlas"), encoding="utf-8").read()
        for png in re.findall(r"^(\S+\.png)\s*$", atlas, re.M):
            p = os.path.join(d, png)
            if not os.path.exists(p):
                open(p, "wb").write(get(base + png))
        out.append({"label": it["label"], "char": it["character"], "name": names.get(it["character"]),
                    "version": it.get("version")})
    json.dump(out, open(os.path.join(SRC, "sud_list.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(out), "sets:", " ".join(o["label"] for o in out))


if __name__ == "__main__":
    main()
