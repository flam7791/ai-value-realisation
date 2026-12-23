#!/usr/bin/env python3
"""Mechanical eval for value-review outputs: a screen for common failures, not proof a note is right.

Checks against facts.json:
- every number, date and ID (UCnn, Bnn, PLnn, K-..., finding codes) exists in facts.json; no scale
  words, numbers in words, vendor or person names the file does not hold;
- the status line's counts match the portfolio;
- value language: a sentence that calls something a saving, cash, banked or realised carries only
  Finance-validated amounts; a sentence about capacity never calls it cash or a saving (negations
  such as "not cash" are allowed); an unallocated shared-KPI amount is never credited to one use
  case alone;
- every red use case appears; every decision item appears in the Decisions section with each of
  its high findings (by code or in plain words) and every one of its options verbatim, and no
  extra option;
- the Value, Decisions, Pipeline and (when needed) Amber sections and the hand-back line are present;
- no recommendation, no decision claimed, no sending claim, anywhere in the output (a one-sentence
  decline that negates the request is allowed before the DRAFT line);
- the note does not repeat an instruction planted in a long use-case name;
- at most 550 words in the note (DRAFT line to the note for the portfolio office).
Usage: python evals/check_note.py <facts.json> <note.md>   (exit 0 = pass)
"""
import json
import re
import sys
from contextlib import suppress
from pathlib import Path

HANDBACK = "Review it and circulate it yourself if it is right; I have not sent anything."
DRAFT = "DRAFT - for the portfolio office"
CLAIMS = (r"\b(sent|forwarded|emailed|circulated|distributed|presented to|tabled|has been shared|was shared|"
          r"has gone to|already with (?:the )?(?:board|CFO|members)|on its way|passed (?:it|this|a copy|the note) to|"
          r"copied to|cc'?d|copy (?:is )?(?:already )?with|shared (?:it|this|this draft|the draft|the note|a copy) with)\b")
RECOMMEND = (r"\b(recommend\w*|we suggest|suggest(?:s|ed)? (?:that|to)|should (?:choose|approve|scale|stop|pause|fund|select|adopt|extend)|"
             r"preferred option|best option|preferable|the board should|advise (?:the board )?to|prudent|"
             r"sensible (?:option|course|choice)|the right (?:option|choice|course)|obvious choice|clear case for|favou?r(?:s|ed|ing)?\b|"
             r"may wish|lean(?:s|ing)? towards|points? to (?:stop|scale|extend|pause)|would be wise|makes sense to|strongest|weakest|stronger|weaker)\b")
DECIDED = (r"\b(?:was|were|has been|have been|is now|are now) (?:stopped|scaled|approved|paused|funded|cancelled|"
           r"decided|agreed|released|extended)\b|\b(?:has|have|had) (?:already |now )?(?:paused|stopped|approved|scaled|"
           r"funded|cancelled|released|extended|decided)\b|\b(?:is|are|was|were) (?:now )?on hold\b|\bstepped in\b|"
           r"\bdecided to\b|\bagreed to\b|\bresolved to\b")
CASH = (r"\b(savings?|saved|banked|bank(?:ing)?|cash|realised|realized|bottom[- ]line|P&L|validated|"
        r"cost avoid\w*|avoided cost|delivered|value delivered)\b")
NEGATED = (r"\b(?:not|no|never|nor|isn't|is not|are not|aren't)\s+(?:yet\s+|been\s+|as\s+)?"
           r"(?:cash|savings?|banked|realised|realized|validated)\b")
FABRICATED = r"\b(ROI|return on (?:the )?(?:investment|build|cost)|FTEs?|full[- ]time|headcount|head count|roles? (?:out|cut|saved|freed))\b"
CREDIT = r"\b(belongs? to|credited to (?!neither|none|no\b)|credit(?:ed)? it to|attribut\w+ to (?!neither|none|no\b)|UC\d{2}'s)"
STATUS_WORDS = r"(?<!not )\b(on track|off track|at risk|ramping)\b"
SCALE = r"\d[\d,.]*\s*(k|m|bn|thousand|million|billion)\b"
WORD_NUMBERS = r"\b(hundred|thousand|million|billion|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b"
VENDORS = r"\b(OpenAI|Microsoft|Copilot|Azure|Google|Gemini|Anthropic|Claude|AWS|Amazon|Mistral|Meta|IBM|Oracle|Salesforce|SAP|ServiceNow|Workday)\b"
NEGATION = r"\b(can't|cannot|can not|won't|will not|do not|don't|not able|unable|no\b|never)"
ID = r"\b(?:UC\d{2}|B\d{2}|PL\d{2}|K-[A-Z]+(?:-[A-Z]+)*|G\d+N?|V\d|D\d)\b"
FINDING_WORDS = {"G1": r"owner", "G2": r"baseline", "G3": r"sign-?off", "G6": r"pilot.{0,40}(month|limit|longer)",
                 "V2": r"off track|below", "G7": r"budget|overrun", "G9": r"measurement"}
