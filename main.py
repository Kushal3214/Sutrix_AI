"""Streamlit workspace for Sutrix AI's source-grounded sutra methods."""

from html import escape

import streamlit as st

from decoder import SanskritInterpreter, SutraDecoder
from explanation import Explanation, ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import (
	NikhilamSolver,
	ParavartyaYojayetSolver,
	SolverError,
	UrdhvaTiryagbhyamSolver,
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
}


st.set_page_config(
	page_title="Sutrix AI | Multiplication Methods",
	page_icon="∴",
	layout="wide",
	initial_sidebar_state="collapsed",
)


def inject_styles() -> None:
	st.markdown(
		"""
		<style>
		:root { --ink: #17324d; --muted: #668096; --paper: #f7fafc; --panel: #ffffff; --line: #d9e4eb; --teal: #12866f; --teal-soft: #e8f6f1; --amber: #f3b83f; --blue-soft: #eef7ff; --red: #c85757; }
		.stApp { background: #f4f8fa; color: var(--ink); }
		.block-container { max-width: 1500px; padding: 1.2rem 1rem 3rem; }
		header[data-testid="stHeader"] { background: transparent; }
		h1, h2, h3, p, label, button { font-family: 'Trebuchet MS', 'Segoe UI', sans-serif; }
		h1 { color: var(--ink); font-size: clamp(2rem, 4vw, 3.6rem); letter-spacing: 0; line-height: 1.05; }
		h2 { color: var(--ink); letter-spacing: 0; }
		.app-header { align-items: center; background: rgba(255,255,255,.92); border: 1px solid var(--line); border-radius: 12px; display: flex; justify-content: space-between; margin-bottom: 1rem; padding: .75rem 1rem; }
		.brand { color: var(--ink); font-size: 1.45rem; font-weight: 800; letter-spacing: .02em; }
		.brand span { color: var(--teal); } .brand-sub { color: var(--muted); font-size: .68rem; margin-top: .15rem; }
		.nav-pill { background: var(--teal-soft); border-bottom: 2px solid var(--teal); border-radius: 7px; color: var(--ink); font-size: .78rem; font-weight: 700; padding: .65rem 1.15rem; }
		.status-pill { border: 1px solid #cfe9df; border-radius: 7px; color: var(--teal); font-size: .72rem; padding: .5rem .75rem; }
		.eyebrow, .section-label, .case-chip { color: var(--teal); font: 700 .68rem 'Cascadia Mono', Consolas, monospace; letter-spacing: .1em; text-transform: uppercase; }
		.hero-copy { color: var(--muted); font-size: .92rem; line-height: 1.55; max-width: 720px; }
		.sutra-script { color: var(--ink); font-size: clamp(1.8rem, 3vw, 3.2rem); line-height: 1.2; margin: .65rem 0 .25rem; }
		.transliteration { color: var(--muted); font: .85rem 'Cascadia Mono', Consolas, monospace; }
		.meaning { color: var(--ink); font-size: .98rem; margin-top: .85rem; }
		.section-label { margin: 1.2rem 0 .55rem; } .panel, .step-card, .result-panel { background: var(--panel); border: 1px solid var(--line); border-radius: 10px; box-shadow: 0 4px 16px rgba(26,65,86,.045); }
		.panel { padding: 1rem; } .principle { border-left: 3px solid var(--teal); color: var(--ink); font-size: .91rem; line-height: 1.5; padding-left: .8rem; }
		.muted, .step-explanation { color: var(--muted); line-height: 1.5; } .reasoning-lines { color: var(--ink); font-size: .82rem; line-height: 1.7; margin-top: .6rem; }
		div[data-testid="stNumberInput"] label { color: var(--muted); font-size: .75rem; } div[data-testid="stNumberInput"] input { background: #fbfdfe; border-color: var(--line); border-radius: 7px; color: var(--ink); font: 1rem 'Cascadia Mono', Consolas, monospace; }
		.stButton > button { background: var(--teal); border: 0; border-radius: 7px; color: white; font-weight: 700; min-height: 2.6rem; width: 100%; } .stButton > button:hover { background: #0e6f5d; color: white; }
		.step-card { margin: .5rem 0; padding: .75rem .9rem; } .step-top { align-items: center; display: flex; gap: .65rem; margin-bottom: .35rem; } .step-number { background: var(--teal); border-radius: 50%; color: white; font: 700 .68rem 'Cascadia Mono', Consolas, monospace; padding: .28rem .36rem; } .step-title { color: var(--ink); font-size: .88rem; font-weight: 700; }
		.step-expression { color: var(--ink); font: .82rem 'Cascadia Mono', Consolas, monospace; overflow-wrap: anywhere; } .step-value { color: var(--teal); font: 700 .95rem 'Cascadia Mono', Consolas, monospace; margin-top: .3rem; } .step-explanation { font-size: .76rem; margin-top: .3rem; }
		.sanskrit-grid { display: grid; gap: .5rem; grid-template-columns: repeat(2, minmax(0, 1fr)); } .segment-card { background: #fbfdfe; border: 1px solid var(--line); border-radius: 7px; padding: .7rem; } .segment-word { color: var(--ink); font-size: .83rem; font-weight: 700; } .segment-label { color: var(--muted); font-size: .62rem; letter-spacing: .04em; margin-top: .5rem; text-transform: uppercase; } .segment-value { color: var(--ink); font-size: .76rem; line-height: 1.35; margin-top: .1rem; } .unestablished { color: var(--muted); font-style: italic; }
		.input-summary { color: var(--teal); font: 1.15rem 'Cascadia Mono', Consolas, monospace; padding-top: 1.45rem; text-align: center; } .result-panel { background: var(--teal-soft); border-color: #c9e9df; padding: 1.2rem; text-align: center; } .result-label { color: var(--teal); font: 700 .66rem 'Cascadia Mono', Consolas, monospace; letter-spacing: .1em; text-transform: uppercase; } .result-value { color: var(--teal); font: 700 clamp(2rem, 5vw, 3.6rem) 'Cascadia Mono', Consolas, monospace; line-height: 1.1; margin-top: .4rem; }
		.verified { color: var(--teal); font: 700 .78rem 'Cascadia Mono', Consolas, monospace; } .not-verified { color: var(--red); font: 700 .78rem 'Cascadia Mono', Consolas, monospace; } .info-grid { display: grid; gap: .45rem; grid-template-columns: 1fr 1fr; } .info-item { border-bottom: 1px solid var(--line); padding: .45rem 0; } .info-key { color: var(--muted); font-size: .65rem; } .info-value { color: var(--ink); font-size: .78rem; margin-top: .12rem; } .footer-note { color: var(--muted); font-size: .72rem; margin-top: 1.2rem; text-align: center; }
		@media (max-width: 700px) { .sanskrit-grid { grid-template-columns: 1fr; } .app-header { align-items: flex-start; gap: .6rem; flex-direction: column; } .block-container { padding: .7rem .65rem 2rem; } }
		</style>
		""",
		unsafe_allow_html=True,
	)


