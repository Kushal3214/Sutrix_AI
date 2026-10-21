import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from knowledge import KnowledgeBase
from main import IMPLEMENTED_SUTRA_IDS, METHOD_ORDER
from ui.sutra_library import (
    SUTRA_DOMAIN_IDS,
    TRADITIONAL_NAMES,
    sutra_matches_query,
)


def _rendered_card_ids(app: AppTest) -> list[str]:
    markup = "\n".join(element.value for element in app.markdown)
    return re.findall(r'class="sx-library-id">(S\d+)</span>', markup)


def test_library_classifies_each_implemented_sutra_once() -> None:
    sutra_ids = [
        sutra_id
        for domain_ids in SUTRA_DOMAIN_IDS.values()
        for sutra_id in domain_ids
    ]

    assert len(sutra_ids) == 16
    assert len(set(sutra_ids)) == 16
    assert set(sutra_ids) == IMPLEMENTED_SUTRA_IDS
    assert len(SUTRA_DOMAIN_IDS["Arithmetic Sutras"]) == 7
    assert len(SUTRA_DOMAIN_IDS["Algebraic Sutras"]) == 9
    assert set(TRADITIONAL_NAMES) == IMPLEMENTED_SUTRA_IDS


def test_library_search_matches_names_sanskrit_applications_and_ids() -> None:
    knowledge_base = KnowledgeBase.load()
    cases = (
        ("S07", "Ānurūpye Śūnyamanyat"),
        ("S10", "Calana-Kalanābhyām"),
        ("S16", "गुणितसमुच्चयः"),
        ("S10", "successive differentials"),
        ("S15", "S15"),
    )

    for sutra_id, query in cases:
        sutra = knowledge_base.get_sutra(sutra_id)
        assert sutra_matches_query(
            sutra, query, TRADITIONAL_NAMES[sutra_id]
        )
        assert not sutra_matches_query(
            sutra, "no matching sutra", TRADITIONAL_NAMES[sutra_id]
        )


def test_library_renders_all_cards_and_opens_selected_sutra_in_solver() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["active_page"] = "Sutra Library"
    app.run()

    assert not app.exception
    card_ids = _rendered_card_ids(app)
    assert len(card_ids) == 16
    assert len(set(card_ids)) == 16
    assert set(card_ids) == IMPLEMENTED_SUTRA_IDS

    markup = "\n".join(element.value for element in app.markdown)
    assert "Arithmetic Sutras" in markup
    assert "Algebraic Sutras" in markup
    assert "Trigonometric Sutras" not in markup
    assert "sx-library-arrow" not in markup
    library_buttons = [
        button for button in app.button if button.key.startswith("library_select_")
    ]
    assert len(library_buttons) == 16
    assert {button.label for button in library_buttons} == {"Use Sutra"}
    assert {
        button.key.removeprefix("library_select_") for button in library_buttons
    } == IMPLEMENTED_SUTRA_IDS

    next(
        button for button in app.button if button.key == "library_select_S05"
    ).click().run()

    assert not app.exception
    assert app.session_state["selected_method"] == "Method 04 — Ekādhikena Pūrveṇa"
    assert app.session_state["active_page"] == "Solver"

    for page in ("History", "About", "Solver"):
        next(button for button in app.button if button.label == page).click().run()
        assert not app.exception
        assert app.session_state["active_page"] == page


def test_library_search_filters_cards_and_shows_empty_state() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["active_page"] = "Sutra Library"
    app.run()

    search_cases = (
        ("Ānurūpye Śūnyamanyat", ["S07"]),
        ("ऊर्ध्वतिर्यग्भ्याम्", ["S03"]),
        ("successive differentials", ["S10", "S17"]),
        ("S15", ["S15"]),
    )
    for query, expected_ids in search_cases:
        app.text_input[0].set_value(query).run()
        assert not app.exception
        assert set(_rendered_card_ids(app)) == set(expected_ids)

    app.text_input[0].set_value("not-a-sutra").run()
    assert not app.exception
    assert _rendered_card_ids(app) == []
    assert any(
        "No Sutras match your search" in element.value for element in app.markdown
    )


def test_each_library_button_selects_its_matching_existing_sutra() -> None:
    app = AppTest.from_file(Path(__file__).parents[1] / "main.py")
    app.session_state["active_page"] = "Sutra Library"
    app.run()

    for method_label, sutra_id in METHOD_ORDER:
        next(
            button
            for button in app.button
            if button.key == f"library_select_{sutra_id}"
        ).click().run()

        assert not app.exception
        assert app.session_state["selected_method"] == method_label
        assert app.session_state["active_page"] == "Solver"

        next(button for button in app.button if button.label == "Sutra Library").click().run()
        assert not app.exception
        assert app.session_state["active_page"] == "Sutra Library"