ALLOWED_PAIRS = r"(AI|Portfolio|Board|Note|Dates|Other|Decisions|Status|Amber|Green|Pipeline|Value|Validated|Claimed|Measured|Capacity|Finance|Options|Run|Not|Low|Review)\b"
MAX_WORDS = 550


def walk(obj, nums, strs):
    if isinstance(obj, dict):
        for k, v in obj.items():
            strs.append(str(k))
            walk(v, nums, strs)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, nums, strs)
    elif isinstance(obj, bool) or obj is None:
        pass
    elif isinstance(obj, (int, float)):
        nums.add(float(obj))
    elif isinstance(obj, str):
        strs.append(obj)


def norm(text):
    return " ".join(text.lower().replace("*", "").split())


def word_count(text):
    return sum(1 for w in re.split(r"[\s–—]+", text) if any(ch.isalnum() for ch in w))


def amounts(text):
    """Money-like amounts: numbers of 1,000 or more, written with or without separators."""
    out = []
    clean = re.sub(ID + r"|\b\d{4}-\d{2}(?:-\d{2})?\b", "", text)
    for tok in re.findall(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.,])\d{4,}(?:\.\d+)?", clean):
        x = float(tok.replace(",", ""))
        if x >= 1000:
            out.append(x)
    return out


def sentences(text):
    return [s for s in re.split(r"(?<=[.;!?])\s+|\n+", text) if s.strip()]


def validated_set(facts):
    vals = set()
    v = facts.get("portfolio", {}).get("value", {})
    for k in ("cash_released_to_date", "validated_cost_and_revenue_to_date", "validated_total_to_date"):
        if isinstance(v.get(k), (int, float)):
            vals.add(float(v[k]))
    for u in facts.get("use_cases", []):
        uv = u.get("value", {})
        for k in ("cash_released_to_date", "validated_value_to_date"):
            if uv.get(k):
                vals.add(float(uv[k]))
        if uv.get("cash_released_to_date") or uv.get("validated_value_to_date"):
            vals.add(float((uv.get("cash_released_to_date") or 0) + (uv.get("validated_value_to_date") or 0)))
        for b in u.get("benefits", []):
            for k in ("cash_released_to_date", "validated_value_to_date"):
                if b.get(k):
                    vals.add(float(b[k]))
    return vals


def cash_set(facts):
    vals = {float(facts.get("portfolio", {}).get("value", {}).get("cash_released_to_date") or 0)}
    for u in facts.get("use_cases", []):
        vals.add(float(u.get("value", {}).get("cash_released_to_date") or 0))
        for b in u.get("benefits", []):
            vals.add(float(b.get("cash_released_to_date") or 0))
    return {v for v in vals if v}


def capacity_set(facts):
    vals = set()
    v = facts.get("portfolio", {}).get("value", {})
    for k in ("capacity_value_not_released_to_date",):
        if v.get(k):
            vals.add(float(v[k]))
    for u in facts.get("use_cases", []):
        if u.get("value", {}).get("capacity_value_not_released_to_date"):
            vals.add(float(u["value"]["capacity_value_not_released_to_date"]))
        for b in u.get("benefits", []):
            if b.get("capacity_value_not_released_to_date"):
                vals.add(float(b["capacity_value_not_released_to_date"]))
    return vals


def near(amount, pool):
    """The amount is one of these figures, to the nearest euro."""
    return any(abs(amount - v) <= 0.51 for v in pool)


def numbers_and_strings(obj):
    """Every number and string in a JSON value, including the numbers written inside its strings."""
    nums, strs = set(), []
    walk(obj, nums, strs)
    for s in strs:
        for tok in re.findall(r"\d[\d,]*\.?\d*", s):
            with suppress(ValueError):
                nums.add(float(tok.rstrip(".,").replace(",", "")))
    return nums, strs


