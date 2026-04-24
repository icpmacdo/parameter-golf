# H100 SXM Smoke Run

## Safety Model

Use `1x NVIDIA H100 80GB HBM3` through the Runpod API and treat the pod as ephemeral.

Safeguards:

- Local API watchdog stops the pod after 90 minutes or about `$6` of estimated runtime.
- In-pod self-stop is armed before data download or training starts.
- Default cleanup is `stop`, not `delete`, so logs remain in `/workspace`.
- After logs are copied locally, terminate/delete the pod only after a separate confirmation.

## Launch

Create or export a Runpod API key locally:

```bash
export RUNPOD_API_KEY=...
```

Create the pod:

```bash
python3 ops/runpod_guard.py create --yes
```

Start a local watchdog in another terminal:

```bash
python3 ops/runpod_guard.py watch --max-minutes 90 --max-dollars 6 | tee .runpod-watch.log
```

Check SSH details:

```bash
python3 ops/runpod_guard.py status
```

## In-Pod Commands

In the Runpod terminal or SSH session:

```bash
set -euo pipefail

# Official Runpod-style self-stop fail-safe. This releases the GPU if we forget.
(sleep 90m; runpodctl pod stop "$RUNPOD_POD_ID") &

cd /workspace
git clone https://github.com/icpmacdo/parameter-golf.git
cd parameter-golf
git checkout codex/parameter-golf-grant-smoke

python3 data/cached_challenge_fineweb.py --variant sp1024 --train-shards 10

RUN_ID=h100_sxm_sp1024_probe \
DATA_PATH=./data/datasets/fineweb10B_sp1024/ \
TOKENIZER_PATH=./data/tokenizers/fineweb_1024_bpe.model \
VOCAB_SIZE=1024 \
VAL_LOSS_EVERY=0 \
torchrun --standalone --nproc_per_node=1 train_gpt.py | tee h100_sxm_sp1024_probe.log
```

The evidence we need is the final `final_int8_zlib_roundtrip` lines, including `val_loss`, `val_bpb`, and compressed model size.

## Stop And Cleanup

Stop after the log is produced:

```bash
python3 ops/runpod_guard.py stop
```

Terminate only after copying logs out of `/workspace`:

```bash
python3 ops/runpod_guard.py delete --yes-delete
```

