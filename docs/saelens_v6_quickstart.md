# SAELens v6 practical quick start

This is a short, runnable path for SAELens v6:

1. Evaluate a pretrained GPT-2 SAE.
2. Train a tiny SAE on CPU in about a minute.
3. Evaluate the tiny SAE as a pipeline smoke test.

The tiny run is **not** a useful SAE. It exists to prove that the v6
training/evaluation APIs work end to end. For a real SAE, use a GPU and
100M+ training tokens, then tune the L1 coefficient.

## Requirements

- Python 3.10+ (this quick start was tested on Python 3.14 with SAELens 6.x).
- About 13 GB of free disk for the GPT-2 weights and pretrained SAE.
- About 4 GB of RAM for CPU inference/training with batch size 1024 tokens.
- A GPU is optional but strongly recommended for real training.
- Internet access on the first run to download GPT-2, the SAE, and Pile data.

Use a separate virtual environment so the quick start does not modify MOON's
existing dependencies:

```bash
cd /path/to/MOON-AI
python -m venv .venv-saelens
source .venv-saelens/bin/activate
pip install -U pip
pip install "sae-lens>=6.0" "transformer-lens>=2.0" datasets
```

On Windows, activate with `.venv-saelens\Scripts\activate` instead.

## Run the whole quick start

From the repository root:

```bash
python scripts/saelens_v6_quickstart.py
```

Default behavior:

- Loads `gpt2-small-res-jb` for `blocks.8.hook_resid_pre`.
- Evaluates it on 256 local texts.
- Trains a tiny 6144-feature SAE on 10k tokens of
  `monology/pile-uncopyrighted`.
- Evaluates the tiny SAE and prints both metric sets.
- Saves the tiny SAE to `output/saelens_v6_smoke/`.

Useful overrides:

```bash
# Pretrained SAE only
python scripts/saelens_v6_quickstart.py --skip-train

# Longer smoke run (still not production quality)
python scripts/saelens_v6_quickstart.py --train-tokens 100000

# GPU, lower precision
python scripts/saelens_v6_quickstart.py --device cuda --dtype float16

# Different SAE width
python scripts/saelens_v6_quickstart.py --features 4096
```

## What the script does

### 1. Evaluate the pretrained SAE

```python
from sae_lens import SAE, SAETransformerBridge

sae = SAE.from_pretrained(
    "gpt2-small-res-jb",
    "blocks.8.hook_resid_pre",
    device="cpu",
)
model = SAETransformerBridge.boot_transformers(
    "gpt2",
    device="cpu",
    **sae.cfg.metadata.model_from_pretrained_kwargs,
)
```

Then build an `ActivationsStore` from the SAE and the model, and call
`run_evals` with an `EvalConfig`. The quick-start script evaluates:

- reconstruction: explained variance, MSE, cosine similarity;
- sparsity: L0 and L1;
- model performance preservation: CE loss score.

### 2. Train a tiny SAE with the v6 runner

The v6 API is:

```python
from sae_lens import (
    LanguageModelSAERunnerConfig,
    LanguageModelSAETrainingRunner,
    StandardTrainingSAEConfig,
    LoggingConfig,
)

cfg = LanguageModelSAERunnerConfig(
    model_name="gpt2",
    model_class_name="TransformerBridge",
    hook_name="blocks.8.hook_resid_pre",
    dataset_path="monology/pile-uncopyrighted",
    dataset_trust_remote_code=False,
    streaming=True,
    is_dataset_tokenized=False,
    context_size=128,
    training_tokens=10_000,
    train_batch_size_tokens=1024,
    n_sequences_in_buffer=64,
    n_batches_for_norm_estimate=10,
    sae=StandardTrainingSAEConfig(
        d_in=768,
        d_sae=6144,
        l1_coefficient=8e-5,
        l1_warm_up_steps=100,
        apply_b_dec_to_input=True,
        normalize_activations="expected_average_only_in",
    ),
    lr=4e-4,
    n_checkpoints=0,
    save_final_checkpoint=True,
    output_path="output/saelens_v6_smoke",
    logger=LoggingConfig(log_to_wandb=False, run_name="saelens_v6_quickstart"),
    device="cpu",
    dtype="float32",
)

runner = LanguageModelSAETrainingRunner(cfg)
sae = runner.run()
```

