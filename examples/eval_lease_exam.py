"""Grade the citation check, and optionally a local model, on the example lease.

Run from the repository root:

    python examples/eval_lease_exam.py                 # the check itself: no model, about a second
    python examples/eval_lease_exam.py ask [MODEL]     # 24 questions, three trials each, with a local server running

The first part feeds correct and deliberately altered citations to the check and counts wrong verdicts. The second
asks questions the lease answers and questions it doesn't. A question counts as reliable only if every trial passes.
See examples/lease-exam/README.md for the rules and earlier results.
"""

import json
import re
import sys
import time
from pathlib import Path

from any2llm.ask import Asker
from any2llm.citations import FAILED, NO_QUOTE, PASSED, check_answer
from any2llm.llm import connect
from any2llm.sources import load

HERE = Path(__file__).resolve().parent
EXAM = HERE / "lease-exam"
TRIALS = 3
CONTEXT = 8192
_DECLINED = re.compile(
    r"\b(?:not|n't|no|none|neither|nor)\b[^.\n]{0,80}\b(?:mention|specif|state|provide|includ|contain|answer|address|"
    r"given|list|indicat|information|detail|found|cover)|does not say|doesn't say", re.IGNORECASE)


def exam(name: str) -> dict:
    return json.loads((EXAM / name).read_text(encoding="utf-8"))


def grade_check(documents: dict) -> int:
    cases = exam("citations.json")
    wrong = 0
    for expected, label in (("valid", "correct citations accepted"), ("invalid", "altered citations rejected")):
        misses = []
        for case in cases[expected]:
            report = check_answer(case["answer"], documents)
            if report.passed != (expected == "valid"):
                misses.append((case, [check.status for check in report.checks]))
        print(f"{label}: {len(cases[expected]) - len(misses)}/{len(cases[expected])}")
        for case, statuses in misses:
            print(f"    {case['kind']}: {', '.join(statuses)}: {case['answer']}")
        wrong += len(misses)
    return wrong


def grade_answer(task: dict, answer: str, report) -> str | None:
    """Return why the answer fails, or None."""
    if "facts" not in task:
        return None if not answer.strip() or _DECLINED.search(answer) else "didn't say the documents lack the answer"
    text = answer.casefold()
    missing = [options[0] for options in task["facts"] if not any(option.casefold() in text for option in options)]
    if missing:
        return f"missing {', '.join(missing)}"
    if any(phrase in text for phrase in task.get("wrong", [])):
        return "wrong claim"
    if report.count(*FAILED) or report.count(NO_QUOTE):
        return f"citation {', '.join(check.status for check in report.checks if check.status not in PASSED)}"
    for check in report.checks:
        if check.file == task.get("file") or check.found_page in task.get("pages", []):
            return None
    return "no confirmed quote from the page that answers it"


def grade_model(library, model: str | None) -> None:
    backend = connect(model=model, context=CONTEXT)
    print(f"{backend.model}, context {backend.context}, {TRIALS} trials")
    for kind, tasks in exam("questions.json").items():
        passes = reliable = 0
        start = time.monotonic()
        for task in tasks:
            failures = []
            for _ in range(TRIALS):
                asker = Asker(backend, library.documents, "en")
                answer = asker.answer(task["question"], lambda _: None)
                if reason := grade_answer(task, answer, asker.check(answer)):
                    failures.append((reason, answer))
            passes += TRIALS - len(failures)
            reliable += not failures
            if failures:
                print(f"  {len(failures)}/{TRIALS} failed: {task['question']}")
                for reason, answer in dict.fromkeys(failures):
                    print(f"      {reason}: {' '.join(answer.split())}")
        print(f"{kind}: {passes}/{len(tasks) * TRIALS} answers passed, {reliable}/{len(tasks)} questions passed every "
              f"trial, {time.monotonic() - start:.0f} s", flush=True)


def main() -> int:
    library = load(HERE / "lease", recursive=False)
    if sys.argv[1:2] == ["ask"]:
        grade_model(library, sys.argv[2] if len(sys.argv) > 2 else None)
        return 0
    return 1 if grade_check({path.as_posix(): parsed for path, parsed in library.documents.items()}) else 0


if __name__ == "__main__":
    raise SystemExit(main())
