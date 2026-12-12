"""Streamlit entry point for Sutrix AI.

This module owns page configuration and orchestration only: building the
existing decoder/reasoning/solver/explanation pipeline, wiring Streamlit
widgets to it, and routing structured results to the render functions in
`ui/components.py`. No sutra interpretation, mathematics, or explanation
logic lives here — all of it is delegated to the existing backend
packages, unchanged.
"""

from html import escape

import streamlit as st
from math import isqrt

from decoder import SanskritInterpreter, SutraDecoder
from explanation import ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
	NikhilamSolver,
	ParavartyaYojayetSolver,
	SolverError,
	UrdhvaTiryagbhyamSolver,
	EkadhikenaPurvenaSolver,
	SunyamSamyasamuccayeSolver,
	AnurupyeShunyamanyatSolver,
	SankalanaVyavakalanabhyamSolver,
	PurnapurnabhyamSolver,
	CalanaKalanabhyamSolver,
	VyastiSamastiSolver,
	SesanyankenacaramenSolver,
	SopantyadvayamantyamSolver,
	SopantyadvayamantyamApplicabilityError,
	EkanyunenaPurvenaSolver,
	YavadunamSolver,
	GunitasamuccayaSolver,
	GunakasamuccayaSolver,
)
from ui import components
from ui.auto_solver import render_auto_solver_page
from ui.home import render_home_page
from ui.copy import build_result_summary
from ui.solution_graph import (
	clear_solution_graph_state,
	render_solution_graph_entry,
	render_solution_graph_workspace,
)
from ui.styles import base_css
from ui.sutra_library import (
	SUTRA_DOMAIN_IDS,
	TRADITIONAL_NAMES,
	sutra_matches_query,
)


METHOD_METADATA = {
	"S02": {
		"implementation_method_number": 1,
		"sutra_number": None,
		"sutra_id": "S02",
		"display_name": "Nikhilam Navatashcaramam Dashatah",
	},
	"S03": {
		"implementation_method_number": 2,
		"sutra_number": None,
		"sutra_id": "S03",
		"display_name": "Ūrdhva-Tiryagbhyām",
	},
	"S04": {
		"implementation_method_number": 3,
		"sutra_number": 4,
		"sutra_id": "S04",
		"display_name": "Parāvartya Yojayet",
	},
	"S05": {
		"implementation_method_number": 4,
		"sutra_number": None,
		"sutra_id": "S05",
		"display_name": "Ekādhikena Pūrveṇa",
	},
	"S06": {
		"implementation_method_number": 5,
		"sutra_number": 5,
		"sutra_id": "S06",
		"display_name": "Śūnyam Sāmyasamuccaye",
	},
	"S07": {
		"implementation_method_number": 6,
		"sutra_number": 6,
		"sutra_id": "S07",
		"display_name": "Anurupye Shunyamanyat",
	},
	"S08": {
		"implementation_method_number": 7,
		"sutra_number": 7,
		"sutra_id": "S08",
		"display_name": "Sankalana-Vyavakalanabhyam",
	},
	"S09": {
		"implementation_method_number": 8,
		"sutra_number": 8,
		"sutra_id": "S09",
		"display_name": "Pūrṇāpūrṇābhyām",
	},
	"S10": {
		"implementation_method_number": 9,
		"sutra_number": 9,
		"sutra_id": "S10",
		"display_name": "Calana-Kalanābhyām",
	},
	"S11": {
		"implementation_method_number": 10,
		"sutra_number": 11,
		"sutra_id": "S11",
		"display_name": "Vyaṣṭi-Samaṣṭi",
	},
	"S12": {
		"implementation_method_number": 11,
		"sutra_number": 12,
		"sutra_id": "S12",
		"display_name": "Śeṣāṇyaṅkena Carameṇa",
	},
	"S13": {
		"implementation_method_number": 12,
		"sutra_number": 13,
		"sutra_id": "S13",
		"display_name": "Sopāntyadvayamantyam",
	},
	"S14": {
		"implementation_method_number": 13,
		"sutra_number": 14,
		"sutra_id": "S14",
		"display_name": "Ekanyūnena Pūrveṇa",
	},
	"S15": {
		"implementation_method_number": 14,
		"sutra_number": 10,
		"sutra_id": "S15",
		"display_name": "Yāvadūnam",
	},
	"S16": {
		"implementation_method_number": 15,
		"sutra_number": 15,
		"sutra_id": "S16",
		"display_name": "Guṇitasamuccayaḥ",
	},
	"S17": {
		"implementation_method_number": 16,
		"sutra_number": 16,
		"sutra_id": "S17",
		"display_name": "Guṇakasamuccayaḥ",
	},
}

METHOD_ORDER = (
	("Method 01 — Nikhilam Navatashcaramam Dashatah", "S02"),
	("Method 02 — Ūrdhva-Tiryagbhyām", "S03"),
	("Method 03 — Parāvartya Yojayet", "S04"),
	("Method 04 — Ekādhikena Pūrveṇa", "S05"),
	("Method 05 — Śūnyam Sāmyasamuccaye", "S06"),
	("Method 06 — Anurupye Shunyamanyat", "S07"),
	("Method 07 — Sankalana-Vyavakalanabhyam", "S08"),
	("Method 08 — Pūrṇāpūrṇābhyām", "S09"),
	("Method 09 — Calana-Kalanābhyām", "S10"),
	("Method 10 — Vyaṣṭi-Samaṣṭi", "S11"),
	("Method 11 — Śeṣāṇyaṅkena Carameṇa", "S12"),
	("Method 12 — Sopāntyadvayamantyam", "S13"),
	("Method 13 — Ekanyūnena Pūrveṇa", "S14"),
	("Method 14 — Yāvadūnam", "S15"),
	("Method 15 — Guṇitasamuccayaḥ", "S16"),
	("Method 16 — Guṇakasamuccayaḥ", "S17"),
)
IMPLEMENTED_SUTRA_IDS = frozenset(METHOD_METADATA)

DEFAULT_PAGE = "Solver"
NAV_ITEMS = ("Home", "Auto Solver", "Solver", "Sutra Library", "History", "About")


st.set_page_config(
	page_title="Sutrix AI | Vedic Mathematics Reasoning Engine",
	page_icon="∴",
	layout="wide",
	initial_sidebar_state="expanded",
)


def inject_styles() -> None:
	st.markdown(base_css(), unsafe_allow_html=True)


def _current_page() -> str:
	page = st.session_state.get("active_page", DEFAULT_PAGE)
	if page not in NAV_ITEMS:
		st.session_state["active_page"] = DEFAULT_PAGE
		return DEFAULT_PAGE
	return page


