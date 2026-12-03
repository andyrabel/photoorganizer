"""Portrait filter: which photos look like formal, posed portraits (studio, school, graduation, wedding party...).

Two signals that are already in the library, so nothing needs scanning:
  * faces: one to a few people, with faces big enough that the people are the subject of the picture
  * CLIP: the picture looks more like the PORTRAIT descriptions than the SNAPSHOT ones
Without the CLIP model files only the face test is used, with stricter sizes (close-ups of one or two people).
"""
import threading

import numpy as np

from library import db, state

# Face sizes are the face box's larger side as a fraction of the picture's width or height.
MIN_FACE = 0.035      # smaller faces are people in the background: not counted
MAX_FACES = 8         # a posed family or wedding-party portrait, but not a crowd
MIN_LARGEST = 0.07    # the biggest face must be at least this big ...
MIN_LARGEST_ONE = 0.10  # ... or this big when there is only one person (a lone person far away is not a portrait)
# face-only mode (no CLIP): close-ups of one or two people
NOCLIP_MAX_FACES = 2
NOCLIP_MIN_LARGEST = 0.18

SCALE = 100.0         # CLIP's logit scale
MIN_PROB = 0.93       # share of the PORTRAIT descriptions in the softmax over all descriptions (checked by eye on a real library)

PORTRAIT = [
    "a professional studio portrait photo", "a formal portrait of a person against a plain backdrop",
    "a school picture day portrait", "a formal headshot", "a graduation portrait in cap and gown",
    "a posed wedding portrait", "a formal family portrait", "a posed portrait of a couple",
    "an old studio portrait photograph", "a vintage formal portrait of a family", "a yearbook photo",
    "a professional photo shoot portrait", "a passport photo",
]
SNAPSHOT = [
    "a candid snapshot of people", "a selfie taken with a phone", "people at a party", "children playing",
    "a casual photo of a person at home", "a photo of people eating at a table", "a vacation snapshot",
    "a group of people outdoors", "a blurry photo of a person", "a person doing an activity",
    "a photo of people at a sports game", "a screenshot of a video call", "a photo of a baby at home",
    "a candid photo at a wedding reception", "a couple dancing at a wedding", "a wedding ceremony in progress",
    "people talking to each other", "a tourist posing in front of a landmark",
]

_text = {"key": None, "mat": None, "n": 0}
_cache = {"key": None, "ids": None}
_lock = threading.Lock()


def _prompt_matrix(eng):
    if _text["key"] != id(eng):
        embs = [eng.embed_text(p) for p in PORTRAIT + SNAPSHOT]
        _text.update(key=id(eng), mat=np.stack(embs), n=len(PORTRAIT))
    return _text["mat"], _text["n"]


def _face_ok(rows, use_clip):
    """media ids whose faces fit a portrait: {id: (faces counted, largest face)}."""
    per = {}
    for r in rows:
        s = max(r["w"], r["h"])
        if s < MIN_FACE:
            continue
        n, big = per.get(r["media_id"], (0, 0.0))
        per[r["media_id"]] = (n + 1, max(big, s))
    ok = {}
    for mid, (n, big) in per.items():
        if use_clip:
            good = n <= MAX_FACES and big >= (MIN_LARGEST_ONE if n == 1 else MIN_LARGEST)
        else:
            good = n <= NOCLIP_MAX_FACES and big >= NOCLIP_MIN_LARGEST
        if good:
            ok[mid] = (n, big)
    return ok


def scores():
    """{media_id: portrait probability} for every photo that passes the face test and the picture test.
    Cached until faces or CLIP embeddings change. In face-only mode the probability is None."""
    import semantic
    use_clip = semantic.available()
    key = (state.faces_version, state.clip_version, use_clip)
    with _lock:
        if _cache["key"] == key:
            return _cache["ids"], use_clip
        rows = db().execute("""SELECT f.media_id, f.w, f.h FROM faces f JOIN media m ON m.id=f.media_id
                               WHERE m.missing=0 AND m.kind='image' AND f.frame IS NULL""").fetchall()
        ok = _face_ok(rows, use_clip)
        if not use_clip:
            out = dict.fromkeys(ok)
        else:
            ids, mat = semantic.index.get()
            keep = np.isin(ids, np.fromiter(ok, dtype=np.int64, count=len(ok)))
            ids, mat = ids[keep], mat[keep]
            out = {}
            if len(ids):
                tmat, n = _prompt_matrix(semantic.engine())
                logits = SCALE * (mat @ tmat.T)
                logits -= logits.max(axis=1, keepdims=True)
                p = np.exp(logits)
                prob = p[:, :n].sum(axis=1) / p.sum(axis=1)
                out = {int(i): round(float(s), 3) for i, s in zip(ids, prob) if s >= MIN_PROB}
        _cache.update(key=key, ids=out)
        return out, use_clip
