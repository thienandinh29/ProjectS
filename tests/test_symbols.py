import unittest

from telex_app.symbols import convert_math, convert_scripts, markdown_to_text, prepare_markdown, code_blocks_to_text


class SymbolTests(unittest.TestCase):
    def test_example_from_user(self):
        out, skipped = convert_scripts("a_j^(1) = max(0, z_j^(1))")
        self.assertEqual(out, "aⱼ⁽¹⁾ = max(0, zⱼ⁽¹⁾)")
        self.assertEqual(skipped, [])

    def test_braces_and_plain_text(self):
        self.assertEqual(convert_scripts("x^{2n+1} + y_{12} = z²")[0], "x²ⁿ⁺¹ + y₁₂ = z²")
        self.assertEqual(convert_scripts("Tiếng Việt")[0], "Tiếng Việt")

    def test_unsupported_is_kept_and_reported(self):
        out, skipped = convert_scripts("a_q và b^q")
        self.assertEqual(out, "a_q và b^q")
        self.assertEqual(skipped, ["_q", "^q"])

    def test_latex_cases(self):
        cases = {
            r"$a_j^{(1)} = \max(0, z_j^{(1)})$": "aⱼ⁽¹⁾ = max(0, zⱼ⁽¹⁾)",
            r"$$\sum_{i=1}^{n} i = \frac{n(n+1)}{2}$$": "∑ᵢ₌₁ⁿ i = (n(n+1))/2",
            r"\int_0^1 x\,dx = \frac12": "∫₀¹ x dx = 1/2",
            r"\frac{-b \pm \sqrt{\Delta}}{2a}": "(-b ± √Δ)/(2a)",
            r"\alpha \to \infty, x \in \mathbb{R}^n": "α → ∞, x ∈ ℝⁿ",
            r"\mathbf{W}^{(1)} \hat{y} \sqrt[3]{8}": "𝐖⁽¹⁾ ŷ ³√8",
            r"\left( x \right) \leq \text{max}": "( x ) ≤ max",
            r"\(\theta_1\) và \[\pi r^2\]": "θ₁ và πr²",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                out, skipped = convert_math(source)
                self.assertEqual(out, expected)
                self.assertEqual(skipped, [])

    def test_unknown_and_non_math_left_alone(self):
        out, skipped = convert_math(r"Giá $5 và $6. \foo x_{1,2}")
        self.assertEqual(out, r"Giá $5 và $6. \foo x_(1,2)")
        self.assertEqual(skipped, [r"\foo", "(đổi sang dạng ^(…) hoặc _(…) ở 1 chỗ không có chỉ số Unicode)"])
        self.assertEqual(convert_math("Tiếng Việt có dấu.")[0], "Tiếng Việt có dấu.")

    def test_markdown_escapes_and_bold(self):
        self.assertEqual(convert_math(r"a \< b \> c \* d"), ("a < b > c * d", []))
        self.assertEqual(convert_math("**W** và **a_j**"), ("𝐖 và 𝐚ⱼ", []))
        out, skipped = convert_math("**Chương 1**: a ** b")
        self.assertEqual(out, "Chương 1: a ** b")
        self.assertEqual(skipped, ["(bỏ in đậm ở 1 đoạn chữ có dấu, giữ chữ thường)"])
        self.assertEqual(convert_math(r"**\alpha**")[0], "α")

    def test_html_sub_sup_and_aggregated_note(self):
        out, skipped = convert_math("z<sup>(1)</sup> = W<SUP>(1)</SUP>x + b<sub>2</sub>, ŷ = σ(z<sup>(2)</sup>)")
        self.assertEqual(out, "z⁽¹⁾ = W⁽¹⁾x + b₂, ŷ = σ(z⁽²⁾)")
        self.assertEqual(skipped, [])
        out, skipped = convert_math("**Bước 1** **Bước 2** x<sub>q</sub>")
        self.assertEqual(out, "Bước 1 Bước 2 x_q")
        self.assertEqual(skipped, ["(đổi sang dạng ^(…) hoặc _(…) ở 1 chỗ không có chỉ số Unicode)", "(bỏ in đậm ở 2 đoạn chữ có dấu, giữ chữ thường)"])

    def test_html_script_fallbacks_from_real_text(self):
        src = "a<sup>−0.732</sup> b<sub>t−1</sub> c<sub>y</sub> d<sup>2×1</sup> e<sup>−z</sup> f<sup>0.20303</sup>"
        out, skipped = convert_math(src)
        self.assertEqual(out, "a^(−0.732) bₜ₋₁ c_y d^(2×1) e⁻ᶻ f^(0.20303)")
        self.assertEqual(skipped, ["(đổi sang dạng ^(…) hoặc _(…) ở 4 chỗ không có chỉ số Unicode)"])

    def test_escaped_brackets_and_bold_numbers_stay_correct(self):
        self.assertEqual(convert_math(r"x = \[1.2, −0.7\]<sup>T</sup>, \(a\) và \(\alpha\) và **0.97**")[0],
                         "x = [1.2, −0.7]ᵀ, (a) và α và 0.97")
        self.assertEqual(convert_math(r"$\pi r^2$ và $\alpha x$")[0], "πr² và αx")

    def test_markdown_structure_removed(self):
        src = "# Tiêu đề\n\n> trích\n\n- mục một\n* mục hai\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n---\n\n*nghiêng* và 2*3\n\n<p align=\"center\"><b>HẾT</b></p>"
        self.assertEqual(markdown_to_text(src),
                         "Tiêu đề\n\ntrích\n\n• mục một\n• mục hai\n\na | b\n1 | 2\n\nnghiêng và 2*3\n\nHẾT")
        text, notes = prepare_markdown("**W**<sup>(1)</sup>")
        self.assertEqual(text, "𝐖⁽¹⁾")

    def test_nested_escaped_brackets_are_not_math(self):
        src = r"ma trận: \[\[4, 3, 2, 3\], \[3, 4, 3, 2\]\] và F = \[\[1, 5\], \[3, 8\]\]"
        self.assertEqual(convert_math(src)[0], "ma trận: [[4, 3, 2, 3], [3, 4, 3, 2]] và F = [[1, 5], [3, 8]]")
        self.assertEqual(convert_math(r"\[\alpha^2\]")[0], "α²")

    def test_matrices_aligned_and_words_with_underscore(self):
        src = r"$W=\begin{bmatrix}0.48&0.75\\0.17&0.91\end{bmatrix},\ h=\begin{bmatrix}x^{(t)}\\a^{(t-1)}\end{bmatrix}$"
        self.assertEqual(convert_math(src)[0], "W=[[0.48, 0.75], [0.17, 0.91]], h=[x⁽ᵗ⁾, a⁽ᵗ⁻¹⁾]ᵀ")
        aligned = "$$\\begin{aligned}\nz&=Wx+b,\\\\\na&=\\tanh(z)\n\\end{aligned}$$"
        self.assertEqual(convert_math(aligned)[0], "z=Wx+b,\na=tanh(z)")
        words = "`lập_trình`, hôm_nay, bún_cá và $\\sum_jW_j \\odot \\boxed{x_i}$"
        self.assertEqual(convert_math(words)[0], "`lập_trình`, hôm_nay, bún_cá và ∑ⱼWⱼ ⊙ xᵢ")
        self.assertEqual(convert_math(r"$\frac{\partial L}{\partial a^{(t)}}$")[0], "(∂L)/(∂a⁽ᵗ⁾)")

    def test_code_blocks_and_markdown_extras(self):
        src = "Dữ liệu:\n\n```text\nD1 = [hôm_qua,  tôi,   học]\n```\n\n```text\n a ---- W ----> b\n```\n\n1. một\n\n`phở` là món"
        text, notes = prepare_markdown(src)
        self.assertEqual(text, "Dữ liệu:\n\nD1 = [hôm_qua, tôi, học]\n\n[Sơ đồ minh họa — chèn hình]\n\n1) một\n\nphở là món")
        self.assertEqual(len(notes), 1)
        self.assertEqual(code_blocks_to_text("```\nx\n```")[1], 0)

    def test_plain_variables_in_dollars_but_not_prices(self):
        self.assertEqual(convert_math("Đầu vào $x$ và $i=6$, $h$")[0], "Đầu vào x và i=6, h")
        self.assertEqual(convert_math("Giá $5 và $6 nhé")[0], "Giá $5 và $6 nhé")

    def test_transpose_calligraphic_and_row_matrix(self):
        out, skipped = convert_math(r"$(u,v)^\top$, $x^{\top}$, $\mathcal L_{\mathrm{BCE}}$, $\begin{bmatrix}2&-1\end{bmatrix}$, $\mathbb{R}^{2\times 2}$")
        self.assertEqual(out, "(u,v)ᵀ, xᵀ, ℒ_(BCE), [2, -1], ℝ^(2×2)")

    def test_latex_listing_cases_underbrace_and_escaped_underscores(self):
        src = "```latex\n\\mathbf{x}\\longrightarrow\\begin{cases}a=1 & \\text{(một)}\\\\[2pt] b=2 & \\text{(hai)}\\end{cases}\n```"
        text, _ = prepare_markdown(src)
        self.assertEqual(text, "𝐱⟶a=1 (một)\nb=2 (hai)")
        self.assertEqual(convert_math(r"$$\underbrace{f_2c_1}_{\text{cũ}}+\underbrace{i_2}_{x}$$")[0], "f₂c₁ (cũ)+i₂")
        self.assertEqual(convert_math(r"c\_{t−1} = f\_2c\_1, w\_y = \[2, 3\], z\_a")[0], "cₜ₋₁ = f₂c₁, w_y = [2, 3], zₐ")
        self.assertEqual(convert_math(r"$\frac{1}{B}\sum_i x_i$ và $\frac{a}{b}=2$")[0], "(1/B)∑ᵢ xᵢ và a/b=2")
        self.assertEqual(convert_math("lập_trình, hôm_nay, f_2c")[0], "lập_trình, hôm_nay, f₂c")


if __name__ == "__main__":
    unittest.main()
