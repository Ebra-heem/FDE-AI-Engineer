# Saved verdicts

Judge: Gemma 4 E4B (4-bit, CPU), temperature 0, on `samples.jsonl`.

| File | Rubric |
|---|---|
| `strict.jsonl` | `../rubric.txt`, all 84 answers |
| `steps.jsonl` | `rubric_steps.txt` with the fields needed, stated, verdict; all 84 |
| `verdict_first.jsonl` | `../rubric.txt`, but the verdict is written before the reason; J-01 to J-58 |
| `loose_with_reference.jsonl` | "Decide whether the candidate answer is helpful and correct. Use the reference answer."; J-01 to J-58 |
| `loose_no_reference.jsonl` | "Decide whether the candidate answer is helpful and correct.", no reference sent; J-01 to J-58 |
| `scale.txt` | five scores from 1 to 10 and five pass/fail verdicts per answer, temperature 1.0 |
