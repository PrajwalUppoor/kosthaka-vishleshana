"""HTTP layer: validation, ownership and assembly. No astrology lives here."""
import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .. import ENGINE_VERSION
from ..calc.chart import compute_chart
from ..calc.dasha import active_periods, dasha_tree
from ..calc.ephemeris import AYANAMSHA, NODE_TYPE
from ..calc.sensitivity import sensitivity
from ..calc.transits import career_targets, double_transits, relationship_targets
from ..calc.vargas import VARGAS
from ..calc.vimsopaka import vimsopaka
from ..constants import FIRST_DAY, LAST_DAY, SAV_HIGH, SAV_LOW, SIGN_LORDS, SIGNS, SIGNS_EN, YEARS_AHEAD
from ..reading.builder import build_reading
from ..reading.day_reading import read_day
from ..reading.varga_reading import read_vargas
from ..reading.vocabulary import GLOSSARY, HOUSES
from ..rules.matching import compare
from ..storage.library import open_library
from ..storage.people import LOCAL_OWNER, LibraryNotSetUp, LibraryUnavailable, PeopleRepository, Person
from ..storage.places import search
from .access import Access, refusal
from .schemas import ZONES, PersonIn

WEB = Path(__file__).parents[3] / "web" / "dist"
router = APIRouter(prefix="/api/v1")


def current_owner() -> str:
    """The seam for accounts: return the signed-in user's id here when logins are added."""
    return LOCAL_OWNER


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
            "house_topics": {h: v[0] for h, v in HOUSES.items()}, "glossary": GLOSSARY,
            "vargas": [{"code": c, "name": v.name, "purpose": v.purpose, "in_bphs": v.in_bphs} for c, v in VARGAS.items()],
            "first_day": FIRST_DAY, "last_day": LAST_DAY, "years_ahead": YEARS_AHEAD, "sav_low": SAV_LOW, "sav_high": SAV_HIGH,
            "timezones": sorted(ZONES)}


@router.get("/places")
def find_places(q: str = Query(max_length=120)):
    return search(q)


@router.get("/people")
def list_people(repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner)):
    out = []
    for p in repo.list(owner):
        chart = compute_chart(p.birth)
        out.append({"person": p, "lagna": SIGNS[chart.lagna.sign], "moon": SIGNS[chart.planet("Moon").sign],
                    "nakshatra": chart.planet("Moon").nakshatra})
    return out


@router.post("/people", status_code=201)
def add_person(data: PersonIn, repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner)):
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
    chart = compute_chart(found.birth)
    return {"person": found, "chart": chart, "sensitivity": sensitivity(found.birth), "vargas": read_vargas(chart),
            "vimsopaka": vimsopaka(chart)}


@router.get("/people/{person_id}/reading")
def get_reading(found: Person = Depends(person), as_of: date = Depends(on_date)):
    chart = compute_chart(found.birth)
    return build_reading(chart, dasha_tree(chart, found.birth), as_of, found.gender)


@router.get("/people/{person_id}/timeline")
def get_timeline(found: Person = Depends(person), as_of: date = Depends(on_date), years: int = Query(YEARS_AHEAD, ge=1, le=20)):
    chart = compute_chart(found.birth)
    tree = dasha_tree(chart, found.birth)
    return {"as_of": as_of, "dasha": tree,
            "active": [p.lord for p in active_periods(tree, datetime.combine(as_of, datetime.min.time()))],
            "windows": {"relationship": double_transits(chart, relationship_targets(chart), as_of, years),
                        "career": double_transits(chart, career_targets(chart), as_of, years)}}


@router.get("/people/{person_id}/day")
def get_day(found: Person = Depends(person), as_of: date = Depends(on_date)):
    chart = compute_chart(found.birth)
    return read_day(chart, dasha_tree(chart, found.birth), as_of, found.tz_offset)


@router.get("/match")
def get_match(bride: str, groom: str, repo: PeopleRepository = Depends(people), owner: str = Depends(current_owner),
              as_of: date = Depends(on_date)):
    if bride == groom:
        raise HTTPException(422, "Choose two different people")
    a, b = person(bride, repo, owner), person(groom, repo, owner)
    return {"bride": a, "groom": b, "match": compare(compute_chart(a.birth), compute_chart(b.birth), as_of)}


def _invalid(_: Request, error: RequestValidationError) -> JSONResponse:
    """Field-by-field messages the form can show beside each input."""
    fields = {}
    for item in error.errors():
        name = next((str(part) for part in reversed(item["loc"]) if isinstance(part, str)), "body")
        fields.setdefault("form" if name == "body" else name, item["msg"].removeprefix("Value error, "))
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
    # A private app: refuse other host names so a web page cannot reach it through DNS tricks.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(access.hosts))
    app.add_exception_handler(RequestValidationError, _invalid)
    app.add_exception_handler(LibraryUnavailable, _no_library)
    app.add_exception_handler(LibraryNotSetUp, _no_tables)
    app.include_router(router)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        if request.url.path == "/healthz":  # for the hosting service: no password and no data
            return PlainTextResponse("ok")
        response = refusal(request, access) or await call_next(request)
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