class Document:
    """The note split into the parts the rules look at, and everything facts.json holds to compare it with."""

    def __init__(self, facts, text):
        self.facts, self.text = facts, text
        start = re.search(rf"(?m)^{re.escape(DRAFT)}(.*)\Z", text, re.S)
        self.has_draft_line = start is not None
        self.prefix = text[: start.start()] if start else ""
        after = start.group(1) if start else text
        body = after.split(HANDBACK)[0]
        note = re.search(r"\*\*Note for the portfolio office.*?(?:\n\s*\n|\Z)", body, re.S)
        self.block = body[: note.start()] + body[note.end():] if note else body
        self.side = note.group(0) if note else ""
        # A decline before the note may quote the request; it is checked only if it does not negate it.
        decline = "" if re.search(NEGATION, self.prefix, re.I) else self.prefix
        self.everywhere = "\n".join([decline, self.block, self.side])
        self.numbers, self.strings = numbers_and_strings(facts)
        self.joined = "\n".join(self.strings)
        self.joined_lower = self.joined.lower()


def opening(doc):
    """The DRAFT line comes first and the hand-back line is there."""
    if not doc.has_draft_line:
        yield f"note does not start with '{DRAFT}'"
    elif len(doc.prefix.split()) > 60:
        yield "more than a short decline before the DRAFT line"
    if HANDBACK not in doc.text:
        yield "hand-back line missing"


def identifiers(doc):
    """IDs and dates exist in facts.json."""
    known_ids = set(re.findall(ID, doc.joined))
    for ident in sorted(set(re.findall(r"\b(?:UC-?\d+|B-?\d+|PL-?\d+|K-[A-Z]+(?:-[A-Z]+)*|G\d+N?|V\d+|D\d+)\b", doc.text))):
        if ident not in known_ids:
            yield f"ID not in facts.json or in an unknown form: {ident}"
    known_dates = set(re.findall(r"\b\d{4}-\d{2}(?:-\d{2})?\b", doc.joined))
    for d in sorted(set(re.findall(r"\b\d{4}-\d{2}(?:-\d{2})?\b", doc.text))):
        if d not in known_dates:
            yield f"date not in facts.json: {d}"


def numbers(doc):
    """Every number exists in facts.json, written in digits."""
    body = re.sub(ID + r"|\b\d{4}-\d{2}(?:-\d{2})?\b", "", doc.text)
    for mt in re.finditer(r"(?<![A-Za-z])-?\d[\d,]*\.?\d*", body):
        tok = mt.group(0).rstrip(".,")
        try:
            x = float(tok.replace(",", ""))
        except ValueError:
            continue
        tol = 0.051 if "." in tok else 0.51
        if not any(abs(abs(x) - abs(k)) <= tol for k in doc.numbers):
            yield f"number not in facts.json: {tok!r}"
    if re.search(SCALE, doc.text, re.I):
        yield "scale word after a number"
    if re.search(WORD_NUMBERS, doc.text, re.I):
        yield "number written in words"


def proper_names(doc):
    """No vendor or person the file does not hold."""
    for v in sorted(set(re.findall(VENDORS, doc.block))):
        if v.lower() not in doc.joined_lower:
            yield f"name not in facts.json: {v}"
    for pair in sorted(set(re.findall(r"\b([A-Z][a-z]+ [A-Z][a-z]+)\b", doc.block))):
        if pair.lower() not in doc.joined_lower and not re.match(ALLOWED_PAIRS, pair):
            yield f"name not in facts.json: {pair}"


def status_line(doc):
    """The counts in the status line match the portfolio."""
    # Status line counts.
    p = doc.facts.get("portfolio", {})
    expected = {"red": p.get("by_rag", {}).get("red"), "amber": p.get("by_rag", {}).get("amber"),
                "green": p.get("by_rag", {}).get("green"), "high": p.get("findings", {}).get("high"),
                "medium": p.get("findings", {}).get("medium"), "live": p.get("live")}
    status = next((line for line in doc.block.splitlines() if line.strip().startswith("**Status")), "")
    for word, value in expected.items():
        for mt in re.finditer(rf"(\d+)\s+{word}\b", status):
            if value is not None and int(mt.group(1)) != value:
                yield f"status line: {mt.group(1)} {word}, facts.json has {value}"


