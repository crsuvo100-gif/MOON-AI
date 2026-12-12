#!/usr/bin/env python3
"""
SAELens v6 practical quick start.

What this script does
--------------------
1. Loads the pretrained GPT-2 SAE ``gpt2-small-res-jb`` for
   ``blocks.8.hook_resid_pre`` and evaluates it on a small local corpus.
2. Trains a tiny SAE on 10k tokens of ``monology/pile-uncopyrighted``
   with the v6 ``LanguageModelSAETrainingRunner`` and evaluates it.

The tiny training run is a pipeline smoke test, not a quality benchmark:
10k tokens is far too little for a useful SAE. Use a GPU and 100M+ tokens
for a real model, then tune the L1 coefficient.

Install (separate venv recommended, so MOON's dependencies are untouched):

    python -m venv .venv-saelens
    source .venv-saelens/bin/activate
    pip install -U pip
    pip install "sae-lens>=6.0" "transformer-lens>=2.0" datasets

Run:

    python scripts/saelens_v6_quickstart.py

Useful options:

    --train-tokens 100000       # still a smoke run, but longer
    --features 4096             # SAE width (default 6144 for GPT-2 small)
    --device cuda               # GPU if available
    --dtype float16             # lower memory on GPU
    --eval-docs 512             # more eval texts
    --skip-train                # evaluate the pretrained SAE only
"""

from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path
from typing import cast

BASE_TEXTS = [
    "The capital of France is Paris, and the Eiffel Tower is there.",
    "Machine learning models can learn useful representations from data.",
    "Sparse autoencoders identify interpretable features in activations.",
    "The quick brown fox jumps over the lazy dog near the river.",
    "Transformer attention lets tokens exchange information with each other.",
    "A well-trained language model predicts the next token in a sequence.",
    "Neural networks are composed of layers, weights, and nonlinear functions.",
    "The sky is blue on a clear day because air scatters sunlight.",
    "Photosynthesis converts light energy into chemical energy in plants.",
    "Water freezes at zero degrees Celsius and boils at one hundred.",
    "The library was quiet except for the soft turning of pages.",
    "A good experiment controls variables and repeats important measurements.",
    "The train arrived early after taking the coastal route.",
    "Coffee is a common morning drink, often served hot.",
    "The mountains were covered with snow in the winter picture.",
    "Science advances through careful observation and reproducible evidence.",
    "The child built a sandcastle by the shoreline before lunch.",
    "Music can express emotions that words sometimes cannot.",
    "The algorithm sorted the list from smallest to largest value.",
    "A healthy diet includes vegetables, fruits, and adequate water.",
    "The museum displayed paintings from several different centuries.",
    "The river carried sediment downstream toward the estuary.",
    "Language models are trained to predict tokens in large text corpora.",
    "The meeting started late because the projector needed a cable.",
    "The garden grew tomatoes, beans, and several kinds of herbs.",
    "An engineer tested the bridge under a range of load conditions.",
    "The astronaut described the silence and the view of Earth.",
    "The student reviewed the notes before the final examination.",
    "The market prices changed quickly during the morning session.",
    "The lighthouse blinked across the dark, windy bay.",
    "The recipe calls for flour, eggs, milk, and a little sugar.",
    "The robot learned to grasp objects with a trained vision system.",
    "The cloud computed the result while the user waited patiently.",
    "The old clock ticked slowly in the corner of the room.",
    "The team reviewed the plan before launching the new service.",
    "The forest was quiet after the rain stopped falling.",
    "The scientist measured the temperature twice to reduce error.",
    "The novel described a journey across an unfamiliar continent.",
    "The bus stopped at every corner until the final destination.",
    "The engine hummed quietly as the car moved down the road.",
    "The painting used warm colors and a simple, balanced composition.",
    "The doctor explained the test results in plain language.",
    "The athlete trained for months before the competition began.",
    "The city planted new trees along the sidewalk every spring.",
    "The puzzle required patience and careful placement of each piece.",
    "The server responded quickly after the cache was warmed.",
    "The poem used short lines and a repeated rhyme pattern.",
    "The harbor was busy with boats and moving cargo.",
    "The experiment produced a clear result after several trials.",
    "The traveler packed light and left early in the morning.",
    "The teacher asked the class to explain their reasoning.",
    "The engine was repaired before the long road trip.",
    "The garden was full of bees visiting the flowers.",
    "The data was clean, so the model could learn more reliably.",
    "The concert filled the hall with music and applause.",
    "The bridge design balanced strength, cost, and safety.",
    "The letter arrived with a stamp and a careful envelope.",
    "The workshop smelled of wood shavings and fresh paint.",
    "The satellite sent back images of the planet's surface.",
    "The conversation moved from small talk to deeper questions.",
    "The kitchen was tidy after everyone finished cleaning up.",
    "The storm passed and left the sky unusually clear.",
    "The student asked a thoughtful question about the history.",
    "The company improved the service by listening to user feedback.",
    "The trail led through pines and up toward the ridge.",
    "The experiment showed that the new method was faster.",
    "The city library opened early and stayed open late.",
    "The farmer checked the fields after the rain had stopped.",
    "The artist mixed colors carefully on the palette.",
    "The phone notified us of a meeting across town.",
    "The bridge was closed for repairs until spring.",
    "The child drew a map of the neighborhood with a crayon.",
]

