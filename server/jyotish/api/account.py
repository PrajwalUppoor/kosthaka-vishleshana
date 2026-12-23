"""Signing up, in and out. Exists only when the app is online; a home computer has no accounts."""
import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AfterValidator, BaseModel, BeforeValidator, Field

from ..storage.accounts import SESSION_DAYS, Account, Accounts
from ..storage.people import LOCAL_OWNER
from .access import Limiter, visitor

COOKIE = "__Host-jyotish"  # browsers accept this prefix only on a secure cookie tied to this exact host
QUARTER, HOUR = 15 * 60, 60 * 60
router = APIRouter(prefix="/api/v1/account")


def _storable(value: str) -> str:
    if "\0" in value or any("\ud800" <= c <= "\udfff" for c in value):
        raise ValueError("Remove the unreadable character")
    return value


def _tidy(value):
    """Phone keyboards add capitals and spaces."""
    return value.strip().lower() if isinstance(value, str) else value


def _simple(value: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", value):
        raise ValueError("Use only letters a to z, numbers, dots, dashes and underscores, starting with a letter or number")
    return value


Username = Annotated[str, BeforeValidator(_tidy), Field(max_length=60), AfterValidator(_storable)]
NewUsername = Annotated[str, BeforeValidator(_tidy), Field(min_length=3, max_length=30), AfterValidator(_simple)]
Password = Annotated[str, Field(max_length=200), AfterValidator(_storable)]
NewPassword = Annotated[str, Field(min_length=10, max_length=200), AfterValidator(_storable)]


class SignUp(BaseModel):
    username: NewUsername
    password: NewPassword


class SignIn(BaseModel):
    username: Username
    password: Password


class Recover(BaseModel):
    username: Username
    code: Annotated[str, Field(max_length=60), AfterValidator(_storable)]
    password: NewPassword


class ChangePassword(BaseModel):
    current: Password
    password: NewPassword


class Leave(BaseModel):
    current: Password


def accounts(request: Request) -> Accounts:
    if not request.app.state.access.online:
        raise HTTPException(404, "This copy of the app has no accounts")
    return request.app.state.accounts


def current_account(request: Request) -> Account | None:
    token = request.cookies.get(COOKIE)
    return request.app.state.accounts.signed_in(token) if token and request.app.state.access.online else None


def signed_in(account: Account | None = Depends(current_account)) -> Account:
    if account is None:
        raise HTTPException(401, "Sign in to use saved people.")
    return account


def current_owner(request: Request) -> str:
    """Whose people a request may touch: everyone's own online, and the one local library at home."""
    return signed_in(current_account(request)).id if request.app.state.access.online else LOCAL_OWNER


def _keep(response: Response, token: str) -> None:
    response.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, path="/", secure=True, httponly=True, samesite="lax")


def _guess(request: Request, username: str):
    """Limits wrong guesses from one place and against one name. Call the result after each wrong one."""
    limiter: Limiter = request.app.state.limiter
    keys = ((f"guess {visitor(request)}", 20), (f"name {username}", 40))
    for key, most in keys:
        limiter.check(key, most, QUARTER)
    return lambda: [limiter.add(key, QUARTER) for key, _ in keys]


@router.get("")
def who(request: Request, account: Account | None = Depends(current_account)):
    return {"accounts": request.app.state.access.online, "username": account and account.username}


@router.post("", status_code=201)
def sign_up(data: SignUp, request: Request, response: Response, store: Accounts = Depends(accounts)):
    limiter, key = request.app.state.limiter, f"new {visitor(request)}"
    limiter.check(key, 10, HOUR)
    limiter.add(key, HOUR)
    if data.password.lower() == data.username:
        raise HTTPException(422, "Choose a password that is not your username")
    made = store.create(data.username, data.password)
    if made is None:
        raise HTTPException(409, "That username is taken. Choose another.")
    _keep(response, store.sign_in(made[0]))
    return {"username": made[0].username, "recovery_code": made[1]}


@router.post("/sign-in")
def sign_in(data: SignIn, request: Request, response: Response, store: Accounts = Depends(accounts)):
    wrong = _guess(request, data.username)
    account = store.check(data.username, data.password)
    if account is None:
        wrong()
        raise HTTPException(403, "The username or password is not right.")
    _keep(response, store.sign_in(account))
    return {"username": account.username}


@router.post("/recover")
def recover(data: Recover, request: Request, response: Response, store: Accounts = Depends(accounts)):
    wrong = _guess(request, data.username)
    done = store.recover(data.username, data.code, data.password)
    if done is None:
        wrong()
        raise HTTPException(403, "The username or recovery code is not right.")
    _keep(response, store.sign_in(done[0]))
    return {"username": done[0].username, "recovery_code": done[1]}


@router.post("/sign-out", status_code=204)
def sign_out(request: Request, response: Response, store: Accounts = Depends(accounts)):
    if token := request.cookies.get(COOKIE):
        store.sign_out(token)
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="lax")


def _confirm(request: Request, store: Accounts, account: Account, password: str) -> None:
    wrong = _guess(request, account.username)
    if store.check(account.username, password) is None:
        wrong()
        raise HTTPException(403, "The current password is not right.")


@router.put("/password", status_code=204)
def change_password(data: ChangePassword, request: Request, response: Response, store: Accounts = Depends(accounts),
                    account: Account = Depends(signed_in)):
    _confirm(request, store, account, data.current)
    store.set_password(account, data.password)
    _keep(response, store.sign_in(account))


@router.post("/delete", status_code=204)
def delete(data: Leave, request: Request, response: Response, store: Accounts = Depends(accounts),
           account: Account = Depends(signed_in)):
    _confirm(request, store, account, data.current)
    store.delete(account)
    response.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="lax")
