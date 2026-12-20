# prompt-pair

Run the same requests through two system prompts in Ollama and see which answers changed.

[![Side-by-side results for two prompts on the same twelve requests](docs/desk.png)](https://sensmon3.github.io/prompt-pair/examples/qwen.html)

## A one-point gain hid two regressions

Prompt A lists four possible labels. Prompt B adds a few rules about when to use each one. On a local run of `qwen2.5:0.5b`, B got every voice request right and lost both requests where A had asked for clarification.

| Expected action | A | B |
| --- | ---: | ---: |
| Write text | 0/3 | 0/3 |
| Draw an image | 3/3 | 3/3 |
| Generate speech | 0/3 | 3/3 |
| Ask for clarification | 2/3 | 0/3 |
| **Total** | **5/12** | **6/12** |

One of the requests was “Same as yesterday.” Each run starts with an empty history. A asked for clarification. B chose to draw an image.

[See both regressions](https://sensmon3.github.io/prompt-pair/examples/qwen.html#loss) · [Replies outside the label set](https://sensmon3.github.io/prompt-pair/examples/qwen.html#outside) · [Raw responses](examples/qwen.json)

## Rebuild the report

The saved run only needs Python 3.10+.

~~~sh
python report.py examples/qwen.json --out runs/desk.html
~~~

You can also open the [saved HTML](examples/qwen.html) offline. The report contains the full inputs and responses. The URL keeps the selected filter and omits the search text.

## Try another model

Pick an installed model from `ollama list`. The runner connects to localhost on port 11434 by default. Set `PAIR_PORT` if yours differs.

~~~sh
python -m pip install -r requirements.txt
python pair.py examples/desk.json --model qwen2.5:0.5b --out runs/round1.json
python report.py runs/round1.json
python -m unittest discover -v
~~~

Edit [desk.json](examples/desk.json) to change prompts `a` and `b`, the request in `text` or the expected label in `want`. Only the scorer sees `want`. The report lands in `runs/round1.html`.

Each prompt gets one attempt per request. The scorer strips surrounding whitespace and compares the entire response with the expected label. The saved run used temperature 0 and seed 7.

A malformed chunk, a missing end marker or the 64-token limit stops the run. There's no resume yet.

For requests where several tool combinations are valid, [skill-cases](https://github.com/SenSMon3/prompt-pair/tree/skill-cases/skill-cases) compares two sets of routing decisions against a list of acceptable answers.
