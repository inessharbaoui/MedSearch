"""Mini moteur de recherche - réanimation médicale. Usage : python moteur.py [dossier_corpus]"""
import csv, json, math, pickle, re, sys, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
import spacy
from spacy.lang.en.stop_words import STOP_WORDS as STOP_EN
from spacy.lang.fr.stop_words import STOP_WORDS

BASE = Path(__file__).parent
INDEX, CACHE = BASE / "index", BASE / "cache"
K1, B = 1.2, 0.75

def normaliser(t):
    """Minuscules, sans accents (é->e, ç->c, œ->oe)."""
    t = t.lower().replace("œ", "oe").replace("æ", "ae")
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))

# Liste blanche : sigles conservés tels quels (chiffres et mots courts compris)
WHITELIST = set("""o2 co2 fio2 pao2 paco2 spo2 sao2 svo2 scvo2 etco2 ph peep pep sdra bpco vni hta avc irm ecg eeg
hco3 na k ca ttt vt vs vmi crp pct ira eer hfo ecmo pic ppc dvd vd vg fc pa pam pvc""".split())
STOP = {normaliser(w) for w in STOP_WORDS} | set("""les des une aux ces cette leur etre avoir
plus moins tres ainsi entre chez lors peut etude fig figure tableau available online article outline""".split())
STOP |= {w for w in STOP_EN if len(w) > 2} - WHITELIST - {"side", "nine", "part"}
MOT = re.compile(r"[a-z]+\d*[a-z]*\d*")

def termes_de(forme):
    """Nettoie une forme : sigle protégé, sinon suppression des chiffres et de la ponctuation."""
    out = []
    for m in MOT.findall(normaliser(forme)):
        if m not in WHITELIST:
            m = re.sub(r"\d", "", m)
        if m in WHITELIST or (len(m) > 2 and m not in STOP):
            out.append(m)
    return out

def lire(chemin):
    brut = chemin.read_bytes()
    try:
        t = brut.decode("utf-8")
    except UnicodeDecodeError:
        t = brut.decode("cp1252", errors="replace")
    t = re.sub(r"<[^>\n]{1,80}>|https?://\S+|\S+@\S+", " ", t)          # balises, URL, e-mails
    t = re.sub(r"(?m)^\s*(Reçu le|accepté le|Available online|Article Outline|©|doi)\b.*$", " ", t)  # métadonnées
    t = re.sub(r"(?<=[a-zé])(?=Mots-clé)", "\n", t)
    return re.sub(r"[ \t\xa0]+", " ", t)

def titre(nom):
    m = re.match(r"Rea(\d{4})vol(\d+)iss(\d+)", nom)
    return f"Réanimation {m[1]}, vol. {m[2]}, n° {m[3]}" if m else nom

def charger_nlp():
    nlp = spacy.load("fr_core_news_md", disable=["parser", "ner"])
    nlp.add_pipe("sentencizer", first=True)
    nlp.max_length = 2_000_000
    return nlp

def traiter(nlp, texte):
    """Retourne (phrases, occurrences) ; occurrence = (terme, position, forme, n° phrase)."""
    blocs = [b for b in texte.splitlines() if b.strip()]
    phrases, occ, pos = [], [], 0
    for doc in nlp.pipe(blocs, batch_size=64):
        for sent in doc.sents:
            n = len(phrases)
            phrases.append(sent.text.strip())
            for tok in sent:
                if tok.is_space or tok.is_punct:
                    continue
                pos += 1
                forme = normaliser(tok.text)
                sigle = [x for x in MOT.findall(forme) if x in WHITELIST]
                if sigle:
                    occ += [(s, pos, forme, n) for s in sigle]
                elif tok.pos_ in {"NOUN", "PROPN", "ADJ", "VERB", "X"} and normaliser(tok.text) not in STOP:
                    occ += [(x, pos, forme, n) for x in termes_de(tok.lemma_)]
    return phrases, occ

def charger_corpus(dossier):
    """Structure demandée : corpus = {doc_id: texte nettoyé des éléments non textuels}."""
    return {f.stem: lire(f) for f in sorted(Path(dossier).rglob("*.txt"))}

def explorer(corpus, traites):
    """Observe le corpus et vérifie la segmentation ; écrit exploration.md."""
    mots = {d: len(t.split()) for d, t in corpus.items()}
    phrases = [p for ph, _ in traites.values() for p in ph]
    tailles = [len(p.split()) for p in phrases]
    total = len(phrases)
    vocab = {w for t in corpus.values() for w in re.findall(r"[^\W\d_]+", t.lower())}
    court, long_ = sum(n < 3 for n in tailles), sum(n > 80 for n in tailles)
    d0 = next(iter(traites))
    exemples = [p for p in traites[d0][0] if 8 <= len(p.split()) <= 30][:3]
    nlp = charger_nlp()
    lignes = ["# Exploration du corpus", "",
        f"- Documents : {len(corpus)} fichiers .txt",
        f"- Longueur (mots) : min {min(mots.values())}, moyenne {sum(mots.values()) // len(mots)}, max {max(mots.values())}",
        f"- Formes distinctes avant traitement : {len(vocab)}",
        "- Structure : chaque fichier regroupe un numéro de revue (éditoriaux, articles, résumés, références), avec des passages en anglais.",
        "", "# Vérification de la segmentation", "",
        f"- Phrases : {total} ; moyenne {sum(tailles) / total:.1f} mots",
        f"- Segments de moins de 3 mots : {court} ({100 * court / total:.1f} %), souvent des titres ou des puces",
        f"- Segments de plus de 80 mots : {long_} ({100 * long_ / total:.1f} %)",
        "", "## Exemples (phrase puis tokens)", ""]
    for p in exemples:
        lignes += [f"- Phrase : {p}", f"  Tokens : {[t.text for t in nlp.make_doc(p)]}"]
    (BASE / "exploration.md").write_text("\n".join(lignes), encoding="utf-8")

