from main import METHOD_METADATA, build_pipeline, format_step_presentation


def test_frontend_builds_both_method_pipelines() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S03")
    solution = solver.solve(652, 43)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert sanskrit.sanskrit == "ऊर्ध्वतिर्यग्भ्याम्"
    assert sanskrit.transliteration == "Ūrdhva-tiryagbhyām"
    assert sanskrit.translation == "vertically and cross-wise"
    assert solution.result == 28036
    assert explanation.steps[0].operation == "alignment"
    assert explanation.steps[1].operation == "vertical_crosswise"
    product_expression, product_value = format_step_presentation(explanation.steps[1])
    assert product_expression == (
        "Units: 2 × 3 = 6<br>"
        "Tens: 5 × 3 + 2 × 4 = 15 + 8 = 23<br>"
        "Hundreds: 6 × 3 + 5 × 4 + 2 × 0 = 18 + 20 + 0 = 38<br>"
        "Thousands: 6 × 4 + 5 × 0 = 24 + 0 = 24<br>"
        "Ten-thousands: 6 × 0 = 0"
    )
    assert product_value == ""
    assert "position" not in product_expression
    assert "Nikhilam components" not in explanation.steps[5].explanation

    _, _, nikhilam_solver, _ = build_pipeline("S02")
    assert nikhilam_solver.solve(98, 97).result == 9506


def test_method_metadata_separates_implementation_order_from_sutra_id() -> None:
    assert METHOD_METADATA["S02"] == {
        "implementation_method_number": 1,
        "sutra_number": None,
        "sutra_id": "S02",
        "display_name": "Nikhilam Navatashcaramam Dashatah",
    }
    assert METHOD_METADATA["S03"] == {
        "implementation_method_number": 2,
        "sutra_number": None,
        "sutra_id": "S03",
        "display_name": "Ūrdhva-Tiryagbhyām",
    }
    assert METHOD_METADATA["S04"] == {
        "implementation_method_number": 3,
        "sutra_number": 4,
        "sutra_id": "S04",
        "display_name": "Parāvartya Yojayet",
    }


def test_frontend_routes_method_04_to_division_pipeline() -> None:
    sanskrit, mathematics, solver, generator = build_pipeline("S04")
    solution = solver.solve(1234, 112)
    explanation = generator.generate(sanskrit, mathematics, solution)

    assert mathematics.primary_operation == "division"
    assert solution.quotient == 11
    assert solution.remainder == 2
    assert explanation.final_answer == {"quotient": 11, "remainder": 2}
