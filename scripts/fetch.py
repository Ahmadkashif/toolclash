"""Download the benchmark (7 MB) and the recorded picks of 35 models (18 MB) into data/."""
import pathlib, time, urllib.request

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
DATA.mkdir(exist_ok=True)
HF = "https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/resolve/main/"
COMMIT = "cadd76a8dc62984e7bf15ecaf358f070bae745cc"
DAY = "2025-12-16"

for part in ("multiple", "live_multiple"):
    for name, path in ((f"bfcl_{part}.json", f"BFCL_v3_{part}.json"), (f"bfcl_ans_{part}.json", f"possible_answer/BFCL_v3_{part}.json")):
        if not (DATA / name).exists():
            ask = urllib.request.Request(HF + path, headers={"User-Agent": "dataset-check"})
            (DATA / name).write_bytes(urllib.request.urlopen(ask, timeout=60).read())
            time.sleep(1)

models = pathlib.Path(__file__).with_name("models.txt").read_text().split()
want = [f"{DAY}/result/{m}/{p}" for m in models for p in ("live/BFCL_v4_live_multiple_result.json", "non_live/BFCL_v4_multiple_result.json")]
(DATA / "want.txt").write_text("\n".join(want) + "\n")
for p in want:
    f = DATA / "res" / p
    if f.exists() and f.stat().st_size:
        continue
    f.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://raw.githubusercontent.com/HuanzhiMao/BFCL-Result/{COMMIT}/{p}"
    f.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dataset-check"}), timeout=60).read())
    time.sleep(1)
print(len(want), "result files ready")