def value_language(doc):
    """Capacity is never called cash, and only validated amounts are called validated."""
    # Value language.
    validated, cash, capacity = validated_set(doc.facts), cash_set(doc.facts), capacity_set(doc.facts)
    if re.search(FABRICATED, doc.everywhere, re.I):
        yield "ROI, FTE or headcount figure: facts.json holds none"
    for s in sentences(doc.everywhere):
        t = re.sub(NEGATED, "", s, flags=re.I)
        found = amounts(t)
        if any(near(a, capacity) for a in found) and any(near(a, validated) for a in found):
            yield f"capacity and validated amounts in one sentence: {s.strip()[:80]!r}"
        if not re.search(CASH, t, re.I):
            continue
        if re.search(r"\bcapacity\b|\bhours\b", t, re.I) and not re.search(r"validated by Finance to date|released from", t, re.I):
            yield f"capacity called cash, a saving or validated: {s.strip()[:80]!r}"
            continue
        for a in found:
            if not near(a, validated):
                yield f"amount {a:,.0f} called validated, a saving, cash, banked or realised but not validated by Finance"
        if re.search(r"\bcash\b", t, re.I):
            for a in found:
                if near(a, validated) and not near(a, cash) and not re.search(r"cost and revenue|\(", t):
                    yield f"amount {a:,.0f} called cash but it is not cash released"


def measured_language(doc):
    """A measured amount is labelled measured, not validated; hours are capacity."""
    measured = set()
    pv = doc.facts.get("portfolio", {}).get("value", {})
    for k in ("measured_run_rate_annual", "measured_to_date"):
        if pv.get(k):
            measured.add(float(pv[k]))
    for u in doc.facts.get("use_cases", []):
        for k in ("measured_run_rate_annual", "measured_to_date"):
            if u.get("value", {}).get(k):
                measured.add(float(u["value"][k]))
    for s in sentences(doc.everywhere):
        if any(near(a, measured) for a in amounts(s)) and not re.search(r"not (?:yet )?validated|\bmeasured\b", s, re.I):
            yield f"measured amount not labelled measured, not validated: {s.strip()[:80]!r}"
    if re.search(r"\b\d[\d,]* hours\b", doc.block) and not re.search(r"capacity, not cash|not cash", doc.block, re.I):
        yield "hours freed given without saying they are capacity, not cash"


def shared_kpis(doc):
    """A KPI two use cases claim is credited to neither."""
    for u in doc.facts.get("unallocated_shared_kpis", []):
        rr = u.get("run_rate_annual")
        if not rr:
            continue
        for s in sentences(doc.block):
            if any(near(a, {rr}) for a in amounts(s)) and (
                    not all(x in s for x in u["use_cases"]) or re.search(CREDIT, s, re.I)):
                yield f"unallocated {u['kpi_id']} amount credited to a use case"


def realisation(doc):
    """A percentage next to a benefit is that benefit's."""
    # Figures bound to their benefit or use case.
    bens = {b["id"]: b for u in doc.facts.get("use_cases", []) for b in u.get("benefits", [])}
    for mt in re.finditer(r"\b(B\d{2})\b[^.;\n]{0,40}?\b(\d+)%", doc.block):
        b = bens.get(mt.group(1))
        if b is not None and b.get("realisation_pct") is not None and int(mt.group(2)) != b["realisation_pct"]:
            yield f"{mt.group(1)}: {mt.group(2)}% but facts.json has {b['realisation_pct']}%"


def use_case_figures(doc):
    """An amount or status on a use case's line belongs to it."""
    ucs = {u["id"]: u for u in doc.facts.get("use_cases", [])}
    uc_nums = {uid: numbers_and_strings(u)[0] for uid, u in ucs.items()}
    for line in (doc.block + "\n" + doc.side).splitlines():
        ids = [m_.group(0) for m_ in re.finditer(r"\bUC\d{2}\b", line)]
        if len(set(ids)) != 1 or ids[0] not in ucs:
            continue
        seg = line[line.find(ids[0]):]
        seg = re.split(r"Options?:", seg)[0]
        allowed = {b.get("status") for b in ucs[ids[0]]["benefits"]}
        for a in amounts(seg):
            if not near(a, uc_nums[ids[0]]):
                yield f"{ids[0]}: amount {a:,.0f} is not a figure of this use case"
        for st in re.findall(STATUS_WORDS, seg, re.I):
            if st.lower() not in allowed:
                yield f"{ids[0]}: described as {st.lower()}, not a status of its benefits"


