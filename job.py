# job.py
from dataclasses import dataclass, asdict
from datetime import datetime
import json
import uuid

@dataclass
class Job:
    id: str
    command: str
    state: str = "pending"
    attempts: int = 0
    max_retries: int = 3
    created_at: str = None
    updated_at: str = None
    locked_by: str = None
    locked_at: str = None

    def __post_init__(self):
        now = datetime.utcnow().isoformat() + "Z"
        if not self.id:
            self.id = str(uuid.uuid4())
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_row(row):
        # row: tuple fetched from sqlite in order of fields used
        keys = ["id","command","state","attempts","max_retries","created_at","updated_at","locked_by","locked_at"]
        return Job(**dict(zip(keys, row)))
