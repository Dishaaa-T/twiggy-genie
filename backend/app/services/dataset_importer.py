import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Dish, Restaurant
from app.schemas import (
    DatasetImportReport,
    DishDataset,
    ImportFailure,
    ImportStats,
    RestaurantDataset,
)

SPICE_LEVEL_MAP = {
    0: "mild",
    1: "mild",
    2: "mild",
    3: "medium",
    4: "hot",
    5: "very_hot",
}


def restaurant_to_record(record: RestaurantDataset) -> dict[str, Any]:
    return {
        "id": record.id,
        "name": record.name,
        "city": record.city,
        "cuisine": [record.cuisine],
        "description": record.description,
        "latitude": record.lat,
        "longitude": record.lng,
        "rating": record.rating,
        "open_hours": record.open_hours,
        "is_open": record.is_open,
        "price_band": str(record.price_band),
    }


def dish_to_record(record: DishDataset) -> dict[str, Any]:
    return {
        "id": record.id,
        "restaurant_id": record.restaurant_id,
        "name": record.name,
        "price": record.price,
        "is_veg": record.veg_type == "veg",
        "is_jain_friendly": record.jain_friendly,
        "spice_level": SPICE_LEVEL_MAP[record.spice_level],
        "allergens": record.allergens,
        "category": record.veg_type,
        "prep_time_minutes": record.prep_minutes,
        "rating": record.rating,
        "is_available": True,
    }


class DatasetImporter:
    def __init__(self, session: Session, dataset_dir: Path) -> None:
        self.session = session
        self.dataset_dir = dataset_dir

    def import_all(self) -> DatasetImportReport:
        restaurants = self._import_restaurants()
        dishes = self._import_dishes()

        try:
            self.session.commit()
        except SQLAlchemyError as exc:
            self.session.rollback()
            raise RuntimeError("Dataset import could not be committed") from exc

        return DatasetImportReport(restaurants=restaurants, dishes=dishes)

    def _import_restaurants(self) -> ImportStats:
        rows = self._load_rows("restaurants.json")
        failures: list[ImportFailure] = []
        records: list[dict[str, Any]] = []

        for row in rows:
            record_id = str(row.get("id", "unknown"))
            try:
                dataset_record = RestaurantDataset.model_validate(row)
            except ValidationError as exc:
                failures.append(ImportFailure(record_id=record_id, error=str(exc)))
                continue

            records.append(restaurant_to_record(dataset_record))

        try:
            imported = self._insert_many(Restaurant, records)
        except RuntimeError as exc:
            failures.extend(
                ImportFailure(record_id=str(record["id"]), error=str(exc))
                for record in records
            )
            imported = 0

        return ImportStats(
            attempted=len(rows),
            imported=imported,
            skipped=len(records) - imported,
            failed=len(failures),
            failures=failures,
        )

    def _import_dishes(self) -> ImportStats:
        rows = self._load_rows("dishes.json")
        failures: list[ImportFailure] = []
        records: list[dict[str, Any]] = []

        for row in rows:
            record_id = str(row.get("id", "unknown"))
            try:
                dataset_record = DishDataset.model_validate(row)
            except ValidationError as exc:
                failures.append(ImportFailure(record_id=record_id, error=str(exc)))
                continue

            records.append(dish_to_record(dataset_record))

        try:
            imported = self._insert_many(Dish, records)
        except RuntimeError as exc:
            failures.extend(
                ImportFailure(record_id=str(record["id"]), error=str(exc))
                for record in records
            )
            imported = 0

        return ImportStats(
            attempted=len(rows),
            imported=imported,
            skipped=len(records) - imported,
            failed=len(failures),
            failures=failures,
        )

    def _load_rows(self, filename: str) -> Sequence[dict[str, Any]]:
        path = self.dataset_dir / filename
        with path.open("r", encoding="utf-8") as file:
            rows = json.load(file)

        if not isinstance(rows, list):
            raise ValueError(f"{filename} must contain a JSON array")
        if not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"{filename} must contain JSON objects")

        return rows

    def _insert_many(
        self,
        model: type[Restaurant] | type[Dish],
        values: list[dict[str, Any]],
    ) -> int:
        if not values:
            return 0

        try:
            ids = [record["id"] for record in values]
            before = self.session.scalar(
                select(func.count())
                .select_from(model)
                .where(model.id.in_(ids))
            )
            self.session.execute(
                insert(model).on_conflict_do_nothing(),
                values,
            )
            after = self.session.scalar(
                select(func.count())
                .select_from(model)
                .where(model.id.in_(ids))
            )
        except SQLAlchemyError as exc:
            self.session.rollback()
            raise RuntimeError(f"Database batch insert failed: {exc}") from exc

        return after - before
