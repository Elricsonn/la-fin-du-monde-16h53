# La fin du monde, c'est pour demain ; à 16h53

Archive des publications de vulgarisation climat et énergie (2021-2026) de la page du même nom, restituées en version originale, avec une page d'accroche « En bref ».

Publié par GitHub Pages : `https://elricsonn.github.io/la-fin-du-monde-16h53/`. Ce qui est dans le dépôt est ce qui est servi. Le fichier `.nojekyll` est indispensable (sans lui, GitHub ne sert pas certains dossiers).

## Comment c'est fait

Le site est fait de pages HTML ordinaires, une par vue : elles se lisent sans JavaScript et les moteurs de recherche y trouvent le texte. Elles ne sont pas écrites à la main : un script les fabrique à partir du fichier des publications.

| Fichier | Rôle |
|---|---|
| `publications.json` | **la source** : les publications, une par ligne (identifiant, thème `cat`, date écrite « 05 oct 2021 », titre, blocs de texte et d'images) |
| `fabriquer.py` | le script qui écrit toutes les pages ; il contient aussi la liste des thèmes, le texte de l'accueil et celui de « En bref » |
| `icones.json` | le tracé des treize pictogrammes (Phosphor Icons, licence MIT) |
| `site.css` | la mise en page |
| `ds/styles.css` | les couleurs, les polices et les composants (système de design « Nocturne ») |
| `assets/` | les images |
| `index.html`, `sommaire.html`, `en-bref.html`, `theme-….html`, `article-….html`, `sitemap.xml` | **fabriqués** : ne jamais les modifier à la main, la fabrication suivante effacerait le changement |
| `16h53.dc.html`, `en-bref.dc.html` | fabriqués aussi : ils renvoient les anciennes adresses vers les nouvelles |

Les polices (Playfair Display, Karla) viennent de Google Fonts ; sans connexion à ce service, le site s'affiche avec les polices de l'appareil. Rien d'autre n'est chargé de l'extérieur.

## Modifier le site

1. Corriger `publications.json` (un texte, une date, une nouvelle publication) ou `fabriquer.py` (un thème, l'accueil, « En bref »).
2. Lancer `python3 fabriquer.py` dans ce dossier. Il annonce le nombre de pages écrites.
3. Enregistrer et envoyer (`git add -A`, `git commit`, `git push`), puis vérifier la publication (`gh run list`).

Le script demande Python 3 et, pour les formules, `pandoc` (`brew install pandoc`). La bibliothèque Pillow est facultative : elle sert à inscrire la taille des images dans les pages.

### Ajouter une publication

Ajouter une ligne dans `publications.json`, avec un `id` neuf, un `cat` parmi les sept thèmes (`serie`, `milan`, `climat`, `transition`, `donnees`, `giec`, `questions`) et une `date` au format « 05 oct 2021 » (mois abrégés : jan, fév, mars, avr, mai, juin, juil, août, sep, oct, nov, déc). Le classement par date, les compteurs et « archive 2021 → 2026 » se recalculent seuls. Le dossier en six volets est rangé par le champ `order`.

Dans un texte, une formule s'écrit en TeX entre `\(` et `\)` (dans la phrase) ou entre `\[` et `\]` (sur sa ligne) ; le script la convertit en MathML, que les navigateurs affichent d'eux-mêmes. Un paragraphe fait d'une seule adresse devient un lien.

## Adresses

- `index.html` : accueil
- `theme-climat.html` : un thème
- `article-27.html` : une publication, par son identifiant
- `sommaire.html`, `en-bref.html`

Jusqu'au 18 décembre 2026, le site tenait dans une seule page (`16h53.dc.html`, format Claude Design, avec React et Babel chargés depuis Internet) et ses adresses s'écrivaient `16h53.dc.html#/article/27`. Ces anciennes adresses fonctionnent toujours : elles mènent à la page correspondante. Le passage en pages statiques est un choix de Pascal du 18/12/2026 ; il n'y a plus de retour possible vers Claude Design, dont le moteur (`support.js`, `image-slot.js`) a été retiré du dépôt.

## Points laissés ouverts (18 décembre 2026)

- La publication n° 6 (thème `intro`, annonce du roman, 20 mai 2024) est dans les données mais dans aucun thème : le site ne la montre pas et ne la compte pas.
- Quinze titres sont le début du texte, coupé par « … » (les publications d'origine n'avaient pas de titre).
- Dix-neuf publications sur trente-neuf ont un lien vers leur source.
- Publication n° 23 (« Question d'Olivier L. ») : l'équation de combustion de l'octane, absente des données reprises de Facebook, a été remise après « alors on a : » le 18/12/2026 à la demande de Pascal ; elle est reprise de la publication n° 24.
