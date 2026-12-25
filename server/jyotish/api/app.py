"""HTTP layer: validation, ownership and assembly. No astrology lives here."""
import os
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .. import ENGINE_VERSION
from ..agent.agent import STARTERS, answer
from ..calc.chart import compute_chart
from ..calc.dasha import active_periods, dasha_tree
from ..calc import ephemeris as eph
from ..calc.ephemeris import AYANAMSHA, NODE_TYPE
from ..calc.sensitivity import sensitivity
from ..calc.transits import career_targets, double_transits, relationship_targets
from ..calc.vargas import VARGAS
from ..calc.vimsopaka import vimsopaka
from ..constants import NINE, NODES, FIRST_DAY, LAST_DAY, SAV_HIGH, SAV_LOW, SIGN_LORDS, SIGNS, SIGNS_EN, YEARS_AHEAD
from ..reading.builder import build_reading
from ..reading.day_reading import read_day
from ..reading.layers import read_layers
from ..reading.life import build_life, portrait, rising_choices
from ..reading.untimed import read_untimed
from ..reading.varga_reading import read_vargas
from ..reading.vocabulary import GLOSSARY, HOUSES
from ..rules.matching import compare
from ..storage.accounts import Accounts
from ..storage.library import open_library
from ..storage.people import LibraryNotSetUp, LibraryUnavailable, PeopleRepository, Person
from ..storage.places import search
from .access import Access, Limiter, from_another_site, visitor
from .account import current_owner
from .account import router as account_router
from .schemas import ZONES, AskIn, PersonIn, UnsavedAskIn

WEB = Path(__file__).parents[3] / "web" / "dist"
router = APIRouter(prefix="/api/v1")
MOST_PEOPLE = 300  # per account online, so one visitor cannot fill the shared database


def people(request: Request) -> PeopleRepository:
    return request.app.state.people


def person(person_id: str, repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner)) -> Person:
    found = repo.get(owner, person_id)
    if found is None:
        raise HTTPException(404, "Person not found")
    return found


def on_date(as_of: date | None = Query(None, ge=FIRST_DAY, le=LAST_DAY)) -> date:
    zone = os.environ.get("JYOTISH_TIMEZONE")  # unset on a home computer, whose own clock is right
    return as_of or datetime.now(ZoneInfo(zone) if zone else None).date()


@router.get("/meta")
def meta():
    return {"engine": ENGINE_VERSION, "ayanamsha": AYANAMSHA, "node": NODE_TYPE, "houses": "Whole sign",
            "signs": [{"name": s, "english": e, "lord": l} for s, e, l in zip(SIGNS, SIGNS_EN, SIGN_LORDS)],
            "house_topics": {h: v[0] for h, v in HOUSES.items()}, "glossary": GLOSSARY, "questions": STARTERS,
            "vargas": [{"code": c, "name": v.name, "purpose": v.purpose, "in_bphs": v.in_bphs} for c, v in VARGAS.items()],
            "first_day": FIRST_DAY, "last_day": LAST_DAY, "years_ahead": YEARS_AHEAD, "sav_low": SAV_LOW, "sav_high": SAV_HIGH,
            "timezones": sorted(ZONES)}


@router.get("/places")
def find_places(q: str = Query(max_length=120)):
    return search(q)


def _timed(p: Person) -> Person:
    if not p.time_known:
        raise HTTPException(409, f"This needs a birth time, and {p.name} has none. Add it under Edit birth details.")
    return p


def _row(p: Person) -> dict:
    if not p.time_known:
        moon = read_untimed(p.birth).places[1].signs
        return {"person": p, "lagna": "", "moon": moon[0].split(" ")[0] if len(moon) == 1 else "", "nakshatra": ""}
    chart = compute_chart(p.birth)
    return {"person": p, "lagna": SIGNS[chart.lagna.sign], "moon": SIGNS[chart.planet("Moon").sign],
            "nakshatra": chart.planet("Moon").nakshatra}


@router.get("/people")
def list_people(repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner)):
    return [_row(p) for p in repo.list(owner)]


@router.post("/people", status_code=201)
def add_person(data: PersonIn, request: Request, repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner)):
    if request.app.state.access.online and len(repo.list(owner)) >= MOST_PEOPLE:
        raise HTTPException(409, f"An account can hold {MOST_PEOPLE} people. Delete one to add another.")
    return repo.add(owner, data.to_person())


@router.get("/people/{person_id}")
def get_person(found: Person = Depends(person)):
    return found


