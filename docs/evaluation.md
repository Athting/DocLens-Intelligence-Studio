# Evaluation

## Recorded results

The isolated local run passed 26 of 26 questions on the five-page DocLens demo. The separate multi-document run passed 24 of 24 questions across transit, water and museum PDFs. Structural checks confirmed column order, merged row and column spans, and a continued table in the fixtures.

The focused Gemini run passed 10 of 10 chart, diagram and scanned-page questions, including a diagram whose connections appear only in the drawing and a scanned table. These are small, authored fixtures. The scores do not establish accuracy on arbitrary PDFs.

Results are recorded in [latest.json](../eval/results/latest.json), [multidoc.json](../eval/results/multidoc.json) and [visual-model.json](../eval/results/visual-model.json). Each question records the reference answer, actual answer, evidence pages and supporting source regions where available, status, pass/fail, and latency and cost metrics. Abstentions have no supporting region.

An additional evaluation of two supplied PDFs passed 12 of 12 questions with Gemini and 4 of 12 in local mode. Source PDFs and their evaluation records are kept locally and are excluded from the repository.

## Reproduce

From the repository root, with the Compose stack running

~~~powershell
docker compose exec -T api python /app/eval/run_multidoc.py
docker compose exec -T api python /app/eval/run_multidoc.py --model --visual
~~~

The first command uses the local answer path and an isolated temporary database. The second uses the configured model for focused visual cases and may incur provider charges. Both write JSON to standard output. Use `--output PATH` to write a file inside the container.

The studio also supports the 26-question demo suite through **Analytics**. Load the sample first. `python eval/run_eval.py --demo` runs it through the API and saves the results locally.

To evaluate your own PDFs, supply a manifest like `eval/external_cases.json` and a directory containing the named files.

~~~powershell
python eval/run_external.py --manifest eval/external_cases.json --pdf-dir PATH --output results.json
python eval/run_external.py --manifest eval/external_cases.json --pdf-dir PATH --model --env-file .env --output model-results.json
~~~

The model command sends retrieved document content to the configured provider and may incur charges. The runner uses a temporary database and leaves the source PDFs unchanged.

## Scoring

The automated scorer checks required answer terms and expected source pages. The multi-document results also retain full reference answers and source regions for human review. A keyword match can miss an incorrect interpretation, so review the recorded evidence before using the scores as a quality guarantee.
