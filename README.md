# Strata: Qwen4-35B-A3B on CUDA and Radeon HIP

This repository builds on [Niko1221/Strata](https://github.com/Niko1221/Strata) and the [alesha-pro Qwen4 CUDA fork](https://github.com/alesha-pro/Strata). The `radeon` branch adds a portable Windows runtime for Radeon AI PRO R9700 with GSQ weights, CPU vision, MTP and offline uv launchers.

[Portable quick start](#radeon-portable-runtime-windows) · [Models](#models) · [CUDA](#cuda-support) · [Validation](#validation) · [Upstream](#upstream-and-remotes)

## Radeon portable runtime (Windows)

The prepared `deploy/` folder contains the HIP engine, AMD libraries, `uv.exe`, private Python, the Python server, model weights, the n-gram table, CPU vision and MTP. Launch configurations, `.bat`/`.sh` starters and instructions under `deploy/` are tracked in Git. Binaries, Python/server payload, models, the generated manifest and runtime state are assembled locally and excluded from Git. A fresh checkout contains the launch files but still needs the runtime payload before they can run.

Start with `deploy\START.bat`, then open **http://127.0.0.1:8081/**. The OpenAI-compatible API is at **http://127.0.0.1:8081/v1**. The server listens locally without an API key and keeps running after the start window closes.

| Action | File |
|---|---|
| Start the default 128K profile | `deploy\START.bat` |
| Check server status | `deploy\STATUS.bat` |
| Stop this runtime's server | `deploy\STOP.bat` |
| Verify packaged files | `deploy\CHECK.bat` |

All portable `.bat` and `.sh` launchers use **`uv run` offline** with the bundled interpreter explicitly selected and Python downloads disabled. The builder uses `uv pip sync` against fixed package versions and wheel hashes. The target computer needs no installed Python, uv, compiler or ROCm SDK. Python runs the server and process management; the native C++/HIP engine performs model inference.

### Context profiles

Replace `<context>` with `128k`, `256k`, `512k`, `640k`, `768k` or `1m`. The two largest limits are 786432 and 1048576 tokens; `1m` reaches the context limit declared in this model's metadata.

| Profile | Launcher in `deploy/` | Settings |
|---|---|---|
| Standard R9700 | `qwen4-35b-a3b-gsq-mtp-<context>.bat` | 4096-token prefill, 32768 GPU-resident KV tokens |
| 16 GB starting configuration | `qwen4-35b-a3b-gsq-16gb-mtp-<context>.bat` | 1024-token prefill, 20480 GPU-resident KV tokens, larger VRAM reserve |

Both families use int8 KV, CPU vision and MTP. The `.sh` counterparts run under **Git Bash on Windows**. This package contains Windows `gfx1201` binaries; other GPU architectures and native Linux need matching builds. The 16 GB profiles have not been tested on a physical 16 GB card. The local test machine has 64 GB system RAM, and large contexts keep their full KV storage in system RAM.

Changing profiles restarts this folder's managed server. Wait for active requests to finish before switching. Add `--plan --json` to inspect a configuration without starting or stopping anything.

### Build and share the runtime

See the [R9700 guide](R9700-FORK-START.txt) for prerequisites, model preparation and building the HIP engine with `BUILD-STRATA-R9700.cmd`.

To assemble a fresh runtime from the local build assets:

```bat
BUILD-PORTABLE-R9700.cmd --out deploy-new
```

The builder currently refuses to overwrite a previously used runtime folder. It requires the prepared models and build outputs described in the guide.

Copy the entire runtime folder to use it elsewhere. For the default `deploy/` folder, run [zip_deploy.bat](zip_deploy.bat) to create a Zstandard ZIP. Stop the server before moving its folder, and extract the complete archive before starting. Use a compatible extractor such as 7-Zip-Zstandard and a filesystem supporting files larger than 4 GiB. Runtime state and Python caches are excluded from the archive.

## Models

The current portable package uses **Qwen4-35B-A3B GSQ-RCO-IQ3_XXS from ISTA-DASLab**, with a separate Q8 n-gram table, a CPU vision projector and a prepared MTP head for the same model. The packaged main file is named `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-trunk40.gguf`.

| Source | Use in this project |
|---|---|
| [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF) | GSQ model and n-gram table used by the current package |
| [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | Vision projector; UD-IQ4_XS weights used in the earlier release-engine test |
| [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) | Source model and the documented MTP preparation route |

[DOWNLOADS.md](DOWNLOADS.md) records exact revisions, hashes and preparation steps. The historical [UD-IQ4_XS test](R9700-START.txt) is separate from the current GSQ package. Model format, architecture, memory requirements and backend support must match the selected configuration; another GGUF file is not automatically interchangeable.

## CUDA support

The original CUDA implementation remains in the source tree, including the fork's `sm_86` kernels and drafting changes. Our only additional engine-code change relative to that fork is the Windows macro-collision fix, `far` to `far_chunks`. CUDA has **not been rebuilt or tested on NVIDIA hardware during this Radeon setup**.

| Build | Backend | Local validation |
|---|---|---|
| CUDA source build | NVIDIA, with inherited `sm_86` specializations | Not tested in this setup |
| Portable `deploy/` | Windows HIP, AMD `gfx1201` | Built and tested on R9700 with CPU vision and MTP |

CUDA and HIP are separate CMake backends. The portable package contains only the HIP build and does not automatically switch to CUDA on an NVIDIA computer. A portable CUDA package needs its own engine, runtime libraries and matching configurations.

The source permits 64-row verification windows for CUDA; HIP currently permits at most 16. `STRATA_Q4_OPT` is gated to the CUDA `q4_lite` build. DFlash2 source is compiled for both CUDA and HIP, but Qwen4 DFlash2 has not been validated in our Radeon package. These distinctions come from source inspection. The Radeon profiles use MTP.

### CUDA source build

The following build commands are adapted from the original CUDA fork. They describe the source-build path and have not been executed as part of the Radeon validation. Run them from a source checkout with a compatible CUDA toolkit, CMake and Ninja. Architecture `86` targets the RTX 3090 class of GPU.

```bash
cmake -S engine -B build-cuda -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_ENABLE_CUDA=ON \
  -DSTRATA_ENABLE_HIP=OFF \
  -DCMAKE_CUDA_ARCHITECTURES=86 \
  -DSTRATA_GEOMETRY=q4_lite \
  -DSTRATA_WINDOW_MAX_T=64
cmake --build build-cuda --target strata -j

cmake -S terminal/tools/vision -B build-vision -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_VISION_CUDA=OFF \
  -DSTRATA_VISION_HIP=OFF
cmake --build build-vision --target strata-vision -j
```

Model preparation and server configuration are separate from compiling the engine. See the [Qwen4 model guide](docs/QWEN4_35B.md), [source installation guide](docs/SOURCE_INSTALL.md) and [Terminal launch documentation](docs/TERMINAL_LAUNCH.md). The Radeon JSON profiles select HIP and are not CUDA launch profiles.

## Validation

The local checks were run on **2026-12-06**, using a **Radeon AI PRO R9700 32 GB, Ryzen 9 3950X, 64 GB RAM and Windows**.

| Check | Result |
|---|---|
| HIP engine and CPU image encoder | Built successfully; device self-test passed |
| Twelve context profiles | Started, reported the requested limits and answered a short arithmetic prompt correctly |
| Vision with 640K, 768K and 1M in both VRAM tiers | Identified all four image quadrants correctly |
| `.bat` and `.sh` launchers | All twelve pairs resolved to identical configurations |
| uv portability | Startup worked without system Python or uv on PATH; a moved Python copy also passed |
| Current uv package integrity | All 3848 manifested files passed SHA-256 verification |
| Automatic tool calls | A known prompt-dependent malformed-XML case remains |

These are functional checks, not a comparative performance or model-quality benchmark. Full-length 128K/256K/512K/640K/768K/1M prompts, physical 16 GB cards, another PC, an actual USB drive, sustained load and NVIDIA CUDA execution have not been tested in this setup.

The [R9700 guide](R9700-FORK-START.txt) records the test conditions, local evidence paths, known tool-call behavior and commands for repeating the checks.

## Upstream and remotes

This checkout uses these remote names:

| Remote | Repository | Role |
|---|---|---|
| `upside` | [Niko1221/Strata](https://github.com/Niko1221/Strata) | Original upstream |
| `origin` | [alesha-pro/Strata](https://github.com/alesha-pro/Strata) | Qwen4 CUDA optimization fork |
| `rb` | [RobertBeckebans/AI_Strata](https://github.com/RobertBeckebans/AI_Strata) | Radeon work repository |

After fetching `upside` on **2026-12-06**, `upside/main` was at `209be8e61` and was already an ancestor of `radeon`. There were no upstream-only commits to merge.

Check again before a future update:

```bash
git fetch upside
git log --oneline HEAD..upside/main
git rev-list --left-right --count upside/main...HEAD
```

The first count is upstream-only commits; the second is local-only commits. Review future upstream changes against both the CUDA fork and HIP runtime. Run the full repository checks before a merge, as required by [CONTRIBUTING.md](.github/CONTRIBUTING.md).

## Credits

- [Niko1221/Strata](https://github.com/Niko1221/Strata): original engine, server and tools.
- [alesha-pro/Strata](https://github.com/alesha-pro/Strata): Qwen4 CUDA fork and optimizations retained here.
- [Qwen](https://huggingface.co/Qwen), [ISTA-DASLab](https://huggingface.co/ISTA-DASLab) and [Unsloth](https://huggingface.co/unsloth): model sources and quantized assets referenced in the download records.
- [Astral uv](https://github.com/astral-sh/uv): Python environment management and portable launch entry point.

Code licensing is described in [LICENSE](LICENSE). Model weights and bundled third-party components have their own licenses.
