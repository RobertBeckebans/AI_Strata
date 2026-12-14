Strata GSQ portable runtime for Windows
======================================

Extract the entire folder to a writable local drive or USB drive.
Run START.bat, then open http://127.0.0.1:8081/ in a browser.
On NVIDIA, use START-CUDA.bat when bin/cuda/ is included.
The OpenAI-compatible API is http://127.0.0.1:8081/v1.
Model name: qwen4-35b-a3b-gsq-rco-iq3_xxs-fork

STOP.bat stops this bundle's server. STATUS.bat reports its state.
CHECK.bat reads all bundled files and verifies their SHA-256 hashes.
The server stays running when the start window closes.
Use STOP.bat before moving, archiving or unplugging the folder.

Requirements: Windows x64, an AVX2-capable CPU, sufficient RAM and either
a gfx1201 Radeon with an AMD driver, or an NVIDIA GPU matching the bundled
CUDA engine with a compatible NVIDIA driver. The CUDA build targets
sm_75/86/89/120 (RTX 20/30/40/50), using CUDA 13.3. Check bin/cuda/BUILD.json.
GPU inference was tested on a 32 GB R9700 with 64 GB system RAM only;
NVIDIA inference and physical 16 GB cards have not been tested here.
No installed Python, compiler, CUDA/ROCm SDK or source checkout is needed.
Startup does not download or install anything.
uv.exe is included in bin/. All .bat and .sh starters use uv run with the
bundled Python explicitly selected, network access disabled, and Python
downloads disabled. A system uv or Python installation is not needed.
The build uses uv pip sync against runtime/requirements.lock (fixed
versions and wheel hashes). Packages are already present when shipped.
Python remains necessary: uv manages and launches it, rather than replacing
the interpreter. The detached server uses that same bundled interpreter.
uv's cache stays under state/uv-cache and is excluded from ZIP archives.

All profiles enable GSQ-RCO-IQ3_XXS, CPU vision, MTP and int8 KV.
They use --ple-io direct: the n-gram table stays on disk, with a bounded
cache of fetched rows. Use a fast SSD; a slow USB drive can reduce speed.
This avoids loading and locking the entire 20.3 GiB table in system RAM.
START.bat selects the original 128K configuration in configs/gsq.json.
Choose a named starter for a different maximum context:

  qwen4-35b-a3b-gsq-mtp-128k.bat       131072 tokens
  qwen4-35b-a3b-gsq-mtp-256k.bat       262144 tokens
  qwen4-35b-a3b-gsq-mtp-512k.bat       524288 tokens
  qwen4-35b-a3b-gsq-mtp-640k.bat       655360 tokens
  qwen4-35b-a3b-gsq-mtp-768k.bat       786432 tokens
  qwen4-35b-a3b-gsq-mtp-1m.bat        1048576 tokens

Each also has a 16 GB variant, for example:
  qwen4-35b-a3b-gsq-16gb-mtp-640k.bat

CUDA uses the same context sizes and model files with separate starters:
  qwen4-35b-a3b-gsq-cuda-mtp-<context>.bat
  qwen4-35b-a3b-gsq-cuda-16gb-mtp-<context>.bat
START-CUDA.bat selects configs/gsq-cuda.json (128K). Its profiles are
starting configurations, not measured NVIDIA tuning results. They keep
int8 KV, CPU vision and MTP; they do not enable DFlash2 or kv-grow.
There is no automatic backend selection. STATUS/STOP/CHECK serve both.

Every starter and START/STOP/STATUS/CHECK has a matching .sh for Git Bash
on Windows. Run it with bash from any working directory. This bundle
contains Windows executables, not a native Linux runtime. The HIP payload
targets gfx1201; the optional CUDA payload targets the architectures above.

The 16 GB profiles reduce prefill from 4096 to 1024 tokens, keep 20480
instead of 32768 KV tokens on the GPU, reserve 1536 instead of 512 MiB
of VRAM, and disable the conversation cache. Expert caching adapts to
available VRAM. CPU vision stays enabled. These are conservative starting
settings; they have not been tested on a physical 16 GB card.
Use 64 GB system RAM as the starting target. Large contexts keep KV in
system RAM and can increase memory use and latency substantially.
The model declares a 1048576-token context limit. Full-length prompts at
128K, 256K, 512K, 640K, 768K and 1M have not been validated here.

Validation on 2026-12-06: all twelve profiles started on the 32 GB R9700
with 64 GB system RAM, reported the requested context limit, and answered
a short arithmetic prompt correctly. The 640K, 768K and 1M profiles in
both VRAM tiers also identified
four image quadrants correctly. All .bat/.sh pairs resolved to identical
configs when run from another working directory. This does not establish
16 GB hardware compatibility or quality at the full context limits.

Starting another profile restarts only this folder's managed server.
Wait for active requests to finish before changing profiles. A failed
restart uses the runtime's rollback mechanism. Starting the same config
again leaves a ready server running. Add --plan --json to any starter
to inspect its resolved config without starting or stopping a server.

The image encoder uses 16 CPU threads and up to 1024 image tokens.
The default server listens on 127.0.0.1:8081 without an API key. Check the
selected config's host field: a LAN profile may listen on 0.0.0.0 instead.
Automatic tool calls can produce malformed XML for some prompts.

Edit the selected file in configs/ while the server is stopped. All file paths in
that template are relative to this folder. START.bat resolves them for
the current location; no drive letter needs editing after extraction.
Changing a bundled configuration intentionally changes its manifest hash.

bin/          uv, engine, CPU image encoder, AMD libraries and license notices
bin/cuda/     Optional CUDA engine, runtime libraries and NVIDIA license
runtime/      Private Python and the matching Strata server/terminal code
models/       Prepared GSQ model, PLE table, projector, pack and MTP runtime
              Also the source checkout's central model store for packaging;
              no model or pack copies under .strata-local are needed.
configs/      Relative launch configurations for each context and VRAM tier
state/        Generated profiles, process state, cache and logs
DOWNLOADS.md  Model sources and preparation details
manifest.json File sizes, SHA-256 hashes and build provenance

state/ is created at first start and is not included in the release ZIP.
Each location has its own state directory, so an extracted copy does not
reuse another location's absolute paths or process identifiers.

Archives named *.zstd.zip are ZIP files using Zstandard compression.
Use a compatible extractor such as 7-Zip-Zstandard. The tested packaging
tool is 7-Zip 24.09 ZS v1.5.7. Extract fully before starting the server.
A FAT32 USB drive cannot hold the large model/archive files; use a file
system supporting files larger than 4 GiB, such as exFAT or NTFS.
USB speed affects startup and model loading; it has not been benchmarked.
