import pathlib
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

PROJ = pathlib.Path(sys.argv[1])
OUT = PROJ / "report" / "Bookstore_Test_Report.docx"
REPO = "https://github.com/sumeyyecomertt/bookstore-testing"

doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(2.2)
sec.top_margin = sec.bottom_margin = Cm(2.0)
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
for lvl, size in ((1, 15), (2, 12.5)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Calibri"
    h.font.size = Pt(size)
    h.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def H(text, lvl=1):
    doc.add_heading(text, level=lvl)


def P(text, bold_prefix=None, italic=False):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    r = p.add_run(text)
    r.italic = italic
    return p


def B(text):
    doc.add_paragraph(text, style="List Bullet")


def CODE(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(9.5)
    return p


def T(header, rows, widths=None, size=9.5):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        run = c.paragraphs[0].add_run(h)
        run.bold = True
        run.font.size = Pt(size)
        shade(c, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(v))
            run.font.size = Pt(size)
    if widths:
        t.autofit = False  # fixed layout: Word keeps the given column widths
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    for k, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))  # a row is never split across pages
        if k == 0:
            trPr.append(OxmlElement("w:tblHeader"))  # header row repeats on every page
    doc.add_paragraph()
    return t


# ------------------------------------------------------------------ title
title = doc.add_heading("Online Bookstore — Test Engineering Project Report", 0)
P("Course project, three-week test engineering assignment", italic=True)
T(["Field", "Value"], [
    ["Team members", "Sema EROL — 2503015001\nSaliha Sümeyye CÖMERT — 220316006\nElif ÖZKANAT — 220315023"],
    ["Repository", REPO + " (private)"],
    ["Python version", "3.12.10 (local, Windows 11), 3.12.16 (GitHub Actions, ubuntu-latest)"],
    ["Tools", "pytest 8.4.2, pytest-cov 7.1.0, coverage.py 7.18.0, Git, GitHub Actions"],
], widths=[4.5, 12])

H("Contribution statement")
T(["Member", "Student ID", "Contribution"], [
    ["Sema EROL", "2503015001",
     "Phase A test design: equivalence partitions and boundary values, complete and reduced decision "
     "tables for discount and shipping, state-transition table; implementation of tests/test_pricing.py "
     "and tests/test_orders.py; traceability matrix (sections 3-4)."],
    ["Saliha Sümeyye CÖMERT", "220316006",
     "Environment setup and baseline measurement; GitHub repository and tag baseline-original; "
     "CI workflow inspection, recording of the successful, fault-injection and restored runs; "
     "flaky/order-dependent test demonstration and repair (sections 1, 8, 9)."],
    ["Elif ÖZKANAT", "220315023",
     "Phase B: running the expanded suite on the original code, defect reports D1-D3 and their separate "
     "fix commits; statement/branch coverage measurement and interpretation; mutation experiment and "
     "analysis (sections 5-7)."],
], widths=[4.5, 3, 9])
P("The report introduction and conclusion were written jointly. All members reviewed every test design, "
  "test and result and can explain them.")

# ------------------------------------------------------------------ 1
H("1. Setup and baseline")
P("The starter archive was extracted, dependencies were installed with "
  "python -m pip install -r requirements.txt and the unmodified code was committed as the initial "
  "commit 2549dd5 (tag baseline-original), including the hidden .github directory. The baseline was "
  "recorded before any change (evidence/baseline_tests.txt, evidence/baseline_coverage.txt/.xml). "
  "The two .txt files were written by PowerShell in UTF-16 and were later converted to UTF-8 for "
  "readability; their content is unchanged.")
T(["Measure", "Baseline (starter suite, original code)"], [
    ["Tests", "2 collected, 2 passed"],
    ["Statement coverage", "30 / 50 = 60.0 %"],
    ["Branch coverage", "11 / 26 = 42.3 %"],
    ["Combined 'Cover' column", "(30 + 11) / (50 + 26) = 41 / 76 = 54 %"],
    ["Missing lines", "orders.py 11, 13, 15, 23-26, 29-33; pricing.py 3, 5, 7, 9, 15, 17, 19, 21"],
], widths=[5, 11.5])
P("The local result was reproduced exactly by the first GitHub Actions run "
  "(run 50288892683, Python 3.12.16): 2 passed, identical coverage table.")

