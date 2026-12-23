"""MedSearch : serveur Flask local (le moteur de recherche est inchangé dans moteur.py)."""
import base64, json, os, re, sys, threading, webbrowser
from functools import lru_cache
from flask import Flask, abort, jsonify, request, send_file
from moteur import BASE, Moteur, normaliser

PORT = 8501
DATA = BASE / "donnees_utilisateur.json"
m = Moteur()
VOCAB = {}
for ph in m.passages.values():
    for p, _ in ph:
        for w in re.findall(r"[^\W\d_]{4,}", p.lower()):
            VOCAB[w] = VOCAB.get(w, 0) + 1

@lru_cache(maxsize=None)
def paragraphes(d):
    b = next((BASE / "corpus").rglob(f"{d}.txt")).read_bytes()
    try: t = b.decode("utf-8")
    except UnicodeDecodeError: t = b.decode("cp1252", errors="replace")
    return [x.strip() for x in t.splitlines() if x.strip()]

@lru_cache(maxsize=None)
def plein(d): return normaliser(" ".join(paragraphes(d)))

def apercu(d):
    return next((p for p, _ in m.passages[d] if 120 < len(p) < 320 and "@" not in p and p[0].isupper()
                 and sum(c.isdigit() for c in p) < 6), m.passages[d][0][0][:250])

def fiche(d): return {"id": d, "titre": m.docs[d]["titre"], "apercu": apercu(d)}

def api(route, q):
    if route == "docs":
        f = normaliser(q).strip()
        return [fiche(d) for d in sorted(m.docs) if not f or f in normaliser(m.docs[d]["titre"]) or f in plein(d)]
    if route == "search":
        termes = set(m.requete(q))
        return [{"id": r["doc_id"], "titre": r["titre"], "apercu": r["extrait"], "score": r["score"],
                 "mots": [w for w in set(re.findall(r"\w+", r["extrait"]))
                          if m.lexique.get(normaliser(w), normaliser(w)) in termes]}
                for r in m.chercher(q, 10)]
    if route == "suggest":
        f = normaliser(q).split()
        if not f or len(f[-1]) < 2: return []
        debut = q.rsplit(None, 1)[0] + " " if len(f) > 1 else ""
        return [debut + w for w in sorted((w for w in VOCAB if normaliser(w).startswith(f[-1])), key=VOCAB.get, reverse=True)[:6]]
    if route == "doc" and q in m.docs:
        return {"id": q, "titre": m.docs[q]["titre"], "p": paragraphes(q)}

web = Flask(__name__)

@web.before_request
def local_seulement():
    if request.host.split(":")[0] not in ("127.0.0.1", "localhost"): abort(403)

@web.get("/")
def accueil(): return send_file(BASE / "ui.html")

@web.get("/img/<any(entete, barre, moniteur):nom>")
def image(nom): return send_file(BASE / "assets" / f"{nom}.png")

@web.get("/api/data")
def lire_donnees():
    try: return jsonify(json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {})
    except (OSError, ValueError): return jsonify({}), 500

@web.post("/api/data")
def ecrire_donnees():
    if request.mimetype != "application/json": abort(403)
    tmp = DATA.with_suffix(".tmp"); tmp.write_text(json.dumps(request.get_json(), ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, DATA); return jsonify({})

@web.get("/api/<route>")
def interroger(route):
    r = api(route, request.args.get("q", ""))
    return (jsonify({}), 404) if r is None else jsonify(r)

if __name__ == "__main__":
    print(f"MedSearch : http://127.0.0.1:{PORT}")
    if "--sans-navigateur" not in sys.argv: threading.Timer(1, webbrowser.open, [f"http://127.0.0.1:{PORT}"]).start()
    web.run(host="127.0.0.1", port=PORT, threaded=True)
