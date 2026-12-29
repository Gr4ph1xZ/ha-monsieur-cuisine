"""Tests für das Rezeptbild: Extraktion (sources) und Upload-Payload (payload).

Hintergrund: ein Rezept erscheint am Gerät nur mit Status "private-publish",
und das verlangt ein Bild. Diese Tests decken den Weg vom schema.org-Feld
"image" bis zum fertigen build_payload()-Aufruf ab, inklusive Chefkochs
Sonderfall, bei dem "image" nur eine @id-Referenz auf ein ImageObject an
anderer Stelle im JSON-LD-Graphen ist.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components" / "monsieur_cuisine"))

from mcbridge.models import Recipe  # noqa: E402
from mcbridge.payload import DEFAULT_CATEGORY_ID, STATUS_DRAFT, STATUS_PRIVATE, build_payload  # noqa: E402
from mcbridge.sources import find_schema_recipe, from_schema_org  # noqa: E402


def test_plain_string_image_url():
    r = from_schema_org({"name": "Test", "image": "https://example.com/foto.jpg"})
    assert r.image_url == "https://example.com/foto.jpg"


def test_image_list_takes_first_entry():
    r = from_schema_org({"name": "Test", "image": ["https://example.com/a.jpg", "https://example.com/b.jpg"]})
    assert r.image_url == "https://example.com/a.jpg"


def test_image_object_with_url_field():
    r = from_schema_org({"name": "Test", "image": {"@type": "ImageObject", "url": "https://example.com/c.jpg"}})
    assert r.image_url == "https://example.com/c.jpg"


def test_no_image_field_yields_empty_string():
    r = from_schema_org({"name": "Test"})
    assert r.image_url == ""


def _chefkoch_style_html(image_url: str) -> str:
    # Nachgebaut aus dem echten Chefkoch-Mitschnitt: "image" im Recipe-Knoten
    # ist nur eine @id-Referenz, das ImageObject steckt im selben @graph.
    return f"""
    <script type="application/ld+json">
    {{
      "@context": "https://schema.org",
      "@graph": [
        {{
          "@type": "Recipe",
          "@id": "https://example.com/rezept#recipe",
          "name": "Wildlachsfilet mit Walnusskruste",
          "image": {{"@id": "https://example.com/rezept#primaryimage"}},
          "recipeIngredient": ["200 g Lachs"]
        }},
        {{
          "@type": "ImageObject",
          "@id": "https://example.com/rezept#primaryimage",
          "url": "{image_url}",
          "contentUrl": "{image_url}"
        }}
      ]
    }}
    </script>
    """


def test_chefkoch_style_id_reference_is_resolved():
    html = _chefkoch_style_html("https://img.chefkoch-cdn.de/beispiel.jpg")
    node = find_schema_recipe(html)
    assert node is not None
    r = from_schema_org(node)
    assert r.image_url == "https://img.chefkoch-cdn.de/beispiel.jpg"


def test_unresolvable_id_reference_falls_back_to_empty():
    html = """
    <script type="application/ld+json">
    {"@type": "Recipe", "name": "Test", "image": {"@id": "#nirgendwo"}}
    </script>
    """
    node = find_schema_recipe(html)
    r = from_schema_org(node)
    assert r.image_url == ""


def _sample_recipe() -> Recipe:
    r = Recipe(title="Test")
    return r


def test_build_payload_without_image_has_no_image_fields():
    payload = build_payload(_sample_recipe(), status=STATUS_DRAFT)
    assert "detailsImage" not in payload
    assert "thumbnail" not in payload


def test_build_payload_with_images_sets_both_fields():
    details = {"portraitMediaId": None, "landscapeMediaId": 111,
               "portraitIsAiGenerated": False, "landscapeIsAiGenerated": False}
    thumb = {"portraitMediaId": None, "landscapeMediaId": 222,
             "portraitIsAiGenerated": False, "landscapeIsAiGenerated": False}
    payload = build_payload(_sample_recipe(), status=STATUS_PRIVATE,
                            details_image=details, thumbnail=thumb)
    assert payload["detailsImage"] == details
    assert payload["thumbnail"] == thumb
    assert payload["status"] == STATUS_PRIVATE


def test_private_status_without_category_gets_default_category():
    details = {"portraitMediaId": None, "landscapeMediaId": 111,
               "portraitIsAiGenerated": False, "landscapeIsAiGenerated": False}
    payload = build_payload(_sample_recipe(), status=STATUS_PRIVATE, details_image=details, thumbnail=details)
    assert payload["categoryIds"] == [DEFAULT_CATEGORY_ID]


def test_draft_status_keeps_empty_category_list():
    payload = build_payload(_sample_recipe(), status=STATUS_DRAFT)
    assert payload["categoryIds"] == []


def test_explicit_category_is_not_overridden():
    r = _sample_recipe()
    r.category_ids = [42]
    details = {"portraitMediaId": None, "landscapeMediaId": 111,
               "portraitIsAiGenerated": False, "landscapeIsAiGenerated": False}
    payload = build_payload(r, status=STATUS_PRIVATE, details_image=details, thumbnail=details)
    assert payload["categoryIds"] == [42]