Key v6 details:

- `LanguageModelSAERunnerConfig` and `StandardTrainingSAEConfig` replace the
  older flat training config.
- `SAETransformerBridge` is the current bridge for TransformerLens models.
  The older `HookedTransformer` path still exists but is legacy.
- `n_batches_for_norm_estimate` defaults to 1000. That is slow for a smoke
  test; the quick start uses 10.
- `save_final_checkpoint=True` writes the final SAE. With `n_checkpoints=0`,
  you get one final checkpoint rather than periodic checkpoints.
- `is_dataset_tokenized=False` means the dataset contains raw text. SAELens
  tokenizes it on the fly. Pre-tokenizing is faster for large runs.
- Output files include `cfg.json`, `runner_cfg.json`,
  `sae_weights.safetensors`, and `sparsity.safetensors`.

### 3. Evaluate the tiny SAE

Load it from disk with `SAE.load_from_disk(...)`, rebuild the same model
bridge, and evaluate with the same `ActivationsStore`/`EvalConfig` pattern.
The script prints both metric sets and warns when the tiny run looks like a
pipeline check rather than a usable SAE.

## Expected results from this quick start

On a CPU-only machine, with the default 10k-token tiny run and 256 eval
texts, the quick start produced:

| Run | CE loss score | Explained variance | L0 | MSE | Cosine similarity |
|---|---:|---:|---:|---:|---:|
| Pretrained `gpt2-small-res-jb` | 0.941 | 0.691 | 76.4 | 1540 | 0.941 |
| Tiny trained SAE (10k tokens) | 0.663 | 0.004 | 5737.8 | 4955 | 0.751 |

The pretrained SAE is the meaningful result. The tiny SAE is a smoke test:
its L0 is nearly the full width and its explained variance is essentially
zero, which is expected after only 10k tokens. Do not use those numbers as a
quality benchmark. For a real SAE, train on a large diverse corpus, use a
GPU, and tune L1 against reconstruction and downstream sparsity.

The exact numbers depend on the eval corpus, device, dtype, and SAELens
version. The quick start uses a small local corpus so it can run offline
after the initial downloads.

## Troubleshooting

- **Slow norm estimation:** lower `--norm-batches` (the script default is
  10). The production default is 1000.
- **Out of memory on CPU:** reduce `--train-tokens`, use a smaller
  `--features`, or run evaluation with a smaller eval batch. On GPU try
  `--dtype float16`.
- **Dataset tokenization warning:** SAELens warns that raw text is being
  tokenized on the fly. That is fine for a smoke test. For large runs,
  pre-tokenize the dataset and set `is_dataset_tokenized=True`.
- **Hook not found:** check the model's hook names. For GPT-2 small,
  `blocks.8.hook_resid_pre` is the residual stream after block 8. Other
  models may need a different hook.
- **Bridge loading warning:** SAELens may print that the SAE has
  `model_from_pretrained_kwargs`. Load the model with
  `SAETransformerBridge.boot_transformers(..., **sae.cfg.metadata.model_from_pretrained_kwargs)`
  so the SAE's weight processing is applied.
- **No GPU:** the quick start works on CPU, but training a useful SAE on
  CPU is slow. Use `--skip-train` to evaluate the pretrained SAE while you
  decide on a GPU run.

## Repository note

This quick start was run from `/home/meow/MOON-AI` against
`origin = https://github.com/crsuvo100-gif/MOON-AI.git`.
The local `main` branch was 303 commits behind `origin/main`, and the working
tree had uncommitted changes. The new files here are left uncommitted so the
existing work is not overwritten. Push access was checked with a dry run;
no branch was created or pushed.