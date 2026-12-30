# toolclash

An AI agent chooses a tool by reading names and descriptions. When two tools read alike, it can take the wrong one, and nobody notices until a user does. toolclash reads your tool list and points at the pairs to reword.

It compares words with fixed rules. No AI model is used, and nothing is sent anywhere.

![Four shop tools joined by lines, thicker where they read alike](demo/screenshot.png)

## Quick start

```sh
uv run toolclash demo                                # a real shop list, writes demo/index.html
uv run toolclash check tools.json                    # OpenAI, Anthropic or MCP tools
uv run toolclash check tools.json --requests asks.jsonl
```

```
look  0.49  inventory_management  <>  get_product_details
            both say:   product, color, id, sizes, availability
            only inventory_management: inventory, check, management, stock, bulk
            only get_product_details: details, size, get, required, about
            note: neither description says when to use the other one instead
```

The exit code is 1 when a pair scores high, so it can guard a build. `--fail-at look` is stricter and `--fail-at never` only reports. `--requests` takes lines like `{"request": "where is my parcel", "tool": "order_status"}` and lists the ones whose words fit another tool better.

## How it works

1. Each tool becomes a bag of words: name, description, parameter names and what the parameters say. Words from names count three times.
2. The score is the cosine between two bags: 0 is nothing in common, 1 is the same words.
3. 0.6 and up is "high". 0.4 to 0.6 is "worth a look".

## Do flagged tools really get mixed up?

The Berkeley Function Calling Leaderboard has requests with a list of tools and the right answer, and its authors publish what each model replied. I took 35 model setups, from small open models to the large paid ones, and counted which tool they called.

Tools were split in two halves with no list shared between them. The rule was chosen on one half. These are the results on the other: 378 requests, 13,230 picks, 644 pairs of tools.

| Score of the pair | Pairs | A model took the wrong one of the two |
|---|---|---|
| under 0.2 | 344 | 0.08% |
| 0.2 to 0.4 | 113 | 0.87% |
| 0.4 to 0.6 | 99 | 2.44% |
| 0.6 and up | 88 | 3.68% |

Flagged pairs (0.4 and up) are 29% of all pairs and hold 291 of the 346 wrong picks, 84%.

Every simpler score below flags the same number of pairs, 187. "Mixed up" means at least 2% of picks went to the wrong one, which is true for 47 pairs.

| Score | Mixed-up pairs found | Wrong picks inside | AUC |
|---|---|---|---|
| **toolclash** | 38 of 47 | 291 | 0.827 |
| Name and description together | 35 | 279 | 0.801 |
| Description words | 32 | 253 | 0.776 |
| Parameter names | 33 | 239 | 0.748 |
| Name words | 28 | 222 | 0.692 |

**How to read this**

- Models are good at this. They took a wrong tool in 2.6% of picks, and no tool at all in 4.9%.
- So a flag means "check the wording", not "this will fail". Of 187 flagged pairs, 149 were hardly ever mixed up.
- The lead over plain "name and description together" is small and may be luck: 0.026, with a 95% range from -0.006 to 0.072. Reading the parameters helps a little at best.
- Some wrong picks are fair ones. For two sensor tools, `get_sensor_readings_history` and `..._by_interval`, 32 of the 35 setups chose against the answer key at least once. That still says the two are hard to tell apart.
- Word matching also points at hard requests. When the words of a request fit a wrong tool best (45 requests), the models were wrong 13.7% of the time, and 1.1% otherwise.

The test half was scored once. Before the split, I had measured a word search for the right tool over the whole benchmark, which told me nothing about pairs or models. After scoring, only the word lists shown to people changed, and the development scores stayed the same to the last digit.

## Limits

- It sees words, not meaning. `add` and `multiply` can be mixed up with a low score, and `refund` and `reimburse` look unrelated.
- The benchmark's lists are short, mostly 2 to 10 tools. Long lists were not tested.
- Ending removal is for English. Other languages work less well, and languages written without spaces hardly at all.
- Whether rewording a flagged pair lowers the number of wrong picks was not tested. That needs a live model.

## Reproduce

```sh
python scripts/fetch.py && python scripts/prepare.py      # 25 MB, a few minutes
python scripts/study.py dev && python scripts/study.py test
uv run pytest
```

Sources and licences: [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT. The demo's example files are Apache 2.0.
