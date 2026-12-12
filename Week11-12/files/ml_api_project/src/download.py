"""Download or copy a model to a specified destination."""

import argparse
import shutil
from pathlib import Path


def download_model(source: str, destination: str) -> Path:
    """Copy a model file to the specified destination."""
    source_path = Path(source)
    destination_path = Path(destination)

    if not source_path.exists():
        raise FileNotFoundError(f"Model file not found: {source_path}")

    destination_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_path, destination_path)

    return destination_path


def main() -> None:
    """Parse command-line arguments and download the model."""
    parser = argparse.ArgumentParser(description="Download or copy a model to a destination.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--destination", required=True)
    args = parser.parse_args()

    result = download_model(args.source, args.destination)
    print(f"Model downloaded successfully: {result}")


if __name__ == "__main__":
    main()
