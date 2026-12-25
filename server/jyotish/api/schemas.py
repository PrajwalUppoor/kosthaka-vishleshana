from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo, available_timezones

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..constants import FIRST_DAY, NINE
from ..storage.people import Person

ZONES = available_timezones()


class PersonIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    gender: Literal["Female", "Male", "Other"]
    birth_date: date
    birth_time: time | None = None
    time_known: bool = True
    place: str = Field(min_length=1, max_length=120)
    lat: float = Field(ge=-89.9, le=89.9)
    lon: float = Field(ge=-180, le=180)
    timezone: str = "Asia/Kolkata"
    tz_offset: float | None = Field(default=None, ge=-14, le=14)  # required only when timezone is "fixed"
    notes: str = Field(default="", max_length=2000)

    @field_validator("name", "place", "notes")
    @classmethod
    def _storable(cls, value: str) -> str:
        if "\0" in value or any("\ud800" <= c <= "\udfff" for c in value):
            raise ValueError("Remove the unreadable character")
        return value

    @field_validator("birth_date")
    @classmethod
    def _supported_year(cls, value: date) -> date:
        if value < FIRST_DAY:
            raise ValueError(f"Birth year must be {FIRST_DAY.year} or later")
        return value

    @field_validator("birth_time")
    @classmethod
    def _local_time(cls, value: time | None) -> time | None:
        if value is None:
            return None
        if value.tzinfo:
            raise ValueError("Give the local clock time without an offset")
        return value.replace(microsecond=0)

    @model_validator(mode="after")
    def _zone_and_past(self):
        if self.time_known and self.birth_time is None:
            raise ValueError("Enter the birth time, or say that it is not known")
        if not self.time_known:
            self.birth_time = None
        if self.timezone == "fixed":
            if self.tz_offset is None:
                raise ValueError("Give the UTC offset")
        elif self.timezone not in ZONES:
            raise ValueError("Unknown time zone")
        earliest = self.local if self.time_known else datetime.combine(self.birth_date, time(0))
        if earliest - timedelta(hours=self.offset) > datetime.now(timezone.utc).replace(tzinfo=None):
            raise ValueError("Birth time is in the future")
        return self

    @property
    def local(self) -> datetime:
        return datetime.combine(self.birth_date, self.birth_time or time(12))

    @property
    def offset(self) -> float:
        """Offset in force at the place on the birth date, including daylight saving."""
        if self.timezone == "fixed":
            return self.tz_offset
        return self.local.replace(tzinfo=ZoneInfo(self.timezone)).utcoffset().total_seconds() / 3600

    def to_person(self) -> Person:
        moment = self.local if self.time_known else self.birth_date
        return Person(name=self.name, gender=self.gender, birth_local=moment.isoformat(), place=self.place,
                      lat=self.lat, lon=self.lon, timezone=self.timezone, tz_offset=self.offset, notes=self.notes)


class AskIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=300)
    about: str = Field(default="", pattern=r"^([a-z]{0,20}|house-([1-9]|1[0-2])|planet-(" + "|".join(NINE) + "))$")  # subject of the question before


class UnsavedAskIn(AskIn):
    person: PersonIn
