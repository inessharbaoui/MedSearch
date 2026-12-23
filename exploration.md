# Exploration du corpus

- Documents : 53 fichiers .txt
- Longueur (mots) : min 1582, moyenne 42885, max 83570
- Formes distinctes avant traitement : 46961
- Structure : chaque fichier regroupe un numéro de revue (éditoriaux, articles, résumés, références), avec des passages en anglais.

# Vérification de la segmentation

- Phrases : 130186 ; moyenne 17.5 mots
- Segments de moins de 3 mots : 32114 (24.7 %), souvent des titres ou des puces
- Segments de plus de 80 mots : 1871 (1.4 %)

## Exemples (phrase puis tokens)

- Phrase : 1 Service de réanimation médicale, hôpital de Hautepierre, avenue Molière, 67098, Strasbourg, France 2 groupe hospitalier cochin, hôpital Saint-Jacques, 27 rue du Faubourg-Saint-Jacques, 75674, Paris cedex 14, France
  Tokens : ['1', 'Service', 'de', 'réanimation', 'médicale', ',', 'hôpital', 'de', 'Hautepierre', ',', 'avenue', 'Molière', ',', '67098', ',', 'Strasbourg', ',', 'France', '2', 'groupe', 'hospitalier', 'cochin', ',', 'hôpital', 'Saint-Jacques', ',', '27', 'rue', 'du', 'Faubourg-Saint-Jacques', ',', '75674', ',', 'Paris', 'cedex', '14', ',', 'France']
- Phrase : Les couleurs de la « une » ont changé pour se rapprocher de celles de la collection de livres « Europe ».
  Tokens : ['Les', 'couleurs', 'de', 'la', '«', 'une', '»', 'ont', 'changé', 'pour', 'se', 'rapprocher', 'de', 'celles', 'de', 'la', 'collection', 'de', 'livres', '«', 'Europe', '»', '.']
- Phrase : L’utilisation d’un nouveau type de papier, plus léger, a fait « maigrir » chaque numéro à volume constant de contenu.
  Tokens : ['L’', 'utilisation', 'd’', 'un', 'nouveau', 'type', 'de', 'papier', ',', 'plus', 'léger', ',', 'a', 'fait', '«', 'maigrir', '»', 'chaque', 'numéro', 'à', 'volume', 'constant', 'de', 'contenu', '.']