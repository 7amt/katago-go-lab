<h1 align="center">KataGo Go Lab</h1>

<p align="center">
  <b>katago-go-lab</b> — a small, unofficial starter lab for running
  <a href="https://github.com/lightvector/KataGo">KataGo</a>, the superhuman Go AI,
  on your own machine.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/KataGo-v1.18.x-5B8DEF" alt="KataGo v1.18.x">
  <img src="https://img.shields.io/badge/Python-stdlib%20only-3776AB" alt="Python stdlib only">
  <img src="https://img.shields.io/badge/status-unofficial%20starter%20lab-orange" alt="Unofficial starter lab">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license">
</p>

---

## What is this?

This repo is **not KataGo itself** and it contains no KataGo code. It is a
beginner-friendly companion written by **Junto**:

- commented example configs for KataGo's GTP and Analysis Engine modes,
- small Python scripts (standard library only) to sanity-check a setup,
- an SGF game review tool that uses KataGo's Analysis Engine (see below),
- notes on choosing a backend, based on the official v1.18.x releases.

Everything official lives here — please download KataGo and its nets only
from these sources:

- Official repository: https://github.com/lightvector/KataGo
- Official releases: https://github.com/lightvector/KataGo/releases
- Official nets / distributed training: https://katagotraining.org

KataGo is created by **David Wu (lightvector)**. All credit for the engine
is his; this lab is just a study notebook around it.

## What's new in v1.18.x

_Last checked: December 2026, against the official release notes._

| Version | Highlights |
|---|---|
| **v1.18.2** (2026-08-30) | Latest release overall, but a **CUDA-only optimization** release. Tensor-core attention on Turing GPUs (sm_75 — RTX 20xx, Tesla T4) can make transformer models **>50% faster**. GTX 16xx cards are also sm_75 but have no tensor cores; they may still speed up with `useFP16 = false`. |
| **v1.18.1** | The latest release for **all other backends**. Its benchmark / `genconfig` now also test a half batch size and 2 NN server threads per GPU, and automatically write the faster settings. |
| **v1.18.0** | Transformer network support (first introduced in v1.17.0) plus major CUDA optimizations — CUDA + cuDNN is now typically faster than TensorRT for transformers on good GPUs (needs **cuDNN ≥ 9.8.0**; old 8.9.7 builds are much slower on transformers; TensorRT < 10 is unsupported). **New ROCm backend** for AMD GPUs (much faster than OpenCL) and a **new ONNX Runtime backend with OpenVINO** for Intel GPU/NPU (`onnxProvider = openvino`). Metal backend for macOS via Homebrew; Eigen AVX2 remains the pure-CPU option (slow). |

On the training side (katagotraining.org): support for versions before
v1.18.0 was retired on 2026-09-15, the first transformer nets were uploaded
to the main `kata1` run on 2026-08-25, and the newest nets (the
`kata1-b18c384nbt` family and successors) are downloaded from
katagotraining.org. **In practice: use v1.18.2 for NVIDIA CUDA, v1.18.1 for
everything else, and grab a current net.**

## Backend chooser

| Your hardware | Backend to pick | Notes |
|---|---|---|
| NVIDIA GPU (RTX 20xx or newer) | **CUDA** | First choice. v1.18.2's tensor-core attention speeds up transformer nets a lot; pair with cuDNN ≥ 9.8.0. |
| NVIDIA GPU, older TensorRT setup | TensorRT | Still works, but TensorRT < 10 is unsupported and CUDA + cuDNN is now typically faster for transformers on good GPUs. |
| AMD GPU | **ROCm** (new) | Much faster than the old OpenCL route. |
| Intel GPU / NPU | **ONNX Runtime + OpenVINO** | Set `onnxProvider = openvino` in the config. |
| Other / older GPU, or unsure | OpenCL | The widely compatible fallback; slower than the native options above. |
| Mac (Apple silicon / macOS) | Metal | Available via the Homebrew build. |
| No GPU at all | Eigen (CPU, AVX2) | Runs anywhere modern, but expect it to be slow — fine for learning the setup, not for deep analysis. |

Not sure? Run KataGo's own benchmark / `genconfig` on your machine and let
it write the settings — since v1.18.1 it tests more combinations and picks
the faster ones automatically.

## Quick start

