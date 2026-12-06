# Model downloads for the Radeon setup

Store the original weights in `models/qwen4-35b-a3b/`, relative to the repository root. This follows the project's `models/` layout. Model weights, prepared packs, build outputs and the private SDK are excluded from Git.

The portable USB runtime is assembled separately under `deploy/`. It includes only GSQ with vision and MTP, using the prepared trunk instead of duplicating the original import shard. Its English `deploy/DOWNLOADS.md` describes the included assets, and `deploy/manifest.json` records every file's hash. Run `zip_deploy.bat` to create `strata-*.zstd.zip` next to the script using 7-Zip-Zstandard. It excludes `deploy/state/`, `__pycache__` and `.pyc` files.

The GSQ launcher uses the first three files below. The two UD-IQ4_XS shards support the alternative release-engine launcher. All five files are present locally; their SHA-256 hashes were checked on 2026-12-06. Together they occupy 70,234,225,664 bytes (65.41 GiB).

## Sources and revisions

| Local filename | Size in bytes | Repository path | Pinned revision | Recorded weight license |
| --- | ---: | --- | --- | --- |
| `Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf` | 15,537,914,144 | [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce), repository root | `e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce` | Apache-2.0 |
| `Qwen4-35B-A3B-ngram-Q8_0.gguf` | 21,760,487,616 | Same repository, `ngram/` | Same GSQ revision | Apache-2.0 |
| `Qwen4-35B-A3B-mmproj-F16.gguf` | 899,283,200 | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/85a51187d937d87d799be9a10fa30732ee31432c), `mmproj-F16.gguf` | `85a51187d937d87d799be9a10fa30732ee31432c` | Apache-2.0 |
| `Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | 20,516,282,464 | Same Unsloth repository, `UD-IQ4_XS/` | Same Unsloth revision | Apache-2.0 |
| `Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | 11,520,258,240 | Same Unsloth repository, `UD-IQ4_XS/` | Same Unsloth revision | Apache-2.0 |

These are quantizations of Qwen4-35B-A3B. The source revisions, expected hashes and license labels above preserve the existing download records. This setup uses the ISTA-DASLab GSQ weights; it does not download the separate uncensored pack advertised in the fork's main README.

The GSQ filename retains its upstream `00001-of-00002` suffix. For this configuration, the separately named Q8_0 n-gram table supplies the PLE data through `--ple-gguf`. Do not rename the UD-IQ4_XS second shard to make a GSQ shard pair. The vision projector is renamed locally to identify the model it belongs to.

## SHA-256

```text
187f5736fdbb6e5a9446ac3b84f3f161a5c031fb29ebd0d413d62b7ed3d5457d  Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf
537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e  Qwen4-35B-A3B-ngram-Q8_0.gguf
3805de49141d2695d7d399ec67766b9f9d9b5f7b00050c1f3e78b3793be77ac6  Qwen4-35B-A3B-mmproj-F16.gguf
513d029c8c267ee07c9d6742dd9958629bb73d4046604524ce3a6734b813120c  Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4  Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf
```

The local copy verification report is `.strata-local/project-models-verified.json`. To compute the hashes again in PowerShell:

```powershell
Get-FileHash models/qwen4-35b-a3b/*.gguf -Algorithm SHA256
```

## Download again if needed

Run these commands from the repository root in PowerShell. Downloads resume existing partial files. Skip files that are already present and pass the hash check.

```powershell
New-Item -ItemType Directory -Force models/qwen4-35b-a3b | Out-Null
$modelDir = 'models/qwen4-35b-a3b'
$gsqBase = 'https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/resolve/e16ce2d2a5dd6d30fbb0b65b53b98043a484ffce'
$unslothBase = 'https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/85a51187d937d87d799be9a10fa30732ee31432c'

# GSQ weights, PLE table and vision projector.
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf" "$gsqBase/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf"
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-ngram-Q8_0.gguf" "$gsqBase/ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf"
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-mmproj-F16.gguf" "$unslothBase/mmproj-F16.gguf"

# Alternative UD-IQ4_XS model; both shards are required to load it.
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf" "$unslothBase/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf"
curl.exe --fail --location --continue-at - --output "$modelDir/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf" "$unslothBase/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf"
```

## Prepared files and MTP

`tools/local/r9700_fork_setup.py` reads the project-local GSQ files and prepares the trunk, pack and expert profile under `.strata-local/`. The source weights stay unchanged. The portable package builder copies these prepared assets into `deploy/`. Start the packaged model with `deploy/START.bat` or a context-specific launcher in `deploy/`. The alternative UD-IQ4_XS files are not included in this package.

The GSQ configuration also uses the existing Q8_0 MTP runtime at `.strata-local/models/qwen4-35b-a3b/prepared/UD-IQ4_XS/mtp-rt/`. It contains `dense.bin`, `dense.txt`, `experts.bin` and `experts.txt`. Its parent directory records the earlier preparation profile; the runtime is the drafter for the same Qwen4 model and is already inside this project.

For a fresh installation, the repository's BF16 preparation route reads only the MTP tensors from [Qwen/Qwen4-35B-A3B at revision 849378c8](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/849378c8db0d4537b7c6731738147378729d8920). The following commands reproduce that route; they are not needed for the current installation:

```powershell
$python = '.strata-local/terminal/current/python/python.exe'
$mtpWork = '.strata-local/models/qwen4-35b-a3b/mtp-bf16'
$mtpRuntime = '.strata-local/models/qwen4-35b-a3b/prepared/UD-IQ4_XS/mtp-rt'
& $python terminal/tools/mtp_fetch.py fetch --out $mtpWork --repo 'https://huggingface.co/Qwen/Qwen4-35B-A3B/resolve/849378c8db0d4537b7c6731738147378729d8920/'
& $python terminal/tools/mtp_pack.py --src $mtpWork --experts q8_0 --out "$mtpWork/mtp-q8_0.gguf"
& $python terminal/tools/mtp_rt.py --gguf "$mtpWork/mtp-q8_0.gguf" --out $mtpRuntime
```

Allow additional disk space for the prepared trunk, pack, MTP files and build tools. Model weights and generated runtime files are local assets, not commit contents.