# ------------------------------------------------------------------ 2
H("2. Requirements used as the test oracle")
T(["ID", "Requirement (from the project brief)"], [
    ["R1", "Negative subtotal raises ValueError; zero is a valid subtotal."],
    ["R2", "Premium: 15 % if subtotal ≥ 10 000, else 10 %. Non-premium: 5 % with coupon, else 0 %. No stacking."],
    ["R3", "Free shipping if subtotal ≥ 15 000; otherwise premium 500, non-premium express 1 500, other 1 000."],
    ["R4", "Total = subtotal − discount + shipping; discount rounded down; shipping based on original subtotal."],
    ["R5", "New order: unique ID, existing SKU, qty > 0, price > 0, sufficient stock (exact stock allowed). "
           "Invalid → ValueError, inventory and orders unchanged."],
    ["R6", "Successful order decreases stock, stores calculated total, status PLACED."],
    ["R7", "Only PLACED orders can be shipped/cancelled. Ship → SHIPPED (stock unchanged). "
           "Cancel → CANCELLED, stock restored exactly once."],
    ["R8", "SHIPPED and CANCELLED are terminal; invalid transitions → ValueError with no change; "
           "unknown order ID → KeyError."],
], widths=[1.3, 15.2])

# ------------------------------------------------------------------ 3
H("3. Phase A — Systematic test design")
H("3.1 Equivalence partitions and boundary values", 2)
T(["Input", "Partition", "Class", "Boundary / representative values"], [
    ["subtotal", "EP-S1: < 0", "invalid (R1)", "−1, −10 000"],
    ["subtotal", "EP-S2: 0 … 9 999", "valid", "0, 9 999"],
    ["subtotal", "EP-S3: 10 000 … 14 999", "valid", "10 000, 10 001, 14 999"],
    ["subtotal", "EP-S4: ≥ 15 000", "valid", "15 000, 15 001, 50 000"],
    ["quantity (stock S=5)", "EP-Q1: ≤ 0", "invalid", "−1, 0"],
    ["quantity", "EP-Q2: 1 … S", "valid", "1, S−1 = 4, S = 5"],
    ["quantity", "EP-Q3: > S", "invalid", "S+1 = 6"],
    ["unit price", "≤ 0 / ≥ 1", "invalid / valid", "−1, 0 / 1"],
    ["stock of SKU", "0 / > 0", "invalid / valid", "item 'Z' with stock 0"],
    ["SKU", "exists / not in stock dict", "valid / invalid", "'A' / 'X'"],
    ["order ID", "new / already used (incl. cancelled)", "valid / invalid", "'O1' twice"],
], widths=[3.2, 5, 3, 5.3])

H("3.2 Discount decision table (R2)", 2)
P("Conditions: C1 = subtotal ≥ 10 000, C2 = premium, C3 = coupon. Negative subtotals are handled "
  "separately (R1) and are not part of the table.")
T(["Rule", "C1", "C2", "C3", "Rate %"], [
    ["DT-D1", "T", "T", "T", "15"], ["DT-D2", "T", "T", "F", "15"],
    ["DT-D3", "T", "F", "T", "5"], ["DT-D4", "T", "F", "F", "0"],
    ["DT-D5", "F", "T", "T", "10"], ["DT-D6", "F", "T", "F", "10"],
    ["DT-D7", "F", "F", "T", "5"], ["DT-D8", "F", "F", "F", "0"],
], widths=[2.5, 2, 2, 2, 2.5])
P("Reduced table ('–' = don't care):")
T(["Rule", "C1", "C2", "C3", "Rate %", "Merged", "Justification"], [
    ["D-R1", "T", "T", "–", "15", "D1, D2", "Premium and coupon do not stack, so coupon is irrelevant."],
    ["D-R2", "F", "T", "–", "10", "D5, D6", "Same reason."],
    ["D-R3", "–", "F", "T", "5", "D3, D7", "The 10 000 threshold only applies to premium customers."],
    ["D-R4", "–", "F", "F", "0", "D4, D8", "Same reason."],
], widths=[1.6, 1.1, 1.1, 1.1, 1.5, 1.9, 8.2])

