#!/usr/bin/env python3
"""Fabrique les pages du site « La fin du monde, c'est pour demain ; à 16h53 ».

    python3 fabriquer.py

Lit publications.json (les textes) et icones.json (les pictogrammes), puis
écrit une vraie page HTML par vue : l'accueil, le sommaire, « En bref », une
page par thème et une page par publication, plus sitemap.xml.

Les pages produites ne chargent aucun script : elles se lisent sans JavaScript
et les moteurs de recherche y trouvent le texte. Les formules sont converties
une fois pour toutes en MathML par pandoc, seul outil extérieur nécessaire
(et seulement si une publication contient une formule).

On ne modifie jamais les pages à la main : on corrige les données ou ce
script, on relance, on publie.
"""
import html
import json
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ICI = Path(__file__).resolve().parent
ADRESSE = "https://elricsonn.github.io/la-fin-du-monde-16h53/"
SITE = "16h53 — La fin du monde, c'est pour demain"
ACCROCHE = ("Comprendre le réchauffement climatique, pour de vrai — la science, "
            "les chiffres et les rapports du GIEC, expliqués pas à pas.")

# Les thèmes, dans l'ordre où le site les présente. Une publication dont le
# thème (« cat ») n'est pas dans cette liste n'est ni montrée ni comptée.
THEMES = {
    "serie": ("Le dossier climat, en six volets", "Dossier", "graduation-cap",
              "Le cours de vulgarisation en six volets, à lire dans l'ordre : du « qu'est-ce que le réchauffement climatique ? » jusqu'aux preuves scientifiques."),
    "milan": ("Les cycles de Milankovitch", "Milankovitch", "planet",
              "Excentricité, obliquité, précession : ce que les cycles orbitaux expliquent des glaciations — et ce qu'ils n'expliquent pas du réchauffement actuel."),
    "climat": ("Comprendre le climat & l'énergie", "Climat", "thermometer-hot",
               "La physique du climat pas à pas : effet de serre, gaz à effet de serre, énergie, combustion, budget carbone et scénarios du GIEC."),
    "transition": ("Les limites de la transition", "Transition", "mountains",
                   "Sortir des fossiles déplace la dépendance vers les métaux : cuivre, terres rares, volumes de roche, géopolitique des minerais critiques. La face cachée de la transition énergétique."),
    "donnees": ("Les chiffres clés & infographies", "Chiffres", "chart-line",
                "Les données du réchauffement : émissions, concentrations, cartes et graphiques du 6ᵉ rapport du GIEC."),
    "giec": ("GIEC, COP & actualité", "Actualité", "newspaper",
             "Les rapports du GIEC, les COP et l'actualité climatique commentés au fil de leur parution."),
    "questions": ("Les questions des lecteurs", "Questions", "chats-circle",
                  "Les questions posées par les lecteurs, et leurs réponses détaillées — physique, chimie, importations…"),
}
MOIS = {"jan": 1, "fév": 2, "fev": 2, "mar": 3, "mars": 3, "avr": 4, "mai": 5, "juin": 6, "juil": 7,
        "août": 8, "aout": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "déc": 12, "dec": 12}

ICONES = json.loads((ICI / "icones.json").read_text(encoding="utf-8"))
POSTS = json.loads((ICI / "publications.json").read_text(encoding="utf-8"))


# ───────────────────────── outils ─────────────────────────

def e(texte):
    """Texte → HTML sûr."""
    return html.escape(texte or "", quote=True)


def ico(nom):
    return f'<svg class="ico" viewBox="0 0 256 256" aria-hidden="true"><path d="{ICONES[nom]}"/></svg>'


def jour(p):
    """« 05 oct 2021 » → (2021, 10, 5), pour classer ; (0, 0, 0) si illisible."""
    m = re.match(r"^(\d{1,2})\s+(\S+?)\.?\s+(\d{4})$", (p.get("date") or "").strip())
    if not m or m.group(2).lower() not in MOIS:
        return (0, 0, 0)
    return (int(m.group(3)), MOIS[m.group(2).lower()], int(m.group(1)))


def date_iso(p):
    a, m, j = jour(p)
    return f"{a:04d}-{m:02d}-{j:02d}" if a else ""


def titre(p):
    return (p.get("title") or "").strip() or "Infographie"


