from argparse import ArgumentParser
from pathlib import Path

from app.database import SessionLocal
from app.services.dataset_importer import DatasetImporter


def main() -> None:
    parser = ArgumentParser(description="Import the Twiggy Genie dataset")
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "twiggy_genie_v1",
    )
    args = parser.parse_args()

    with SessionLocal() as session:
        report = DatasetImporter(session, args.dataset_dir).import_all()

    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