@st.cache_resource
def build_pipeline(sutra_id: str) -> tuple[SanskritInterpreter, MathematicalInterpreter, object, ExplanationGenerator]:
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
	)
	return (
		sanskrit,
		mathematics,
		solver,
		ExplanationGenerator(),
	)


def render_sutra_intro(sanskrit, method_metadata, operation: str) -> None:
	method_number = method_metadata["implementation_method_number"]
	traditional_number = method_metadata["sutra_number"]
	traditional_label = (
		f"Traditional Sutra #{traditional_number}"
		if traditional_number is not None
		else "Traditional Sutra number not established in project metadata"
	)
	st.markdown(
		f'<div class="eyebrow">Sutrix AI / METHOD {method_number:02d}</div>',
		unsafe_allow_html=True,
	)
	st.title("Work with structure.")
	st.markdown(
		f'<p class="hero-copy">A source-grounded workspace for exploring {sanskrit.transliteration}.</p>',
		unsafe_allow_html=True,
	)
	st.markdown('<div class="section-label">Section 01 / Sutra</div>', unsafe_allow_html=True)
	st.markdown(
		f'<div class="panel"><div class="case-chip">METHOD {method_number:02d} · {traditional_label}</div><div class="sutra-script">{sanskrit.sanskrit}</div><div class="transliteration">{sanskrit.transliteration}</div><div class="meaning">“{sanskrit.translation}”</div><div class="muted">Operation: {operation.title()} · Project Sutra ID: {method_metadata["sutra_id"]}</div></div>',
		unsafe_allow_html=True,
	)


