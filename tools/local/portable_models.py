"""The prepared model assets shared by source setup and portable packaging."""
from pathlib import Path
import shutil

MODEL_NAME = 'Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-trunk40.gguf'
MODEL_FILES = (
    MODEL_NAME, 'Qwen4-35B-A3B-ngram-Q8_0.gguf', 'Qwen4-35B-A3B-mmproj-F16.gguf',
    'expert-profile.bin', 'mtp/dense.bin', 'mtp/dense.txt', 'mtp/experts.bin', 'mtp/experts.txt',
    'pack/compat-bf16.json', 'pack/conversions.json', 'pack/dense.bin', 'pack/index.txt',
    'pack/native_experts.txt', 'pack/tokenizer/chat_template.jinja', 'pack/tokenizer/merges.txt',
    'pack/tokenizer/token_type.json', 'pack/tokenizer/tokenizer.json', 'pack/tokenizer/vocab.json',
)


def validate_models(source: Path) -> None:
    missing = [name for name in MODEL_FILES if not (source / name).is_file() or (source / name).stat().st_size == 0]
    if missing:
        raise FileNotFoundError(f'Incomplete prepared model in {source}: {", ".join(missing)}. See DOWNLOADS.md.')


def stage_models(source: Path, destination: Path) -> None:
    """Copy only runtime assets; never include optional source weights or scratch files."""
    source, destination = source.resolve(), destination.resolve()
    validate_models(source)
    if source == destination:
        return
    if source in destination.parents or destination in source.parents:
        raise ValueError('Model source and destination must not contain one another.')
    for name in MODEL_FILES:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target)
