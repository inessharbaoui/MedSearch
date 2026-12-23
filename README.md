# Mini moteur de recherche - réanimation
1. `python -m venv .venv` puis activer l'environnement (Python 3.10 à 3.12 conseillé)
2. `pip install -r requirements.txt`
3. Copier les 53 fichiers .txt dans `corpus/`
4. `python moteur.py` (reconstruit l'index, quelques minutes)
5. `python app.py` puis http://127.0.0.1:8501

Le dossier `index/` est déjà généré : l'étape 5 fonctionne sans les étapes 3 et 4.
Si vous modifiez le prétraitement, supprimez le dossier `cache/` avant l'étape 4.

Le script écrit aussi `exploration.md` (observations sur le corpus et contrôle de la segmentation). Classement : BM25 avec IDF = ln(N/DF) ; un terme présent dans tous les documents a donc un poids nul.

Interface : app.py (serveur Flask) et ui.html. Données personnelles : donnees_utilisateur.json (à sauvegarder). Vocabulaire et index : index/vocab.csv et index/index.json.