def render_sanskrit_decoding(sanskrit) -> None:
	st.markdown('<div class="section-label">Section 02 / Sanskrit decoding</div>', unsafe_allow_html=True)
	segment_cards = []
	for segment in sanskrit.segments:
		segment_sanskrit = segment.sanskrit or "Not established in current source."
		math_role = segment.mathematical_significance or "Not established in current source."
		compute_role = segment.computational_role or "Not established in current source."
		segment_cards.append(
			f'<div class="segment-card"><div class="segment-word">{segment.transliteration}</div><div class="segment-label">Sanskrit text</div><div class="segment-value unestablished">{segment_sanskrit}</div><div class="segment-label">Transliteration</div><div class="segment-value">{segment.transliteration}</div><div class="segment-label">Literal meaning</div><div class="segment-value">{segment.literal_meaning}</div><div class="segment-label">Mathematical significance</div><div class="segment-value unestablished">{math_role}</div><div class="segment-label">Computational role</div><div class="segment-value unestablished">{compute_role}</div></div>'
		)
	st.markdown(f'<div class="sanskrit-grid">{"".join(segment_cards)}</div>', unsafe_allow_html=True)


def render_why_section(mathematics, sutra_name: str, solution=None, explanation=None) -> None:
	st.markdown('<div class="section-label">Section 03 / Why this sutra?</div>', unsafe_allow_html=True)
	if solution is None or explanation is None:
		why_text = mathematics.applicability[0] if mathematics.applicability else "This source-grounded method applies to its supported operation."
		reasoning = f"The solver will apply the {sutra_name} procedure to the two operands."
	else:
		why_text = explanation.applicability["explanation"]
		if solution.sutra_id == "S02":
			reasoning = (
				f"{solution.operand_a} and {solution.operand_b} are evaluated against the selected base {solution.base}."
				f"<br>{solution.operand_a} − {solution.base} = {solution.deviation_a}"
				f"<br>{solution.operand_b} − {solution.base} = {solution.deviation_b}"
			)
		elif solution.sutra_id == "S03":
			reasoning = (
				f"The aligned operands are {solution.aligned_operands[0]} and {solution.aligned_operands[1]}."
				f"<br>{len(solution.positional_products)} output positions receive vertical/cross-wise products."
			)
		else:
			reasoning = (
				f"The divisor {solution.operand_b} is transformed into coefficients "
				f"{solution.transformed_divisor_coefficients}."
				f"<br>Quotient {solution.quotient}, remainder {solution.remainder}."
			)
	st.markdown(
		f'<div class="panel"><div class="case-chip">Method selection / source-grounded</div><p class="muted">{why_text}</p><div class="reasoning-lines">{reasoning}</div><div class="principle">{mathematics.principle}</div></div>',
		unsafe_allow_html=True,
	)


def render_explanation(explanation: Explanation, show_result: bool = True) -> None:
	st.markdown('<div class="section-label">Section 05 / Step-by-step derivation</div>', unsafe_allow_html=True)
	for step in explanation.steps:
		expression, computed = format_step_presentation(step)
		st.markdown(
			f'<div class="step-card"><div class="step-top"><span class="step-number">STEP {step.step_number:02d}</span><span class="step-title">{step.title}</span></div><div class="step-expression">{expression}</div><div class="step-value">{computed}</div><div class="step-explanation">{step.explanation}</div></div>',
			unsafe_allow_html=True,
		)
	if not show_result:
		return
	verified = explanation.verification["verified"]
	status_class = "verified" if verified else "not-verified"
	status_text = "INDEPENDENT VERIFICATION PASSED" if verified else "INDEPENDENT VERIFICATION FAILED"
	st.markdown('<div class="section-label">Section 06 / Result</div>', unsafe_allow_html=True)
	result_value = (
		f"Q = {explanation.final_answer['quotient']} · R = {explanation.final_answer['remainder']}"
		if isinstance(explanation.final_answer, dict)
		else str(explanation.final_answer)
	)
	st.markdown(
		f'<div class="result-panel"><div class="result-label">Final answer</div><div class="result-value">{result_value}</div><div class="{status_class}">{status_text}</div></div>',
		unsafe_allow_html=True,
	)