1. **Download KataGo** for your platform from the
   [official releases](https://github.com/lightvector/KataGo/releases)
   (v1.18.2 for CUDA, v1.18.1 otherwise) and unzip it.
2. **Download a net** from [katagotraining.org](https://katagotraining.org)
   (a `.bin.gz` model file — the current `kata1` nets are the safe pick).
3. **Generate a config tuned to your machine** with KataGo's benchmark /
   `genconfig` tool, or start from the commented examples in
   [`configs/`](configs/).
4. **Check your files** with this lab's helper:

   ```bash
   python scripts/check_setup.py \
     --katago /path/to/katago \
     --model /path/to/model.bin.gz \
     --config configs/gtp_example.cfg
   ```

5. **Run KataGo in GTP mode:**

   ```bash
   katago gtp -config configs/gtp_example.cfg -model <your-model>.bin.gz
   ```

6. Optional smoke test that talks GTP to the binary for you:

   ```bash
   python scripts/gtp_probe.py --katago /path/to/katago \
     --model /path/to/model.bin.gz --config configs/gtp_example.cfg
   ```

For programmatic analysis there is also the **Analysis Engine**
(`katago analysis -config configs/analysis_example.cfg -model <net>.bin.gz`),
which speaks line-delimited JSON over stdin/stdout — see
[`configs/analysis_example.cfg`](configs/analysis_example.cfg).

## Tool: SGF game review

`scripts/analyze_sgf.py` reviews a finished game. It parses the SGF
file itself, asks KataGo's Analysis Engine about every position, and
prints a plain-text report:

- game info (players, board size, komi, result),
- a per-move table: played move, Black's winrate and score lead after
  the move, and the engine's top move for that position,
- a winrate trend list,
- the five biggest winrate drops — the moves where the player to move
  lost the most winrate, with the move the engine preferred instead.

```bash
python3 scripts/analyze_sgf.py game.sgf \
  --katago /path/to/katago \
  --model /path/to/model.bin.gz \
  --config configs/analysis_example.cfg \
  --visits 100 --out report.txt
```

Options: `--visits N` (analysis strength per position, default 100),
`--rules` (default `chinese`), `--komi` (default: from the SGF), and
`--lang en|zh|ja` for the report language (default `en`; the rest of
this repo stays in English).

This needs a real KataGo binary and net for actual analysis — see the
quick start above. `examples/sample_game.sgf` is a short made-up game
to try it with, and the test suite in `tests/` runs the tool against a
fake engine, so it works without KataGo installed:

```bash
python3 -m unittest discover -s tests -v
```

## Hooking up a GUI

KataGo in GTP mode is the engine; you still want a board to look at. In each
GUI you add a new engine entry, point it at the `katago` executable, and give
it arguments along the lines of
`gtp -config <your.cfg> -model <your-model>.bin.gz`:

- **Sabaki** — a clean, cross-platform board editor; register KataGo under
  its engine preferences and attach it to a game to play or analyse.
- **KaTrain** — built specifically around KataGo, with analysis and
  teaching-style feedback; it can download and manage KataGo for you,
  which makes it the easiest first GUI.
- **LizzieYzy** — a feature-rich analysis board popular for deep,
  continuous KataGo analysis of games and variations.

If a GUI launch fails, check the `logFile` named in your config first —
wrong model/config paths are the usual cause.

## Repo structure

```text
katago-go-lab/
├── README.md
├── configs/
│   ├── gtp_example.cfg        # commented GTP-mode starting config
│   └── analysis_example.cfg   # commented Analysis Engine config
├── scripts/
│   ├── check_setup.py         # verify binary / model / config exist
│   ├── gtp_probe.py           # minimal GTP smoke test
│   ├── sgf_parser.py          # small SGF parser (main line only)
│   └── analyze_sgf.py         # SGF game review via the Analysis Engine
├── examples/
│   └── sample_game.sgf        # short made-up game for trying the tool
├── tests/
│   ├── fake_katago.py         # fake analysis engine for tests
│   └── test_analyze_sgf.py    # parser + end-to-end tests (no KataGo needed)
├── docs/
│   └── backend_guide.md       # longer backend notes
├── LICENSE
└── .gitignore
```

## Credits & license

- **KataGo** is by **David Wu (lightvector)** —
  https://github.com/lightvector/KataGo — and is a separate project with
  **its own license**, which this repo's license does *not* cover. Nets come
  from https://katagotraining.org under that project's terms.
- This lab's own text, configs and scripts are released under the
  **MIT License** (see [LICENSE](LICENSE)). Copyright (c) 2026 Junto / 7amt.
- This is an unofficial study project, not affiliated with the KataGo
  project.