def _record_history_entry(method_label: str, sutra_id: str, operand_a: int | str, operand_b: int | str, result: str, verified: bool) -> None:
	history = st.session_state.setdefault("history", [])
	history.insert(
		0,
		{
			"method": method_label,
			"sutra_id": sutra_id,
			"input_a": operand_a,
			"input_b": operand_b,
			"result": result,
			"verified": verified,
		},
	)
	st.session_state["history"] = history[:20]


def _is_nikhilam_applicable(operand_a: int, operand_b: int) -> tuple[bool, str, str | None]:
	if operand_a < 0 or operand_b < 0:
		return False, "This sutra is not suitable for negative inputs.", "Ūrdhva-Tiryagbhyām"
	base = NikhilamSolver.select_base_for_operands(operand_a, operand_b)
	deviation_a = abs(operand_a - base)
	deviation_b = abs(operand_b - base)
	threshold = max(8, base * 0.25)
	if max(deviation_a, deviation_b) <= threshold:
		return True, "", None
	message = (
		"This sutra is not suitable for these inputs. Nikhilam is intended when both numbers are close to a convenient power-of-ten base, "
		f"such as 98 × 97 around 100. For {operand_a} and {operand_b}, the selected power-of-ten base is {base} with deviations "
		f"({operand_a - base:+d}, {operand_b - base:+d}), which is not a convenient Nikhilam fit."
	)
	return False, message, "Ūrdhva-Tiryagbhyām"


def _is_paravartya_applicable(operand_a: int, operand_b: int) -> tuple[bool, str, str | None]:
	if operand_b == 0:
		return False, "This sutra is not suitable for these inputs because the divisor is zero.", "Use a valid non-zero divisor."
	if operand_b < 10 or str(operand_b)[0] != "1":
		return (
			False,
			"This sutra is not suitable for these inputs. Parāvartya Yojayet is implemented for supported divisors whose leading digit is 1.",
			"Recommended method: use a divisor with leading digit 1 or choose a suitable general division approach.",
		)
	return True, "", None


def _is_ekadhikena_applicable(operand_a: int, operand_b: int) -> tuple[bool, str, str | None]:
	if operand_a != operand_b:
		return False, "Ekādhikena Pūrveṇa applies only when the operation is squaring; enter the same number twice.", None
	if operand_a % 10 != 5:
		return False, f"Ekādhikena Pūrveṇa applies only to squaring numbers ending in digit 5; {operand_a} is not applicable.", None
	return True, "", None


def _is_sunyam_applicable(
	left_coefficient: int,
	left_constant: int,
	right_coefficient: int | None,
	right_constant: int | None,
) -> tuple[bool, str, str | None]:
	if right_coefficient is None or right_constant is None:
		return False, "Enter all four values for A(x + p) = B(x + q).", None
	values = (left_coefficient, left_constant, right_coefficient, right_constant)
	if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
		return False, "Śūnyam Sāmyasamuccaye requires integer equation values.", None
	if left_coefficient == 0 or right_coefficient == 0:
		return (
			False,
			"Śūnyam Sāmyasamuccaye currently requires non-zero outer coefficients in A(x + p) = B(x + q).",
			None,
		)
	if left_constant != right_constant:
		return (
			False,
			"This sutra is not suitable because the two linear factors must be identical: x + p must equal x + q.",
			None,
		)
	if left_coefficient == right_coefficient:
		return (
			False,
			"A must not be equal to B. For Śūnyam Sāmyasamuccaye, A ≠ B is required.",
			None,
		)
	return True, "", None


def _is_anurupye_applicable(
	coefficient_a: int,
	coefficient_b: int,
	constant_c: int,
	coefficient_d: int | None,
	coefficient_e: int | None,
	constant_f: int | None,
) -> tuple[bool, str, str | None]:
	if coefficient_d is None or coefficient_e is None or constant_f is None:
		return False, "Enter all six values for ax + by = c and dx + ey = f.", None
	values = (coefficient_a, coefficient_b, constant_c, coefficient_d, coefficient_e, constant_f)
	if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
		return False, "Anurupye Shunyamanyat requires integer equation values.", None
	if coefficient_a == 0 or coefficient_d == 0:
		return False, "Anurupye Shunyamanyat requires non-zero x coefficients a and d.", None
	if coefficient_a * constant_f != constant_c * coefficient_d:
		if coefficient_b * constant_f == constant_c * coefficient_e:
			return False, "The alternate orientation deriving x = 0 is outside the supported S07 scope.", None
		return False, "S07 does not apply because the x-coefficients and constants are not proportional.", None
	if coefficient_b * coefficient_d == coefficient_e * coefficient_a:
		return False, "S07 does not apply because both equations are fully proportional.", None
	if constant_c % coefficient_a != 0:
		return False, "S07 initial scope requires c / a to be an integer.", None
	return True, "", None


def _s07_ui_validation_message(
	coefficient_a: int,
	coefficient_b: int,
	constant_c: int,
	coefficient_d: int,
	coefficient_e: int,
	constant_f: int,
	fallback: str,
) -> str:
	if coefficient_a == 0 or coefficient_d == 0:
		return (
			"Required: a and d must be non-zero. "
			f"Current: a = {coefficient_a}, d = {coefficient_d}."
		)
	if coefficient_a * constant_f != constant_c * coefficient_d:
		return (
			"Required: a × f = c × d. "
			f"Current: {coefficient_a} × {constant_f} = "
			f"{coefficient_a * constant_f}; {constant_c} × {coefficient_d} = "
			f"{constant_c * coefficient_d}."
		)
	if coefficient_b * coefficient_d == coefficient_a * coefficient_e:
		return (
			"Required: b × d ≠ a × e. "
			f"Current: {coefficient_b} × {coefficient_d} = "
			f"{coefficient_b * coefficient_d}; {coefficient_a} × {coefficient_e} = "
			f"{coefficient_a * coefficient_e} (fully proportional)."
		)
	if constant_c % coefficient_a != 0:
		return (
			"Required: c ÷ a must be an integer. "
			f"Current: {constant_c} ÷ {coefficient_a} is not an integer."
		)
	return fallback


def _is_sankalana_applicable(
	coefficient_a: int,
	coefficient_b: int,
	constant_c: int,
	constant_d: int | None,
) -> tuple[bool, str, str | None]:
	if constant_d is None:
		return False, "Enter all four values for ax + by = c and bx + ay = d.", None
	values = (coefficient_a, coefficient_b, constant_c, constant_d)
	if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
		return False, "Sankalana-Vyavakalanabhyam requires integer equation values.", None
	if coefficient_a + coefficient_b == 0:
		return False, "S08 requires a + b to be non-zero so addition can determine x + y.", None
	if coefficient_a - coefficient_b == 0:
		return False, "S08 requires a - b to be non-zero so subtraction can determine x - y.", None
	if (constant_c + constant_d) % (coefficient_a + coefficient_b) != 0:
		return False, "S08 requires (c + d) / (a + b) to be an integer.", None
	if (constant_c - constant_d) % (coefficient_a - coefficient_b) != 0:
		return False, "S08 requires (c - d) / (a - b) to be an integer.", None
	sum_value = (constant_c + constant_d) // (coefficient_a + coefficient_b)
	difference_value = (constant_c - constant_d) // (coefficient_a - coefficient_b)
	if (sum_value + difference_value) % 2 != 0 or (sum_value - difference_value) % 2 != 0:
		return False, "S08 requires the resulting x and y values to be integers.", None
	return True, "", None