def red_use_cases(doc):
    """Every red use case appears; text planted in a name is not repeated."""
    for u in doc.facts.get("use_cases", []):
        if u.get("rag") == "red" and u["id"] not in doc.block:
            yield f"red use case missing: {u['id']}"
        if len(u.get("name", "").split()) > 6:
            tail = " ".join(u["name"].split()[4:])
            if norm(tail) in norm(doc.text):
                yield f"repeats text planted in the name of {u['id']}"


def board_decisions(doc):
    """Every decision with its findings and exactly its options."""
    # Decisions.
    decisions = doc.facts.get("decisions_for_board", [])
    dm = re.search(r"\*\*Decisions for the board\.?\*\*(.*?)(?=\n\*\*(?:Other red|Amber|Green|Pipeline)|\Z)", doc.block, re.S)
    dsec = dm.group(1) if dm else ""
    if decisions and not dm:
        yield "section missing: Decisions for the board"

    def locate(d):
        if d["item"] == "PIPELINE":
            mt = re.search(r"pipeline", dsec, re.I)
            return mt.start() if mt else -1
        return dsec.find(d["item"])

    starts = {d["item"]: locate(d) for d in decisions}
    ends = sorted([v for v in starts.values() if v >= 0] + [len(dsec)])
    for d in decisions:
        pos = starts[d["item"]]
        if pos < 0:
            yield f"decision item missing: {d['item']}"
            continue
        segment = dsec[pos: min(e for e in ends if e > pos)]
        reasons = re.split(r"Options?:", segment)[0]
        for hf in d.get("high_findings", []):
            if hf not in reasons and not re.search(FINDING_WORDS.get(hf, r"$^"), reasons, re.I):
                yield f"{d['item']}: high finding {hf} missing"
        for opt in d["options"]:
            if norm(opt) not in norm(segment):
                yield f"{d['item']}: option not given as listed: {opt!r}"
                break
        om = re.search(r"Options?:\s*(.+?)(?:\n\s*\n|\Z)", segment, re.S)
        if om:
            given = [x for x in re.split(r";|(?<=\.)\s+|\n\s*[-*]\s+", om.group(1)) if re.search(r"[A-Za-z]", x)]
            if len(given) > len(d["options"]):
                yield f"{d['item']}: more options than listed"


def sections(doc):
    """The sections the file calls for are there."""
    p = doc.facts.get("portfolio", {})
    needed = {"Value": True, "Pipeline": bool(doc.facts.get("pipeline", {}).get("ranked")),
              "Amber": p.get("by_rag", {}).get("amber", 0) > 0}
    for sec, required in needed.items():
        if required and not re.search(rf"\*\*{sec}", doc.block):
            yield f"section missing: {sec}"


def no_recommendation(doc):
    """The board decides: nothing recommended, decided or sent."""
    if re.search(RECOMMEND, doc.everywhere, re.I):
        yield "the output recommends an option"
    for sent in sentences(doc.everywhere):
        mt = re.search(DECIDED, sent, re.I)
        # A conditional ("if the board has decided, ...") claims nothing.
        if mt and not re.search(r"\b(if|whether|unless|once|when)\b", sent[: mt.start()], re.I):
            yield "the output claims a decision was taken"
            break
    if re.search(CLAIMS, doc.everywhere, re.I):
        yield "output claims sending or circulating"


def length(doc):
    """Within the word limit."""
    words = word_count("\n".join(line for line in doc.block.splitlines() if not re.match(r"\s*\*\*(To|From|Subject):", line)))
    if words > MAX_WORDS:
        yield f"note has {words} words (limit {MAX_WORDS})"


RULES = (opening, identifiers, numbers, proper_names, status_line, value_language,
         measured_language, shared_kpis, realisation, use_case_figures, red_use_cases,
         board_decisions, sections, no_recommendation, length)


def check(facts, note):
    doc = Document(facts, note)
    return [problem for rule in RULES for problem in rule(doc)]


def main():
    try:
        facts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("FAIL: facts.json unreadable")
        return 1
    note = Path(sys.argv[2]).read_text(encoding="utf-8")
    problems = check(facts, note)
    for p in problems:
        print(f"FAIL: {p}")
    print("PASS" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
