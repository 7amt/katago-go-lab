# Backend guide — picking how KataGo runs on your machine

> Last updated: **2026-12**, based on KataGo **v1.18.2 / v1.18.1**.
> Written in this lab's own words from the official release notes.
> Official sources: <https://github.com/lightvector/KataGo/releases> ·
> <https://katagotraining.org>

KataGo's neural net can be evaluated by several different "backends".
The search, rules and strength are the same idea everywhere — what changes
is how fast positions get evaluated on your hardware. Picking the right
backend is the single biggest speed decision in a new setup.

## The short version

- NVIDIA GPU → **CUDA** build (v1.18.2).
- AMD GPU → **ROCm** build (v1.18.1).
- Intel GPU/NPU → **ONNX Runtime + OpenVINO** (v1.18.1).
- Mac → **Metal** build (Homebrew).
- Anything else / fallback → **OpenCL**.
- No GPU → **Eigen CPU** (works, but slow).

## NVIDIA: CUDA is the main road now

v1.18.0 reworked the CUDA path, and for the newer transformer networks
CUDA + cuDNN is now typically *faster* than TensorRT on a good GPU.
Two version details matter:

- Use **cuDNN ≥ 9.8.0**. Builds against the old cuDNN 8.9.7 are much
  slower on transformer nets.
- **TensorRT < 10 is unsupported.** If you stay on TensorRT, keep it
  current — but for most people CUDA is now the simpler, faster pick.

v1.18.2 is a CUDA-only optimization release on top of that:

- On **Turing GPUs with tensor cores (sm_75: RTX 20xx, Tesla T4)**,
  tensor-core attention can make transformer models **over 50% faster**.
- **GTX 16xx** cards are also sm_75 but have *no* tensor cores. They
  may still get faster with `useFP16 = false` in the config, because
  half precision buys them nothing. See the commented tip in
  `configs/gtp_example.cfg`.

For non-CUDA backends, v1.18.2 changes nothing — **v1.18.1 is your
release**, and its improved benchmark / `genconfig` (it now also tries
half batch size and 2 NN server threads per GPU, then writes the faster
settings automatically) is worth running before you hand-tune anything.

## AMD: ROCm replaces the OpenCL workaround

v1.18.0 added a native **ROCm backend** for AMD GPUs, and it is much
faster than running KataGo through OpenCL on the same card. If you have
a supported AMD GPU, this is the build to download; OpenCL remains only
as a compatibility fallback.

## Intel: ONNX Runtime with OpenVINO

Also new in v1.18.0: an **ONNX Runtime backend** that can target Intel
GPUs and NPUs through **OpenVINO**. The switch is a config line in the
ONNX build:

```text
onnxProvider = openvino
```

This is the interesting option for modern Intel laptops, where the
integrated GPU / NPU would otherwise sit idle while the CPU struggles
with the Eigen backend.

## macOS: Metal

The **Metal backend** is the macOS route, distributed via Homebrew.
On a Mac, prefer it over OpenCL or CPU builds.

## OpenCL: the universal fallback

OpenCL runs on a very wide range of GPUs and is still the right choice
when none of the native backends fit your hardware or drivers. Expect
it to be noticeably slower than CUDA / ROCm on comparable cards.

## Eigen: CPU only, AVX2

The **Eigen backend** needs no GPU at all and uses AVX2 on modern CPUs.
It is genuinely slow compared to any GPU backend — fine for checking
that your model and config load, for tiny scripts, or for learning how
GTP works, but not for serious analysis.

## Transformer nets changed the tuning picture

Transformer network support arrived in v1.17.0 and matured in v1.18.x;
the first transformer nets joined the main `kata1` run on
katagotraining.org on 2026-08-25, and support for pre-v1.18.0 versions
was retired there on 2026-09-15. Practical consequences:

1. Keep KataGo itself current (v1.18.x) — older builds cannot use the
   newest nets properly.
2. Download current nets from katagotraining.org (the `kata1-b18c384nbt`
   family and its successors).
3. Re-run the benchmark / `genconfig` after switching to a transformer
   net: batch size and thread settings that were optimal for older nets
   may not be optimal now.

## A sane tuning order

1. Install the right backend build for your hardware (table above).
2. Run the official benchmark / `genconfig`; keep the settings it writes.
3. Only then adjust by hand: `nnMaxBatchSize` if you run out of GPU
   memory, `numSearchThreads` / analysis threads to match your CPU,
   and `useFP16 = false` for the GTX 16xx transformer case.
