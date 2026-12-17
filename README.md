# Strata Portable for Windows

This repository builds on [Niko1221/Strata](https://github.com/Niko1221/Strata) and the [alesha-pro Qwen4 CUDA fork](https://github.com/alesha-pro/Strata). The `portable` branch runs Qwen4-35B-A3B from one folder on Windows. The AMD HIP and NVIDIA CUDA engines share the same GSQ weights, CPU vision encoder, MTP head and offline uv launchers.

[Portable quick start](#portable-runtime-windows) · [Models](#models) · [CUDA](#cuda-support) · [Validation](#validation) · [Upstream](#upstream-and-remotes)

## Portable runtime (Windows)

The prepared `deploy/` folder contains the HIP engine, AMD libraries, `uv.exe`, private Python, the Python server, model weights, the n-gram table, CPU vision and MTP. A CUDA engine and its libraries can be added under `bin/cuda/`, sharing the same models, Python and CPU vision encoder. Launch configurations, `.bat`/`.sh` starters and instructions under `deploy/` are tracked in Git. Binaries, Python/server payload, models, the generated manifest and runtime state are assembled locally and excluded from Git. A fresh checkout contains the launch files but still needs the runtime payload before they can run.

Start with `deploy\START.bat`, then open **http://127.0.0.1:8081/**. The OpenAI-compatible API is at **http://127.0.0.1:8081/v1**. The server listens locally without an API key and keeps running after the start window closes.

| Action | File |
|---|---|
| Start the default 128K profile | `deploy\START.bat` |
| Start CUDA with the 128K profile | `deploy\START-CUDA.bat` (requires the CUDA payload) |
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

Both families use int8 KV, CPU vision and MTP. CUDA counterparts are named `qwen4-35b-a3b-gsq-cuda-mtp-<context>.bat` and `qwen4-35b-a3b-gsq-cuda-16gb-mtp-<context>.bat`. The `.sh` counterparts run under **Git Bash on Windows**. The HIP engine targets `gfx1201`; the optional CUDA build targets NVIDIA `sm_75/86/89/120`. These are Windows binaries, not a native Linux runtime. The 16 GB profiles have not been tested on a physical 16 GB card, and CUDA inference has not been tested on NVIDIA hardware. The local test machine has 64 GB system RAM, and large contexts keep their full KV storage in system RAM.

All portable profiles use `--ple-io direct`: the n-gram table stays on disk, with a bounded cache of fetched rows. Use a fast SSD. On the R9700 with 64 GB RAM and the 1M profile, a comparison on 2026-12-09 freed about 20 GiB of physical RAM at startup. The 47K-token source-code task took 54.5 seconds with direct reads versus 54.2 seconds with the table locked in RAM. This was a small local comparison, not a full 1M-context test or a measurement on NVIDIA hardware.

Changing profiles restarts this folder's managed server. Wait for active requests to finish before switching. Add `--plan --json` to inspect a configuration without starting or stopping anything.

### Build and share the runtime

See the [R9700 guide](R9700-FORK-START.txt) for prerequisites, model preparation and building the HIP engine with `BUILD-STRATA-R9700.cmd`.

To assemble a fresh runtime from the local build assets:

```bat
BUILD-PORTABLE-R9700.cmd --out deploy-new
```

The builder refuses to overwrite a previously used runtime folder. It reads prepared models from `deploy/models/qwen4-gsq/` and the base configuration from `deploy/configs/gsq.json`, alongside the build outputs described in the guide. It uses the uv and Python already in `deploy/`. Temporary HIP staging is removed on success or failure, without making an intermediate ZIP. No separate model, pack or Terminal installation is kept under `.strata-local/`. Exporting to `deploy-new` deliberately creates a separate copy; use `zip_deploy.bat` to share the existing runtime without making an export directory.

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

The original CUDA implementation remains in the source tree, including the fork's `sm_86` kernels and drafting changes. CUDA inference has **not been tested on NVIDIA hardware** during this setup. A successful build and a working launcher are not GPU inference validation.

| Build | Backend | Local validation |
|---|---|---|
| CUDA build in `deploy/bin/cuda/` | NVIDIA, with inherited `sm_86` specializations | See `bin/cuda/BUILD.json`; GPU inference untested |
| HIP build in `deploy/bin/` | Windows HIP, AMD `gfx1201` | Built and tested on R9700 with CPU vision and MTP |

Windows CUDA packaging was checked on **2026-12-08** with CUDA **13.3.73** and MSVC **19.44**: both executables built successfully, help/device-list commands ran with only Windows directories on PATH, DLL dependencies resolved, and the engine contained machine code for all four target architectures. All 13 CUDA `.bat`/`.sh` pairs resolved to identical configurations. No NVIDIA GPU was available for an inference test. Evidence is recorded locally in `.strata-local/build-cuda.log` and `.strata-local/cuda-package-check.json`.

CUDA and HIP are separate CMake backends. Choose `START.bat` for Radeon or `START-CUDA.bat` for NVIDIA; there is no automatic GPU selection between backends. Both use the same managed server, models and CPU vision encoder. The CUDA payload includes cudart, cuBLAS and cuBLASLt plus the toolkit license; the target PC needs a compatible NVIDIA driver, not an installed CUDA Toolkit. The local toolkit is CUDA 13.3. The default build targets RTX 20/30/40/50 architectures; this does not establish that every card has enough VRAM for every profile.

On Windows, build and add CUDA to the existing `deploy/` folder:

```bat
BUILD-STRATA-CUDA.cmd
BUILD-PORTABLE-CUDA.cmd
```

The first command requires Visual Studio 2022 C++ tools, CMake, Ninja and CUDA. `STRATA_CUDA_ROOT`, `STRATA_CUDA_ARCHS`, `STRATA_BUILD_JOBS` and `STRATA_VCVARS` override their defaults. The second command uses bundled uv/Python and adds the CUDA engine, 13 configs and 26 starters without copying models or rewriting Radeon configs. Stop any running CUDA instance before replacing its binaries. For a fresh combined bundle, use `BUILD-PORTABLE-R9700.cmd --out deploy-new --cuda-build .strata-local/build-fork-cuda`.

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
| uv package integrity on December 6 | All 3848 manifested files passed SHA-256 verification before adding CUDA |
| Automatic tool calls | A known prompt-dependent malformed-XML case remains |

These are functional checks, not a comparative performance or model-quality benchmark. Full-length 128K/256K/512K/640K/768K/1M prompts, physical 16 GB cards, another PC, an actual USB drive, sustained load and NVIDIA CUDA execution have not been tested in this setup.

The [R9700 guide](R9700-FORK-START.txt) records the test conditions, local evidence paths, known tool-call behavior and commands for repeating the checks.

## Upstream and remotes

This checkout uses these remote names:

| Remote | Repository | Role |
|---|---|---|
| `upside` | [Niko1221/Strata](https://github.com/Niko1221/Strata) | Original upstream |
| `origin` | [alesha-pro/Strata](https://github.com/alesha-pro/Strata) | Qwen4 CUDA optimization fork |
| `rb` | [RobertBeckebans/AI_Strata](https://github.com/RobertBeckebans/AI_Strata) | Portable deployment fork |

The `portable` branch started from `radeon` at `50853537d`. It includes the CUDA fork through `ead3842d1`. We review changes from `upside` individually to keep the portable launchers and the shared model layout working.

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