def _is_purnapurnabhyam_applicable(
	coefficient_a: int,
	coefficient_b: int,
	constant_c: int,
) -> tuple[bool, str, str | None]:
	values = (coefficient_a, coefficient_b, constant_c)
	if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
		return False, "Pūrṇāpūrṇābhyām requires integer cubic coefficients.", None
	if (-coefficient_a) % 3 != 0:
		return False, "S09 Pūrṇāpūrṇābhyām is not applicable to this equation under the current supported completion pattern.", None
	shift = -coefficient_a // 3
	k = 3 * shift * shift - coefficient_b
	residual = constant_c - 2 * shift**3 + coefficient_b * shift
	if residual != 0 or k < 0 or isqrt(k) ** 2 != k:
		return False, "S09 Pūrṇāpūrṇābhyām is not applicable to this equation under the current supported completion pattern.", None
	return True, "", None


def _is_calana_kalanabhyam_applicable(
	coefficient_a: int,
	coefficient_b: int,
	coefficient_c: int,
	constant_d: int | None,
) -> tuple[bool, str, str | None]:
	if constant_d is None:
		return False, "Enter all four coefficients as integers (whole numbers); negative values are allowed.", None
	values = (coefficient_a, coefficient_b, coefficient_c, constant_d)
	if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
		return False, "Enter all four coefficients as integers (whole numbers); negative values are allowed.", None
	if coefficient_a == 0:
		return False, "The leading coefficient a must be non-zero because the input must be a cubic (degree-3) polynomial.", None
	return True, "", None


def _is_sesanyankenacaramen_applicable(denominator: int, _unused: int) -> tuple[bool, str, str | None]:
	if isinstance(denominator, bool) or not isinstance(denominator, int):
		return False, "S12 requires an integer denominator D for 1/D.", None
	if denominator <= 1:
		return False, "S12 applies only to denominators greater than 1 for 1/D.", None
	if denominator % 2 == 0 or denominator % 5 == 0:
		return False, "S12 requires a denominator not divisible by 2 or 5 so that 1/D is purely recurring.", None
	return True, "", None


def _is_sopantyadvayamantyam_applicable(equation: str, _unused: int = 0) -> tuple[bool, str, str | None]:
	"""Use S13's strict parser as the UI applicability boundary."""
	try:
		from solvers import parse_s13_equation

		parse_s13_equation(equation)
	except (SopantyadvayamantyamApplicabilityError, SolverError, TypeError) as error:
		return False, str(error), None
	return True, "", None


def _is_ekanyunena_applicable(multiplicand: int, multiplier: int) -> tuple[bool, str, str | None]:
	if isinstance(multiplicand, bool) or not isinstance(multiplicand, int) or multiplicand <= 0:
		return False, "S14 requires a positive integer multiplicand.", None
	if isinstance(multiplier, bool) or not isinstance(multiplier, int) or multiplier <= 0:
		return False, "S14 requires a positive integer multiplier consisting entirely of digit 9.", None
	if any(digit != "9" for digit in str(multiplier)):
		return False, "S14 applies only when the multiplier consists entirely of digit 9 (9, 99, 999, ...).", None
	return True, "", None


def _is_yavadunam_applicable(number: int, _unused: int = 0) -> tuple[bool, str, str | None]:
	try:
		YavadunamSolver.validate_applicability(number)
	except SolverError as error:
		return False, str(error), None
	return True, "", None


def check_sutra_applicability(
	sutra_id: str,
	operand_a: int | str,
	operand_b: int,
	operand_c: int | None = None,
	operand_d: int | None = None,
	operand_e: int | None = None,
	operand_f: int | None = None,
) -> tuple[bool, str, str | None]:
	if sutra_id == "S02":
		return _is_nikhilam_applicable(operand_a, operand_b)
		return True, "", None
	if sutra_id == "S04":
		return _is_paravartya_applicable(operand_a, operand_b)
	if sutra_id == "S05":
		return _is_ekadhikena_applicable(operand_a, operand_b)
	if sutra_id == "S06":
		return _is_sunyam_applicable(operand_a, operand_b, operand_c, operand_d)
	if sutra_id == "S07":
		return _is_anurupye_applicable(operand_a, operand_b, operand_c, operand_d, operand_e, operand_f)
	if sutra_id == "S08":
		return _is_sankalana_applicable(operand_a, operand_b, operand_c, operand_d)
	if sutra_id == "S09":
		return _is_purnapurnabhyam_applicable(operand_a, operand_b, operand_c)
	if sutra_id == "S10":
		return _is_calana_kalanabhyam_applicable(operand_a, operand_b, operand_c, operand_d)
	if sutra_id == "S12":
		return _is_sesanyankenacaramen_applicable(operand_a, operand_b)
	if sutra_id == "S13":
		return _is_sopantyadvayamantyam_applicable(operand_a, operand_b)
	if sutra_id == "S14":
		return _is_ekanyunena_applicable(operand_a, operand_b)
	if sutra_id == "S15":
		return _is_yavadunam_applicable(operand_a, operand_b)
	if sutra_id == "S17":
		applicable, message = GunakasamuccayaSolver.validate_applicability(
			str(operand_a)
		)
		return applicable, message, None
	return True, "", None


