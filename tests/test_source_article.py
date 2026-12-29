import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge import from_html, parse_ingredient_line  # noqa: E402
from mcbridge.article import find_article_recipe, find_linked_recipe  # noqa: E402

HEAD = ('<html><head><meta property="og:image" content="https://img.example/x.jpg">'
        '<script type="application/ld+json">{"@graph":[{"@type":"NewsArticle"}]}</script></head><body>'
        '<nav><h3>Zutaten finden</h3><ul><li>Menü</li><li>Mehr</li></ul></nav>')

COOKIES = HEAD + """
<h1>Testkekse: Aus der Box aufs Blech</h1><p>Einleitung mit Text.</p>
<h2>Testkekse</h2>
<ul><li><strong>Arbeitszeit</strong> ca. 10 Minuten</li><li><strong>Gesamtzeit</strong> ca. 1 Std. 25 Minuten</li></ul>
<div><!--[--><h3 id="z" class="cms-anchor">Zutaten für 8 Plätzchen</h3><!--]--></div>
<div><ul class="x"><li><p>30 g Butter</p></li><li>0.5 TL Vanillepaste</li><li>1 Eigelb</li><li>8 Pralinen</li></ul></div>
<h3>Zubereitung</h3>
<ol><li>Butter schaumig schlagen.</li><li>Bei 180 Grad backen.</li></ol>
<p>Schlusswort.</p>
<h2>Noch mehr Plätzchen</h2><ol><li>Fremder Schritt</li></ol></body></html>"""

LASAGNE = HEAD + """
<h1>Faule Lasagne</h1>
<h3>Zutaten für 4 Portionen</h3>
<p><strong>Für die Sauce:</strong></p><ul><li>1 Zwiebel</li><li>2 Knoblauchzehen</li></ul>
<p>Außerdem:</p><ul><li>500 g Ravioli</li></ul>
<h3>Zubereitung:</h3><ol><li>Ofen vorheizen.</li><li>Alles schichten.</li></ol>
<h2>Tipps</h2><p>Dazu Salat.</p></body></html>"""


def test_magazine_recipe():
    r = from_html(COOKIES)
    assert r.title == "Testkekse"
    assert (r.servings, r.serving_unit) == (8, "Plätzchen")
    assert (r.preparation_min, r.ready_in_min) == (10, 85)
    assert r.image_url == "https://img.example/x.jpg"
    assert [(i.name, i.amount, i.unit) for i in r.groups[0].ingredients] == [
        ("Butter", "30", "g"), ("Vanillepaste", "0.5", "Tl"), ("Eigelb", "1", ""), ("Pralinen", "8", "")]
    text = " ".join(s.description for s in r.steps)
    assert "schaumig" in text and "180 Grad" in text
    assert "Fremder" not in text and "Schlusswort" not in text
    assert any("Artikeltext" in w for w in r.warnings)


def test_magazine_recipe_with_groups():
    r = from_html(LASAGNE)
    assert r.title == "Faule Lasagne"
    assert [(g.name, len(g.ingredients)) for g in r.groups] == [("Für die Sauce", 2), ("Außerdem", 1)]


def test_steps_as_paragraphs():
    html = "<h1>Dip</h1><h2>Zutaten</h2><ul><li>1 Ei</li><li>Salz</li></ul><h2>So geht's</h2><p>Rühren.</p><p>Essen.</p><h2>X</h2><p>Nein</p>"
    assert find_article_recipe(html)["recipeInstructions"] == ["Rühren.", "Essen."]


@pytest.mark.parametrize("html", [
    HEAD + "<h1>Nur Text</h1><p>Kein Rezept</p>",
    "<h1>A</h1><h2>Zutaten richtig lagern</h2><p>Text</p><h2>Fazit</h2>",
    "<h1>A</h1><h2>Zutaten</h2><ul><li>1 Ei</li><li>Salz</li></ul>",
])
def test_no_recipe(html):
    with pytest.raises(ValueError):
        from_html(html)


VIDEO = """<h1>Burger</h1><h2>Das Rezept aus dem Video</h2>
<a href="https://www.chefkoch.de/rezepte/4430851780396762/Burger.html?x=1"><h3>Burger mit Rucola</h3></a>
<h2>Das passt zu diesem Artikel</h2><a href="/rezepte/1/Fremd.html"><h3>Fremd</h3></a>"""


def test_video_article_links_to_recipe():
    base = "https://www.chefkoch.de/magazin/artikel/1-burger"
    assert find_linked_recipe(VIDEO, base) == "https://www.chefkoch.de/rezepte/4430851780396762/Burger.html"
    assert find_linked_recipe(VIDEO, "https://example.org/magazin/x") is None
    only_other = VIDEO[VIDEO.index("<h2>Das passt"):]
    assert find_linked_recipe(only_other, base) is None
    evil = VIDEO.replace("https://www.chefkoch.de/rezepte", "https://chefkoch.de.evil.test/rezepte")
    assert find_linked_recipe(evil, base) is None


@pytest.mark.parametrize("line,name,amount,unit", [
    ("1½ TL Salz", "Salz", "1.5", "Tl"),
    ("½ TL Salz", "Salz", "0.5", "Tl"),
    ("1 1/2 EL Öl", "Öl", "1.5", "El"),
    ("1/2 TL Zimt", "Zimt", "0.5", "Tl"),
    ("ca. 200 g Mehl", "Mehl", "200", "g"),
    ("2–3 Eier", "Eier", "2", ""),
    ("1 geh. TL Gewürzpaste", "Gewürzpaste (gehäuft)", "1", "Tl"),
    ("2 gestrichene TL Backpulver", "Backpulver (gestrichen)", "2", "Tl"),
    ("100 g Mandeln, gemahlen", "Mandeln, gemahlen", "100", "g"),
])
def test_amounts(line, name, amount, unit):
    i = parse_ingredient_line(line)
    assert (i.name, i.amount, i.unit) == (name, amount, unit)