def liste(cat):
    """Les publications d'un thème : le dossier dans l'ordre de ses volets,
    les autres de la plus ancienne à la plus récente."""
    l = [p for p in POSTS if p["cat"] == cat]
    return sorted(l, key=(lambda p: p.get("order") or 0) if cat == "serie" else jour)


def nombre(n):
    return f"{n} article" + ("s" if n > 1 else "")


def periode(l):
    if not l:
        return ""
    return l[0]["date"] if l[0]["date"] == l[-1]["date"] else f'{l[0]["date"]} → {l[-1]["date"]}'


FORMULE = re.compile(r"(\\\(.*?\\\)|\\\[.*?\\\])")


def sans_formules(s):
    s = re.sub(r"\\\[|\\\]|\\\(|\\\)", "", s or "")
    s = re.sub(r"\\(mathrm|tfrac|times|longrightarrow|circ|nu|,)", " ", s)
    return re.sub(r"\s+", " ", re.sub(r"[{}_^]", "", s)).strip()


def extrait(p, longueur=155):
    s = next((sans_formules(b["v"]) for b in p["blocks"]
              if b["t"] == "p" and b.get("v") and not est_adresse(b["v"])), "")
    if len(s) > longueur:
        s = re.sub(r"\s+\S*$", "", s[:longueur]) + "…"
    return s


def est_adresse(v):
    return bool(re.match(r"^https?://\S+$", v.strip()))


@lru_cache(maxsize=None)
def mathml(formule):
    """Une formule TeX, \\( … \\) ou \\[ … \\], → balise <math> (MathML)."""
    try:
        r = subprocess.run(["pandoc", "-f", "markdown+tex_math_single_backslash", "-t", "html",
                            "--math-method=mathml"], input=formule, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        sys.exit("Il manque pandoc, nécessaire pour convertir les formules (brew install pandoc).")
    m = re.search(r"<math.*?</math>", r.stdout, re.S)
    if not m:
        sys.exit(f"Formule non convertie : {formule}")
    # L'annotation TeX d'origine alourdit la page sans rien afficher.
    m = re.sub(r"<annotation.*?</annotation>", "", m.group(0), flags=re.S).replace("\n", "")
    # Virgule décimale : pandoc écrit 6{,}24 en trois morceaux, que le navigateur
    # espace comme une énumération (« 6, 24 »). On en refait un seul nombre.
    return re.sub(r"<mn>(\d+)</mn><mo>,</mo><mn>(\d+)</mn>", r"<mn>\1,\2</mn>", m)


def paragraphe(v):
    return "".join(mathml(x) if FORMULE.fullmatch(x) else e(x) for x in FORMULE.split(v))


def taille(src):
    """width/height de l'image, pour que la page ne saute pas au chargement."""
    try:
        from PIL import Image
        with Image.open(ICI / src) as im:
            return f' width="{im.width}" height="{im.height}"'
    except Exception:
        return ""


# ───────────────────────── gabarit commun ─────────────────────────

def bandeau(courant=""):
    liens = "".join(
        f'<a class="navlink" href="theme-{k}.html"{" aria-current=page" if courant == k else ""}>{e(v[1])}</a>'
        for k, v in THEMES.items() if liste(k))
    return (f'<nav class="bandeau" aria-label="Thèmes">'
            f'<a class="navlink marque" href="index.html" aria-label="16h53, accueil">16<span class="or">h</span>53</a>'
            f'{liens}<a class="navlink" href="en-bref.html">En bref</a>'
            f'<a class="navlink sommaire" href="sommaire.html"{" aria-current=page" if courant == "sommaire" else ""}>Sommaire</a></nav>')


def page(fichier, titre_onglet, description, corps, genre="website", avec_bandeau=True, courant=""):
    url = ADRESSE + ("" if fichier == "index.html" else fichier)
    doc = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre_onglet)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{genre}">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="{e(SITE)}">
