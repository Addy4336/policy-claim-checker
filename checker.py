"""Check individual answer claims against short, plain-English policy statements."""

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Evidence:
    line: int
    quote: str


@dataclass(frozen=True)
class Finding:
    claim: str
    verdict: str
    reason: str
    evidence: tuple[Evidence, ...] = ()


def statements(text):
    """Keep the original wording and one-based line numbers."""
    for number, line in enumerate(text.splitlines(), 1):
        for part in re.split(r"(?<=[.!?])\s+|;\s*", line.strip()):
            if part:
                yield Evidence(number, part)


def clauses(sentence):
    # Split explicit subjects only. Conditions can govern both sides of a join.
    subject = r"(?:the\s+[\w-]+|we|you|they|customers?)"
    verb = r"(?:pay|pays|can|must|will|is|are|may|receive|receives|covers?)"
    join = rf",?\s+(?:and|but)\s+(?={subject}\s+{verb}\b)"
    scoped = r"\b(if|unless|except|when|only|either|or|that|whether|because)\b"
    if re.search(scoped, sentence, re.I) or sentence.endswith("?"):
        return [sentence]
    return re.split(join, sentence, flags=re.I)


def normalized(text):
    return " ".join(text.rstrip(".! ").split())


def payment(text):
    """Extract (payer, expense) from a complete, unconditional payment rule."""
    party = r"(?:the )?(?P<payer>customer|shop)"
    expense = (r"(?:the )?(?P<expense>(?:(?:return|delivery|handling|service) )?"
               r"(?:postage|shipping|fee|charge))")
    active = re.fullmatch(rf"{party} pays (?:for )?{expense}", text.casefold())
    passive = re.fullmatch(rf"{expense} is paid by {party}", text.casefold())
    match = active or passive
    return (match["payer"], match["expense"]) if match else None


def check(reference, answer):
    """Return one Finding per claim in answer order. All evidence is verbatim."""
    if not reference.strip() or not answer.strip():
        raise ValueError("Reference and answer must both contain text.")
    policy = []
    for source in statements(reference):
        rule = normalized(source.quote)
        policy.append((source, rule, payment(rule)))
        # Two complete payment clauses can share one source sentence.
        parts = clauses(source.quote)
        if len(parts) > 1:
            payments = [payment(normalized(part)) for part in parts]
            if all(payments):
                policy.extend((source, None, item) for item in payments)
    results = []
    answer_claims = (part for source in statements(answer) for part in clauses(source.quote))
    for claim in answer_claims:
        key = normalized(claim)
        claim_payment = payment(key)
        supporting, opposing = [], []
        for source, rule, rule_payment in policy:
            if key == rule or (claim_payment and claim_payment == rule_payment):
                supporting.append(source)
            elif claim_payment and rule_payment and claim_payment[1] == rule_payment[1]:
                opposing.append(source)

        if supporting and opposing:
            result = Finding(claim, "insufficient_evidence", "The policy names conflicting payers.",
                             tuple(supporting + opposing))
        elif supporting:
            result = Finding(claim, "supported", "The cited rule states this claim.", tuple(supporting))
        elif opposing:
            result = Finding(claim, "contradicted", "The cited rule names a different payer.", tuple(opposing))
        else:
            result = Finding(claim, "insufficient_evidence", "No rule established this claim.")
        results.append(result)
    return results


DEMO_POLICY = (
    "Unopened kits can be returned within 30 days of delivery.\n"
    "The customer pays return postage."
)
DEMO_ANSWERS = {
    "Supported": "Return postage is paid by the customer.",
    "Unsupported": "Refunds arrive within two business days.",
    "Mixed": "Unopened kits can be returned within 30 days of delivery, and the shop pays return postage.",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="run the three built-in cases")
    parser.add_argument("--reference", type=Path, help="UTF-8 policy file")
    parser.add_argument("--answer", type=Path, help="UTF-8 answer file")
    args = parser.parse_args()
    if args.demo:
        if args.reference or args.answer:
            parser.error("use --demo alone")
        print("Policy\n" + DEMO_POLICY)
        for label, answer in DEMO_ANSWERS.items():
            print(f"\n{label} example")
            for finding in check(DEMO_POLICY, answer):
                print(f"  [{finding.verdict}] {finding.claim}")
                print(f"    {finding.reason}")
                for source in finding.evidence:
                    print(f"    Line {source.line}: {source.quote}")
    else:
        if not args.reference or not args.answer:
            parser.error("supply --demo or both --reference and --answer")
        try:
            findings = check(args.reference.read_text(encoding="utf-8-sig"),
                             args.answer.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            parser.error(str(error))
        print(json.dumps([asdict(finding) for finding in findings], indent=2))


if __name__ == "__main__":
    main()
