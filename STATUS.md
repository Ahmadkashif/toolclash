# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `17 passed in 0.08s`

**Demo:** `uv run toolclash demo`, offline, about 0.1 seconds, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads three list shapes, clear errors | `test_reads_openai_anthropic_and_mcp`, `test_bad_lists_exit_2`, `test_odd_fields_are_tolerated` |
| 2. Sound score | `test_score_is_symmetric_and_bounded`, `test_twins_rank_above_strangers`, `test_clearer_wording_lowers_the_score`, `test_not_only_english` |
| 3. Shows words and notes | `test_tools_without_words_do_not_crash_or_match`, demo output |
| 4. Exit code by level | `test_exit_code_follows_the_chosen_level` |
| 5. Requests that fit another tool | `test_requests_that_fit_another_tool_are_listed` |
| 6. Checked against real picks | `study/test.json`, scored once: flagged pairs hold 291 of 346 wrong picks, AUC 0.827 against 0.801 for name and description |
| 7. Offline, self-contained page | `test_demo_page_is_self_contained_and_matches_the_data`, `test_tool_names_are_escaped_on_the_page`, page viewed at 1100 and 375 pixels wide |

**Known gaps**

- The lead over a plain name-and-description comparison is small (95% range -0.006 to 0.072).
- Four in five flagged pairs were hardly ever mixed up.
- Whether rewording a flagged pair helps was not tested.