<meta property="og:title" content="{e(titre_onglet)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ctext y='25' x='2' font-size='22'%3E%F0%9F%94%A5%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="ds/styles.css">
<link rel="stylesheet" href="site.css">
</head>
<body>
<div class="page">
{bandeau(courant) if avec_bandeau else ""}
{corps}
</div>
</body>
</html>
"""
    (ICI / fichier).write_text(doc, encoding="utf-8")
    return fichier


# ───────────────────────── les pages ─────────────────────────

def accueil(visibles):
    annees = [jour(p)[0] for p in visibles if jour(p)[0]]
    archive = f"{min(annees)} → {max(annees)}" if annees else ""
    total = len(visibles)
    volets = "".join(
        f'<a class="carte volet" href="article-{p["id"]}.html"><span class="volet-num">{i}</span>'
        f'<span class="volet-titre prose">{e(re.sub(r"^[0-9]+[.] *", "", titre(p)))}</span></a>'
        for i, p in enumerate(liste("serie"), 1))
    cartes = "".join(
        f'<a class="carte theme-carte" href="theme-{k}.html"><span class="theme-haut">'
        f'<span class="pastille">{ico(v[2])}</span><span class="theme-num">{i:02d}</span></span>'
        f'<span class="theme-nom">{e(v[0])}</span>'
        f'<span class="theme-bas">{nombre(len(liste(k)))}{ico("arrow-right")}</span></a>'
        for i, (k, v) in enumerate(((k, v) for k, v in THEMES.items() if liste(k)), 1))
    corps = f"""<main>
<section>
  <div class="hero">
    <div class="hero-image lighten"><img src="assets/terre-en-feu.jpg" alt="" width="1024" height="1024"></div>
    <div class="hero-voile"></div>
    <div class="hero-texte"><div>
      <div class="hero-sur">La fin du monde, c'est pour demain&#8239;; à</div>
      <h1 class="hero-titre">16<span class="or">h</span>53</h1>
      <p class="hero-accroche prose">{e(ACCROCHE)}</p>
      <div class="hero-boutons">
        <a class="btn btn-primary" href="theme-serie.html">Commencer le dossier climat</a>
        <a class="btn btn-ghost" href="#themes">Explorer par thème</a>
      </div>
    </div></div>
  </div>
  <div class="chiffres">
    <div class="large chiffres-grille">
      <div><p class="chiffre-val">+1,55&#8239;°C</p><p class="chiffre-lib">réchauffement en 2024 vs 1850-1900</p><p class="chiffre-src">1ʳᵉ année au-delà de +1,5&#8239;°C · OMM 2024</p></div>
      <div><p class="chiffre-val">423&#8239;ppm</p><p class="chiffre-lib">de CO₂ en 2024, contre 280 en 1750</p><p class="chiffre-src">record, +3,8 ppm en un an · NOAA</p></div>
      <div><p class="chiffre-val">57,1&#8239;Gt</p><p class="chiffre-lib">d'eqCO₂ émis en 2023</p><p class="chiffre-src">record mondial · PNUE 2024</p></div>
      <div><p class="chiffre-val">{total}</p><p class="chiffre-lib">publications, en version originale</p><p class="chiffre-src">archive {archive}</p></div>
    </div>
    <div class="large chiffres-note">Indicateurs actualisés en juillet 2026 (OMM, NOAA, PNUE). Les articles ci-dessous conservent les chiffres d'origine de leur date de publication.</div>
  </div>
</section>

<section class="large bloc">
  <div class="bloc-tete">
    <div>
      <div class="surtitre">{ico("graduation-cap")}Par où commencer</div>
      <h2 class="bloc-titre">Le cours en six volets</h2>
    </div>
    <p class="bloc-chapo prose">« Qu'est-ce que le réchauffement climatique&#8239;? » — de la définition aux preuves scientifiques, une série à lire dans l'ordre.</p>
  </div>
  <div class="volets">{volets}</div>
</section>

<section id="themes" class="large bloc themes">
  <div class="surtitre">{ico("squares-four")}Toutes les thématiques</div>
  <h2 class="bloc-titre" style="margin-bottom:30px">Explorer par thème</h2>
  <div class="themes-grille">{cartes}</div>
</section>

<section class="large roman-bloc">
  <a class="carte roman" href="../le-7e-initie/index.html">
    <span class="pastille grande">{ico("book")}</span>
    <div class="roman-texte">
      <div class="roman-sur">Du même auteur</div>
      <h3 class="roman-titre">Le 7ᵉ Initié</h3>
      <p class="roman-chapo prose">Le roman de l'auteur : un thriller ésotérique. Une parenthèse hors du climat.</p>
    </div>
    <span class="btn btn-secondary">Découvrir le roman</span>
  </a>
