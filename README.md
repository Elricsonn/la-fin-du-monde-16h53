# La fin du monde, c'est pour demain ; à 16h53

Archive des publications de vulgarisation climat et énergie (2021-2026) de la page du même nom, restituées en version originale, avec une page d'accroche « En bref ».

Publié par GitHub Pages : `https://elricsonn.github.io/la-fin-du-monde-16h53/`. Pas d'étape de fabrication : ce qui est dans le dépôt est ce qui est servi. Le fichier `.nojekyll` est indispensable (sans lui, GitHub ne sert pas certains dossiers).

## Comment c'est fait

Le site sort de Claude Design (système de design « Nocturne »). Il garde ce format pour pouvoir y retourner :

| Fichier | Rôle |
|---|---|
| `index.html` | simple redirection vers `16h53.dc.html` |
| `16h53.dc.html` | toute l'application : le gabarit des quatre vues (accueil, thème, article, sommaire) et, en bas, la classe `Component` qui les alimente |
| `en-bref.dc.html` | la page « En bref », statique |
| `posts-data.js` | les publications (`window.POSTS`) : identifiant, thème (`cat`), date écrite (« 05 oct 2021 »), titre, blocs de texte et d'images |
| `assets/posts/`, `assets/figures/` | les images des publications |
| `support.js`, `image-slot.js`, `ds/` | le moteur et le style livrés par Claude Design ; ne pas modifier à la main |

Le moteur charge React, Babel, les icônes Phosphor et KaTeX depuis Internet à l'ouverture : sans connexion, ou sans JavaScript, la page reste vide.

## Adresses

Chaque vue a son adresse, que l'on peut partager :

- `16h53.dc.html` : accueil
- `16h53.dc.html#/theme/climat` : un thème (`serie`, `milan`, `climat`, `transition`, `donnees`, `giec`, `questions`)
- `16h53.dc.html#/article/27` : une publication, par son identifiant
- `16h53.dc.html#/sommaire` : le sommaire

Une adresse inconnue ramène à l'accueil.

## Ajouter une publication

Ajouter un objet dans `posts-data.js`, avec un `id` neuf, un `cat` parmi les sept thèmes et une `date` au format « 05 oct 2021 » (mois abrégés : jan, fév, mars, avr, mai, juin, juil, août, sep, oct, nov, déc). Le classement par date, les compteurs et « archive 2021 → 2026 » se recalculent seuls. Le dossier en six volets est rangé par le champ `order`.

## Points laissés ouverts (18 décembre 2026)

- La publication n° 6 (thème `intro`, annonce du roman, 20 mai 2024) est dans les données mais dans aucun thème : le site ne la montre pas et ne la compte plus.
- Quinze titres sont le début du texte, coupé par « … » (les publications d'origine n'avaient pas de titre).
- Dix-neuf publications sur trente-neuf ont un lien vers leur source.
- Une version sans React ni Babel, avec une vraie page par article (lisible par les moteurs de recherche), demanderait de quitter le format Claude Design.
