# Parameter Golf $500 Grant Prep

## Current Position

Request the development grant first, not the advanced competitor grant.

- Target grant: `$500 / ~160 compute hours`
- Role: founder
- Honest status right now: repo cloned and reviewed, no fork, no PR, no run logs yet
- Required next evidence: a fork/branch with a PR-ready records folder, at least one successful smoke or early H100 run log, and a clear README explaining the experiment

The `$1,000` tier says it is for people actively competing near the top of the leaderboard. Do not use that tier until we have logs that are genuinely close to the current public record family.

## Credible Technical Angle

Use a narrow, auditable experiment instead of claiming a breakthrough:

> We are testing whether a compact Parameter Golf stack can improve the 16MB tradeoff through better allocation of recurrence, data diversity, and quantization budget. The starting point is the public record direction: small tokenizer variants, depth recurrence, parallel residuals / XSA-style attention changes, compressed embeddings, full GPTQ-style quantization, and legal score-first evaluation-time adaptation where applicable. The compute request is for controlled ablations and reproducibility, not brute-force seed search.

This reads as serious because it matches the repository's accepted submission patterns:

- Submissions are judged on validation bits per byte under a 16MB artifact cap.
- Accepted PRs add one folder under `records/`.
- Required files are `README.md`, `submission.json`, a generated train log, and `train_gpt.py`.
- Non-record submissions are allowed if they are interesting, justified, run successfully, and satisfy the 16MB constraint.

## Minimum Evidence Before Submitting The Form

1. Fork `openai/parameter-golf`.
2. Create a branch like `ian-dev-grant-recurrence-gptq-ablation`.
3. Add one records folder under `records/track_non_record_16mb/` or `records/track_10min_16mb/`.
4. Include a README that clearly says this is an early ablation and lists what changed.
5. Include `submission.json` with placeholder or early score metadata only if the run has completed.
6. Include at least one train log from a real run.
7. Open the PR, even if it is non-record / work-in-progress.
8. Paste that PR link into the grant form.

## First Runpod Command Path

Use the official Parameter Golf Runpod template if possible. On the pod:

```bash
cd /workspace
git clone https://github.com/openai/parameter-golf.git
cd parameter-golf
python3 data/cached_challenge_fineweb.py --variant sp1024 --train-shards 10

RUN_ID=baseline_sp1024_probe \
DATA_PATH=./data/datasets/fineweb10B_sp1024/ \
TOKENIZER_PATH=./data/tokenizers/fineweb_1024_bpe.model \
VOCAB_SIZE=1024 \
VAL_LOSS_EVERY=0 \
torchrun --standalone --nproc_per_node=1 train_gpt.py | tee baseline_sp1024_probe.log
```

If credits are not available yet, do the smallest local MLX smoke first on Apple Silicon:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install mlx numpy sentencepiece huggingface-hub datasets tqdm
python3 data/cached_challenge_fineweb.py --variant sp1024 --train-shards 1

RUN_ID=mlx_smoke \
ITERATIONS=200 \
TRAIN_BATCH_TOKENS=8192 \
VAL_LOSS_EVERY=0 \
VAL_BATCH_SIZE=8192 \
python3 train_gpt_mlx.py | tee mlx_smoke.log
```

## $500 Form Copy

Use this only after a PR/log exists.

### Brief Description Of Approach

```text
I am preparing a Parameter Golf submission focused on controlled ablations for a 16MB language-model artifact. The approach builds on the public directions that have worked in the challenge: compact tokenizer variants, recurrence / virtual-depth allocation, attention-path changes such as parallel residuals or XSA-style layers, and GPTQ-style post-training compression. The concrete experiment is to test whether a small, auditable stack can trade recurrence depth, data-loader diversity, and quantization budget more effectively while staying inside the 16MB artifact cap and the 10-minute evaluation spirit.

I am requesting the development grant because the work is now compute-bound: I need Runpod time to run baseline reproduction, one or two ablation variants, artifact-size checks, and at least one reproducibility run with complete logs. I will submit the result as a public Parameter Golf PR with a records folder containing README.md, submission.json, train_gpt.py, train logs, artifact-size evidence, and rule-compliance notes. The goal is an honest non-record or early record submission with enough detail for reviewers to audit, not broad seed search.
```

### What Have You Tried So Far

Use after the first smoke and PR are real:

```text
Cloned and reviewed the repo, reproduced the baseline/smoke path, created a PR-ready records folder, and started recurrence/quantization ablation logging with artifact-size checks.
```

If only repo review and local setup are real, use this more conservative version:

```text
Cloned and reviewed the repo, studied accepted record folders, and set up the baseline/smoke path. Next step is a logged Runpod baseline plus one ablation PR.
```

### PR Links

Paste the public PR URL(s), comma separated.

## Do Not Claim Yet

- Do not say we are near the top.
- Do not ask for `$1,000` yet.
- Do not claim baseline reproduction until we have a real log.
- Do not claim a PR until the fork/PR exists.
- Do not claim a score without the corresponding log and artifact-size evidence.

