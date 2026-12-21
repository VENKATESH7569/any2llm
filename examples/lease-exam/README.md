# Lease exam

Two questions about the [example lease](../lease/): does the citation check give the right verdict, and does a local model answer correctly? The first part needs no model and takes under a second.

```sh
python examples/eval_lease_exam.py                          # the check
python examples/eval_lease_exam.py ask qwen3:4b-instruct    # the model, with Ollama or another local server running
```

## Rules

- [`citations.json`](citations.json) holds 16 correct citations in different styles and 24 altered ones: made up, wrong page or file, a changed number, a dropped "not", swapped parties. A correct citation has to pass, an altered one has to fail.
- [`questions.json`](questions.json) holds 16 questions the lease answers and 8 it doesn't. An answer passes when it has every expected fact, makes no listed wrong claim, and every citation is confirmed, with at least one on the page that answers it. For the other 8, the model has to say that the documents don't have the answer.
- Each question is asked three times. It counts as reliable only if all three answers pass.

## Results, December 2026

| Part | any2llm 0.4.1 | any2llm 0.5.0 |
| --- | --- | --- |
| Correct citations accepted | 16 of 16 | 16 of 16 |
| Altered citations rejected | 10 of 24 | 24 of 24 |

Version 0.4.1 confirmed "240 euros" on a page that says "1,240 euros", and accepted longer quotes with a changed word as *found with small differences*: "six months" to "three months", a dropped "not", Landlord to Tenant. Both now fail, and the test suite runs these 40 citations.

With the current check, qwen3:4b-instruct (8,192-token context, laptop RTX 4050) passed 43 of 48 answers to the questions the lease answers, 14 of 16 of them in every trial. It passed all 24 answers to the questions the lease doesn't answer. What it got wrong:

- It said a cat needs permission, and quoted the sentence that says the opposite, from the wrong file. The check flagged the file. With the right file name, the answer would have passed: the check confirms where a quote is, not whether it supports the claim.
- It gave the right repair deadline without quotation marks in 2 of 3 answers, so there was nothing to check.

## Limits

- One short, clean document in English. Contracts with scans, tables, or amendments are harder.
- The check was fixed with these citations in view, so 24 of 24 doesn't mean it catches everything. A quote with an ellipsis can still hide a word: "The Landlord may ... refuse" passes for "may not refuse".
- Facts are graded by matching text. Read the answers before you trust a new model's score.