</section>

<footer class="pied">
  <div class="large">
    <div class="pied-marque">16<span class="or">h</span>53 — <span class="estompe">La fin du monde, c'est pour demain</span></div>
    <div class="pied-note">Archive restituée en version originale · {total} publications</div>
  </div>
</footer>
</main>"""
    return page("index.html", "La fin du monde, c'est pour demain ; à 16h53", ACCROCHE, corps)


def sommaire(visibles):
    groupes = ""
    for k, v in THEMES.items():
        l = liste(k)
        if not l:
            continue
        lignes = "".join(
            f'<a class="ligne" href="article-{p["id"]}.html"><time class="ligne-date" datetime="{date_iso(p)}">{e(p["date"])}</time>'
            f'<span class="ligne-titre prose">{e(titre(p))}</span>{ico("arrow-right")}</a>' for p in l)
        groupes += (f'<section class="groupe"><div class="groupe-tete"><span class="pastille petite">{ico(v[2])}</span>'
                    f'<h2 class="groupe-titre"><a href="theme-{k}.html">{e(v[0])}</a></h2>'
                    f'<span class="groupe-nb">{nombre(len(l))}</span></div>{lignes}</section>\n')
    total = len(visibles)
    corps = f"""<main class="col col-sommaire">
<a class="btn btn-ghost retour" href="index.html">{ico("arrow-left")}Accueil</a>
<div class="surtitre">{ico("list-numbers")}Index complet</div>
<h1 class="titre-page">Sommaire</h1>
<p class="chapo prose">Toutes les publications de la page, regroupées par thème et classées par date. {total} articles en version originale.</p>
{groupes}</main>"""
    return page("sommaire.html", "Sommaire · " + SITE,
                f"Les {total} publications du site, regroupées par thème et classées par date.", corps, courant="sommaire")


def theme(k):
    nom, court, icone, chapo = THEMES[k]
    l = liste(k)
    entrees = "".join(
        f'<li><a class="carte entree" href="article-{p["id"]}.html"><div><div class="entree-haut">'
        + (f'<span class="entree-volet">Volet {i}</span>' if k == "serie" else "")
        + f'<time class="tag tag-outline" datetime="{date_iso(p)}">{e(p["date"])}</time></div>'
        f'<span class="entree-titre prose">{e(titre(p))}</span>'
        f'<span class="entree-extrait prose">{e(extrait(p))}</span></div>{ico("arrow-right")}</a></li>'
        for i, p in enumerate(l, 1))
    corps = f"""<main class="col col-theme">
<a class="btn btn-ghost retour" href="index.html">{ico("arrow-left")}Accueil</a>
<div class="theme-entete"><span class="pastille grande">{ico(icone)}</span>
<div class="theme-compte">{nombre(len(l))} · {e(periode(l))}</div></div>
<h1 class="titre-page titre-theme">{e(nom)}</h1>
<p class="chapo prose">{e(chapo)}</p>
<ol class="liste">{entrees}</ol>
</main>"""
    return page(f"theme-{k}.html", f"{nom} · {SITE}", chapo, corps, courant=k)


def bouton_source(lien):
    if not lien:
        return ""
    libelle = "Ouvrir le lien"
    if re.search(r"amzn|amazon", lien):
        libelle = "Découvrir le livre"
    elif "reporterre" in lien:
        libelle = "Lire l'article source"
    elif "youtu" in lien:
        libelle = "Voir la vidéo"
    return f'<p class="source"><a class="btn btn-secondary" href="{e(lien)}" target="_blank" rel="noopener">{libelle} →</a></p>'


def article(p, precedent, suivant):
    k = p["cat"]
    blocs = []
    premiere_image = True
    for b in p["blocks"]:
        v = b.get("v") or ""
        if b["t"] == "p" and est_adresse(v):
            if re.search(r"facebook\.com", v, re.I):
                continue          # les renvois vers la page Facebook d'origine ne sont pas montrés
            court = re.sub(r"/+$", "", re.sub(r"^https?://", "", v.strip()))
            if len(court) > 60:
                court = court[:60] + "…"
            blocs.append(f'<p class="lien"><a href="{e(v.strip())}" target="_blank" rel="noopener">{ico("arrow-square-out")}{e(court)}</a></p>')
        elif b["t"] == "p":
            blocs.append(f'<p class="prose">{paragraphe(v)}</p>')
        elif b["t"] in ("img", "fig"):
            alt = b.get("cap") or f'Illustration de la publication du {p["date"]}'
            paresse = "" if premiere_image else ' loading="lazy"'
            premiere_image = False
            image = f'<img src="{e(b["src"])}" alt="{e(alt)}"{taille(b["src"])}{paresse}>'
            if b["t"] == "fig":
                blocs.append(f'<figure class="schema">{image}<figcaption>{e(b.get("cap"))}</figcaption></figure>')
            else:
                blocs.append(f'<figure class="image">{image}</figure>')
    voisins = ""
    if precedent:
        voisins += (f'<a class="carte voisin" href="article-{precedent["id"]}.html" rel="prev">'
                    f'<div class="voisin-sens">{ico("arrow-left")} Précédent</div>'
                    f'<div class="voisin-titre prose">{e(titre(precedent))}</div></a>')
    if suivant:
        voisins += (f'<a class="carte voisin suivant" href="article-{suivant["id"]}.html" rel="next">'
                    f'<div class="voisin-sens">Suivant {ico("arrow-right")}</div>'
                    f'<div class="voisin-titre prose">{e(titre(suivant))}</div></a>')
    court = THEMES[k][1]
    corps = f"""<main class="col col-article">