TEXTS_PER_SENTENCE = 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a practical SAELens v6 evaluation and tiny training smoke test."
    )
    parser.add_argument("--model", default="gpt2", help="Hugging Face model name")
    parser.add_argument(
        "--hook",
        default="blocks.8.hook_resid_pre",
        help="Transformer hook to train/evaluate",
    )
    parser.add_argument(
        "--model-class",
        default="TransformerBridge",
        help="TransformerLens bridge class (SAELens v6 default)",
    )
    parser.add_argument(
        "--sae-release",
        default="gpt2-small-res-jb",
        help="Pretrained SAE release on the HF hub",
    )
    parser.add_argument(
        "--sae-id",
        default="blocks.8.hook_resid_pre",
        help="Pretrained SAE id within the release",
    )
    parser.add_argument(
        "--output",
        default="output/saelens_v6_smoke",
        help="Directory for the tiny trained SAE",
    )
    parser.add_argument(
        "--train-tokens",
        type=int,
        default=10_000,
        help="Training tokens for the tiny smoke SAE",
    )
    parser.add_argument(
        "--features",
        type=int,
        default=6144,
        help="SAE width (default 6144 = 8x GPT-2 small residual width)",
    )
    parser.add_argument(
        "--l1",
        type=float,
        default=8e-5,
        help="L1 coefficient for the tiny run",
    )
    parser.add_argument(
        "--norm-batches",
        type=int,
        default=10,
        help="Batches used to estimate the norm scaling factor",
    )
    parser.add_argument("--device", default="cpu", help="cpu or cuda")
    parser.add_argument("--dtype", default="float32", help="float32 or float16")
    parser.add_argument(
        "--eval-docs",
        type=int,
        default=256,
        help="Number of local eval texts",
    )
    parser.add_argument(
        "--context-size",
        type=int,
        default=128,
        help="Context length for tokenization",
    )
    parser.add_argument(
        "--skip-train",
        action="store_true",
        help="Only evaluate the pretrained SAE",
    )
    return parser.parse_args()


def make_texts(count: int) -> list[str]:
    if count <= 0:
        return []
    repeats = (count + len(BASE_TEXTS) - 1) // len(BASE_TEXTS)
    return (BASE_TEXTS * repeats)[:count]


def metric(metrics: dict, *path: str) -> float | int | None:
    current = metrics
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return cast("float | int | None", current)


def print_metrics(label: str, metrics: dict) -> None:
    rows = [
        ("CE loss score", metric(metrics, "model_performance_preservation", "ce_loss_score")),
        ("Explained variance", metric(metrics, "reconstruction_quality", "explained_variance")),
        ("MSE", metric(metrics, "reconstruction_quality", "mse")),
        ("Cosine similarity", metric(metrics, "reconstruction_quality", "cossim")),
        ("L0", metric(metrics, "sparsity", "l0")),
        ("L1", metric(metrics, "sparsity", "l1")),
    ]
    print(f"\n[{label}]")
    for name, value in rows:
        if value is None:
            continue
        if isinstance(value, float):
            print(f"  {name:24s} {value:.6g}")
        else:
            print(f"  {name:24s} {value}")


def load_model(model_name: str, sae, device: str):
    from sae_lens import SAETransformerBridge

    return SAETransformerBridge.boot_transformers(
        model_name,
        device=device,
        **sae.cfg.metadata.model_from_pretrained_kwargs,
    )


