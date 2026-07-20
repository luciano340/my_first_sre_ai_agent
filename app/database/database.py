from typing import Optional
import uuid
from dto.events_dto import EventsDto
from database.database_interface import DataBaseInterface
from sqlalchemy import create_engine, Column, String, DateTime, DECIMAL, inspect
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from database.exceptions import EventEmptyORM, EventInsertErroORM

DATABASE_URL = "mysql+mysqlconnector://root:root@mysql/event"
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=True, bind=engine)
inspector = inspect(engine)

Base = declarative_base()
class EventoORM(Base):
    __tablename__ = "events"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer = Column(String(255))
    long_text = Column(LONGTEXT)
    timestamp = Column(DateTime)

class DataBase(DataBaseInterface):
    _instance: Optional[Session] = None
    
    def __init__(self):
        if 'events' not in inspector.get_table_names():
            Base.metadata.create_all(bind=engine)
        self.session = DataBase.get_instance()

    @classmethod
    def get_instance(cls) -> Session:
        if cls._instance is None:
            cls._instance = SessionLocal()
        return cls._instance

    def insert(self, event_raw: EventsDto) -> None:
        self.session
        event = EventoORM(
            id=str(event_raw.id),
            customer=event_raw.customer,
            timestamp=event_raw.timestamp,
            long_text=event_raw.long_text
        )
        try:
            self.session.add(event)
            self.session.commit()
        except Exception as err:
            raise EventInsertErroORM(err)
    
    def get_all(self) -> list[EventsDto]:
        raw_events = self.session.query(EventoORM).all()

        if raw_events is None:
            raise EventEmptyORM(f"Events cannot be found!")
        
        events = []

        for e in raw_events:
            events.append(
                EventsDto(
                    id=e.id,
                    customer=e.customer,
                    timestamp=e.timestamp,
                    long_text=e.long_text
                )
            )
        
        return events

    def kill_instance(self) -> None:
        if self.session:
            self.session.close()
            DataBase._instance = None