"""Thin client for the Kimai REST API (bearer token only; X-AUTH-* is deliberately unsupported).

Endpoints and quirks: docs/integracje/kimai-api.md.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from .errors import ApiError, ErrorKind
from .http_limits import fetch
from .models import Activity, Customer, Entry, EntryDetails, Project, Tag, User


class KimaiClient:
    def __init__(
        self,
        url: str,
        token: str,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: float = 10.0,
    ) -> None:
        self._token = token.strip()  # a pasted token often brings a newline along
        self._http = httpx.Client(
            base_url=url.strip().rstrip("/"),
            headers={"Authorization": f"Bearer {self._token}", "Accept": "application/json"},
            timeout=timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = fetch(self._http, method, path, **kwargs)
        except httpx.TransportError as error:
            raise ApiError.from_transport(error, secret=self._token) from None
        if response.is_success:
            return response
        raise ApiError.from_response(response)

    def _json(self, method: str, path: str, **kwargs: Any) -> Any:
        return _decode(self._request(method, path, **kwargs))

    def me(self) -> User:
        return _one(User.from_api, self._json("GET", "/api/users/me"))

    def version(self) -> str:
        return _one(lambda data: str(data["version"]), self._json("GET", "/api/version"))

    def projects(self) -> list[Project]:
        # Without ignoreDates the API hides projects whose start/end window has passed.
        data = self._json("GET", "/api/projects", params={"visible": "1", "ignoreDates": "1"})
        return _many(Project.from_api, data)

    def customers(self) -> list[Customer]:
        return _many(Customer.from_api, self._json("GET", "/api/customers", params={"visible": "1"}))

    def activities(self, project_id: int | None = None) -> list[Activity]:
        params = {"visible": "1", "globals": "true"}
        if project_id:
            params["project"] = str(project_id)
        return _many(Activity.from_api, self._json("GET", "/api/activities", params=params))

    def active(self) -> list[Entry]:
        return _many(Entry.from_api, self._json("GET", "/api/timesheets/active"))

    def latest(self, size: int = 20) -> list[Entry]:
        # Not /api/timesheets/recent: that collapses the list to one row per project + activity.
        params = {"size": str(size), "orderBy": "begin", "order": "DESC", "full": "true"}
        return _many(Entry.from_api, self._json("GET", "/api/timesheets", params=params))

    def search(self, term: str, size: int = 50) -> list[Entry]:
        """F-33. Kimai matches every word of `term` in the description only (not project names)."""
        params = {"term": term, "size": str(size), "orderBy": "begin", "order": "DESC", "full": "true"}
        return _many(Entry.from_api, self._json("GET", "/api/timesheets", params=params))

    def range(self, begin: str, end: str, *, page_size: int = 500, max_pages: int = 10) -> list[Entry]:
        """Every entry starting inside the window; Kimai answers 404 past the last page."""
        collected: list[Entry] = []
        for page in range(1, max_pages + 1):
            params = {"begin": begin, "end": end, "size": str(page_size), "page": str(page), "full": "true"}
            try:
                response = self._request("GET", "/api/timesheets", params=params)
            except ApiError as error:
                if error.kind is ErrorKind.NOT_FOUND and page > 1:
                    break
                raise
            collected.extend(_many(Entry.from_api, _decode(response)))
            if page >= int(response.headers.get("X-Total-Pages", page)):
                break
        return collected

    def start(
        self,
        *,
        project_id: int,
        activity_id: int,
        description: str,
        begin: str,
        billable: bool | None = None,
    ) -> Entry:
        body: dict[str, Any] = {
            "begin": begin,
            "project": project_id,
            "activity": activity_id,
            "description": description,
        }
        if billable is not None:  # untouched switch: Kimai derives billable itself
            body["billable"] = billable
        return _one(Entry.from_api, self._json("POST", "/api/timesheets", json=body))

    def create_entry(
        self,
        *,
        project_id: int,
        activity_id: int,
        description: str,
        begin: str,
        end: str,
        billable: bool | None = None,
    ) -> Entry:
        """A finished entry typed in by hand (Plan 5): Kimai takes begin and end in one POST."""
        body: dict[str, Any] = {
            "begin": begin,
            "end": end,
            "project": project_id,
            "activity": activity_id,
            "description": description,
        }
        if billable is not None:
            body["billable"] = billable
        return _one(Entry.from_api, self._json("POST", "/api/timesheets", json=body))

    def delete_entry(self, entry_id: int) -> None:
        self._request("DELETE", f"/api/timesheets/{entry_id}")

    def stop(self, entry_id: int) -> Entry:
        return _one(Entry.from_api, self._json("PATCH", f"/api/timesheets/{entry_id}/stop"))

    def update(self, entry_id: int, changes: dict[str, object]) -> Entry:
        return _one(Entry.from_api, self._json("PATCH", f"/api/timesheets/{entry_id}", json=changes))

    def entry_details(self, entry_id: int) -> EntryDetails:
        """Every option of one entry, for the edit window (tags, rates, custom fields)."""
        return _one(EntryDetails.from_api, self._json("GET", f"/api/timesheets/{entry_id}"))

    def tags(self) -> list[Tag]:
        """Every visible tag (an empty `name` matches all); the edit window offers them to choose."""
        data = self._json("GET", "/api/tags/find", params={"name": ""})
        return [Tag.from_api(item) for item in data if isinstance(item, dict) and item.get("name")]

    def set_meta(self, entry_id: int, name: str, value: str) -> None:
        """A custom field the server defines; Kimai refuses names it does not know."""
        self._request("PATCH", f"/api/timesheets/{entry_id}/meta", json={"name": name, "value": value})


_BAD_SHAPE = (KeyError, TypeError, ValueError, AttributeError)


def _bad(status: int = 200) -> ApiError:
    return ApiError(ErrorKind.BAD_RESPONSE, status, "unexpected response")


def _decode(response: httpx.Response) -> Any:
    """A 200 that is not JSON is a captive portal or a wrong address, not Kimai."""
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        raise _bad(response.status_code) from None


def _one[T](parse: Callable[[Any], T], data: Any) -> T:
    if not isinstance(data, dict):
        raise _bad()
    try:
        return parse(data)
    except _BAD_SHAPE:
        raise _bad() from None


def _many[T](parse: Callable[[Any], T], data: Any) -> list[T]:
    if not isinstance(data, list):
        raise _bad()
    return [_one(parse, item) for item in data]
