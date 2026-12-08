# Models included in this runtime

This bundle contains the prepared GSQ model, CPU vision assets and the MTP drafter. It does not contain the optional UD-IQ4_XS model or the original GSQ import shard in addition to its prepared trunk. Nothing is downloaded at startup.

All runtime files and their SHA-256 hashes are listed in `manifest.json`. Run `CHECK.bat` to verify them after copying or extracting the folder.

## Python and uv

The bundle includes `bin/uv.exe` and standalone CPython under `runtime/python/`.
All launchers use `uv run` offline with this interpreter explicitly selected.
The build synchronizes its 25 packages with `uv pip sync` and the hash-pinned
`runtime/requirements.lock` copied from the repository's Windows CPython 3.12 lock.
No package installation occurs at startup. The locally validated versions are
uv 0.9.28 and CPython 3.12.15. uv is from [Astral's uv project](https://github.com/astral-sh/uv);
its MIT and Apache-2.0 licenses are included under `bin/licenses/uv/`.

## Original model sources

The following source revisions and expected hashes are preserved from the download records. The original source files were verified locally on 2026-12-06. Their recorded weight license is Apache-2.0.

| Source file | Repository and revision | SHA-256 of the original file |
| --- | --- | --- |
| `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` | [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce) at `e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce` | `187f5736fdbb6e5a9446ac3b84f3f161a5c031fb29ebd0d413d62b7ed3d5457d` |
| `ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf` | Same ISTA-DASLab repository and revision | `537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e` |
| `mmproj-F16.gguf` | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c) at `85a51187d937d87d799be9a10fa30732ee31432c` | `3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6` |

## Runtime layout and preparation

All model files are under `models/qwen4-gsq/`:

- `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-trunk40.gguf`: the main model, produced from the GSQ shard by `terminal/tools/qwen4_split_gguf.py`. It contains the 40-layer trunk; native quantized expert bytes are retained. Its hash differs from the original shard and is recorded in the bundle manifest.
- `pack/`: produced by `terminal/tools/iq_pack.py --compat-bf16`, including the tokenizer, dense weights and native-expert index.
- `Qwen4-35B-A3B-ngram-Q8_0.gguf`: the original Q8_0 PLE table, unchanged and supplied explicitly with `--ple-gguf`.
- `Qwen4-35B-A3B-mmproj-F16.gguf`: the unchanged projector, renamed locally to identify the model.
- `expert-profile.bin`: the uniform 40-layer, 256-expert routing profile produced by `terminal/tools/make_profile.py`.
- `mtp/`: the prepared Q8_0 drafter runtime, including `dense.bin`, `dense.txt`, `experts.bin` and `experts.txt`.

The MTP runtime was prepared through the repository's BF16 route: `mtp_fetch.py`, `mtp_pack.py --experts q8_0`, then `mtp_rt.py`. The source is [Qwen/Qwen4-35B-A3B at revision 849378c8db0d4537b7c6731738147378729d8920](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/849378c8db0d4537b7c6731738147378729d8920), fetching only the MTP tensors. These prepared files are already included; the import tools and full BF16 checkpoint are not required to run this folder.

The engine and server come from the same Strata fork checkout. The bundle manifest records the source commit and local Windows build fix. The private Python runtime and AMD dependencies are included. AMD component license notices are under `bin/rocm/licenses/`; the system AMD display driver must already be installed.
