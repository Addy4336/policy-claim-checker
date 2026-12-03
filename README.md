# Policy claim checker

A support answer can quote a return window correctly and still promise the customer free postage. This offline Python CLI checks each claim against a supplied policy and quotes the rule behind each supported or contradicted verdict.

## Try it

From the repository root, run the three original cases with Python 3.10 or newer. The checker uses only the standard library.

```sh
python checker.py --demo
```

The mixed case produces:

```text
Mixed example
  [supported] Unopened kits can be returned within 30 days of delivery
    The cited rule states this claim.
    Line 1: Unopened kits can be returned within 30 days of delivery.
  [contradicted] the shop pays return postage.
    The cited rule names a different payer.
    Line 2: The customer pays return postage.
```

To check your own UTF-8 text files and print JSON, run:

```sh
python checker.py --reference policy.txt --answer answer.txt
```

The same functionality is available as `check(reference, answer)` in `checker.py`. It returns findings in answer order. Each contains the claim, verdict, reason, and a list of source quotations with one-based line numbers. An unsupported answer is a successful check. Missing or empty inputs produce a CLI error.

## How a verdict is reached

1. Read the policy as short, standalone statements. Split answers at sentence boundaries and recognize simple joins such as “and the shop pays …”. Keep joins containing explicit conditions intact.
2. Compare each claim with every policy statement. For a short support policy, this makes every line eligible as evidence. A complete match after case, whitespace, and terminal punctuation normalization earns `supported`.
3. Recognize one additional family of rules. “The shop pays the handling fee” and “The handling fee is paid by the shop” identify the same payer and expense. Under the demo's single-payer assumption, a rule assigning that expense to the other party earns `contradicted`. Different expenses cannot establish a conflict.
4. Return `insufficient_evidence` when no rule verifies the claim. If the policy assigns the same expense to both parties, return that verdict with both quotes so the reader can inspect the conflict.

## Check the work

```sh
python -m unittest -v
```

One test checks the verdicts, claim count, and exact evidence lines for all three demo answers. Another keeps the handling-fee claim fixed while changing the policy's payer. It also checks conflicting rules, different expenses, dropped eligibility conditions, altered deadlines, and negation.

## Where it gets things wrong

With the demo policy, “Return postage is at the buyer's expense” receives `insufficient_evidence`. A reader can verify it, but the payment grammar misses the paraphrase. The checker also assumes standalone policy sentences. An exception inherited from a heading or a later paragraph can invalidate a quoted match. Complex joined claims may stay together, and contradiction detection covers only the payment forms above.

**One change I would make:** Evaluate a local entailment model on a hand-labeled set of paraphrases paired with near-identical claims that change the payer, deadline, or condition. I would adopt it if it recovers missed paraphrases without increasing false support on those near-misses.
