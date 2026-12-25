# skill-cases

Compare two runs of a tool router against the same labeled requests. Look at `lost` first. That's where a better overall score can hide a broken case.

~~~sh
python demo.py
~~~

~~~text
Exact matches   A 5/12   B 11/12
False triggers  A 4   B 0   (must abstain: 5)
lost      1   extend
gained    7   wording, explain, captions, bilingual, format, plan, sequence
missed    0   -
kept      4   cover, edit, label, defer
~~~

The [demo](demo.py) compares two keyword rules on [12 requests](examples/cases.jsonl). The narrower rule avoids four false triggers but misses the request to extend an image to landscape format. Five cases require no tool at all.

## Score your own runs

Use one JSON object per line. The scorer joins the files by `id`. Each inner list in `accept` is a complete set of tools that would solve the request.

~~~json
{"id":"captions","text":"Extract and translate the subtitles","accept":[["transcribe","translate"],["bilingual"]]}
~~~

An actual selection looks like this.

~~~json
{"id":"captions","picked":["translate","transcribe"]}
~~~

Order doesn't affect the score. Use `[[]]` when the only correct answer is to call nothing. Use `[]` in `picked` when the router actually abstained. Missing records raise an input error.

~~~sh
python .agents/skills/check-skill-routing/scripts/compare.py examples/cases.jsonl examples/a.jsonl examples/b.jsonl --json
python -m unittest -q
~~~

The JSON report omits request text and lists the closest acceptable sets, including ties. The comparison exits with 1 if any previously correct case regresses, 2 for input errors and 0 otherwise. The sample deliberately exits with 1.

## Use it as a skill

Copy the [check-skill-routing directory](.agents/skills/check-skill-routing) into your project's `.agents/skills/` folder. In a client that supports skills, try this request.

> Use $check-skill-routing to compare cases.jsonl, a.jsonl and b.jsonl. Show regressions first and list the missing or extra tools for each one.

Use Python 3.10 or newer. No packages or API keys are required. Collapse retries to unique tool names before scoring. Keep the original events if you also need to check how many times a tool ran.