def format_step_presentation(step) -> tuple[str, str]:
	"""Turn internal S03 product terms into readable positional calculations."""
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


def render_app_header(method_metadata) -> None:
	st.markdown(
		f'<div class="app-header"><div><div class="brand">SUTRIX <span>AI</span></div><div class="brand-sub">Explainable AI framework for Indian mathematical sutras</div></div><div class="nav-pill">Interpreter</div><div class="status-pill">✓ Source-grounded result</div></div>',
		unsafe_allow_html=True,
	)


def render_interpretation_summary(mathematics, sutra) -> None:
	items = [
		("Concept", mathematics.principle),
		("Operation", mathematics.primary_operation.title()),
		("Applicable to", mathematics.applicability[0] if mathematics.applicability else "Supported cases"),
		("Type", "Source-grounded interpretation"),
	]
	rows = "".join(
		f'<div class="info-item"><div class="info-key">{escape(label)}</div><div class="info-value">{escape(str(value))}</div></div>'
		for label, value in items
	)
	st.markdown('<div class="section-label">03 / Mathematical interpretation</div>', unsafe_allow_html=True)
	st.markdown(f'<div class="panel"><div class="info-grid">{rows}</div></div>', unsafe_allow_html=True)


def render_source_and_notes(sutra, mathematics) -> None:
	st.markdown('<div class="section-label">08 / Applicability & notes</div>', unsafe_allow_html=True)
	notes = list(mathematics.limitations)
	if not notes:
		notes = ["No additional limitations are encoded in the current source record."]
	st.markdown(
		f'<div class="panel"><div class="principle">{escape(" ".join(mathematics.applicability) or "Supported source-grounded cases.")}</div><p class="muted">{"<br>".join(escape(note) for note in notes)}</p></div>',
		unsafe_allow_html=True,
	)
	st.markdown('<div class="section-label">09 / Source & provenance</div>', unsafe_allow_html=True)
	source = sutra.source
	source_text = (
		f"{source.get('title', 'Source record')} · {source.get('author', 'Author not specified')} · "
		f"{source.get('edition', 'Edition not specified')}"
	)
	st.markdown(
		f'<div class="panel"><div class="info-item"><div class="info-key">Source</div><div class="info-value">{escape(source_text)}</div></div><div class="info-item"><div class="info-key">Reference ID</div><div class="info-value">{escape(str(source.get("source_id", "Not established")))}</div></div></div>',
		unsafe_allow_html=True,
	)


def render_related_and_examples(knowledge_base, sutra_id: str, sutra) -> None:
	other_names = [item.name for item in knowledge_base.sutras if item.sutra_id != sutra_id]
	examples = [item.get("expression", "") for item in sutra.examples if item.get("expression")]
	st.markdown('<div class="section-label">10 / Related sutras</div>', unsafe_allow_html=True)
	st.markdown(
		f'<div class="panel"><div class="muted">{" · ".join(escape(name) for name in other_names) or "No related sutras loaded."}</div></div>',
		unsafe_allow_html=True,
	)
	st.markdown('<div class="section-label">11 / Example problems</div>', unsafe_allow_html=True)
	st.markdown(
		f'<div class="panel"><div class="muted">{" · ".join(escape(example) for example in examples) or "No worked examples recorded."}</div></div>',
		unsafe_allow_html=True,
	)


def render_explanation_result(explanation: Explanation) -> None:
	final_answer = explanation.final_answer
	if isinstance(final_answer, dict):
		result_value = f"Q = {final_answer['quotient']} · R = {final_answer['remainder']}"
	else:
		result_value = str(final_answer)
	st.markdown(
		f'<div class="result-panel"><div class="result-label">Computed output</div><div class="result-value">{escape(result_value)}</div></div>',
		unsafe_allow_html=True,
	)