@router.put("/people/{person_id}")
def update_person(data: PersonIn, found: Person = Depends(person), repo: PeopleRepository = Depends(people),
                  owner: str = Depends(current_owner)):
    return repo.update(owner, found.id, data.to_person())


@router.delete("/people/{person_id}", status_code=204)
def delete_person(found: Person = Depends(person), repo: PeopleRepository = Depends(people),
                  owner: str = Depends(current_owner)):
    repo.delete(owner, found.id)


@router.get("/people/{person_id}/chart")
def get_chart(found: Person = Depends(person)):
    if not found.time_known:
        return {"person": found, "untimed": read_untimed(found.birth)}
    chart, moves = compute_chart(found.birth), sensitivity(found.birth)
    return {"person": found, "chart": chart, "portrait": portrait(chart), "sensitivity": moves, "rising": rising_choices(chart, moves),
            "vargas": read_vargas(chart), "vimsopaka": vimsopaka(chart)}


@router.get("/people/{person_id}/reading")
def get_reading(found: Person = Depends(person), as_of: date = Depends(on_date)):
    chart = compute_chart(_timed(found).birth)
    return build_reading(chart, dasha_tree(chart, found.birth), as_of, found.gender)


@router.get("/people/{person_id}/life")
def get_life(found: Person = Depends(person), as_of: date = Depends(on_date)):
    chart = compute_chart(_timed(found).birth)
    tree = dasha_tree(chart, found.birth)
    return build_life(chart, tree, build_reading(chart, tree, as_of, found.gender), found.birth.local.date())


@router.get("/people/{person_id}/timeline")
def get_timeline(found: Person = Depends(person), as_of: date = Depends(on_date), years: int = Query(YEARS_AHEAD, ge=1, le=20)):
    chart = compute_chart(_timed(found).birth)
    tree = dasha_tree(chart, found.birth)
    return {"as_of": as_of, "dasha": tree,
            "active": [p.lord for p in active_periods(tree, datetime.combine(as_of, datetime.min.time()))],
            "windows": {"relationship": double_transits(chart, relationship_targets(chart), as_of, years),
                        "career": double_transits(chart, career_targets(chart), as_of, years)}}


@router.get("/people/{person_id}/day")
def get_day(found: Person = Depends(person), as_of: date = Depends(on_date)):
    chart = compute_chart(_timed(found).birth)
    return read_day(chart, dasha_tree(chart, found.birth), as_of, found.tz_offset)


@router.get("/people/{person_id}/layers")
def get_layers(found: Person = Depends(person), as_of: date = Depends(on_date)):
    chart = compute_chart(_timed(found).birth)
    tree = dasha_tree(chart, found.birth)
    return read_layers(chart, tree, read_day(chart, tree, as_of, found.tz_offset), found.gender)


def _ask(found: Person, data: AskIn, as_of: date):
    chart = compute_chart(_timed(found).birth)
    return answer(data.question, chart, dasha_tree(chart, found.birth), as_of, found.birth.local.date(), found.tz_offset, found.gender,
                  found.name, data.about)


@router.post("/people/{person_id}/ask")
def ask(data: AskIn, found: Person = Depends(person), as_of: date = Depends(on_date)):
    """Questions are personal, so they travel in the body and are not stored."""
    return _ask(found, data, as_of)


def _match(a: Person, b: Person, as_of: date) -> dict:
    return {"bride": a, "groom": b, "match": compare(compute_chart(_timed(a).birth), compute_chart(_timed(b).birth), as_of)}


@router.get("/match")
def get_match(bride: str, groom: str, repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner),
              as_of: date = Depends(on_date)):
    if bride == groom:
        raise HTTPException(422, "Choose two different people")
    return _match(person(bride, repo, owner), person(groom, repo, owner), as_of)


# Analysing without saving. The birth details arrive in the body, never in an address that a log could keep, and nothing
# is stored. No sign-in is needed, so the number of requests is limited.
def analyst(request: Request) -> None:
    if request.app.state.access.online:
        key = f"analyse {visitor(request)}"
        request.app.state.limiter.check(key, 240, 300)
        request.app.state.limiter.add(key, 300)


def unsaved(data: PersonIn, _: None = Depends(analyst)) -> Person:
    return data.to_person()


class MatchIn(BaseModel):
    bride: str | PersonIn  # a saved person's id, or birth details
    groom: str | PersonIn


@router.post("/analyse/person")
def analyse_person(found: Person = Depends(unsaved)):
    return found


@router.post("/analyse/row")
def analyse_row(found: Person = Depends(unsaved)):
    return _row(found)