def construire(dossier):
    fichiers = sorted(Path(dossier).rglob("*.txt"))
    corpus = charger_corpus(dossier)
    print(f"Inventaire : {len(corpus)} fichiers .txt")
    if not fichiers:
        sys.exit(f"Aucun fichier .txt dans {dossier}")
    INDEX.mkdir(exist_ok=True); CACHE.mkdir(exist_ok=True)
    nlp = None
    for f in fichiers:                      # cache : permet de reprendre après une interruption
        c = CACHE / (f.stem + ".pkl")
        if not c.exists():
            nlp = nlp or charger_nlp()
            c.write_bytes(pickle.dumps(traiter(nlp, corpus[f.stem])))
            print("traité :", f.name, flush=True)

    index, lexique, passages, docs = defaultdict(dict), defaultdict(Counter), {}, []
    for f in fichiers:
        d = f.stem
        phrases, occ = pickle.loads((CACHE / (d + ".pkl")).read_bytes())
        termes_phrase = [set() for _ in phrases]
        occ = [o for o in occ if o[0] in WHITELIST or o[0] not in STOP]
        for terme, pos, forme, n in occ:
            index[terme].setdefault(d, []).append(pos)
            lexique[forme][terme] += 1
            termes_phrase[n].add(terme)
        passages[d] = list(zip(phrases, termes_phrase))
        docs.append({"doc_id": d, "titre": titre(d), "fichier": f.name, "longueur": len(occ),
                     "nb_phrases": len(phrases), "nb_termes_uniques": len({o[0] for o in occ})})

    explorer(corpus, {f.stem: pickle.loads((CACHE / (f.stem + ".pkl")).read_bytes()) for f in fichiers})
    N = len(docs)
    with open(INDEX / "docs.csv", "w", newline="", encoding="utf-8") as out:
        w = csv.DictWriter(out, docs[0].keys()); w.writeheader(); w.writerows(docs)
    with open(INDEX / "vocab.csv", "w", newline="", encoding="utf-8") as out:
        w = csv.writer(out); w.writerow(["terme", "df", "tf_total", "idf", "tf_par_document"])
        for t in sorted(index):
            tf = {d: len(p) for d, p in index[t].items()}
            w.writerow([t, len(tf), sum(tf.values()), round(math.log(N / len(tf)), 4),
                        ";".join(f"{d}:{n}" for d, n in tf.items())])
    (INDEX / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    (INDEX / "recherche.pkl").write_bytes(pickle.dumps(
        {"passages": passages, "lexique": {f: c.most_common(1)[0][0] for f, c in lexique.items()}}))
    print(f"{N} documents, {len(index)} termes, {sum(d['longueur'] for d in docs)} occurrences")

class Moteur:
    def __init__(self):
        self.index = json.loads((INDEX / "index.json").read_text(encoding="utf-8"))
        aux = pickle.loads((INDEX / "recherche.pkl").read_bytes())
        self.passages, self.lexique = aux["passages"], aux["lexique"]
        with open(INDEX / "docs.csv", encoding="utf-8") as f:
            self.docs = {r["doc_id"]: r for r in csv.DictReader(f)}
        self.avgdl = sum(int(d["longueur"]) for d in self.docs.values()) / len(self.docs)

    def requete(self, q):
        """Normalise et lemmatise la requête avec les lemmes appris sur le corpus."""
        termes = []
        for mot in re.findall(r"\w+", normaliser(q)):
            if mot in STOP and mot not in WHITELIST:
                continue
            t = mot if mot in WHITELIST else self.lexique.get(mot)
            if not t and len(mot) >= 6:       # forme inconnue : terme partageant le plus long préfixe
                racine = mot[:max(6, len(mot) - 3)]
                proches = [x for x in self.index if x.startswith(racine)]
                t = max(proches, key=lambda x: len(self.index[x]), default=None)
            termes += [t] if t else termes_de(mot)
        return list(dict.fromkeys(termes))

    def expliquer(self, d, termes):
        """Détail du score BM25 d'un document : (terme, TF, IDF, contribution)."""
        N, dl, out = len(self.docs), int(self.docs[d]["longueur"]), []
        for t in termes:
            post = self.index.get(t, {})
            if d in post:
                tf, idf = len(post[d]), math.log(N / len(post))
                out.append((t, tf, idf, idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / self.avgdl))))
        return out

    def chercher(self, q, k=10):
        termes, scores, N = self.requete(q), Counter(), len(self.docs)
        for t in termes:
            postings = self.index.get(t, {})
            if not postings:                            # mot absent du corpus
                continue
            idf = math.log(N / len(postings))           # IDF = log(N / DF)
            for d, pos in postings.items():
                tf, dl = len(pos), int(self.docs[d]["longueur"])
                scores[d] += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / self.avgdl))
        res = []
        for d, s in scores.most_common(k):
            phrase, communs = max(self.passages[d],
                                  key=lambda p: (len(p[1] & set(termes)), 40 < len(p[0]) < 400))
            res.append({"doc_id": d, "titre": self.docs[d]["titre"], "score": s,
                        "extrait": phrase[:450], "trouves": sorted(communs)})
        return res

if __name__ == "__main__":
    construire(sys.argv[1] if len(sys.argv) > 1 else BASE / "corpus")
