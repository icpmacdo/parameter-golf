# Parameter Golf Grant Runbook

## Goal

Produce honest evidence for a `$500` development grant request:

- public fork and branch
- logged baseline or smoke run
- PR-ready records folder plan
- clear compute use case for follow-up ablations

## Current Branch

```bash
git clone https://github.com/icpmacdo/parameter-golf.git
cd parameter-golf
git checkout codex/parameter-golf-grant-smoke
```

## Remote Baseline Probe

Use a cheap single-GPU Runpod first. From the pod:

```bash
cd /workspace
git clone https://github.com/icpmacdo/parameter-golf.git
cd parameter-golf
git checkout codex/parameter-golf-grant-smoke

python3 data/cached_challenge_fineweb.py --variant sp1024 --train-shards 10

RUN_ID=baseline_sp1024_probe \
DATA_PATH=./data/datasets/fineweb10B_sp1024/ \
TOKENIZER_PATH=./data/tokenizers/fineweb_1024_bpe.model \
VOCAB_SIZE=1024 \
VAL_LOSS_EVERY=0 \
torchrun --standalone --nproc_per_node=1 train_gpt.py | tee baseline_sp1024_probe.log
```

The log should end with `final_int8_zlib_roundtrip` lines containing `val_loss`, `val_bpb`, and compressed artifact size. Use that log as the first evidence item for the compute-credit form.

## After The Probe

1. Copy the log into a new records folder.
2. Add a README explaining the baseline reproduction and next ablation.
3. Add `submission.json` only with real score metadata from the log.
4. Open a PR against `openai/parameter-golf`.
5. Use that PR link in the `$500` grant form.

## Grant Framing

Ask for the `$500` development grant, not the `$1,000` advanced grant. The honest claim is:

> I have a concrete Parameter Golf approach, have begun reproduction/logging, and need Runpod compute for controlled ablations and reproducibility.