H("3.3 Shipping decision table (R3)", 2)
P("Conditions: C1 = subtotal ≥ 15 000, C2 = premium, C3 = express.")
T(["Rule", "C1", "C2", "C3", "Fee"], [
    ["DT-S1", "T", "T", "T", "0"], ["DT-S2", "T", "T", "F", "0"],
    ["DT-S3", "T", "F", "T", "0"], ["DT-S4", "T", "F", "F", "0"],
    ["DT-S5", "F", "T", "T", "500"], ["DT-S6", "F", "T", "F", "500"],
    ["DT-S7", "F", "F", "T", "1500"], ["DT-S8", "F", "F", "F", "1000"],
], widths=[2.5, 2, 2, 2, 2.5])
T(["Rule", "C1", "C2", "C3", "Fee", "Merged", "Justification"], [
    ["S-R1", "T", "–", "–", "0", "S1–S4", "At or above the threshold shipping is free for everybody."],
    ["S-R2", "F", "T", "–", "500", "S5, S6", "Premium shipping price does not depend on express."],
    ["S-R3", "F", "F", "T", "1500", "S7", "No reduction possible."],
    ["S-R4", "F", "F", "F", "1000", "S8", "No reduction possible."],
], widths=[1.6, 1.1, 1.1, 1.1, 1.5, 1.9, 8.2])
P("The tests implement every rule of the complete tables (not only the reduced ones), with the threshold "
  "condition evaluated exactly at its boundary (10 000 / 9 999 and 15 000 / 14 999).")

H("3.4 State-transition table (R6–R8)", 2)
T(["ID", "Current state", "Event", "Expected next state / result", "Stock effect"], [
    ["ST1", "(none)", "place (valid)", "PLACED", "− quantity"],
    ["ST2", "PLACED", "ship", "SHIPPED", "unchanged"],
    ["ST3", "PLACED", "cancel", "CANCELLED", "+ quantity"],
    ["ST4", "SHIPPED", "ship", "ValueError, stays SHIPPED", "unchanged"],
    ["ST5", "SHIPPED", "cancel", "ValueError, stays SHIPPED", "unchanged"],
    ["ST6", "CANCELLED", "ship", "ValueError, stays CANCELLED", "unchanged"],
    ["ST7", "CANCELLED", "cancel", "ValueError, stays CANCELLED", "unchanged (restored once)"],
    ["ST8", "unknown ID", "ship / cancel", "KeyError", "unchanged"],
    ["ST9", "PLACED / SHIPPED / CANCELLED", "place (same order ID)", "ValueError, existing order unchanged",
     "unchanged"],
], widths=[1.4, 2.8, 2.6, 5.5, 4.2])

# ------------------------------------------------------------------ 4
H("4. Test implementation and traceability")
P("Tests are in tests/test_pricing.py and tests/test_orders.py; tests/test_starter.py is unchanged. "
  "Each test name starts with its requirement ID and each parametrised case carries the design ID "
  "(EP/BV/DT/ST) in its pytest id. A fixture creates a fresh Bookstore for every test, invalid "
  "operations are checked with pytest.raises, and a deep-copied snapshot of stock and orders is "
  "compared before/after every rejected operation to prove that nothing changed.")
