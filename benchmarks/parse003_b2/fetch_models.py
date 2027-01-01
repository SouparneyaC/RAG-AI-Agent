"""Acquire only the official pinned Table Transformer artifacts and verify them."""
import hashlib
import json
from pathlib import Path

from huggingface_hub import snapshot_download

HERE = Path(__file__).resolve().parent


def main():
    manifest = json.loads((HERE / "model_manifest.json").read_text())
    for model in manifest:
        target = HERE / "local" / "models" / model["model"].rsplit("/", 1)[-1]
        snapshot_download(
            model["model"],
            revision=model["revision"],
            local_dir=target,
            allow_patterns=[asset["name"] for asset in model["files"]],
        )
        for asset in model["files"]:
            path = target / asset["name"]
            assert path.stat().st_size == asset["bytes"], path
            assert hashlib.sha256(path.read_bytes()).hexdigest() == asset["sha256"], path
        print(f"Verified {model['model']} at {model['revision']}")


if __name__ == "__main__":
    main()