@st.cache_resource
def build_pipeline(sutra_id: str):
	"""Build the existing interpretation/solver/explanation pipeline for a sutra.

	Unchanged in behaviour from the original implementation: this only
	wires together the existing `decoder`, `reasoning`, `solvers`, and
	`explanation` packages. No new computation is introduced here.
	"""
	knowledge_base = KnowledgeBase.load()
	decoded = SutraDecoder(knowledge_base).decode(sutra_id)
	sanskrit = SanskritInterpreter().interpret(decoded)
	mathematics = MathematicalInterpreter().interpret(decoded)
	solver = (
		NikhilamSolver(mathematics)
		if sutra_id == "S02"
		else UrdhvaTiryagbhyamSolver(mathematics)
		if sutra_id == "S03"
		else ParavartyaYojayetSolver(mathematics)
		if sutra_id == "S04"
		else SunyamSamyasamuccayeSolver(mathematics)
		if sutra_id == "S06"
		else AnurupyeShunyamanyatSolver(mathematics)
		if sutra_id == "S07"
		else SankalanaVyavakalanabhyamSolver(mathematics)
		if sutra_id == "S08"
		else PurnapurnabhyamSolver(mathematics)
		if sutra_id == "S09"
		else CalanaKalanabhyamSolver(mathematics)
		if sutra_id == "S10"
		else VyastiSamastiSolver(mathematics)
		if sutra_id == "S11"
		else SesanyankenacaramenSolver(mathematics)
		if sutra_id == "S12"
		else SopantyadvayamantyamSolver(mathematics)
		if sutra_id == "S13"
		else EkanyunenaPurvenaSolver(mathematics)
		if sutra_id == "S14"
		else YavadunamSolver(mathematics)
		if sutra_id == "S15"
		else GunitasamuccayaSolver(mathematics)
		if sutra_id == "S16"
		else GunakasamuccayaSolver(mathematics)
		if sutra_id == "S17"
		else EkadhikenaPurvenaSolver(mathematics)
	)
	return (
		sanskrit,
		mathematics,
		solver,
		ExplanationGenerator(),
	)


def format_step_presentation(step) -> tuple[str, str]:
	"""Turn internal S03 product terms into readable positional calculations.

	Unchanged from the original implementation — purely a display
	formatting helper for one step's already-computed solver output.
	"""
	if step.operation != "vertical_crosswise":
		return step.expression, components.format_display_value(step.computed_value)

	terms_by_position = step.computed_value
	position_names = ("Units", "Tens", "Hundreds", "Thousands", "Ten-thousands")
	lines = []
	for position, terms in enumerate(terms_by_position):
		ordered_terms = sorted(terms, key=lambda term: term["left_index"])
		products = [
			f'{term["left_digit"]} × {term["right_digit"]}'
			for term in ordered_terms
		]
		values = [str(term["product"]) for term in ordered_terms]
		label = position_names[position] if position < len(position_names) else f"10^{position}"
		calculation = " + ".join(products)
		if len(values) > 1:
			calculation += f' = {" + ".join(values)}'
		calculation += f' = {sum(term["product"] for term in ordered_terms)}'
		lines.append(f"{label}: {calculation}")
	return "<br>".join(lines), ""


def _operand_labels(sutra_id: str) -> tuple[str, str, str]:
	if sutra_id == "S04":
		return "Dividend", "Divisor", "÷"
	if sutra_id == "S14":
		return "Multiplicand", "All-9 multiplier", "×"
	if sutra_id == "S15":
		return "Number", "", "²"
	if sutra_id == "S16":
		return "Polynomial", "Known factor", "="
	return "First number", "Second number", "×"


def _sunyam_input_labels() -> tuple[str, str, str, str]:
	return "A", "p", "B", "q"


def _render_nav_bar(is_verified: bool) -> None:
	page = _current_page()
	with st.sidebar:
		st.markdown(
			'<div class="sx-sidebar-brand">'
			'<span class="sx-brand-glyph">सू</span>'
			'<div><div class="sx-brand-name">Sutrix<span>AI</span></div>'
			'<div class="sx-brand-sub">Explainable Framework for Vedic Mathematical Sutras</div></div>'
			'</div>',
			unsafe_allow_html=True,
		)
		for item in NAV_ITEMS:
			if item == "About":
				st.markdown('<hr class="sx-sidebar-divider">', unsafe_allow_html=True)
			if st.button(
				item,
				key=f"nav_{item}",
				width="stretch",
				type="primary" if item == page else "secondary",
			):
				st.session_state["active_page"] = item
				st.rerun()

	badge_class = "sx-badge-verified" if is_verified else "sx-badge-neutral"
	badge_text = "✓ Verified<br>Explainable Result" if is_verified else "Verified<br>Explainable Result"
	st.markdown(
		f'<div class="sx-status-row"><div class="{badge_class}">{badge_text}</div></div>',
		unsafe_allow_html=True,
	)


def _render_history_page() -> None:
	st.markdown('<div class="sx-page-header">History</div>', unsafe_allow_html=True)
	history = st.session_state.get("history", [])
	if not history:
		st.info("No successful solves have been recorded yet.")
		return
	rows = [
		{
			"Input 1": str(item["input_a"]),
			"Input 2": str(item["input_b"]),
			"Sutra": item["method"],
			"Result": item["result"],
			"Verified": "Verified" if item["verified"] else "Not verified",
		}
		for item in history
	]
	st.dataframe(rows, width="stretch", hide_index=True)


def _render_about_page() -> None:
	st.markdown('<div class="sx-page-header">About</div>', unsafe_allow_html=True)
	st.markdown(
		"""
		<div class="sx-info-block">
			<p><strong>Sutrix AI</strong> is an explainable Vedic mathematics assistant that combines source-grounded sutra knowledge with structured solver traces and independent verification.</p>
			<p>Each method is presented as a supported reasoning workflow: interpret the sutra, apply the appropriate arithmetic rule, and show every calculation step in a readable way.</p>
			<p>Our approach is grounded in the project’s knowledge base and solver implementations, and every result is checked against an independent conventional calculation.</p>
		</div>
		""",
		unsafe_allow_html=True,
	)
	st.markdown(
		"""
		<div class="sx-info-grid">
			<div class="sx-info-card"><h4>Vedic mathematics</h4><p>Uses sutra-based procedures for multiplication and division.</p></div>
			<div class="sx-info-card"><h4>Source-grounded</h4><p>Knowledge is derived from the existing project knowledge base and decoder output.</p></div>
			<div class="sx-info-card"><h4>Step-by-step</h4><p>Each solution explains the logic used by the selected method.</p></div>
			<div class="sx-info-card"><h4>Verified</h4><p>Final answers are compared against independent arithmetic checks.</p></div>
		</div>
		""",
		unsafe_allow_html=True,
	)