T(["Req.", "Test function(s)", "Design items", "Cases"], [
    ["R1", "test_r1_negative_subtotal_raises, test_r1_zero_subtotal_is_valid", "EP-S1, BV −1, BV 0", "7"],
    ["R2", "test_r2_discount_decision_table, test_r2_premium_discount_threshold_boundaries",
     "DT-D1…D8, BV 0/9 999/10 000/10 001", "13"],
    ["R3", "test_r3_shipping_decision_table, test_r3_shipping_threshold_boundaries",
     "DT-S1…S8, BV 0/14 999/15 000/15 001", "12"],
    ["R4", "test_r4_order_total, test_r4_shipping_based_on_original_subtotal, "
           "test_r4_premium_and_coupon_do_not_stack", "rounding, original-subtotal rule", "9"],
    ["R5", "test_r5_valid_quantities_accepted, test_r5_minimum_unit_price_accepted, "
           "test_r5_invalid_order_raises_and_changes_nothing, test_r5_duplicate_order_id_rejected_without_change, "
           "test_r5_cancelled_order_id_cannot_be_reused", "EP-Q1…Q3, price, SKU, ID, ST9", "13"],
    ["R6", "test_r6_successful_order_updates_stock_total_and_status, test_r6_total_uses_all_flags, "
           "test_r6_successive_orders_consume_stock, test_r6_new_store_does_not_alias_input_dict", "ST1", "4"],
    ["R7", "test_r7_st2_ship_placed_order, test_r7_st3_cancel_placed_order_restores_stock", "ST2, ST3", "2"],
    ["R8", "test_r8_terminal_states_reject_transitions, test_r8_stock_restored_exactly_once, "
           "test_r8_st8_unknown_order_raises_key_error", "ST4…ST8", "7"],
], widths=[1.3, 9.2, 4, 1.4], size=8.5)
P("Total: 67 new test cases + 2 unchanged starter tests = 69 collected tests.")

# ------------------------------------------------------------------ 5
H("5. Phase B — Defect discovery and correction")
P("The expanded suite was first run against the unmodified implementation (commit 7f4527b): "
  "8 failed, 61 passed (evidence/phaseB/01_expanded_tests_on_original.txt). The 8 failures were traced "
  "to three distinct defects. Each was corrected in its own commit; the original remains available as "
  "tag baseline-original.")
T(["ID", "Req.", "Reproducing test", "Expected", "Actual (original)", "Correction / commit"], [
    ["D1", "R2", "test_r2_discount_decision_table[DT-D1, DT-D2], "
                 "…threshold_boundaries[BV-10000], test_r4_order_total[premium-15pct-at-10000], "
                 "test_r6_successful_order_…",
     "discount_rate(10000, True, False) = 15; order_total = 9000",
     "10; order_total = 9500",
     "pricing.py:4 'subtotal > 10000' → 'subtotal >= 10000' (bfe1892)"],
    ["D2", "R5", "test_r5_valid_quantities_accepted[BV-exact-stock], test_r6_successive_orders_consume_stock",
     "place qty = stock succeeds, stock becomes 0",
     "ValueError('insufficient stock')",
     "orders.py:14 'quantity >= stock' → 'quantity > stock' (7611c1c)"],
    ["D3", "R7/R8", "test_r8_terminal_states_reject_transitions[ST5-shipped-cancel]",
     "cancel on SHIPPED raises ValueError; state and stock unchanged",
     "Order became CANCELLED and stock was increased",
     "orders.py:30 \"== 'CANCELLED'\" → \"!= 'PLACED'\" (e3d5f46)"],
], widths=[1, 1.4, 4.6, 3.3, 3, 3.6], size=8.5)
T(["After commit", "Result"], [
    ["7f4527b (tests only, original code)", "8 failed, 61 passed"],
    ["bfe1892 (D1 fixed)", "3 failed, 66 passed"],
    ["7611c1c (D2 fixed)", "1 failed, 68 passed"],
    ["e3d5f46 (D3 fixed)", "69 passed"],
], widths=[7, 6])
P("No requirement was changed and no assertion was weakened to obtain passing tests.")

# ------------------------------------------------------------------ 6
H("6. Coverage measurement")
P("Command: python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml. "
  "Statement and branch values were taken from coverage.xml (lines-covered/lines-valid and "
  "branches-covered/branches-valid).")
