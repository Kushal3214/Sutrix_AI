"""Streamlit entry point for Sutrix AI.

This module owns page configuration and orchestration only: building the
existing decoder/reasoning/solver/explanation pipeline, wiring Streamlit
widgets to it, and routing structured results to the render functions in
`ui/components.py`. No sutra interpretation, mathematics, or explanation
logic lives here — all of it is delegated to the existing backend
packages, unchanged.
"""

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
)
from ui import components
from ui.copy import build_result_summary
from ui.styles import base_css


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
)
IMPLEMENTED_SUTRA_IDS = frozenset(METHOD_METADATA)

DEFAULT_PAGE = "Solver"
NAV_ITEMS = ("Solver", "Sutra Library", "History", "About")


st.set_page_config(
	page_title="Sutrix AI | Vedic Mathematics Reasoning Engine",
	page_icon="∴",
	layout="wide",
	initial_sidebar_state="collapsed",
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
	bases = (10, 100, 1000)
	best_choice = None
	for base in bases:
		deviation_a = abs(operand_a - base)
		deviation_b = abs(operand_b - base)
		score = max(deviation_a, deviation_b) + min(deviation_a, deviation_b) / 2
		if best_choice is None or score < best_choice[0]:
			best_choice = (score, base, deviation_a, deviation_b)
	if best_choice is None:
		return False, "This sutra is not suitable for these inputs.", "Ūrdhva-Tiryagbhyām"
	_, base, deviation_a, deviation_b = best_choice
	threshold = max(8, base * 0.25)
	if max(deviation_a, deviation_b) <= threshold:
		return True, "", None
	message = (
		"This sutra is not suitable for these inputs. Nikhilam is intended when both numbers are close to a convenient power-of-ten base, "
		f"such as 98 × 97 around 100. For {operand_a} and {operand_b}, the best supported base is {base} with deviations "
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
			"This equation has no unique solution through the supported rule because both sides are identical.",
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
		return False, "Enter all four integer coefficients for the cubic.", None
	values = (coefficient_a, coefficient_b, coefficient_c, constant_d)
	if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
		return False, "S10 Calana-Kalanābhyām requires exact integer cubic coefficients.", None
	if coefficient_a == 0:
		return False, "S10 Calana-Kalanābhyām supports degree-3 polynomials only.", None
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
		return step.expression, str(step.computed_value)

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
	return "First number", "Second number", "×"


def _sunyam_input_labels() -> tuple[str, str, str, str]:
	return "A", "p", "B", "q"


def _render_nav_bar(is_verified: bool) -> None:
	page = _current_page()
	brand_col, nav_col, badge_col = st.columns([2.2, 3.1, 1.1])
	with brand_col:
		st.markdown(
			'<div class="sx-brand">'
			'<span class="sx-brand-glyph">सू</span>'
			'<div><div class="sx-brand-name">SUTRIX <span>AI</span></div>'
			'<div class="sx-brand-sub">Explainable Framework for Vedic Mathematical Sutras</div></div>'
			'</div>',
			unsafe_allow_html=True,
		)
	with nav_col:
		st.markdown('<div class="sx-nav">', unsafe_allow_html=True)
		nav_cols = st.columns(len(NAV_ITEMS))
		for nav_col_item, item in zip(nav_cols, NAV_ITEMS):
			with nav_col_item:
				button = st.button(
					item,
					key=f"nav_{item}",
					use_container_width=True,
					type="primary" if item == page else "secondary",
				)
				if button:
					st.session_state["active_page"] = item
					st.rerun()
		st.markdown('</div>', unsafe_allow_html=True)
	with badge_col:
		badge_class = "sx-badge-verified" if is_verified else "sx-badge-neutral"
		badge_text = "✓ Verified<br>Explainable Result" if is_verified else "Verified<br>Explainable Result"
		st.markdown(f'<div class="{badge_class}">{badge_text}</div>', unsafe_allow_html=True)


def _render_history_page() -> None:
	st.markdown('<div class="sx-page-header">History</div>', unsafe_allow_html=True)
	history = st.session_state.get("history", [])
	if not history:
		st.info("No successful solves have been recorded yet.")
		return
	rows = [
		{
			"Input 1": item["input_a"],
			"Input 2": item["input_b"],
			"Sutra": item["method"],
			"Result": item["result"],
			"Verified": "Verified" if item["verified"] else "Not verified",
		}
		for item in history
	]
	st.dataframe(rows, use_container_width=True, hide_index=True)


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
	st.markdown('<div class="sx-page-header">Sutra Library</div>', unsafe_allow_html=True)
	st.markdown(
		'<div class="sx-page-subtitle">This section contains the sutras currently supported by SutrixAI.</div>',
		unsafe_allow_html=True,
	)
	method_map = {v: k for k, v in METHOD_ORDER}
	columns = st.columns(min(3, len(knowledge_base.sutras)) or 1)
	for index, sutra in enumerate(knowledge_base.sutras):
		method_label = method_map.get(sutra.sutra_id, sutra.name)
		is_implemented = sutra.sutra_id in IMPLEMENTED_SUTRA_IDS
		example = sutra.examples[0] if sutra.examples else {}
		example_text = example.get("expression") or "—"
		with columns[index % len(columns)]:
			st.markdown(
				f"""
				<div class="sx-lib-card">
					<div class="sx-lib-section-label">SUTRA</div>
					<div class="sx-lib-name">{sutra.name}</div>
					<div class="sx-lib-translit">{sutra.transliteration}</div>
					<div class="sx-lib-row">
						<div class="sx-lib-label">Status</div>
						<div class="sx-lib-value">{"Implemented" if is_implemented else "Not Implemented"}</div>
					</div>
					<div class="sx-lib-row">
						<div class="sx-lib-label">Meaning</div>
						<div class="sx-lib-value">{sutra.translation}</div>
					</div>
					<div class="sx-lib-row">
						<div class="sx-lib-label">Operation</div>
						<div class="sx-lib-value">{sutra.operations.get('primary', '—')}</div>
					</div>
					<div class="sx-lib-row">
						<div class="sx-lib-label">Description</div>
						<div class="sx-lib-value">{sutra.mathematical_interpretation.get('principle', '—')}</div>
					</div>
					<div class="sx-lib-row">
						<div class="sx-lib-label">Example</div>
						<div class="sx-lib-value">{example_text}</div>
					</div>
				</div>
				""",
				unsafe_allow_html=True,
			)
			if is_implemented and st.button("Use Sutra", key=f"library_select_{sutra.sutra_id}", use_container_width=False):
				st.session_state["selected_method"] = method_label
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
	default_first, default_second = presets[0] if presets else (0, 0)
	if first_key not in st.session_state:
		st.session_state[first_key] = default_first
	if second_key not in st.session_state:
		st.session_state[second_key] = default_second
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
			elif sutra_id == "S07":
				equation_columns = st.columns(6)
				labels = ("a", "b", "c", "d", "e", "f")
				keys = tuple(f"operand_{name}_{sutra_id}" for name in labels)
				operands = []
				for column, label, key in zip(equation_columns, labels, keys):
					with column:
						operands.append(st.number_input(label, step=1, key=key))
				operand_a, operand_b, operand_c, operand_d, operand_e, operand_f = operands
				st.caption("Solve ax + by = c and dx + ey = f")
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
				st.caption("Detect repeated factors in ax³ + bx² + cx + d")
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
			if sutra_id == "S11":
				applicable, guidance, recommendation = True, "", None
			elif sutra_id == "S13":
				applicable, guidance, recommendation = check_sutra_applicability(sutra_id, operand_a, 0)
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
				st.session_state[error_key] = guidance + (f" {recommendation}" if recommendation else "")
				st.rerun()
			try:
				solution = (
					solver.solve(operand_a)
					if sutra_id in ("S11", "S12", "S13")
					else solver.solve(int(operand_a), int(operand_b), int(operand_c), int(operand_d), int(operand_e), int(operand_f))
					if sutra_id == "S07"
					else solver.solve(int(operand_a), int(operand_b), int(operand_c), int(operand_d))
					if sutra_id == "S08"
					else solver.solve(int(operand_a), int(operand_b), int(operand_c))
					if sutra_id == "S09"
					else solver.solve(int(operand_a), int(operand_b), int(operand_c), int(operand_d))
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
				history_operand_a = operand_a if sutra_id in ("S11", "S13") else int(operand_a)
				history_operand_b = "" if sutra_id in ("S11", "S12", "S13") else int(operand_b)
				_record_history_entry(method_label, sutra_id, history_operand_a, history_operand_b, result_text, explanation.verification["verified"])
			except SolverError as error:
				st.session_state.pop(solution_key, None)
				st.session_state.pop(explanation_key, None)
				st.session_state[error_key] = str(error)
			st.rerun()

		if last_error is not None:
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
			else:
				st.caption("Enter two numbers and select “Solve step-by-step” to generate a source-grounded derivation.")

	with right_col:
		if last_explanation is not None:
			components.render_final_answer(last_explanation)
			components.render_verification(last_explanation)
		else:
			st.caption("No result yet. Solve a problem to compute the answer.")

		components.render_applicability_notes(mathematics)
		components.render_source_and_provenance(sutra)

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
