from pydantic import BaseModel


class ImportFailure(BaseModel):
    record_id: str
    error: str


class ImportStats(BaseModel):
    attempted: int
    imported: int
    skipped: int
    failed: int
    failures: list[ImportFailure]


class DatasetImportReport(BaseModel):
    restaurants: ImportStats
    dishes: ImportStats