T(["Suite / code", "Statements", "Statement %", "Branches", "Branch %", "Combined 'Cover'"], [
    ["Starter suite, original code", "30 / 50", "60.0 %", "11 / 26", "42.3 %", "54 %"],
    ["Starter suite, corrected code", "30 / 50", "60.0 %", "11 / 26", "42.3 %", "54 %"],
    ["Expanded suite, original code", "50 / 50", "100 %", "26 / 26", "100 %", "100 %"],
    ["Expanded suite, corrected code", "50 / 50", "100 %", "26 / 26", "100 %", "100 %"],
], widths=[5.2, 2.3, 2.1, 2.1, 2, 2.6])
P("The starter suite missed every error path (lines 3, 15: negative subtotal; 11, 13, 15 of orders.py: "
  "invalid orders), every premium/coupon/express branch and the whole ship/cancel lifecycle. "
  "The targeted tests of section 4 cover all 50 statements and all 26 branch outcomes, so no gap remains. "
  "The 'Cover' column is the combined ratio (covered statements + covered branches) / (statements + branches), "
  "e.g. 41/76 = 54 %, which is neither the statement nor the branch percentage.")
P("Missed branch outcomes of the starter suite (26 − 11 = 15), taken from the missing-branches attribute "
  "of evidence/baseline_coverage.xml, and the tests that now cover them:")
T(["Branch outcome", "Condition / outcome", "Covered by (expanded suite)"], [
    ["orders.py 10→11", "place: duplicate order ID → ValueError",
     "test_r5_duplicate_order_id_rejected_without_change, test_r5_cancelled_order_id_cannot_be_reused"],
    ["orders.py 12→13", "place: unknown SKU / quantity ≤ 0 / price ≤ 0 → ValueError",
     "test_r5_invalid_order_raises_and_changes_nothing [EP-unknown-sku, BV-qty-0, BV-price-0, …]"],
    ["orders.py 14→15", "place: quantity > stock → ValueError",
     "test_r5_invalid_order_raises_and_changes_nothing [BV-stock-plus-1, EP-zero-stock-item]"],
    ["orders.py 24→25", "ship: status ≠ PLACED → ValueError", "test_r8_terminal_states_reject_transitions [ST4, ST6]"],
    ["orders.py 24→26", "ship: PLACED → SHIPPED", "test_r7_st2_ship_placed_order"],
    ["orders.py 30→31", "cancel: status ≠ PLACED → ValueError",
     "test_r8_terminal_states_reject_transitions [ST5, ST7], test_r8_stock_restored_exactly_once"],
    ["orders.py 30→32", "cancel: PLACED → CANCELLED, stock restored", "test_r7_st3_cancel_placed_order_restores_stock"],
    ["pricing.py 2→3", "discount_rate: subtotal < 0 → ValueError",
     "test_r1_negative_subtotal_raises [discount_rate, order_total]"],
    ["pricing.py 4→5", "premium and subtotal ≥ 10 000 → 15 %",
     "test_r2_discount_decision_table [DT-D1, DT-D2], …threshold_boundaries [BV-10000]"],
    ["pricing.py 6→7", "premium below 10 000 → 10 %",
     "test_r2_discount_decision_table [DT-D5, DT-D6], …threshold_boundaries [BV-9999]"],
    ["pricing.py 8→9", "non-premium with coupon → 5 %", "test_r2_discount_decision_table [DT-D3, DT-D7]"],
    ["pricing.py 14→15", "shipping_fee: subtotal < 0 → ValueError", "test_r1_negative_subtotal_raises [shipping_fee]"],
    ["pricing.py 16→17", "subtotal ≥ 15 000 → free shipping",
     "test_r3_shipping_decision_table [DT-S1…S4], …threshold_boundaries [BV-15000]"],
    ["pricing.py 18→19", "premium below 15 000 → 500", "test_r3_shipping_decision_table [DT-S5, DT-S6]"],
    ["pricing.py 20→21", "non-premium express below 15 000 → 1 500",
     "test_r3_shipping_decision_table [DT-S7], …threshold_boundaries [BV-14999]"],
], widths=[2.8, 5.7, 8], size=8.5)
P("Important observation: the expanded suite already had 100 % statement and branch coverage on the "
  "original, defective code. Coverage alone would therefore not have revealed D1–D3; they were found "
  "because the tests use boundary values and exact oracles from the requirements.")