<a class="btn btn-ghost retour" href="theme-{k}.html">{ico("arrow-left")}{e(court)}</a>
<article>
<div class="article-tags"><span class="tag tag-accent">{e(court)}</span><time class="tag tag-outline" datetime="{date_iso(p)}">{e(p["date"])}</time></div>
<h1 class="titre-article prose">{e(titre(p))}</h1>
<div class="texte">
{chr(10).join(blocs)}
</div>
{bouton_source(p.get("link") or "")}
</article>
<nav class="voisins" aria-label="Publications voisines">{voisins}</nav>
</main>"""
    return page(f'article-{p["id"]}.html', f"{titre(p)} · {SITE}", extrait(p), corps, genre="article", courant=k)


def en_bref():
    corps = """<div class="bref-retour"><a href="index.html">← 16<span class="or">h</span>53</a></div>
<main class="col col-bref">
<div class="bref-sur"><span></span>En deux minutes</div>
<h1 class="bref-titre">Le réchauffement climatique n'est plus un fantasme.</h1>
<p class="bref-chapo prose">Voici ce qu'il faut en retenir, avant d'entrer dans le détail.</p>
<div class="bref-chiffres">
  <div><p class="chiffre-val">+1,55 °C</p><p class="chiffre-lib">en 2024, contre 1850-1900</p></div>
  <div><p class="chiffre-val">423 ppm</p><p class="chiffre-lib">de CO₂ dans l'air, contre 280 en 1750</p></div>
  <div><p class="chiffre-val">800 000</p><p class="chiffre-lib">ans de climat reconstitués</p></div>
</div>
<section class="bref-points">
  <div><h2>Le mécanisme</h2>
  <p class="prose">Sans les gaz à effet de serre, il ferait −18 °C sur Terre ; grâce à eux, il fait +15. Depuis la révolution industrielle, l'humanité ajoute ses propres émissions à celles de la nature. Ce « bonus » est la seule cause du réchauffement.</p></div>
  <div><h2>Pourquoi c'est grave</h2>
  <p class="prose">La première espèce en péril est la nôtre : de 3,3 à 3,6 milliards d'humains sont vulnérables. Montée des eaux, canicules, rendements agricoles en baisse, migrations. Et il ne s'agit pas seulement de température, mais du régime des pluies et de la fréquence des événements extrêmes.</p></div>
  <div><h2>Comment on le sait</h2>
  <p class="prose">Glaces de l'Antarctique, pollens des tourbières, squelettes de foraminifères au fond des océans. Et des modèles qui, en ne tenant compte que des facteurs naturels, ne parviennent pas à reproduire les températures mesurées depuis 1850. Il faut y ajouter nos émissions pour que la courbe colle.</p></div>
