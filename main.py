"""Single-page Streamlit interface for Sutrix AI's Nikhilam capability."""

import streamlit as st

from decoder import SanskritInterpreter, SutraDecoder
from explanation import Explanation, ExplanationGenerator
from knowledge import KnowledgeBase
from reasoning import MathematicalInterpreter
from solvers import NikhilamSolver, SolverError


st.set_page_config(
	page_title="Sutrix AI | Nikhilam",
	page_icon="∴",
	layout="wide",
	initial_sidebar_state="collapsed",
)


def inject_styles() -> None:
	st.markdown(
		"""
		<style>
		:root {
			--ink: #f4f0e8;
			--muted: #a6a9b3;
			--navy: #080d18;
			--panel: #101827;
			--panel-soft: #141e2f;
			--line: #263246;
			--gold: #f4c95d;
			--gold-soft: #ffe7a3;
			--green: #8ee0b0;
			--red: #ff9b8f;
		}

		.stApp {
			background:
				radial-gradient(circle at 90% 0%, rgba(244, 201, 93, .12), transparent 28rem),
				linear-gradient(135deg, #080d18 0%, #0b1220 54%, #101827 100%);
			color: var(--ink);
		}
		.block-container { max-width: 1180px; padding: 3.5rem 2.5rem 5rem; }
		header[data-testid="stHeader"] { background: transparent; }
		h1, h2, h3, p, label { font-family: 'Trebuchet MS', 'Segoe UI', sans-serif; }
		h1 { color: var(--ink); font-size: clamp(2.3rem, 5vw, 4.8rem); letter-spacing: 0; line-height: 1.02; }
		h2 { color: var(--ink); letter-spacing: 0; }
		.eyebrow { color: var(--gold); font: 700 .75rem 'Cascadia Mono', Consolas, monospace; letter-spacing: .12em; text-transform: uppercase; }
		.hero-copy { color: var(--muted); font-size: 1.08rem; max-width: 650px; line-height: 1.7; }
		.sutra-script { color: var(--gold-soft); font-size: clamp(2rem, 4vw, 3.8rem); line-height: 1.25; margin: .7rem 0 .35rem; }
		.transliteration { color: var(--muted); font: 1rem 'Cascadia Mono', Consolas, monospace; }
		.meaning { color: var(--ink); font-size: 1.15rem; margin-top: 1.3rem; }
		.section-label { color: var(--gold); font: 700 .72rem 'Cascadia Mono', Consolas, monospace; letter-spacing: .12em; text-transform: uppercase; margin: 2.5rem 0 .8rem; }
		.panel, .step-card { background: rgba(16, 24, 39, .82); border: 1px solid var(--line); border-radius: 14px; }
		.panel { padding: 1.6rem 1.8rem; }
		.principle { border-left: 3px solid var(--gold); color: var(--gold-soft); font-size: 1.08rem; line-height: 1.6; padding: .3rem 0 .3rem 1.1rem; }
		.muted { color: var(--muted); line-height: 1.6; }
		.case-chip { color: var(--gold); font: 700 .72rem 'Cascadia Mono', Consolas, monospace; letter-spacing: .08em; text-transform: uppercase; }
		div[data-testid="stNumberInput"] label { color: var(--muted); font-size: .82rem; }
		div[data-testid="stNumberInput"] input { color: var(--ink); background: var(--panel-soft); border-color: var(--line); border-radius: 9px; font: 1.15rem 'Cascadia Mono', Consolas, monospace; }
		.stButton > button { background: var(--gold); border: 0; border-radius: 9px; color: #15130e; font-weight: 700; min-height: 3rem; padding: 0 1.4rem; width: 100%; }
		.stButton > button:hover { background: var(--gold-soft); color: #15130e; }
		.step-card { margin: .7rem 0; padding: 1.15rem 1.35rem; }
		.step-top { align-items: center; display: flex; gap: .75rem; margin-bottom: .7rem; }
		.step-number { color: var(--gold); font: 700 .75rem 'Cascadia Mono', Consolas, monospace; }
		.step-title { color: var(--ink); font-size: 1.02rem; font-weight: 700; }
		.step-expression { color: var(--gold-soft); font: 1.05rem 'Cascadia Mono', Consolas, monospace; overflow-wrap: anywhere; }
		.step-value { color: var(--ink); font: 700 1.25rem 'Cascadia Mono', Consolas, monospace; margin-top: .55rem; }
		.step-explanation { color: var(--muted); font-size: .9rem; line-height: 1.55; margin-top: .65rem; }
		.sanskrit-grid { display: grid; gap: .75rem; grid-template-columns: repeat(2, minmax(0, 1fr)); }
		.segment-card { background: rgba(20, 30, 47, .72); border: 1px solid var(--line); border-radius: 10px; padding: 1rem; }
		.segment-word { color: var(--gold-soft); font: 700 1.05rem 'Cascadia Mono', Consolas, monospace; }
		.segment-label { color: var(--muted); font-size: .72rem; letter-spacing: .04em; margin-top: .75rem; text-transform: uppercase; }
		.segment-value { color: var(--ink); font-size: .92rem; line-height: 1.45; margin-top: .15rem; }
		.unestablished { color: var(--muted); font-style: italic; }
		.reasoning-lines { color: var(--gold-soft); font: 1rem 'Cascadia Mono', Consolas, monospace; line-height: 1.8; margin-top: .8rem; }
		.input-summary { color: var(--gold-soft); font: 1.2rem 'Cascadia Mono', Consolas, monospace; text-align: center; }
		.result-panel { background: linear-gradient(135deg, rgba(244, 201, 93, .15), rgba(16, 24, 39, .88)); border: 1px solid rgba(244, 201, 93, .55); border-radius: 14px; padding: 1.8rem; text-align: center; }
		.result-label { color: var(--gold); font: 700 .75rem 'Cascadia Mono', Consolas, monospace; letter-spacing: .12em; text-transform: uppercase; }
		.result-value { color: var(--gold-soft); font: 700 clamp(2.5rem, 7vw, 5rem) 'Cascadia Mono', Consolas, monospace; line-height: 1.1; margin-top: .55rem; }
		.verified { color: var(--green); font: 700 .9rem 'Cascadia Mono', Consolas, monospace; }
		.not-verified { color: var(--red); font: 700 .9rem 'Cascadia Mono', Consolas, monospace; }
		.footer-note { color: var(--muted); font-size: .78rem; margin-top: 3rem; text-align: center; }
		@media (max-width: 700px) { .sanskrit-grid { grid-template-columns: 1fr; } .block-container { padding: 2.2rem 1rem 4rem; } }
		</style>
		""",
		unsafe_allow_html=True,
	)