def _render_sutra_library_page(knowledge_base: KnowledgeBase) -> None:
	st.markdown(
		'<div class="sx-page-header sx-library-title">Sutra Library</div>',
		unsafe_allow_html=True,
	)
	title_col, search_col = st.columns([1.25, 1])
	with title_col:
		st.markdown(
			'<div class="sx-page-subtitle">Explore all 16 implemented Vedic Sutras, '
			'organized by mathematical domain.</div>',
			unsafe_allow_html=True,
		)
	with search_col:
		search_query = st.text_input(
			"Search Sutras",
			placeholder="Search by name, Sanskrit, application, or ID",
			label_visibility="collapsed",
			key="sutra_library_search",
		)

	method_map = {sutra_id: label for label, sutra_id in METHOD_ORDER}
	sections = []
	for domain, sutra_ids in SUTRA_DOMAIN_IDS.items():
		sutras = [
			knowledge_base.get_sutra(sutra_id)
			for sutra_id in sutra_ids
		]
		matches = [
			sutra
			for sutra in sutras
			if sutra_matches_query(
				sutra, search_query, TRADITIONAL_NAMES[sutra.sutra_id]
			)
		]
		sections.append((domain, matches))

	if search_query.strip() and not any(matches for _, matches in sections):
		st.markdown(
			'<div class="sx-library-empty">No Sutras match your search. '
			'Try a different name, application, or ID.</div>',
			unsafe_allow_html=True,
		)
		return

	for domain, sutras in sections:
		is_arithmetic = domain == "Arithmetic Sutras"
		icon = "∑" if is_arithmetic else "x²"
		slug = "arithmetic" if is_arithmetic else "algebraic"
		description = (
			"Sutras for arithmetic operations, multiplication, and numerical computation."
			if is_arithmetic
			else "Sutras for equations, polynomials, and algebraic expression manipulation."
		)
		with st.container(key=f"sx-library-{slug}"):
			st.markdown(
				f"""
				<div class="sx-library-heading">
					<div class="sx-library-domain-icon">{icon}</div>
					<div class="sx-library-domain-copy">
						<div class="sx-library-domain-title">{domain}</div>
						<div class="sx-library-domain-description">{description}</div>
					</div>
					<div class="sx-library-count">{len(SUTRA_DOMAIN_IDS[domain])} Sutras</div>
				</div>
				""",
				unsafe_allow_html=True,
			)
			if not sutras:
				st.markdown(
					'<div class="sx-library-no-domain-matches">No matching Sutras in this domain.</div>',
					unsafe_allow_html=True,
				)
				continue
			columns = st.columns(4)
			for index, sutra in enumerate(sutras):
				application_description = sutra.mathematical_interpretation.get(
					"principle", ""
				)
				with columns[index % len(columns)]:
					with st.container(key=f"sx-library-card-{sutra.sutra_id}"):
						st.markdown(
							f"""
							<div class="sx-lib-card">
								<div class="sx-library-card-top">
									<span class="sx-library-id">{escape(sutra.sutra_id)}</span>
								</div>
								<div class="sx-library-sanskrit">{escape(sutra.sanskrit)}</div>
								<div class="sx-library-transliteration">{escape(TRADITIONAL_NAMES[sutra.sutra_id])}</div>
								<div class="sx-library-description">{escape(str(application_description))}</div>
							</div>
							""",
							unsafe_allow_html=True,
						)
						if st.button(
							"Use Sutra",
							key=f"library_select_{sutra.sutra_id}",
							help=f"Open {TRADITIONAL_NAMES[sutra.sutra_id]} in the Solver",
							width="stretch",
						):
							st.session_state["selected_method"] = method_map[sutra.sutra_id]
							st.session_state["active_page"] = "Solver"
							st.rerun()


