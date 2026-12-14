# Model downloads for the Radeon setup

The central model directory is `deploy/models/qwen4-gsq/`. Source setup and portable packaging both use its prepared trunk, pack, tokenizer, n-gram table, vision projector and MTP runtime. Model weights, prepared packs, build outputs and the private SDK are excluded from Git.

The portable USB runtime is `deploy/`. Its `DOWNLOADS.md` describes the included assets, and `manifest.json` records every file's hash. Building another package copies the prepared assets from this central directory; no model copies under `.strata-local/` or the repository-root `models/` are needed. Run `zip_deploy.bat` to create `strata-*.zstd.zip` using 7-Zip-Zstandard. It excludes `deploy/state/`, `__pycache__` and `.pyc` files.

The table below records the original inputs verified on 2026-12-06. The running GSQ model uses a prepared trunk, not the original import shard. The UD-IQ4_XS shards belong to the historical release-engine test. These original imports are no longer retained in this checkout; their download records remain available for reconstruction.

## Sources and revisions

| Local filename | Size in bytes | Repository path | Pinned revision | Recorded weight license |
| --- | ---: | --- | --- | --- |
| `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` | 15,537,914,144 | [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce), repository root | `e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce` | Apache-2.0 |
| `Qwen4-35B-A3B-ngram-Q8_0.gguf` | 21,760,487,616 | Same repository, `ngram/` | Same GSQ revision | Apache-2.0 |
| `Qwen4-35B-A3B-mmproj-F16.gguf` | 899,283,200 | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c), `mmproj-F16.gguf` | `85a51187d937d87d799be9a10fa30732ee31432c` | Apache-2.0 |
| `Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | 20,516,282,464 | Same Unsloth repository, `UD-IQ4_XS/` | Same Unsloth revision | Apache-2.0 |
| `Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | 11,520,258,240 | Same Unsloth repository, `UD-IQ4_XS/` | Same Unsloth revision | Apache-2.0 |

These are quantizations of Qwen4-35B-A3B. The source revisions, expected hashes and license labels above preserve the existing download records. This setup uses the ISTA-DASLab GSQ weights.

The GSQ filename retains its upstream `00001-of-00002` suffix. For this configuration, the separately named Q8_0 n-gram table supplies the PLE data through `--ple-gguf`. Do not rename the UD-IQ4_XS second shard to make a GSQ shard pair. The vision projector is renamed locally to identify the model it belongs to.

## SHA-256

```text
187f5736fdbb6e5a9446ac3b84f3f161a5c031fb29ebd0d413d62b7ed3d5457d  Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf
537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e  Qwen4-35B-A3B-ngram-Q8_0.gguf
3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6  Qwen4-35B-A3B-mmproj-F16.gguf
513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c  Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4  Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf
```

The historical import verification report is `.strata-local/project-models-verified.json`. Use `deploy/CHECK.bat` to verify the retained runtime, whose prepared trunk has a different hash. After downloading original imports again, check them with:

```powershell
Get-FileHash deploy/models/source/qwen4/*.gguf -Algorithm SHA256
```

## Download again if needed

Run these commands from the repository root in PowerShell only when reconstructing missing assets. Stop the server before preparing model files. Downloads resume existing partial files. Skip files already present with the expected hash. Temporary original imports belong under `deploy/models/source/`; remove that directory after preparation, before archiving the runtime.

```powershell
$modelDir = 'deploy/models/source/qwen4'
$runtimeDir = 'deploy/models/qwen4-gsq'
New-Item -ItemType Directory -Force $modelDir, $runtimeDir | Out-Null
$gsqBase = 'https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/resolve/e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce'
$unslothBase = 'https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/85a51187d937d87d799be9a10fa30732ee31432c'

# GSQ weights, PLE table and vision projector.
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf" "$gsqBase/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"
curl.exe --fail --location --continue-at - --output "$runtimeDir/Qwen4-35B-A3B-ngram-Q8_0.gguf" "$gsqBase/ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf"
curl.exe --fail --location --continue-at - --output "$runtimeDir/Qwen4-35B-A3B-mmproj-F16.gguf" "$unslothBase/mmproj-F16.gguf"

# Alternative UD-IQ4_XS model; both shards are required to load it.
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf" "$unslothBase/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" "$unslothBase/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf"
```

## Prepared files and MTP

`tools/local/r9700_fork_setup.py` uses prepared assets in `deploy/models/qwen4-gsq/` and writes the source-engine configuration `.strata-local/fork-gsq.json`. If the trunk is missing, pass `--source-gguf` with the original GSQ shard. Missing packs and expert profiles are prepared directly in the central model directory. Existing prepared files are reused; the original shard is unnecessary for normal packaging or startup.

The Q8_0 MTP runtime is in `deploy/models/qwen4-gsq/mtp/`. It contains `dense.bin`, `dense.txt`, `experts.bin` and `experts.txt`. No copy under the old UD-IQ4_XS preparation directory is needed.

For a fresh installation, the repository's BF16 preparation route reads only the MTP tensors from [Qwen/Qwen4-35B-A3B at revision 849378c8](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/849378c8db0d4537b7c6731738147378729d8920). The following commands reproduce that route; they are not needed for the current installation:

```powershell
$uv = 'deploy/bin/uv.exe'
$python = 'deploy/runtime/python/python.exe'
$mtpWork = 'deploy/models/source/mtp-bf16'
$mtpRuntime = 'deploy/models/qwen4-gsq/mtp'
$uvArgs = @('run', '--offline', '--no-config', '--no-project', '--no-env-file', '--no-python-downloads', '--cache-dir', '.strata-local/uv-cache', '--python', $python, 'python', '-B')
& $uv @uvArgs terminal/tools/mtp_fetch.py fetch --out $mtpWork --repo 'https://huggingface.co/Qwen/Qwen4-35B-A3B/resolve/849378c8db0d4537b7c6731738147378729d8920/'
& $uv @uvArgs terminal/tools/mtp_pack.py --src $mtpWork --experts q8_0 --out "$mtpWork/mtp-q8_0.gguf"
& $uv @uvArgs terminal/tools/mtp_rt.py --gguf "$mtpWork/mtp-q8_0.gguf" --out $mtpRuntime
& $uv @uvArgs tools/local/r9700_fork_setup.py --source-gguf 'deploy/models/source/qwen4/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf'
```

These commands require the built HIP and vision binaries. The MTP fetch command accesses the network; uv itself uses existing packages offline. After reconstruction, remove the temporary source imports and refresh the stopped bundle's manifest as described in `R9700-FORK-START.txt`. Model weights and generated runtime files are local assets, not commit contents.