def main() -> None:
	inject_styles()
	method_options = {
		f'Method {metadata["implementation_method_number"]:02d} — {metadata["display_name"]}': metadata["sutra_id"]
		for metadata in METHOD_METADATA.values()
	}
	selected_method = st.selectbox("Multiplication method", tuple(method_options))
	sutra_id = method_options[selected_method]
	method_metadata = METHOD_METADATA[sutra_id]
	knowledge_base = KnowledgeBase.load()
	sutra = knowledge_base.get_sutra(sutra_id)
	try:
		sanskrit, mathematics, solver, generator = build_pipeline(sutra_id)
	except Exception as error:
		st.error(f"Unable to initialize the selected knowledge pipeline: {error}")
		st.stop()

	render_app_header(method_metadata)
	render_sutra_intro(sanskrit, method_metadata, mathematics.primary_operation)
	last_solution = st.session_state.get(f"solution_{sutra_id}")
	last_explanation = st.session_state.get(f"explanation_{sutra_id}")
	left_column, center_column, right_column = st.columns([1.02, 1.45, 1.02], gap="small")
	with left_column:
		render_sanskrit_decoding(sanskrit)
		render_interpretation_summary(mathematics, sutra)
		render_why_section(mathematics, sanskrit.sutra, last_solution, last_explanation)
	with center_column:
		st.markdown('<div class="section-label">04 / Solve with user input</div>', unsafe_allow_html=True)
		with st.form("solve_form"):
			first_label = "Dividend" if sutra_id == "S04" else "First number"
			first_value = 1234 if sutra_id == "S04" else (98 if sutra_id == "S02" else 652)
			second_label = "Divisor" if sutra_id == "S04" else "Second number"
			second_value = 112 if sutra_id == "S04" else (97 if sutra_id == "S02" else 43)
			input_columns = st.columns([1, .16, 1])
			with input_columns[0]:
				operand_a = st.number_input(first_label, min_value=0, value=first_value, step=1)
			with input_columns[1]:
				st.markdown(f'<div class="input-summary">{"÷" if sutra_id == "S04" else "×"}</div>', unsafe_allow_html=True)
			with input_columns[2]:
				operand_b = st.number_input(second_label, min_value=0, value=second_value, step=1)
			submitted = st.form_submit_button(f"Solve step-by-step with {sanskrit.transliteration}")
		if last_explanation is not None:
			render_explanation(last_explanation, show_result=False)
		else:
			st.markdown('<p class="footer-note">Enter values to generate a source-grounded derivation.</p>', unsafe_allow_html=True)
	with right_column:
		st.markdown('<div class="section-label">06 / Result</div>', unsafe_allow_html=True)
		if last_explanation is not None:
			render_explanation_result(last_explanation)
		else:
			st.markdown('<div class="result-panel"><div class="result-label">Computed output</div><div class="result-value">—</div></div>', unsafe_allow_html=True)
		st.markdown('<div class="section-label">07 / Verification</div>', unsafe_allow_html=True)
		if last_explanation is not None:
			verification = last_explanation.verification
			verification_text = "Verified · results match" if verification["verified"] else "Verification failed"
			st.markdown(f'<div class="panel"><div class="verified">✓ {verification_text}</div><p class="muted">{escape(verification["expression"])}</p></div>', unsafe_allow_html=True)
		else:
			st.markdown('<div class="panel"><div class="muted">Independent verification appears after solving.</div></div>', unsafe_allow_html=True)
		render_source_and_notes(sutra, mathematics)
	render_related_and_examples(knowledge_base, sutra_id, sutra)
	st.markdown('<div class="section-label">12 / Export & share</div>', unsafe_allow_html=True)
	st.markdown('<div class="panel"><div class="muted">Structured explanation is ready for review in this workspace.</div></div>', unsafe_allow_html=True)

	if submitted:
		try:
			solution = solver.solve(int(operand_a), int(operand_b))
			explanation = generator.generate(sanskrit, mathematics, solution)
			st.session_state[f"solution_{sutra_id}"] = solution
			st.session_state[f"explanation_{sutra_id}"] = explanation
			st.rerun()
		except SolverError as error:
			st.error(str(error))
		return


if __name__ == "__main__":
	main()