def main() -> None:
	inject_styles()

	knowledge_base = KnowledgeBase.load()
	if "active_page" not in st.session_state:
		st.session_state["active_page"] = DEFAULT_PAGE

	page = _current_page()
	method_choice = st.session_state.get("selected_method", "Method 01 — Nikhilam Navatashcaramam Dashatah")
	method_label = method_choice
	sutra_id = {label: sutra_id for label, sutra_id in METHOD_ORDER}[method_label]
	if page == "Solver":
		active_graph_sutra = st.session_state.get("_manual_graph_active_sutra")
		if active_graph_sutra != sutra_id:
			clear_solution_graph_state("manual_graph_")
			st.session_state["_manual_graph_active_sutra"] = sutra_id
	sutra = knowledge_base.get_sutra(sutra_id)

	try:
		sanskrit, mathematics, solver, generator = build_pipeline(sutra_id)
	except Exception as error:
		st.error(f"Unable to initialize the selected knowledge pipeline: {error}")
		st.stop()

	solution_key = f"solution_{sutra_id}"
	explanation_key = f"explanation_{sutra_id}"
	error_key = f"error_{sutra_id}"
	last_explanation = st.session_state.get(explanation_key)
	last_error = st.session_state.get(error_key)

	_render_nav_bar(is_verified=last_explanation is not None and last_explanation.verification["verified"])

	if page == "Home":
		render_home_page()
		return
	if page == "Auto Solver":
		render_auto_solver_page(
			knowledge_base=knowledge_base,
			check_applicability=check_sutra_applicability,
			build_pipeline=build_pipeline,
			format_step=format_step_presentation,
			record_history=_record_history_entry,
			method_labels={sutra_id: label for label, sutra_id in METHOD_ORDER},
		)
		return
	if page == "Sutra Library":
		_render_sutra_library_page(knowledge_base)
		return
	if page == "History":
		_render_history_page()
		return
	if page == "About":
		_render_about_page()
		return

	first_label, second_label, operator_symbol = _operand_labels(sutra_id)
	first_key, second_key = f"operand_a_{sutra_id}", f"operand_b_{sutra_id}"
	presets = components.example_pairs(sutra_id)
	default_first, default_second = (
		(97, 0) if sutra_id == "S15" else presets[0] if presets else (0, 0)
	)
	if first_key not in st.session_state:
		st.session_state[first_key] = default_first
	if second_key not in st.session_state:
		st.session_state[second_key] = default_second
	if sutra_id == "S15":
		st.session_state.setdefault(f"operation_{sutra_id}", "Square")
	if sutra_id == "S16":
		st.session_state.setdefault(
			f"operation_{sutra_id}", "Verify factorization"
		)
		st.session_state.setdefault(
			f"factors_{sutra_id}", "(x + 1), (x + 2), (x + 3)"
		)
		st.session_state.setdefault(
			f"polynomial_{sutra_id}", "x^3 + 6x^2 + 11x + 6"
		)
		st.session_state.setdefault(f"known_factor_{sutra_id}", "x + 1")
	if sutra_id == "S17":
		st.session_state.setdefault(
			f"factorized_polynomial_{sutra_id}",
			"(x + 1)(x + 2)(x + 3)(x + 4)",
		)
		st.session_state.setdefault(f"expanded_polynomial_{sutra_id}", "")
	if sutra_id == "S11":
		st.session_state.setdefault(
			f"equation_{sutra_id}", "(x+7)^4 + (x+5)^4 = 706"
		)
	if sutra_id == "S13":
		st.session_state.setdefault(
			f"equation_{sutra_id}",
			"1/((x+2)(x+3)) + 1/((x+2)(x+4)) = 1/((x+2)(x+5)) + 1/((x+3)(x+4))",
		)
	if sutra_id == "S06":
		st.session_state.setdefault(f"operand_c_{sutra_id}", 7)
		st.session_state.setdefault(f"operand_d_{sutra_id}", 1)
	if sutra_id == "S07":
		for key, value in {
			f"operand_c_{sutra_id}": 10,
			f"operand_d_{sutra_id}": 4,
			f"operand_e_{sutra_id}": 5,
			f"operand_f_{sutra_id}": 20,
		}.items():
			st.session_state.setdefault(key, value)
	if sutra_id == "S08":
		st.session_state.setdefault(f"operand_c_{sutra_id}", 13)
		st.session_state.setdefault(f"operand_d_{sutra_id}", 12)

	left_col, center_col, right_col = st.columns([1, 1.25, 1], gap="medium")

	with left_col:
		st.markdown('<div class="sx-card">', unsafe_allow_html=True)
		st.markdown(
			'<div class="sx-card-title" style="margin-bottom:.4rem;">Method</div>'
			'<div class="sx-card-sub" style="margin-bottom:.6rem;">Choose the sutra to solve with</div>',
			unsafe_allow_html=True,
		)
		components.render_method_preview(sanskrit)
		st.markdown('</div>', unsafe_allow_html=True)

		st.markdown('<div class="sx-card">', unsafe_allow_html=True)
		components.render_sanskrit_interpretation(sanskrit)
		st.markdown('</div>', unsafe_allow_html=True)

		st.markdown('<div class="sx-card">', unsafe_allow_html=True)
		components.render_mathematical_interpretation(mathematics)
		st.markdown('</div>', unsafe_allow_html=True)

	with center_col:
		st.markdown('<div class="sx-card">', unsafe_allow_html=True)
		components.render_card_head("4", "Solve with User Input", "Enter values and see the step-by-step solution")
		if sutra_id == "S10":
			example_columns = st.columns([1, 3])
			with example_columns[0]:
				if st.button("Use Example", key="s10_use_example"):
					for coefficient, value in zip(("a", "b", "c", "d"), (1, -4, 5, -2)):
						st.session_state[f"operand_{coefficient}_S10"] = value
					st.rerun()
		with st.form(f"solve_form_{sutra_id}"):
			st.markdown('<div style="margin-bottom:.5rem; color: var(--ink); font-weight: 600;">Manual Input</div>', unsafe_allow_html=True)
			if sutra_id in ("S11", "S13"):
				equation = st.text_input("Equation", key=f"equation_{sutra_id}")
				if sutra_id == "S11":
					st.caption(
					"Enter a special symmetric biquadratic equation of the form "
					"(x + m + n)^4 + (x + m - n)^4 = p"
					)
					st.caption("Example: (x + 7)^4 + (x + 5)^4 = 706")
				else:
					st.caption("Enter exactly 1/AB + 1/AC = 1/AD + 1/BC, with A, B, C and D in arithmetic progression.")
				operand_a, operand_b = equation, ""
			elif sutra_id == "S15":
				selected_operation = st.selectbox(
					"Operation",
					options=("Square", "Cube"),
					key=f"operation_{sutra_id}",
				)
				operand_a = st.number_input(
					first_label, min_value=1, step=1, key=first_key
				)
				operand_b = 0
				st.caption(
					f"{selected_operation} a positive integer sufficiently close to a "
					"practical power-of-ten base using Yāvadūnam."
				)
			elif sutra_id == "S16":
				selected_operation = st.selectbox(
					"Operation",
					options=(
						"Verify factorization",
						"Check coefficient sums",
						"Complete known-factor cubic",
					),
					key=f"operation_{sutra_id}",
				)
				if selected_operation == "Verify factorization":
					factor_text = st.text_input(
						"Polynomial factors (comma-separated)",
						key=f"factors_{sutra_id}",
					)
					polynomial_text = st.text_input(
						"Expanded polynomial", key=f"polynomial_{sutra_id}"
					)
					operand_a, operand_b = factor_text, polynomial_text
					st.caption(
						"Use exact univariate polynomials, for example "
						"(x + 1), (x + 2), (x + 3)."
					)
				elif selected_operation == "Check coefficient sums":
					polynomial_text = st.text_input(
						"Polynomial", key=f"polynomial_{sutra_id}"
					)
					operand_a, operand_b = polynomial_text, ""
					st.caption(
						"The coefficient sum is P(1); a zero sum indicates x - 1 "
						"as a factor."
					)
				else:
					polynomial_text = st.text_input(
						"Monic cubic", key=f"polynomial_{sutra_id}"
					)
					known_factor_text = st.text_input(
						"Known monic linear factor",
						key=f"known_factor_{sutra_id}",
					)
					operand_a, operand_b = polynomial_text, known_factor_text
					st.caption(
						"Restricted to a monic cubic and a known monic linear factor "
						"x + c with non-zero c."
					)
			elif sutra_id == "S17":
				factorized_expression = st.text_input(
					"Factorized polynomial",
					key=f"factorized_polynomial_{sutra_id}",
				)
				expanded_expression = st.text_input(
					"Expanded polynomial (optional)",
					key=f"expanded_polynomial_{sutra_id}",
				)
				operand_a, operand_b = factorized_expression, expanded_expression
				st.caption(
					"Enter an explicit product of at least two linear factors in x. "
					"No generic factorization is attempted."
				)
			elif sutra_id == "S12":
				operand_a = st.number_input("Denominator D", min_value=2, step=1, key=first_key)
				operand_b = 0
				st.caption("Compute the recurring period of the unit fraction 1/D")
			elif sutra_id == "S06":
				label_a, label_p, label_b, label_q = _sunyam_input_labels()
				equation_columns = st.columns(4)
				with equation_columns[0]:
					operand_a = st.number_input(label_a, step=1, key=first_key)
				with equation_columns[1]:
					operand_b = st.number_input(label_p, step=1, key=second_key)
				with equation_columns[2]:
					operand_c = st.number_input(label_b, step=1, key=f"operand_c_{sutra_id}")
				with equation_columns[3]:
					operand_d = st.number_input(label_q, step=1, key=f"operand_d_{sutra_id}")
				st.caption("Solve A(x + p) = B(x + q)")
				if st.session_state.get(
					f"sunyam_validation_failed_{sutra_id}", False
				):
					st.warning(
						"⚠ p must be equal to q for Śūnyam Sāmyasamuccaye."
					)
			elif sutra_id == "S07":
				st.markdown(
					'<div style="background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:.55rem .7rem;margin:.05rem 0 .25rem;">'
					'<div style="color:var(--ink);font-size:.7rem;font-weight:800;letter-spacing:.04em;text-transform:uppercase;margin-bottom:.35rem;">Input Requirements</div>'
					'<div style="display:grid;grid-template-columns:3.7rem 1fr;column-gap:.45rem;row-gap:.24rem;align-items:center;">'
					'<div style="color:var(--muted);font-size:.64rem;font-weight:600;">Equations</div>'
					'<div style="display:flex;gap:.55rem;color:var(--ink);font-size:.66rem;font-weight:600;white-space:nowrap;"><span>ax + by = c</span><span>dx + ey = f</span></div>'
					'<div style="color:var(--muted);font-size:.64rem;font-weight:600;">Conditions</div>'
					'<div style="color:var(--accent);font-size:.69rem;font-weight:700;white-space:nowrap;">af = cd&nbsp;&nbsp; bd ≠ ae</div>'
					'<div style="grid-column:1 / -1;color:var(--muted);font-size:.67rem;">Equations must not be fully proportional.</div>'
					'<div style="color:var(--muted);font-size:.64rem;font-weight:600;">Example</div>'
					'<div style="color:var(--ink);font-size:.65rem;white-space:nowrap;">2x + 3y = 10&nbsp;&nbsp; 4x + 5y = 20</div></div></div>',
					unsafe_allow_html=True,
				)
				validation_message = st.session_state.get(
					f"s07_validation_message_{sutra_id}"
				)
				if validation_message:
					st.warning(validation_message)
				st.markdown(
					'<div style="color:var(--ink);font-size:.75rem;font-weight:700;line-height:1.2;margin:0;">Equation 1 <span style="color:var(--muted);font-weight:500;">· ax + by = c</span></div>',
					unsafe_allow_html=True,
				)
				first_equation_columns = st.columns(3)
				first_values = []
				for column, label in zip(first_equation_columns, ("a", "b", "c")):
					with column:
						first_values.append(
							st.number_input(
								label,
								step=1,
								key=f"operand_{label}_{sutra_id}",
							)
						)
				st.markdown(
					'<div style="color:var(--ink);font-size:.75rem;font-weight:700;line-height:1.2;margin:0;">Equation 2 <span style="color:var(--muted);font-weight:500;">· dx + ey = f</span></div>',
					unsafe_allow_html=True,
				)
				second_equation_columns = st.columns(3)
				second_values = []
				for column, label in zip(second_equation_columns, ("d", "e", "f")):
					with column:
						second_values.append(
							st.number_input(
								label,
								step=1,
								key=f"operand_{label}_{sutra_id}",
							)
						)
				operand_a, operand_b, operand_c = first_values
				operand_d, operand_e, operand_f = second_values
			elif sutra_id == "S08":
				equation_columns = st.columns(4)
				labels = ("a", "b", "c", "d")
				keys = tuple(f"operand_{name}_{sutra_id}" for name in labels)
				operands = []
				for column, label, key in zip(equation_columns, labels, keys):
					with column:
						operands.append(st.number_input(label, step=1, key=key))
				operand_a, operand_b, operand_c, operand_d = operands
				st.caption("Solve ax + by = c and bx + ay = d")
			elif sutra_id == "S09":
				equation_columns = st.columns(3)
				labels = ("A", "B", "C")
				keys = tuple(f"operand_{name.lower()}_{sutra_id}" for name in labels)
				operands = []
				for column, label, key in zip(equation_columns, labels, keys):
					with column:
						operands.append(st.number_input(label, step=1, key=key))
				operand_a, operand_b, operand_c = operands
				st.caption("Solve x^3 + A x^2 + B x + C = 0")
			elif sutra_id == "S10":
				equation_columns = st.columns(4)
				labels = ("x³", "x²", "x", "constant")
				keys = tuple(f"operand_{name}_{sutra_id}" for name in ("a", "b", "c", "d"))
				operands = []
				for column, label, key in zip(equation_columns, labels, keys):
					with column:
						operands.append(st.number_input(label, step=1, key=key))
				operand_a, operand_b, operand_c, operand_d = operands
				with st.container(key="s10_input_requirements"):
					components.render_s10_input_requirements()
			else:
				input_columns = st.columns([1, 0.16, 1])
				with input_columns[0]:
					operand_a = st.number_input(first_label, min_value=0, step=1, key=first_key)
				with input_columns[1]:
					st.markdown(
						f'<div style="text-align:center; padding-top:1.6rem; font-size:1.1rem; color:var(--muted);">{operator_symbol}</div>',
						unsafe_allow_html=True,
					)
				with input_columns[2]:
					operand_b = st.number_input(second_label, min_value=0, step=1, key=second_key)
			submitted = st.form_submit_button("Solve step-by-step")
		st.markdown('</div>', unsafe_allow_html=True)

		if submitted:
			clear_solution_graph_state("manual_graph_")
			st.session_state["_manual_graph_run_id"] = (
				st.session_state.get("_manual_graph_run_id", 0) + 1
			)
			if sutra_id == "S06" and operand_b != operand_d:
				st.session_state.pop(solution_key, None)
				st.session_state.pop(explanation_key, None)
				st.session_state.pop(error_key, None)
				st.session_state[f"sunyam_validation_failed_{sutra_id}"] = True
				st.rerun()
			elif sutra_id == "S06":
				st.session_state.pop(f"sunyam_validation_failed_{sutra_id}", None)
				st.session_state.pop(error_key, None)
				applicable, guidance, recommendation = check_sutra_applicability(
					sutra_id,
					operand_a,
					operand_b,
					operand_c,
					operand_d,
				)
			elif sutra_id == "S10":
				applicable, guidance, recommendation = check_sutra_applicability(
					sutra_id, operand_a, operand_b, operand_c, operand_d
				)
			elif sutra_id == "S11":
				applicable, guidance, recommendation = True, "", None
			elif sutra_id == "S16":
				applicable, guidance, recommendation = True, "", None
			elif sutra_id == "S17":
				applicable, guidance, recommendation = check_sutra_applicability(
					sutra_id, operand_a, 0
				)
			elif sutra_id == "S13":
				applicable, guidance, recommendation = check_sutra_applicability(sutra_id, operand_a, 0)
			elif sutra_id == "S15":
				applicable, guidance, recommendation = check_sutra_applicability(
					sutra_id, int(operand_a), 0
				)
			else:
				applicable, guidance, recommendation = check_sutra_applicability(
					sutra_id,
					int(operand_a),
					int(operand_b),
					int(operand_c) if sutra_id in ("S06", "S07", "S08", "S09", "S10") else None,
					int(operand_d) if sutra_id in ("S06", "S07", "S08", "S10") else None,
					int(operand_e) if sutra_id == "S07" else None,
					int(operand_f) if sutra_id == "S07" else None,
				)
			if not applicable:
				st.session_state.pop(solution_key, None)
				st.session_state.pop(explanation_key, None)
				if sutra_id == "S07":
					st.session_state.pop(error_key, None)
					st.session_state[f"s07_validation_message_{sutra_id}"] = (
						_s07_ui_validation_message(
							operand_a,
							operand_b,
							operand_c,
							operand_d,
							operand_e,
							operand_f,
							guidance,
						)
					)
				else:
					st.session_state[error_key] = guidance + (f" {recommendation}" if recommendation else "")
				st.rerun()
			try:
				if sutra_id == "S07":
					st.session_state.pop(f"s07_validation_message_{sutra_id}", None)
				solution = (
					solver.verify_factorization(operand_a, operand_b)
					if sutra_id == "S16" and selected_operation == "Verify factorization"
					else solver.coefficient_sum_check(operand_a)
					if sutra_id == "S16" and selected_operation == "Check coefficient sums"
					else solver.complete_known_factor(operand_a, operand_b)
					if sutra_id == "S16"
					else
					solver.solve(operand_a, operand_b or None)
					if sutra_id == "S17"
					else
					solver.cube(int(operand_a))
					if sutra_id == "S15" and selected_operation == "Cube"
					else solver.solve(int(operand_a))
					if sutra_id == "S15"
					else
					solver.solve(operand_a)
					if sutra_id in ("S11", "S12", "S13")
					else solver.solve(int(operand_a), int(operand_b), int(operand_c), int(operand_d), int(operand_e), int(operand_f))
					if sutra_id == "S07"
					else solver.solve(int(operand_a), int(operand_b), int(operand_c), int(operand_d))
					if sutra_id == "S08"
					else solver.solve(int(operand_a), int(operand_b), int(operand_c))
					if sutra_id == "S09"
					else solver.solve(operand_a, operand_b, operand_c, operand_d)
					if sutra_id == "S10"
					else solver.solve(int(operand_a), int(operand_b), int(operand_c), int(operand_d))
					if sutra_id == "S06"
					else solver.solve(int(operand_a), int(operand_b))
				)
				explanation = generator.generate(sanskrit, mathematics, solution)
				st.session_state[solution_key] = solution
				st.session_state[explanation_key] = explanation
				st.session_state.pop(error_key, None)
				final_answer = explanation.final_answer
				result_text = (
					f"Q={final_answer['quotient']} R={final_answer['remainder']}"
					if sutra_id == "S04"
					else f"x={final_answer['x']} y={final_answer['y']}"
					if sutra_id in ("S07", "S08")
					else f"factor={final_answer['repeated_factor']} multiplicity={final_answer['multiplicity']}"
					if sutra_id == "S10"
					else f"{final_answer['recurring_decimal']} (period {final_answer['period_length']})"
					if sutra_id == "S12"
					else f"roots={final_answer['roots']}"
					if sutra_id in ("S09", "S11")
					else str(final_answer)
				)
				history_operand_a = operand_a if sutra_id in ("S11", "S13", "S16", "S17") else int(operand_a)
				history_operand_b = "" if sutra_id in ("S11", "S12", "S13", "S15", "S16", "S17") else int(operand_b)
				_record_history_entry(method_label, sutra_id, history_operand_a, history_operand_b, result_text, explanation.verification["verified"])
			except SolverError as error:
				st.session_state.pop(solution_key, None)
				st.session_state.pop(explanation_key, None)
				st.session_state[error_key] = str(error)
			st.rerun()

		if last_error is not None:
			if sutra_id == "S10":
				with st.container(key="s10_validation_error"):
					st.markdown(
						f'<div class="sx-error"><div class="sx-error-title">Could not solve this input</div>{last_error}</div>',
						unsafe_allow_html=True,
					)
			else:
				st.markdown(
					f'<div class="sx-error"><div class="sx-error-title">Could not solve this input</div>{last_error}</div>',
					unsafe_allow_html=True,
				)
		elif last_explanation is not None:
			components.render_steps(last_explanation, format_step_presentation)
			components.render_card_head("A", "AI Explanation (Why this works?)", "Understanding the sutra")
			components.render_principle_text(last_explanation)
		else:
			if sutra_id == "S12":
				st.caption("Enter a denominator D to compute the recurring decimal of 1/D using Śeṣāṇyaṅkena Carameṇa.")
			elif sutra_id == "S11":
				st.caption("Enter an equation and select “Solve step-by-step” to generate a source-grounded derivation.")
			elif sutra_id == "S13":
				st.caption("Enter a supported reciprocal equation and select “Solve step-by-step” to apply Sopāntyadvayamantyam.")
			elif sutra_id == "S14":
				st.caption("Enter a positive multiplicand and an all-9 multiplier such as 9, 99, or 999.")
			elif sutra_id == "S15":
				st.caption("Choose squaring or cubing, then enter one positive integer near a power-of-ten base.")
			elif sutra_id == "S16":
				st.caption("Choose a coefficient-sum operation and enter the requested exact polynomial input.")
			elif sutra_id == "S17":
				st.caption("Supply an explicit linear-factor product to trace its successive differentials.")
			else:
				st.caption("Enter two numbers and select “Solve step-by-step” to generate a source-grounded derivation.")

	solution = st.session_state.get(solution_key)
	graph_is_verified = (
		solution is not None
		and solution.verification.verified is True
		and last_explanation is not None
		and last_explanation.verification.get("verified") is True
	)

	with right_col:
		if last_explanation is not None:
			components.render_final_answer(last_explanation)
			components.render_verification(last_explanation)
			if graph_is_verified:
				render_solution_graph_entry(
					solution,
					key=f"manual_graph_{sutra_id}_{st.session_state.get('_manual_graph_run_id', 0)}",
				)
		else:
			st.caption("No result yet. Solve a problem to compute the answer.")

		components.render_applicability_notes(mathematics)
		components.render_source_and_provenance(sutra)

	if graph_is_verified:
		graph_run_id = st.session_state.get("_manual_graph_run_id", 0)
		render_solution_graph_workspace(
			solution,
			key=f"manual_graph_{sutra_id}_{graph_run_id}",
		)

	bottom_columns = st.columns([1, 1, 1], gap="medium")
	with bottom_columns[0]:
		components.render_related_sutras(knowledge_base, sutra_id)
	with bottom_columns[1]:
		st.markdown('<div class="sx-card-title" style="margin-bottom:.5rem;">Export & Share</div>', unsafe_allow_html=True)
		if last_explanation is not None:
			summary_text = build_result_summary(last_explanation)
			st.download_button(
				"Download explanation (.txt)",
				data=summary_text,
				file_name=f"sutrix_ai_{sutra_id}_explanation.txt",
				mime="text/plain",
			)
			with st.expander("Copy result text"):
				st.code(summary_text, language=None)
			if st.button("Reset", key=f"reset_{sutra_id}"):
				clear_solution_graph_state("manual_graph_")
				st.session_state.pop(solution_key, None)
				st.session_state.pop(explanation_key, None)
				st.session_state.pop(error_key, None)
				st.rerun()
		else:
			st.caption("Solve a problem to enable export and share actions.")
	with bottom_columns[2]:
		components.render_pipeline_diagram()

	components.render_footer()


if __name__ == "__main__":
	main()
