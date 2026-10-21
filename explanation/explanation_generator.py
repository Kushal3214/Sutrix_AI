"""Generate explanations from interpretation and solver output."""

from typing import Any, Mapping

from decoder import SanskritInterpretation
from models import Solution
from reasoning import MathematicalInterpretation

from .models import Explanation, ExplanationStep


class ExplanationGenerator:
    """Translate existing structured outputs into a human-readable explanation."""

    def generate(
        self,
        sanskrit: SanskritInterpretation,
        mathematics: MathematicalInterpretation,
        solution: Solution,
    ) -> Explanation:
        """Generate an explanation without performing any mathematical calculation."""
        if solution.sutra_id != mathematics.sutra_id:
            raise ValueError("Solution and mathematical interpretation must share a sutra ID")

        steps = tuple(
            self._explain_step(step, solution, mathematics)
            for step in solution.steps
        )
        return Explanation(
            sutra={
                "id": solution.sutra_id,
                "name": sanskrit.sutra,
                "sanskrit": sanskrit.sanskrit,
                "transliteration": sanskrit.transliteration,
                "literal_meaning": sanskrit.translation,
                "status": "source_supported",
            },
            applicability={
                "statements": mathematics.applicability,
                "explanation": self._applicability_explanation(solution, mathematics),
                "status": "source_supported",
            },
            principle={
                "text": mathematics.principle,
                "status": mathematics.statement_statuses.get(
                    "principle", "source_supported"
                ),
            },
            steps=steps,
            final_answer=(
                {"quotient": solution.quotient, "remainder": solution.remainder}
                if solution.operation == "division"
                else {"x": solution.result, "y": solution.secondary_result}
                if solution.operation == "simultaneous_linear_equations"
                else {"roots": solution.roots}
                if solution.operation == "cubic_completion"
                else {
                    "repeated_factor": solution.repeated_factor_display,
                    "multiplicity": solution.factor_multiplicity,
                    "residual_factor": solution.residual_factor_display,
                }
                if solution.operation == "successive_differentiation_repeated_factor_detection"
                else {"roots": solution.roots}
                if solution.operation == "symmetric_biquadratic"
                else {
                    "recurring_decimal": solution.recurring_decimal + "...",
                    "period_length": solution.period_length,
                    "caramanka": solution.caramanka,
                }
                if solution.operation == "recurring_decimal"
                else solution.normalization["answer"]
                if solution.sutra_id == "S16"
                else solution.normalization["result"]
                if solution.sutra_id == "S17"
                else solution.result
            ),
            verification={
                "verified": solution.verification.verified,
                "expression": solution.verification.verification_expression,
                "result": solution.verification.verification_result,
                "status": "calculation",
            },
        )

    def _explain_step(
        self,
        step: Any,
        solution: Solution,
        mathematics: MathematicalInterpretation,
    ) -> ExplanationStep:
        explanation = self._step_explanation(step.operation, solution, mathematics)
        return ExplanationStep(
            step_number=step.number,
            title=self._step_title(step.operation, step.name),
            operation=step.operation,
            expression=self._step_expression(step, solution),
            computed_value=step.computed_value,
            explanation=explanation,
            status="calculation",
        )

    @staticmethod
    def _step_expression(step: Any, solution: Solution) -> str:
        if step.operation == "successive_quotients":
            calculations = solution.successive_quotient_calculations
            return " ; ".join(
                f"digit {item['position'] + 1}: {item['input_digit']} + "
                f"{item['terms']} = {item['quotient_coefficient']}"
                for item in calculations
            ) or "No quotient terms are required."
        if step.operation == "remainder_correction":
            if not solution.corrections:
                return f"working remainder = {solution.remainder}"
            return " ; ".join(
                f"{correction['type']}: Q = {correction.get('quotient', solution.quotient)}, "
                f"R = {correction.get('remainder', solution.remainder)}"
                for correction in solution.corrections
            )
        return step.expression

    @staticmethod
    def _step_title(operation: str, fallback: str) -> str:
        titles = {
            "base_selection": "Select base",
            "subtraction": "Calculate deviations",
            "cross_adjustment": "Cross operation",
            "deviation_product": "Deviation multiplication",
            "normalization": "Normalize right component",
            "composition": "Combine components",
            "result": "Result",
            "verification": "Independent verification",
            "alignment": "Align the numbers",
            "vertical_crosswise": "Vertical and cross-wise products",
            "positional_sums": "Sum positional contributions",
            "carry_propagation": "Propagate carries",
            "digit_composition": "Combine the digits",
            "input": "Identify input",
            "previous_part": "Extract previous part",
            "one_more": "Calculate one more",
            "multiplication": "Multiply the two parts",
            "append_25": "Append 25",
            "identify_equation": "Identify the equation",
            "identify_common_factor": "Identify the common factor",
            "apply_sunyam_rule": "Apply Śūnyam Sāmyasamuccaye",
            "solve_common_factor": "Solve the common factor",
            "linear_equation_result": "Result",
            "substitution_verification": "Independent verification",
            "identify_equations": "Identify the equations",
            "compare_proportional_terms": "Compare proportional terms",
            "apply_anurupye_rule": "Apply Anurupye Shunyamanyat",
            "substitute_zero": "Substitute y = 0",
            "solve_x": "Solve x",
            "simultaneous_equation_result": "Result",
            "simultaneous_substitution_verification": "Independent verification",
            "addition": "Add the equations",
            "subtraction": "Subtract the equations",
            "combine_sum_difference": "Combine the sum and difference",
            "original_equation": "Original equation",
            "identify_shift": "Identify the completion shift",
            "complete_cube": "Complete the cube",
            "rearrange_equation": "Rearrange the equation",
            "substitute_variable": "Apply substitution",
            "transformed_equation": "Show transformed equation",
            "factor_equation": "Factor the equation",
            "solve_transformed_equation": "Obtain transformed roots",
            "convert_roots": "Convert roots back to x",
            "verify_all_roots": "Independent verification",
            "original_polynomial": "Original polynomial",
            "first_differential": "First differential",
            "analyse_first_differential": "Analyse first differential",
            "identify_candidate_factor": "Identify candidate factor",
            "second_differential": "Second differential",
            "test_factor_persistence": "Test factor persistence",
            "determine_multiplicity": "Determine multiplicity",
            "divide_repeated_factor": "Divide out repeated factor",
            "final_factorisation": "Final factorisation",
            "polynomial_verification": "Independent verification",
            "identify_middle_binomial": "Identify middle binomial",
            "center_equation": "Center the equation",
            "symmetric_expansion": "Cancel odd powers",
            "quadratic_in_a_squared": "Form quadratic in a²",
            "solve_quadratic_in_a_squared": "Solve for a²",
            "recover_centered_values": "Recover centered values",
            "convert_roots": "Convert roots",
            "s11_verification": "Independent verification",
            "identify_denominator": "Identify the denominator",
            "determine_caramanka": "Determine Caramāṅka",
            "generate_remainders": "Generate the remainders",
            "apply_caramanka": "Apply Śeṣāṇyaṅkena Carameṇa",
            "construct_recurring_decimal": "Construct the recurring decimal",
            "s12_verification": "Independent verification",
            "s13_original_equation": "Original equation",
            "s13_identify_factors": "Identify A, B, C and D",
            "s13_verify_progression": "Verify arithmetic progression",
            "s13_identify_last_terms": "Identify last and penultimate terms",
            "s13_apply_rule": "Apply Sopāntyadvayamantyam",
            "s13_substitute_terms": "Substitute D and C",
            "s13_solve_linear": "Solve the linear equation",
            "s13_verification": "Independent verification",
            "s14_input": "Identify multiplication",
            "s14_multiplier_width": "Count multiplier nines",
            "s14_select_case": "Select digit-length case",
            "s14_padding": "Pad multiplicand",
            "s14_split": "Split multiplicand",
            "s14_ekanyuna": "Apply Ekanyūna",
            "s14_left_portion": "Calculate left portion",
            "s14_complement": "Take 9's complement",
            "s14_assemble": "Assemble result",
            "s14_verification": "Independent verification",
            "s17_input_factors": "Identify supplied factors",
            "s17_expand_product": "Expand the supplied factors",
            "s17_compare_expansion": "Compare the supplied expansion",
            "s17_differential": "Calculate successive differential",
            "s17_factor_combination": "Construct factor relationship",
            "s17_relationship_verification": "Verify factor relationship",
            "s17_sympy_verification": "Independent SymPy verification",
            "s17_final_verification": "Final verification",
            "s15_input": "Input number",
            "s15_base": "Select the power-of-ten base",
            "s15_deviation": "Find the deficiency or excess",
            "s15_adjustment": "Adjust the number",
            "s15_square_deviation": "Square the deviation",
            "s15_normalization": "Normalize the right portion",
            "s15_assembly": "Assemble the portions",
            "s15_result": "Yāvadūnam result",
            "s15_verification": "Independent verification",
            "s15_cube_input": "Input number",
            "s15_cube_base": "Select the base",
            "s15_cube_deviation": "Find the deficiency or excess",
            "s15_cube_adjustment": "Adjust the first portion",
            "s15_cube_middle": "Form the middle portion",
            "s15_cube_right": "Form the right portion",
            "s15_cube_normalization": "Normalize the portions",
            "s15_cube_assembly": "Assemble the portions",
            "s15_cube_result": "Yāvadūnam cube result",
            "s15_cube_verification": "Independent verification",
        }
        return titles.get(operation, fallback)

    @staticmethod
    def _step_explanation(
        operation: str,
        solution: Solution,
        mathematics: MathematicalInterpretation,
    ) -> str:
        if operation == "base_selection":
            return (
                f"The solver selected power-of-ten base {solution.base} with a "
                f"{solution.normalization['right_width']}-digit right component. "
                "The source demonstrates the power-of-ten pattern; larger bases "
                "are an implementation extension."
            )
        if operation == "subtraction":
            return (
                f"Operand A is {solution.deviation_a:+d} from the base and operand B is "
                f"{solution.deviation_b:+d} from the base."
            )
        if operation == "cross_adjustment":
            return ExplanationGenerator._cross_explanation(solution, mathematics)
        if operation == "deviation_product":
            return "The signed deviations are multiplied to form the raw right component."
        if operation == "normalization":
            carry = solution.normalization["carry_or_borrow"]
            if carry > 0:
                return "The right component exceeds its width, so its carry is added to the left component."
            if carry < 0:
                return "The negative right component requires a borrow from the left component before padding."
            if solution.normalization["padding_applied"]:
                return "The right component fits its width and is left-padded with zeroes."
            return "The right component fits its fixed width without carry or borrow."
        if operation == "composition":
            return "The normalized left and right components are combined using the selected base."
        if operation == "result":
            if solution.sutra_id == "S02":
                return "This is the result produced by the preceding Nikhilam components."
            return "This is the result produced by vertical and cross-wise digit multiplication."
        if operation == "verification":
            if solution.sutra_id == "S06":
                return "The candidate root is checked by substituting it into both original equation sides."
            return "The completed result is checked independently using conventional multiplication."
        if operation == "alignment":
            return "The operands are aligned by place value, padding the shorter operand with leading zeroes."
        if operation == "vertical_crosswise":
            return "Each output position receives its vertical or cross-wise digit products from the solver trace."
        if operation == "positional_sums":
            return "Products contributing to each output position are added before carries are propagated."
        if operation == "carry_propagation":
            return "Each positional total is split into an output digit and a carry to the next position."
        if operation == "digit_composition":
            return "The output digits are combined by place value into the solver result."
        if operation == "input":
            return "The input is used as the number to be squared."
        if operation == "previous_part":
            return "Removing the final 5 leaves the previous decimal part a."
        if operation == "one_more":
            return "The sutra calls for one more than the previous part."
        if operation == "multiplication":
            return "The previous part is multiplied by one more than itself."
        if operation == "append_25":
            return "Appending 25 forms the final two digits of the square."
        if operation == "identify_equation":
            return "The equation is represented in the supported form A(x + p) = B(x + q)."
        if operation == "identify_common_factor":
            return "The two factors are compared to confirm that the same linear factor occurs on both sides."
        if operation == "apply_sunyam_rule":
            return "Because the outer coefficients differ, the shared Samuccaya is set to zero."
        if operation == "solve_common_factor":
            return "Solving the common linear factor set equal to zero gives the value of x."
        if operation == "linear_equation_result":
            return "This is the root produced by the supported Śūnyam Sāmyasamuccaye procedure."
        if operation == "substitution_verification":
            return "The root is independently substituted into both sides of the original equation."
        if operation == "identify_equations":
            return "The input is represented as two simultaneous equations in x and y."
        if operation == "compare_proportional_terms":
            return "Exact cross-multiplication confirms that the x-coefficients and constants are proportional."
        if operation == "apply_anurupye_rule":
            return "Because the equations are not fully proportional, Anurupye Shunyamanyat sets the other variable y to zero."
        if operation == "substitute_zero":
            return "Substituting y = 0 reduces the first equation to a single equation in x."
        if operation == "solve_x":
            return "Dividing the remaining equation gives the integer value of x."
        if operation == "simultaneous_equation_result":
            if solution.sutra_id == "S07":
                return "This is the ordered result for the supported orientation: x followed by y = 0."
            return "This is the ordered result from combining x + y and x - y: x followed by y."
        if operation == "simultaneous_substitution_verification":
            return "The candidate x and y values are independently substituted into both original equations."
        if operation == "addition":
            return "Adding the equations collects the interchanged coefficients into a multiple of x + y."
        if operation == "subtraction":
            return "Subtracting the equations collects the interchanged coefficients into a multiple of x - y."
        if operation == "combine_sum_difference":
            return "Adding and subtracting the derived sum and difference gives x and y."
        if operation == "original_equation":
            return "The input is represented as the approved monic cubic equation."
        if operation == "identify_shift":
            return "The x-squared coefficient determines the integer completion shift h = -A / 3."
        if operation == "complete_cube":
            return "The cubic is completed using the source-supported expansion of (x - h)^3."
        if operation == "rearrange_equation":
            return "The completed cube is rearranged into the supported linear-factor form."
        if operation == "substitute_variable":
            return "The shift is named y so the completed equation can be solved in the transformed variable."
        if operation == "transformed_equation":
            return "The approved completion pattern reduces the cubic to y^3 = ky."
        if operation == "factor_equation":
            return "Factoring y^3 - ky gives y(y^2 - k) = 0."
        if operation == "solve_transformed_equation":
            return "The transformed factor equation provides every supported y root."
        if operation == "convert_roots":
            return "Each transformed root is converted back with x = y + h."
        if operation == "verify_all_roots":
            return "Every returned root is independently evaluated in the original cubic."
        if operation == "original_polynomial":
            return "The input is represented as an exact univariate cubic with integer coefficients."
        if operation == "first_differential":
            return "The first formal differential is computed exactly from the polynomial coefficients."
        if operation == "analyse_first_differential":
            return "The candidate linear factors come from the exact structure of the first differential."
        if operation == "identify_candidate_factor":
            return "This candidate is retained because it is a factor of both the original polynomial and its first differential."
        if operation == "second_differential":
            return "The second formal differential tests whether the candidate factor persists."
        if operation == "test_factor_persistence":
            return "The candidate persists across successive differentials; this is the source-grounded reason for identifying a repeated factor."
        if operation == "determine_multiplicity":
            return "The last differential in which the candidate persists determines the supported multiplicity."
        if operation == "divide_repeated_factor":
            return "Exact polynomial division removes the established repeated factor and leaves the residual polynomial."
        if operation == "final_factorisation":
            return "The repeated factor and residual polynomial form the reported exact factorisation."
        if operation == "polynomial_verification":
            return "The reported factors are multiplied exactly and compared with the original polynomial."
        if operation == "identify_middle_binomial":
            return "The two binomials have a common middle expression and equal opposite offsets."
        if operation == "center_equation":
            return "Replacing the two binomials with a ± n centers the equation around the average binomial."
        if operation == "symmetric_expansion":
            return "The symmetric expansion cancels the odd powers of the centered variable."
        if operation == "quadratic_in_a_squared":
            return "Setting u = a² turns the centered fourth-degree equation into a quadratic in u."
        if operation == "solve_quadratic_in_a_squared":
            return "The resulting quadratic is solved directly for the possible values of a²."
        if operation == "recover_centered_values":
            return "Each valid a² value yields the corresponding positive and negative centered values."
        if operation == "convert_roots":
            return "The centered values are converted back with x = a - m."
        if operation == "s11_verification":
            return "Every returned root is independently substituted into the original symmetric biquadratic."
        if operation == "identify_denominator":
            return "The input is treated as the denominator D of the source-supported unit fraction 1/D."
        if operation == "determine_caramanka":
            return "Caramāṅka is selected from the source mapping so the last digit of D times Caramāṅka ends in 9."
        if operation == "generate_remainders":
            return "The exact remainder recurrence generates one complete repeating cycle without floating-point arithmetic."
        if operation == "apply_caramanka":
            return "For each remainder, the last digit of remainder × Caramāṅka supplies the corresponding quotient digit."
        if operation == "construct_recurring_decimal":
            return "The quotient digits are concatenated into the recurring period."
        if operation == "s12_verification":
            return "The digits are compared with conventional long division and the repeating block is checked algebraically."
        if operation == "s13_original_equation":
            return "The equation is retained in the source-supported reciprocal form."
        if operation == "s13_identify_factors":
            return "A, B, C and D are identified from their actual denominator positions, not by heuristic sorting."
        if operation == "s13_verify_progression":
            return "The consecutive factor differences are checked exactly before the sutra rule is used."
        if operation == "s13_identify_last_terms":
            return "The last term is D and the penultimate term is C."
        if operation == "s13_apply_rule":
            return "The source rule sets the last term plus twice the penultimate term equal to zero."
        if operation == "s13_substitute_terms":
            return "The identified D and C expressions are substituted into the source rule."
        if operation == "s13_solve_linear":
            return "The resulting non-constant linear equation is solved exactly."
        if operation == "s13_verification":
            return "The candidate is substituted into every original denominator and both sides of the original reciprocal equation."
        if operation == "s14_input":
            return "The source-supported operation is multiplication by an all-9 multiplier."
        if operation == "s14_multiplier_width":
            return "The number of nines fixes the width retained by the right-hand portion."
        if operation == "s14_select_case":
            return "The source procedure depends on how the multiplicand digit count compares with the multiplier digit count."
        if operation == "s14_padding":
            return "The shorter multiplicand is left-padded with zeroes to the multiplier width before applying the procedure."
        if operation == "s14_split":
            return "The longer multiplicand is split into its excess left part and its right source part at the multiplier width."
        if operation == "s14_ekanyuna":
            return "Ekanyūna takes one less than the source portion specified by the selected case."
        if operation == "s14_left_portion":
            return "For Case 3, the excess part is subtracted from the Ekanyūna right source portion."
        if operation == "s14_complement":
            return "The 9's complement is retained at the exact multiplier width, including leading zeroes."
        if operation == "s14_assemble":
            return "The source-derived portions are assembled into the final product; Case 3 uses the stated minimal positional reconstruction."
        if operation == "s14_verification":
            return "The assembled product is independently checked with ordinary multiplication."
        if operation == "s15_input":
            return "This is the positive integer to be squared using Yāvadūnam."
        if operation == "s15_base":
            return (
                f"The selected practical power-of-ten base is {solution.base}; "
                "the solver chooses by relative deviation."
            )
        if operation == "s15_deviation":
            if solution.case == "below_base":
                return (
                    f"The number is below {solution.base}, so its deficiency is "
                    f"{solution.normalization['deviation_magnitude']}."
                )
            if solution.case == "above_base":
                return (
                    f"The number is above {solution.base}, so its excess is "
                    f"{solution.normalization['deviation_magnitude']}."
                )
            return "The input equals the selected base, so its deficiency or excess is zero."
        if operation == "s15_adjustment":
            if solution.case == "below_base":
                return "Reduce the number by its deficiency to form the left portion."
            if solution.case == "above_base":
                return "Increase the number by its excess to form the left portion."
            return "At the exact base, the left portion remains the base."
        if operation == "s15_square_deviation":
            return (
                f"Square the {solution.normalization['deviation_name']}; "
                "this forms the right portion."
            )
        if operation == "s15_normalization":
            width = solution.normalization["right_width"]
            carry = solution.normalization["carry"]
            if carry:
                return (
                    f"The base gives a {width}-digit right portion. Carry {carry} "
                    "from the squared deviation into the left portion."
                )
            if solution.normalization["padding_applied"]:
                return (
                    f"Pad the right portion to exactly {width} digits, as determined "
                    "by the selected base."
                )
            return f"Keep the right portion at the base-defined width of {width} digits."
        if operation == "s15_assembly":
            return "Join the normalized left portion and fixed-width right portion."
        if operation == "s15_result":
            return "This is the result produced by the Yāvadūnam adjustment and squared-deviation steps."
        if operation == "s15_verification":
            return "The sutra result is independently checked using ordinary integer squaring."
        if operation == "s15_cube_input":
            return "This is the positive integer to be cubed using Yāvadūnam."
        if operation == "s15_cube_base":
            return (
                f"The selected practical power-of-ten base is {solution.base}; "
                "the solver chooses by relative deviation."
            )
        if operation == "s15_cube_deviation":
            if solution.deviation_a < 0:
                return (
                    f"The number is below {solution.base}; its deficiency is "
                    f"{solution.normalization['deviation_magnitude']}."
                )
            if solution.deviation_a > 0:
                return (
                    f"The number is above {solution.base}; its excess is "
                    f"{solution.normalization['deviation_magnitude']}."
                )
            return "The input equals the selected base, so its deviation is zero."
        if operation == "s15_cube_adjustment":
            return "Adjust the number by twice its signed deviation for the first portion."
        if operation == "s15_cube_middle":
            return "Three times the squared deviation forms the middle portion."
        if operation == "s15_cube_right":
            return "The signed cube of the deviation forms the right portion."
        if operation == "s15_cube_normalization":
            return (
                f"Normalize each portion to the base-defined width of "
                f"{solution.normalization['right_width']} digits, propagating carries."
            )
        if operation == "s15_cube_assembly":
            return "Join the normalized left, middle, and right portions."
        if operation == "s15_cube_result":
            return "This is the result produced by the three Yāvadūnam cube portions."
        if operation == "s15_cube_verification":
            return "The sutra result is independently checked using ordinary integer cubing."
        if operation == "s17_input_factors":
            return "These are the explicitly supplied linear factors; S17 does not discover factors from an arbitrary polynomial."
        if operation == "s17_expand_product":
            return "The factor arrays are multiplied exactly to obtain the polynomial."
        if operation == "s17_compare_expansion":
            return "An optional expanded polynomial is compared coefficient by coefficient with the supplied factor product."
        if operation == "s17_differential":
            return "Differentiate the expanded polynomial using exact coefficient arithmetic."
        if operation == "s17_factor_combination":
            return "Construct the corresponding sum of products of the supplied factors; for non-monic factors, omitted slopes weight each term."
        if operation == "s17_relationship_verification":
            return "The explicit factor-combination polynomial is compared with the corresponding differential."
        if operation == "s17_sympy_verification":
            return "SymPy independently differentiates the supplied factor product and checks this differential."
        if operation == "s17_final_verification":
            return "The factorization, every factor-combination relationship, and every independent SymPy derivative must agree."
        if operation.startswith("s16_"):
            explanations = {
                "s16_input": "The stated polynomial factors and expanded polynomial are parsed as exact coefficient arrays.",
                "s16_factor_coefficients": "Missing powers are retained with zero coefficients before summing.",
                "s16_factor_sum": "A factor's coefficient sum is its value at x = 1.",
                "s16_factor_sum_product": "Guṇitasamuccayaḥ multiplies the coefficient sums of the proposed factors.",
                "s16_polynomial_coefficients": "The expanded polynomial is read as an exact coefficient sequence, including zero coefficients.",
                "s16_polynomial_sum": "The sum of these coefficients is the value of the expanded polynomial at x = 1.",
                "s16_compare_sums": "The Sutra's coefficient-sum invariant is checked separately from the exact expansion.",
                "s16_exact_expansion": "Exact coefficient convolution checks every power so a matching sum cannot hide an incorrect expansion.",
                "s16_verification_result": "Both the coefficient-sum relation and exact expanded polynomial must agree.",
                "s16_input_polynomial": "The input polynomial is normalized without changing its exact rational coefficients.",
                "s16_coefficient_sum": "Evaluating the polynomial at 1 is equivalent to adding its coefficients.",
                "s16_x_minus_one": "A zero coefficient sum means P(1) = 0 and indicates x - 1 as a factor.",
                "s16_x_plus_one": "Evaluating at -1 tests whether x + 1 is a factor.",
                "s16_coefficient_sum_result": "The result reports the coefficient sum and the corresponding linear-factor indications.",
                "s16_completion_input": "The input is restricted to a monic cubic for this completion procedure.",
                "s16_known_factor": "The supplied monic linear factor is used as known information, not discovered by generic factorization.",
                "s16_quotient_sum": "Guṇitasamuccayaḥ determines the quotient's coefficient sum from the cubic and known-factor sums.",
                "s16_quotient_end_coefficients": "The quotient's leading and constant coefficients follow from the monic cubic and constant terms.",
                "s16_missing_coefficient": "Subtracting the known end coefficients from the quotient sum gives the missing middle coefficient.",
                "s16_construct_quotient": "The derived coefficients form the only quotient candidate produced by this constrained procedure.",
                "s16_completion_verification": "The candidate is accepted only if exact multiplication reproduces the supplied cubic.",
            }
            return explanations.get(
                operation, "This step applies the source-associated coefficient-sum procedure."
            )
        if operation == "identify_divisor":
            return "The divisor is identified as the main divisor component for the supported Parāvartya procedure."
        if operation == "transpose_coefficients":
            return "The non-leading divisor digits are transposed into the signed coefficients used successively."
        if operation == "successive_quotients":
            return "Successive quotient coefficients are calculated from the dividend digits and transposed coefficients."
        if operation == "remainder_correction":
            return "The working remainder is normalized; a negative remainder is corrected by borrowing one divisor from the quotient."
        if operation == "division_result":
            return "The final quotient and remainder are produced by the Parāvartya calculation."
        return "This explanation reflects the corresponding structured solver step."

    @staticmethod
    def _cross_explanation(
        solution: Solution, mathematics: MathematicalInterpretation
    ) -> str:
        case = solution.case
        case_guidance = mathematics.cases.get(case)
        if case == "mixed":
            return (
                "The operands have opposite-signed deviations; the cross operation uses "
                f"the other operand's signed deviation ({solution.deviation_b:+d})."
            )
        if case == "both_above_base":
            return "Both deviations are positive, so the cross operation adds the excess to the operand."
        if case == "both_below_base":
            return "Both deviations are negative, so the cross operation subtracts the other deviation's magnitude."
        if case == "zero_deviation":
            return "One operand equals the base, so its zero deviation leaves the cross component equal to the other operand."
        if case_guidance:
            return "The cross component follows the source-backed case guidance."
        return "The cross component follows the computed solver step."

    @staticmethod
    def _applicability_explanation(
        solution: Solution, mathematics: MathematicalInterpretation
    ) -> str:
        if solution.sutra_id == "S04":
            return "Parāvartya Yojayet applies here as supported numerical division using transposed divisor coefficients."
        if solution.sutra_id == "S05":
            return "Ekādhikena Pūrveṇa applies because the operation is squaring and the input ends in 5."
        if solution.sutra_id == "S06":
            return "Śūnyam Sāmyasamuccaye applies because both sides have the same linear factor and their outer coefficients differ."
        if solution.sutra_id == "S07":
            return "Anurupye Shunyamanyat applies because the x-coefficients and constants are proportional, while the equations are not fully proportional."
        if solution.sutra_id == "S08":
            return "Sankalana-Vyavakalanabhyam applies because the x- and y-coefficients are interchanged between the two equations."
        if solution.sutra_id == "S09":
            return "Pūrṇāpūrṇābhyām applies because the monic cubic reduces by completion and the shift y = x - h to the supported form y^3 = ky."
        if solution.sutra_id == "S10":
            return "Calana-Kalanābhyām applies because a factor common to the cubic and its first differential persists through the successive-differential test."
        if solution.sutra_id == "S11":
            return "Vyaṣṭi-Samaṣṭi applies because the input has two fourth-power binomials centered on one average binomial with equal opposite offsets."
        if solution.sutra_id == "S13":
            return "Sopāntyadvayamantyam applies because the reciprocal denominators occur as AB, AC, AD and BC and their four identified linear factors form an arithmetic progression."
        if solution.sutra_id == "S14":
            return "Ekanyūnena Pūrveṇa applies because the multiplier consists entirely of digit 9."
        if solution.sutra_id == "S15":
            operation_name = "cubing" if solution.operation == "cubing" else "squaring"
            return (
                f"Yāvadūnam applies to this near-base {operation_name}: {solution.operand_a} "
                f"uses base {solution.base} with {solution.normalization['deviation_name']} "
                f"{solution.normalization['deviation_magnitude']}."
            )
        if solution.sutra_id == "S16":
            mode = solution.normalization["mode"]
            if mode == "factorization_verification":
                return (
                    "Guṇitasamuccayaḥ compares the product of the factor coefficient "
                    "sums with the expanded polynomial's coefficient sum; exact "
                    "multiplication is checked separately."
                )
            if mode == "coefficient_sum_check":
                return (
                    "For a univariate polynomial, the coefficient sum equals P(1), "
                    "so a zero sum indicates x - 1 as a factor."
                )
            return (
                "This source-associated corollary is applied only to the supplied "
                "monic cubic and known monic linear factor; it does not perform "
                "generic factorization."
            )
        if solution.sutra_id == "S17":
            return (
                "Guṇakasamuccayaḥ is applied to the explicitly supplied product "
                "of linear factors, relating those factors to successive "
                "differentials. No generic factorization is attempted."
            )
        if solution.case == "mixed":
            return "The method applies with signed deviations, including the mixed-sign case."
        return "The method applies because the operands are related to a supported convenient base."
