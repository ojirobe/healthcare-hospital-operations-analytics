from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
METADATA_PATH = RAW_DIR / "acquisition_metadata.json"
DATASETS = {
    "hospital_general_information": "xubh-q36u",
    "timely_effective_care_hospital": "yv7e-xc69",
}
METADATA_TEMPLATE = "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{identifier}"


def curl_bytes(url: str) -> bytes:
    result = subprocess.run(
        ["curl", "--fail", "--location", "--retry", "3", "--silent", "--show-error", url],
        check=True,
        capture_output=True,
    )
    return result.stdout


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    manifest: dict[str, object] = {"retrieved_at_utc": retrieved_at, "publisher": "CMS", "datasets": {}}
    for local_name, identifier in DATASETS.items():
        metadata_url = METADATA_TEMPLATE.format(identifier=identifier)
        metadata = json.loads(curl_bytes(metadata_url))
        distribution = next(item for item in metadata["distribution"] if item.get("mediaType") == "text/csv")
        download_url = distribution["downloadURL"]
        payload = curl_bytes(download_url)
        file_path = RAW_DIR / f"{local_name}.csv"
        file_path.write_bytes(payload)
        manifest["datasets"][local_name] = {
            "identifier": identifier,
            "title": metadata["title"],
            "landing_page": metadata["landingPage"],
            "metadata_url": metadata_url,
            "download_url": download_url,
            "cms_modified": metadata.get("modified"),
            "cms_released": metadata.get("released"),
            "file_name": file_path.name,
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    METADATA_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