# ------------------------------------------------------------------ 7
H("7. Controlled mutation experiment")
P("Baseline: corrected implementation (e3d5f46), on which both suites pass. 18 mutants were applied one "
  "at a time by mutation/run_mutation.py: 17 single-change mutants (relational, arithmetic, Boolean and "
  "constant replacement) and M07, a deliberately constructed two-token mutant used to study an equivalent "
  "mutant (section 7.1). The script runs the starter suite and the expanded suite against each mutant and "
  "restores the original file afterwards. No mutant was committed. Full pytest output: "
  "mutation/results/raw_log.txt; table: mutation/results/mutation_table.md.")
rows = []
md = (PROJ / "mutation" / "results" / "mutation_table.md").read_text(encoding="utf-8").splitlines()[2:]
for line in md:
    c = [x.strip() for x in line.strip("|").split("|")]
    kills = c[7].split("<br>")
    more = [k for k in kills if k.startswith("(+")]
    names = [k for k in kills if not k.startswith("(+")]
    n = len(names) + (int(re.search(r"\d+", more[0]).group()) if more else 0)
    killers = ("; ".join(names[:2]) + (f" (+{n - 2} more)" if n > 2 else "")) if c[7] != "-" else "–"
    starter = c[5]
    rows.append([c[0], c[1].replace("bookstore/", ""), c[2], c[3].strip("`") + " → " + c[4].strip("`"),
                 starter, c[6], killers])
rows = [r if r[0] != "M07" else r[:4] + ["equivalent", "equivalent"] + [r[6]] for r in rows]
T(["ID", "File:line", "Operator", "Change", "Starter", "Expanded", "Killed by (expanded)"],
  rows, widths=[1.2, 2.3, 1.9, 3.3, 1.8, 1.8, 4.8], size=7.5)
H("7.1 Equivalent mutant", 2)
P("M07 (shipping_fee: subtotal >= 15000 → subtotal > 14999) is equivalent: the brief restricts subtotals "
  "to integers, and for every integer x, x ≥ 15000 ⇔ x > 14999. No test within the required input "
  "domain can distinguish it, so it is excluded from the score. It was not assumed equivalent because it "
  "survived; the equivalence was argued from the input domain. M07 is the only mutant that changes two "
  "tokens (operator and constant); it is therefore not counted among the 17 single-change mutants and is "
  "classified as equivalent for both suites. Invalid mutants: 0. Timeouts: 0.")
H("7.2 Mutation scores", 2)
T(["Suite", "Killed", "Survived (non-equiv.)", "Equivalent", "Invalid / timeout", "Mutation score"], [
    ["Starter (2 tests)", "1 (M15)", "16", "1", "0 / 0", "1 / 17 = 5.9 %"],
    ["Expanded (69 tests)", "17", "0", "1", "0 / 0", "17 / 17 = 100 %"],
], widths=[3.5, 2, 3.2, 2, 2.6, 3.2])
P("Iteration: round 1 ran the 18 mutants against the starter suite; 16 non-equivalent mutants survived "
  "(all except M15). Each survivor was traced to a design item that the starter suite does not exercise "
  "(boundaries 0/10 000/15 000, quantity/price 0, floor rounding, premium/coupon/express branches, "
  "ship/cancel transitions). Round 2 ran the same mutants against the expanded suite of sections 3–4, "
  "which contains tests for these items: every non-equivalent mutant was killed. The expanded suite was "
  "designed in Phase A, before the mutation experiment, so the experiment confirmed its strength rather "
  "than prompting new tests; because no non-equivalent mutant survived round 2, no further tests were "
  "required. The 'killed by' column shows which tests are responsible.")