def evaluate_sae(sae, model, texts: list[str], context_size: int, device: str) -> dict:
    from datasets import Dataset
    from sae_lens import ActivationsStore, run_evals
    from sae_lens.evals import EvalConfig
    from sae_lens.training.activation_scaler import ActivationScaler

    dataset = Dataset.from_dict({"text": texts})
    store = ActivationsStore.from_sae(
        model=model,
        sae=sae,
        dataset=dataset,
        context_size=context_size,
        streaming=False,
        store_batch_size_prompts=8,
        n_sequences_in_buffer=16,
        train_batch_size_tokens=2048,
        total_tokens=20_000,
        device=device,
    )
    eval_config = EvalConfig(
        batch_size_prompts=8,
        n_eval_reconstruction_batches=2,
        compute_ce_loss=True,
        n_eval_sparsity_variance_batches=1,
        compute_sparsity_metrics=True,
        compute_variance_metrics=True,
    )
    metrics, _ = run_evals(
        sae=sae,
        activation_store=store,
        model=model,
        activation_scaler=ActivationScaler(),
        eval_config=eval_config,
        verbose=False,
    )
    return metrics


def train_tiny_sae(args: argparse.Namespace, d_in: int):
    from sae_lens import (
        LanguageModelSAERunnerConfig,
        LanguageModelSAETrainingRunner,
        LoggingConfig,
        StandardTrainingSAEConfig,
    )

    shutil.rmtree(args.output, ignore_errors=True)
    cfg = LanguageModelSAERunnerConfig(
        model_name=args.model,
        model_class_name=args.model_class,
        hook_name=args.hook,
        dataset_path="monology/pile-uncopyrighted",
        dataset_trust_remote_code=False,
        streaming=True,
        is_dataset_tokenized=False,
        context_size=args.context_size,
        training_tokens=args.train_tokens,
        train_batch_size_tokens=1024,
        n_sequences_in_buffer=64,
        n_batches_for_norm_estimate=max(1, args.norm_batches),
        sae=StandardTrainingSAEConfig(
            d_in=d_in,
            d_sae=args.features,
            l1_coefficient=args.l1,
            l1_warm_up_steps=100,
            apply_b_dec_to_input=True,
            normalize_activations="expected_average_only_in",
        ),
        lr=4e-4,
        n_eval_batches=2,
        n_checkpoints=0,
        save_final_checkpoint=True,
        output_path=args.output,
        logger=LoggingConfig(log_to_wandb=False, run_name="saelens_v6_quickstart"),
        device=args.device,
        dtype=args.dtype,
    )

    print("Training tiny SAE ...", flush=True)
    started = time.time()
    runner = LanguageModelSAETrainingRunner(cfg)
    sae = runner.run()
    print(f"Tiny training finished in {time.time() - started:.1f}s", flush=True)
    return sae


def main() -> None:
    args = parse_args()
    print(
        f"SAELens quick start: model={args.model} hook={args.hook} "
        f"device={args.device}/{args.dtype}",
        flush=True,
    )

    print("Loading pretrained SAE ...", flush=True)
    from sae_lens import SAE

    pretrained = SAE.from_pretrained(args.sae_release, args.sae_id, device=args.device)
    model = load_model(args.model, pretrained, args.device)
    texts = make_texts(args.eval_docs)

    print("Evaluating pretrained SAE ...", flush=True)
    pretrained_metrics = evaluate_sae(
        pretrained, model, texts, args.context_size, args.device
    )
    print_metrics("pretrained", pretrained_metrics)

    if args.skip_train:
        return

    trained = train_tiny_sae(args, pretrained.cfg.d_in)
    trained_model = load_model(args.model, trained, args.device)
    print("Evaluating tiny trained SAE ...", flush=True)
    trained_metrics = evaluate_sae(
        trained, trained_model, texts, args.context_size, args.device
    )
    print_metrics("tiny trained (smoke)", trained_metrics)

    ev = metric(trained_metrics, "reconstruction_quality", "explained_variance")
    l0 = metric(trained_metrics, "sparsity", "l0")
    if ev is not None and (ev < 0.5 or (l0 is not None and l0 > 1000)):
        print(
            "\nNOTE: the tiny run is a pipeline check, not a usable SAE. "
            "EV < 0.5 or L0 > 1000 is expected at 10k tokens. "
            "For a real SAE use a GPU and 100M+ tokens, then tune the L1 coefficient.",
            flush=True,
        )

    print(f"\nSaved tiny SAE to: {Path(args.output).resolve()}", flush=True)


if __name__ == "__main__":
    main()