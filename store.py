"""SQLModel models and data access for TimeIt."""
import os
import time
from pathlib import Path

from sqlalchemy.orm import selectinload
from sqlmodel import (
    Field,
    Relationship,
    Session,
    SQLModel,
    create_engine,
    select,
)


class Item(SQLModel, table=True):
    """A thing the user tracks time for."""

    id: int | None = Field(default=None, primary_key=True)
    name: str
    started_at: float | None = None
    records: list["Record"] = Relationship(
        back_populates="item",
        cascade_delete=True,
    )


class Record(SQLModel, table=True):
    """One finished time record of an item."""

    id: int | None = Field(default=None, primary_key=True)
    item_id: int = Field(foreign_key="item.id")
    start: float
    end: float
    item: Item | None = Relationship(back_populates="records")


def default_db_path() -> Path:
    """Return the database path, honoring Flet's app data directory."""
    base = os.getenv("FLET_APP_STORAGE_DATA")
    folder = Path(base) if base else Path(__file__).parent / "data"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "timeit.db"


class Store:
    """Create the database on startup and wrap operations in sessions."""

    def __init__(self, db_path: Path | str | None = None):
        path = Path(db_path) if db_path else default_db_path()
        self.engine = create_engine(f"sqlite:///{path}")
        SQLModel.metadata.create_all(self.engine)

    def list_items(self) -> list[Item]:
        with Session(self.engine) as session:
            stmt = select(Item).options(selectinload(Item.records))
            return list(session.exec(stmt).all())

    def get_item(self, item_id: int) -> Item | None:
        stmt = (
            select(Item)
            .where(Item.id == item_id)
            .options(selectinload(Item.records))
        )
        with Session(self.engine) as session:
            return session.exec(stmt).first()

    def add_item(self, name: str) -> Item:
        with Session(self.engine) as session:
            item = Item(name=name.strip())
            session.add(item)
            session.commit()
            session.refresh(item)
            return item

    def rename_item(self, item_id: int, name: str) -> None:
        with Session(self.engine) as session:
            item = session.get(Item, item_id)
            if item:
                item.name = name.strip()
                session.commit()

    def delete_item(self, item_id: int) -> None:
        with Session(self.engine) as session:
            item = session.get(Item, item_id)
            if item:
                session.delete(item)
                session.commit()

    def start_item(self, item_id: int) -> None:
        with Session(self.engine) as session:
            item = session.get(Item, item_id)
            if item and item.started_at is None:
                item.started_at = time.time()
                session.commit()

    def stop_item(self, item_id: int) -> None:
        with Session(self.engine) as session:
            item = session.get(Item, item_id)
            if item and item.started_at is not None:
                record = Record(
                    item_id=item.id,
                    start=item.started_at,
                    end=time.time(),
                )
                item.started_at = None
                session.add(record)
                session.commit()

    def delete_record(self, record_id: int) -> None:
        with Session(self.engine) as session:
            record = session.get(Record, record_id)
            if record:
                session.delete(record)
                session.commit()


def item_average(item: Item) -> float | None:
    """Return the average length in seconds of all records, if any."""
    if not item.records:
        return None
    total = sum(record.end - record.start for record in item.records)
    return total / len(item.records)


def format_duration(seconds: float) -> str:
    """Format a duration in seconds as a short Chinese text."""
    total = int(round(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours} 小时 {minutes} 分"
    if minutes:
        return f"{minutes} 分 {secs} 秒"
    return f"{secs} 秒"