H("7.3 Coverage versus mutation score", 2)
P("Coverage tells whether code was executed; the mutation score tells whether the tests would notice if it "
  "were wrong. Examples from this project: M02 (>= → >) and M12/M13 (<= 0 → < 0) are on lines that a "
  "100 %-coverage suite executes, but they are only killed by tests at the exact boundary value. M10 "
  "(// → /) is executed by every order-total test but only killed by cases whose discount is not a whole "
  "number of cents. Conversely, the expanded suite reached 100 % coverage even on the defective original "
  "code. High coverage is therefore necessary but not sufficient for fault detection.")
H("7.4 Revisions to the experiment", 2)
P("Single-change mutants: M16 and M17 previously replaced a whole condition "
  "(order['status'] != 'PLACED' → order['status'] == 'CANCELLED'), i.e. two tokens at once. They were "
  "replaced by single-change mutants: M16 changes the constant 'PLACED' → 'SHIPPED' in ship() and M17 "
  "changes the operator != → == in cancel(). The table and scores above come from the regenerated run.")

# ------------------------------------------------------------------ 8
H("8. Phase C — Continuous integration")
H("8.1 Workflow inspection (.github/workflows/tests.yml)", 2)
T(["Element", "Configuration", "Meaning"], [
    ["Trigger", "on: [push, pull_request]", "Every push (any branch or tag) and every pull request runs the suite. "
                                            "Pushing the tag baseline-original therefore also started a run."],
    ["Runner", "runs-on: ubuntu-latest", "Clean Linux VM for every run — no local state can leak in."],
    ["Python", "actions/setup-python@v5, '3.12'", "Matches the required version (3.12.16 was installed)."],
    ["Installation", "pip install -r requirements.txt", "pytest and pytest-cov from the pinned ranges."],
    ["Tests + coverage", "pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml",
     "Fails the job if any test fails; prints statement/branch coverage."],
    ["Artifact", "actions/upload-artifact@v4, if: always()", "coverage.xml is uploaded even when tests fail."],
], widths=[2.6, 5.6, 8.3], size=8.5)
P("Note: GitHub reported the warning 'Node.js 20 is deprecated … forced to run on Node.js 24' for "
  "checkout@v4, setup-python@v5 and upload-artifact@v4. It does not affect the results.")
H("8.2 CI runs", 2)
T(["Run", "Commit", "Content", "Expected", "Observed"], [
    ["#1", "2549dd5", "Original starter code (baseline), branch main", "pass", "PASS — 2 passed (run 50288892683)"],
    ["#2", "2549dd5", "Same commit, triggered by pushing tag baseline-original", "pass", "PASS"],
    ["#3", "7f4527b", "Expanded tests on original code", "fail", "FAIL — 8 failed, 61 passed"],
    ["#4", "e3d5f46", "D1–D3 fixed", "pass", "PASS — 69 passed"],
    ["#5", "8962916", "Flaky-test demonstration added (excluded from suite)", "pass", "PASS — 69 passed"],
    ["#6", "fb21b79", "TEMPORARY fault: exact stock rejected again (D2 re-introduced)", "fail",
     "FAIL — 2 failed (BV-exact-stock, successive_orders)"],
    ["#7", "ec4130e", "Revert of the temporary fault", "pass", "PASS — 69 passed"],
    ["#8", "970f876", "README, evidence and report", "pass", "PASS"],
], widths=[1, 1.8, 6.0, 1.8, 5.9], size=8.5)
P("All runs: " + REPO + "/actions. The three required runs are #4 (successful), #6 (temporary fault) "
  "and #7 (restored); their screenshots follow (files in evidence/ci/). Commits pushed after run #8 "
  "(report finalisation, mutation-script fix and regenerated evidence) also trigger the workflow; their "
  "runs are listed on the Actions page. "
  "The fault-injection run shows CI acting "
  "as a regression gate: the defect was re-introduced in a single-character change and the boundary tests "
  "immediately turned the pipeline red; the revert restored a green build.")

