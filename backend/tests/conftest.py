from collections.abc import Generator
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.importer.service import import_report


@pytest.fixture
def session(tmp_path) -> Generator[Session, None, None]:
    engine = create_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db_session:
        yield db_session


@pytest.fixture
def real_session(session: Session) -> Session:
    input_dir = Path(__file__).parents[2] / "data" / "input"
    import_report(session, input_dir / "distribution.xlsx")
    import_report(session, input_dir / "completion.xlsx")
    return session