</section>
<blockquote class="bref-citation">
  « Une voiture qui roule à 100 km/h a deux façons de s'arrêter : freiner, et passer de 100 à 0 en quelques secondes — ou percuter un mur, et passer de 100 à 0 instantanément. Le résultat n'est pas le même. »
  <span>Sur l'argument des cycles naturels : la Terre a connu 10 °C d'écart sur des dizaines de milliers d'années. Nous en prenons 5 en trois siècles.</span>
</blockquote>
<div class="bref-suite">
  <p class="sur">Pour de vrai</p>
  <h2>Le cours en six volets</h2>
  <p class="prose">De la définition aux preuves scientifiques, une série à lire dans l'ordre — sans jargon et sans catastrophisme.</p>
  <a class="btn btn-primary" href="theme-serie.html">Commencer le dossier climat</a>
</div>
<p class="bref-sources">Chiffres : OMM, NOAA, PNUE (2024). Contenu d'après les rapports du Giec, via Reporterre, 07/05/2022.</p>
</main>"""
    return page("en-bref.html", "En bref · " + SITE,
                "Le réchauffement climatique en quelques chiffres sourcés : l'essentiel du site 16h53 sur une seule page.",
                corps, avec_bandeau=False)


def anciennes_adresses():
    """Jusqu'en décembre 2026 le site tenait dans 16h53.dc.html, avec des
    adresses en #/article/27. Ces deux pages renvoient les anciens liens,
    déjà partagés, vers les nouvelles pages."""
    (ICI / "16h53.dc.html").write_text("""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>La fin du monde, c'est pour demain ; à 16h53</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="%sindex.html">
<script>
// Ancienne adresse → nouvelle page : #/article/27 → article-27.html, etc.
(function () {
  var p = (location.hash || "").replace(/^#\\/?/, "").split("/"), cible = "index.html";
  if (p[0] === "sommaire") cible = "sommaire.html";
  else if (p[0] === "theme" && /^[a-z]+$/.test(p[1] || "")) cible = "theme-" + p[1] + ".html";
  else if (p[0] === "article" && /^[0-9]+$/.test(p[1] || "")) cible = "article-" + p[1] + ".html";
  location.replace(cible);
})();
</script>
<noscript><meta http-equiv="refresh" content="0; url=index.html"></noscript>
</head>
<body><p><a href="index.html">Le site a changé d'adresse : ouvrir l'accueil</a></p></body>
</html>
""" % ADRESSE, encoding="utf-8")
    (ICI / "en-bref.dc.html").write_text("""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>En bref · %s</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="%sen-bref.html">
<meta http-equiv="refresh" content="0; url=en-bref.html">
</head>
<body><p><a href="en-bref.html">Cette page a changé d'adresse : l'ouvrir</a></p></body>
</html>
""" % (SITE, ADRESSE), encoding="utf-8")


def main():
    inconnus = sorted({p["cat"] for p in POSTS} - set(THEMES))
    visibles = [p for p in POSTS if p["cat"] in THEMES]
    ids = [p["id"] for p in POSTS]
    if len(ids) != len(set(ids)):
        sys.exit("Deux publications portent le même identifiant.")
    faites = [accueil(visibles), sommaire(visibles), en_bref()]
    for k in THEMES:
        l = liste(k)
        if not l:
            continue
        faites.append(theme(k))
        for i, p in enumerate(l):
            faites.append(article(p, l[i - 1] if i else None, l[i + 1] if i + 1 < len(l) else None))
    anciennes_adresses()
    # Une publication ou un thème retirés des données ne doivent pas laisser leur page.
    for f in list(ICI.glob("article-*.html")) + list(ICI.glob("theme-*.html")):
        if f.name not in faites:
            f.unlink()
            print("retirée :", f.name)
    (ICI / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{ADRESSE}{'' if f == 'index.html' else f}</loc></url>\n" for f in faites)
        + "</urlset>\n", encoding="utf-8")
    print(f"{len(faites)} pages écrites pour {len(visibles)} publications.")
    if inconnus:
        n = len(POSTS) - len(visibles)
        print(f"Non montrée(s) : {n} publication(s) de thème {', '.join(inconnus)}, absent de la liste des thèmes.")


if __name__ == "__main__":
    main()