from docx.shared import Cm as _Cm
for fname, cap in [
    ("ci_run1_pytest.png", "Run #1 — baseline: starter suite on original code, 2 passed, 54 % combined coverage."),
    ("ci_run4_success.png", "Run #4 — successful run after correcting D1–D3."),
    ("ci_run6_failure.png", "Run #6 — temporary fault pushed: job fails (exit code 1)."),
    ("ci_run6_pytest_log.png", "Run #6 — pytest log: the two exact-stock boundary tests detect the fault "
                               "(2 failed, 67 passed) while coverage is still 100 %."),
    ("ci_run7_restored.png", "Run #7 — fault reverted, pipeline green again."),
]:
    doc.add_picture(str(PROJ / "evidence" / "ci" / fname), width=_Cm(16))
    cp = doc.add_paragraph()
    r = cp.add_run("Figure: " + cap)
    r.italic = True
    r.font.size = Pt(9)
P("Run #6 also illustrates the coverage/fault-detection gap: with the fault present the suite still "
  "reported 100 % statement and branch coverage, yet the build failed only because two tests assert the "
  "exact-stock boundary.")

# ------------------------------------------------------------------ 9
H("9. Flaky / order-dependent test investigation")
P("Demonstration in flaky_demo/ (kept outside tests/; pytest.ini sets testpaths = tests so it never runs "
  "in the real suite or in CI). flaky_demo/conftest.py shuffles the test order with a seed taken from "
  "FLAKY_SEED, simulating random ordering in a reproducible way; flaky_demo/run_repeats.py runs a "
  "directory 10 times with seeds 1–10.")
P("Cause: in flaky_demo/before/test_shared_state.py both tests share one module-level Bookstore. "
  "test_place_reduces_stock mutates it, so test_initial_stock_is_three only passes if it runs first.",
  bold_prefix="")
P("Repair: flaky_demo/after/test_isolated.py creates a fresh Bookstore through a pytest fixture for "
  "each test (isolation); the outcome no longer depends on the order.")
T(["Version", "Runs", "Passed", "Failed", "Observation"], [
    ["Before (shared state)", "10", "3", "7", "Passes only for seeds 5, 7, 9 (initial-stock test first)"],
    ["After (fixture)", "10", "10", "0", "Passes in both orders"],
], widths=[3.8, 1.3, 1.5, 1.5, 8.4])
P("Raw outputs: flaky_demo/results_before.txt and flaky_demo/results_after.txt. The real suite uses the "
  "same fixture pattern, which is why it is order-independent.")

# ------------------------------------------------------------------ 10
H("10. Conclusion")
B("Most effective tests: the boundary cases taken from the decision tables (DT-D1/D2 and BV-10000), the "
  "exact-stock boundary (BV-exact-stock) and the invalid-transition rows of the state table (ST5). "
  "Together they found all three defects and killed most mutants.")
B("High coverage did not guarantee fault detection: the expanded suite reached 100 % statement and branch "
  "coverage on the defective code, and the starter suite's 54 % coverage killed only 1 of 17 "
  "non-equivalent mutants. Precise oracles at boundaries made the difference.")
B("CI supported regression testing by running the full suite on every push in a clean environment; "
  "a re-introduced boundary defect was caught automatically.")
B("Limitations: only 18 hand-selected mutants (no mutation tool), one of which (M07) is a deliberately "
  "constructed two-token equivalent mutant judged manually; inputs outside the specified types "
  "(floats, None, strings) are out of scope and untested; the flaky demo simulates ordering rather than "
  "using a real parallel runner.")

# ------------------------------------------------------------------ 11
H("11. Reproducing the results")
for line in [
    "python -m pip install -r requirements.txt",
    "python -m pytest -v",
    "python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml",
    "python mutation/run_mutation.py",
    "python flaky_demo/run_repeats.py flaky_demo/before",
    "python flaky_demo/run_repeats.py flaky_demo/after",
    "git checkout baseline-original   # original code; git checkout main to return",
]:
    CODE(line)

OUT.parent.mkdir(exist_ok=True)
doc.save(OUT)
print(OUT)