@st.cache_resource
def build_pipeline() -> tuple[SanskritInterpreter, MathematicalInterpreter, NikhilamSolver, ExplanationGenerator]:
	knowledge_base = KnowledgeBase.load()
	decoded = SutraDecoder(knowledge_base).decode("S02")
	sanskrit = SanskritInterpreter().interpret(decoded)
	mathematics = MathematicalInterpreter().interpret(decoded)
	return (
		sanskrit,
		mathematics,
		NikhilamSolver(mathematics),
		ExplanationGenerator(),
	)


def render_sutra_intro(sanskrit) -> None:
	st.markdown('<div class="eyebrow">Sutrix AI / Method 02</div>', unsafe_allow_html=True)
	st.title("Multiply with proximity.")
	st.markdown(
		'<p class="hero-copy">A source-grounded workspace for exploring Nikhilam multiplication through deviations from a convenient power-of-ten base.</p>',
		unsafe_allow_html=True,
	)
	st.markdown('<div class="section-label">Section 01 / Sutra</div>', unsafe_allow_html=True)
	st.markdown(
		f'<div class="panel"><div class="sutra-script">{sanskrit.sanskrit}</div><div class="transliteration">{sanskrit.transliteration}</div><div class="meaning">“{sanskrit.translation}”</div></div>',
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


def render_why_section(mathematics, solution=None, explanation=None) -> None:
	st.markdown('<div class="section-label">Section 03 / Why this sutra?</div>', unsafe_allow_html=True)
	if solution is None or explanation is None:
		why_text = "Nikhilam is selected for multiplication involving operands suitably related to a convenient power-of-ten base."
		reasoning = "The solver will choose the closest supported base automatically."
	else:
		why_text = explanation.applicability["explanation"]
		reasoning = (
		f"{solution.operand_a} and {solution.operand_b} are evaluated against the selected base {solution.base}."
		f"<br>{solution.operand_a} − {solution.base} = {solution.deviation_a}"
		f"<br>{solution.operand_b} − {solution.base} = {solution.deviation_b}"
		"<br>Therefore the source-supported Nikhilam method is applicable."
	)
	st.markdown(
		f'<div class="panel"><div class="case-chip">Method selection / source-grounded</div><p class="muted">{why_text}</p><div class="reasoning-lines">{reasoning}</div><div class="principle">{mathematics.principle}</div></div>',
		unsafe_allow_html=True,
	)


def render_explanation(explanation: Explanation) -> None:
	st.markdown('<div class="section-label">Section 05 / Step-by-step derivation</div>', unsafe_allow_html=True)
	for step in explanation.steps:
		computed = str(step.computed_value)
		st.markdown(
			f'<div class="step-card"><div class="step-top"><span class="step-number">STEP {step.step_number:02d}</span><span class="step-title">{step.title}</span></div><div class="step-expression">{step.expression}</div><div class="step-value">{computed}</div><div class="step-explanation">{step.explanation}</div></div>',
			unsafe_allow_html=True,
		)
	verified = explanation.verification["verified"]
	status_class = "verified" if verified else "not-verified"
	status_text = "INDEPENDENT VERIFICATION PASSED" if verified else "INDEPENDENT VERIFICATION FAILED"
	st.markdown('<div class="section-label">Section 06 / Result</div>', unsafe_allow_html=True)
	st.markdown(
		f'<div class="result-panel"><div class="result-label">Final answer</div><div class="result-value">{explanation.final_answer}</div><div class="{status_class}">{status_text}</div></div>',
		unsafe_allow_html=True,
	)


def main() -> None:
	inject_styles()
	try:
		sanskrit, mathematics, solver, generator = build_pipeline()
	except Exception as error:
		st.error(f"Unable to initialize the Nikhilam knowledge pipeline: {error}")
		st.stop()

	render_sutra_intro(sanskrit)
	render_sanskrit_decoding(sanskrit)
	last_solution = st.session_state.get("solution")
	last_explanation = st.session_state.get("explanation")
	render_why_section(mathematics, last_solution, last_explanation)
	st.markdown('<div class="section-label">Section 04 / User example</div>', unsafe_allow_html=True)
	with st.form("solve_form"):
		input_columns = st.columns([1, .2, 1])
		with input_columns[0]:
			operand_a = st.number_input("First number", min_value=0, value=98, step=1)
		with input_columns[1]:
			st.markdown('<div class="input-summary">×</div>', unsafe_allow_html=True)
		with input_columns[2]:
			operand_b = st.number_input("Second number", min_value=0, value=97, step=1)
		submitted = st.form_submit_button("Solve with Nikhilam")

	if submitted:
		try:
			solution = solver.solve(int(operand_a), int(operand_b))
			explanation = generator.generate(sanskrit, mathematics, solution)
			st.session_state.solution = solution
			st.session_state.explanation = explanation
			st.rerun()
		except SolverError as error:
			st.error(str(error))
		return
	if last_explanation is not None:
		render_explanation(last_explanation)
	else:
		st.markdown('<p class="footer-note">Choose two non-negative integers to generate a source-grounded derivation.</p>', unsafe_allow_html=True)


if __name__ == "__main__":
	main()
