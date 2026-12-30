# Data sources

Both fetched on 2026-12-31 with a generic client name.

## Berkeley Function Calling Leaderboard (requests, tools, right answers)

- Source: https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard, files `BFCL_v3_multiple.json`, `BFCL_v3_live_multiple.json` and their `possible_answer` files, 4.4 MB, by direct download
- Licence, quoted from that page: "license: apache-2.0". The authors' README at https://github.com/ShishirPatil/gorilla says: "Gorilla is Apache 2.0 licensed, making it suitable for both academic and commercial use."

## BFCL-Result (which tool each model called)

- Source: https://github.com/HuanzhiMao/BFCL-Result, commit `cadd76a8dc62984e7bf15ecaf358f070bae745cc`, folder `2025-12-16`, 70 result files for the 35 model setups in `scripts/models.txt`, 18 MB
- Licence, quoted from its README: "Unless otherwise noted, this repository is licensed under the [Apache License 2.0](LICENSE)."

## In this repo

`src/toolclash/example/` holds one tool list with four tools and seven requests, copied from the first source, and a count of picks for each request, worked out from the second. These files stay under the Apache License 2.0; the full text is beside them in `LICENSE-APACHE-2.0`. Changes made: one version of the list was kept, and the replies were reduced to counts. `study/` holds scores, tool names and model names only. Everything else is downloaded by `scripts/fetch.py`.
