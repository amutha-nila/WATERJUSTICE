from pathlib import Path
import argparse
import requests
import sys
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "stations.csv": "https://raw.githubusercontent.com/diagram-chasing/cwc-flood-forecasts/main/data/stations.csv",
    "daily.parquet": "https://diagram-chasing.github.io/cwc-flood-forecasts/daily.parquet",
}

def download(url: str, destination: Path, force: bool = False) -> None:
    if destination.exists() and destination.stat().st_size > 0 and not force:
        print(f"[already present] {destination.name} ({destination.stat().st_size:,} bytes)")
        return
    temp = destination.with_suffix(destination.suffix + ".part")
    print(f"Downloading {destination.name} from {url}")
    try:
        with requests.get(url, stream=True, timeout=(30, 180)) as response:
            response.raise_for_status()
            total = int(response.headers.get("content-length", 0))
            downloaded = 0
            with temp.open("wb") as f:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            print(f"\r{downloaded/total:.1%}", end="", flush=True)
        temp.replace(destination)
        print(f"\nSaved {destination} ({destination.stat().st_size:,} bytes)")
    except Exception:
        if temp.exists():
            temp.unlink()
        raise

def verify_downloads():
    stations = RAW / "stations.csv"
    daily = RAW / "daily.parquet"
    station_head = pd.read_csv(stations, nrows=5)
    if "station_code" not in {str(c).strip().lower() for c in station_head.columns}:
        raise ValueError("Downloaded station metadata failed schema validation: station_code missing.")
    parquet = pq.ParquetFile(daily)
    columns = set(parquet.schema.names)
    required = {"station_code", "date_ist", "variable", "mean"}
    missing = required - columns
    if missing:
        raise ValueError(f"Downloaded Parquet failed schema validation; missing columns: {sorted(missing)}")
    print(f"Validated station metadata ({len(station_head.columns)} columns) and Parquet schema ({parquet.metadata.num_rows:,} rows).")


def main():
    parser = argparse.ArgumentParser(description="Download CWC-derived public observation data.")
    parser.add_argument("--force", action="store_true", help="Re-download existing files.")
    args = parser.parse_args()
    for filename, url in SOURCES.items():
        download(url, RAW / filename, args.force)
    verify_downloads()
    print("\nDownload complete and schema-validated. Review data/DATA_SOURCE.md before analysis.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nDownload failed: {exc}", file=sys.stderr)
        sys.exit(1)