@router.post("/analyse/chart")
def analyse_chart(found: Person = Depends(unsaved)):
    return get_chart(found)


@router.post("/analyse/reading")
def analyse_reading(found: Person = Depends(unsaved), as_of: date = Depends(on_date)):
    return get_reading(found, as_of)


@router.post("/analyse/life")
def analyse_life(found: Person = Depends(unsaved), as_of: date = Depends(on_date)):
    return get_life(found, as_of)


class SkyIn(BaseModel):
    on: date = Field(ge=FIRST_DAY, le=LAST_DAY)


@router.post("/analyse/sky")
def analyse_sky(data: SkyIn, _: None = Depends(analyst)):
    """Where the planets stand at noon UTC. The date can be a birthday, so it travels in the body too."""
    jd = eph.julian_day(datetime.combine(data.on, time(12)))
    found = {name: eph.position(jd, name) for name in NINE}
    return [{"name": n, "longitude": round(lon, 3), "sign": int(lon // 30), "retrograde": speed < 0 and n not in NODES}
            for n, (lon, speed) in found.items()]


@router.post("/analyse/timeline")
def analyse_timeline(found: Person = Depends(unsaved), as_of: date = Depends(on_date)):
    return get_timeline(found, as_of, YEARS_AHEAD)


@router.post("/analyse/day")
def analyse_day(found: Person = Depends(unsaved), as_of: date = Depends(on_date)):
    return get_day(found, as_of)


@router.post("/analyse/layers")
def analyse_layers(found: Person = Depends(unsaved), as_of: date = Depends(on_date)):
    return get_layers(found, as_of)


@router.post("/analyse/ask")
def analyse_ask(data: UnsavedAskIn, as_of: date = Depends(on_date), _: None = Depends(analyst)):
    return _ask(data.person.to_person(), data, as_of)


@router.post("/analyse/match")
def analyse_match(data: MatchIn, request: Request, repo: PeopleRepository = Depends(people), as_of: date = Depends(on_date),
                  _: None = Depends(analyst)):
    a, b = (person(side, repo, current_owner(request)) if isinstance(side, str) else side.to_person()
            for side in (data.bride, data.groom))
    return _match(a, b, as_of)


def _message(error: dict) -> str:
    match error["type"]:
        case "string_too_short" | "too_short":
            least = error["ctx"]["min_length"]
            return "Fill this in" if least == 1 else f"Use at least {least} characters"
        case "string_too_long" | "too_long":
            return f"Use at most {error['ctx']['max_length']} characters"
    return error["msg"].removeprefix("Value error, ")


def _invalid(_: Request, error: RequestValidationError) -> JSONResponse:
    """Field-by-field messages the form can show beside each input."""
    fields = {}
    for item in error.errors():
        name = next((str(part) for part in reversed(item["loc"]) if isinstance(part, str)), "body")
        fields.setdefault("form" if name == "body" else name, _message(item))
    return JSONResponse({"detail": "Please check the highlighted fields", "fields": fields}, 422)


def _no_library(*_) -> JSONResponse:
    return JSONResponse({"detail": "The people library cannot be reached. Wait a minute and try again. If it still fails, "
                                   "open the project in Supabase: free projects pause when unused and need restoring there."}, 503)


def _no_tables(*_) -> JSONResponse:
    return JSONResponse({"detail": "The database is connected but its tables are missing. In Supabase, open Project Settings, "
                                   "then Integrations, turn on Deploy to production for GitHub, and push again."}, 503)


def create_app(repo: PeopleRepository | None = None, web: Path = WEB, access: Access = Access()) -> FastAPI:
    app = FastAPI(title="Jyotish", version=ENGINE_VERSION, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.people = repo or open_library()
    app.state.accounts, app.state.access, app.state.limiter = Accounts(app.state.people), access, Limiter()
    # A private app: refuse other host names so a web page cannot reach it through DNS tricks.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(access.hosts))
    app.add_exception_handler(RequestValidationError, _invalid)
    app.add_exception_handler(LibraryUnavailable, _no_library)
    app.add_exception_handler(LibraryNotSetUp, _no_tables)
    app.include_router(router)
    app.include_router(account_router)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        if request.url.path == "/healthz":  # for the hosting service: no data
            return PlainTextResponse("ok")
        response = from_another_site(request) or await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if access.online:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        target = (web / path).resolve()
        if path and target.is_relative_to(web.resolve()) and target.is_file():
            return FileResponse(target)
        index = web / "index.html"
        if not index.is_file():
            raise HTTPException(503, "The interface is not built yet. Run start.ps1.")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return app
