Strata GSQ portable runtime for Radeon AI PRO R9700
=================================================

Extract the entire folder to a writable local drive or USB drive.
Run START.bat, then open http://127.0.0.1:8081/ in a browser.
The OpenAI-compatible API is http://127.0.0.1:8081/v1.
Model name: qwen4-35b-a3b-gsq-rco-iq3_xxs-fork

STOP.bat stops this bundle's server. STATUS.bat reports its state.
CHECK.bat reads all bundled files and verifies their SHA-256 hashes.
The server stays running when the start window closes.
Use STOP.bat before moving, archiving or unplugging the folder.

Requirements: Windows x64, Radeon AI PRO R9700 (gfx1201) with a working
AMD display driver, and sufficient RAM. This configuration was prepared
on a 32 GB R9700 with 64 GB system RAM. Other cards have not been tested.
No installed Python, Visual Studio, ROCm SDK or source checkout is needed.
Startup does not download or install anything.

The configuration enables GSQ-RCO-IQ3_XXS, CPU vision, MTP and int8 KV.
128K context is configured; a full 128K prompt has not been validated.
The image encoder uses 16 CPU threads and up to 1024 image tokens.
The server listens on 127.0.0.1:8081 only, without an API key.
Automatic tool calls can produce malformed XML for some prompts.

Edit configs/gsq.json while the server is stopped. All file paths in
that template are relative to this folder. START.bat resolves them for
the current location; no drive letter needs editing after extraction.
Changing a bundled configuration intentionally changes its manifest hash.

bin/          Engine, CPU image encoder, AMD libraries and license notices
runtime/      Private Python and the matching Strata server/terminal code
models/       Prepared GSQ model, PLE table, projector, pack and MTP runtime
configs/      Relative launch configuration
state/        Generated profiles, process state, cache and logs
downloads.md  Model sources and preparation details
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
