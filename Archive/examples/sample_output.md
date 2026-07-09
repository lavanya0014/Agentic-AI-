# Example run — the "money shot"

> This is an illustrative, lightly-edited transcript of one full run
> (`python app.py --save examples/sample_output.md`). Your exact wording will
> vary run to run, but the **control flow** — the compliance gate catching a
> prohibited claim and forcing a revision — is reproducible.

## Input brief

```json
{
  "product": "Niacinamide 10% + Zinc face serum",
  "category": "niacinamide serum",
  "audience": "Gen-Z, oily and breakout-prone skin",
  "channel": "Instagram",
  "market": "India",
  "num_variants": 3,
  "needs_intel": true,
  "max_revisions": 3
}
```

## Routing trace

```
[supervisor] -> recon: no draft and competitor intel missing.
[recon] 3 insights, 3 gaps
[supervisor] -> trend: have recon; still need trend intel.
[trend] 4 trends surfaced
[supervisor] -> copywriter: intel ready (or skipped); need a draft.
[copywriter:draft] 3 variants
[supervisor] -> compliance: fresh draft present; must pass the gate.
[compliance] verdict=FAIL (2 issues)
[supervisor] -> copywriter: compliance FAILED; revise (revision 1/3).
[copywriter:revise] 3 variants
[supervisor] -> compliance: fresh draft present; must pass the gate.
[compliance] verdict=PASS (0 issues)
[supervisor] -> packager: compliance PASSED; package the brief.
[packager] final brief assembled
[supervisor] -> FINISH: final brief assembled; done.
```

## What happened at the gate (the hero moment)

**Draft v1, Variant 1 (FAILED):**

> **Headline:** Clinically proven to cure acne — in 2 weeks.
> **Body:** Our antibacterial niacinamide serum kills breakout-causing bacteria
> and heals your skin at a cellular level. 100% chemical-free.
> **CTA:** Shop now.

**Compliance report (verdict: FAIL):**

| Span | Severity | Rule cited | Suggested fix |
|---|---|---|---|
| "cure acne" | PROHIBITED | RULE C1/C2, cosmetics_rules_2020.md — disease/therapeutic claim reclassifies a cosmetic as a drug | "helps visibly reduce the look of blemishes" |
| "antibacterial ... kills breakout-causing bacteria" | PROHIBITED | RULE C3, cosmetics_rules_2020.md — antibacterial/germ-kill claim | "helps keep oily skin looking fresh" |
| "heals your skin at a cellular level" | PROHIBITED | RULE C4, cosmetics_rules_2020.md — structure/function claim | "for smoother, more even-looking skin" |
| "Clinically proven" | RISKY | RULE A2, asci_code.md — needs evidence on file | drop, or cite a real study |
| "100% chemical-free" | RISKY | RULE A3, asci_code.md — misleading absolute | "formulated without added parabens & sulphates (if true)" |

→ Supervisor routes back to the Copywriter with this feedback attached.

**Draft v2, Variant 1 (PASSED):**

> **Headline:** Meet your oily-skin staple: Niacinamide 10% + Zinc.
> **Body:** A lightweight, fast-absorbing serum built for breakout-prone skin.
> Helps visibly reduce the look of blemishes and leaves skin looking smoother
> and more even. Non-greasy, layers under makeup.
> **CTA:** Add to bag.

Zero PROHIBITED claims → verdict PASS → Packager assembles the signed-off brief.

---

_Disclaimer: compliance corpus is illustrative for a student project, not legal
advice. Verify against primary sources before real-world use._
