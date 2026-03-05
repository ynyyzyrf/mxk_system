import os
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx

RMS_API_BASE_URL = (os.getenv("RMS_API_BASE_URL") or "").rstrip("/")
RMS_API_KEY = (os.getenv("RMS_API_KEY") or "").strip()
ACCOUNT_API_BASE_URL = (os.getenv("ACCOUNT_API_BASE_URL") or "").rstrip("/")

RMS_ALLOWED_TAG_NAMES: Set[str] = {"4P", "4PB", "4PC", "5M", "6M"}


class IntegrationError(RuntimeError):
    pass


def _normalize_rms_employee(e: Any) -> str:
    if e is None:
        return ""
    if isinstance(e, str):
        return e.strip()
    if isinstance(e, dict):
        for k in (
            "userId",
            "userid",
            "id",
            "employeeId",
            "userName",
            "username",
            "name",
            "displayName",
            "cnName",
            "enName",
        ):
            v = e.get(k)
            if v is None:
                continue
            s = str(v).strip()
            if s:
                return s
    return str(e).strip()


def _normalize_rms_label(l: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(l, dict):
        return None
    name = str(l.get("name") or l.get("labelName") or "").strip()
    if not name:
        return None
    employees_raw = l.get("employees") or l.get("employee") or l.get("employeesList") or []
    employees: List[str] = []
    if isinstance(employees_raw, list):
        for e in employees_raw:
            s = _normalize_rms_employee(e)
            if s:
                employees.append(s)
    return {"name": name, "employees": employees}


def _normalize_rms_groups(payload: Any) -> List[Dict[str, Any]]:
    groups: List[Dict[str, Any]] = []

    def add_group(name: str, labels: List[Dict[str, Any]]) -> None:
        gname = (name or "").strip()
        if not gname or not labels:
            return
        groups.append({"name": gname, "labels": labels})

    if isinstance(payload, list):
        if payload and isinstance(payload[0], dict) and ("labels" in payload[0] or "groupName" in payload[0]):
            for g in payload:
                if not isinstance(g, dict):
                    continue
                gname = str(g.get("name") or g.get("groupName") or "").strip()
                raw_labels = g.get("labels") or []
                labels: List[Dict[str, Any]] = []
                if isinstance(raw_labels, list):
                    for l in raw_labels:
                        nl = _normalize_rms_label(l)
                        if nl is not None:
                            labels.append(nl)
                add_group(gname, labels)
            return groups

        labels: List[Dict[str, Any]] = []
        for l in payload:
            nl = _normalize_rms_label(l)
            if nl is not None:
                labels.append(nl)
        add_group("RMS", labels)
        return groups

    if isinstance(payload, dict):
        for key in ("groups", "items", "data"):
            v = payload.get(key)
            if isinstance(v, list):
                return _normalize_rms_groups(v)
        for key in ("labels", "labelGroups"):
            v = payload.get(key)
            if isinstance(v, list):
                return _normalize_rms_groups(v)

    return groups


def _filter_rms_groups(groups: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for g in groups:
        if not isinstance(g, dict):
            continue
        gname = str(g.get("name") or "").strip()
        raw_labels = g.get("labels") or []
        labels: List[Dict[str, Any]] = []
        if isinstance(raw_labels, list):
            for l in raw_labels:
                if not isinstance(l, dict):
                    continue
                lname = str(l.get("name") or "").strip()
                if not lname or lname not in RMS_ALLOWED_TAG_NAMES:
                    continue
                labels.append(
                    {
                        "name": lname,
                        "employees": list(l.get("employees") or []),
                    }
                )
        if labels:
            out.append({"name": gname or "RMS", "labels": labels})
    if not out:
        out.append({"name": "RMS", "labels": [{"name": n, "employees": []} for n in sorted(RMS_ALLOWED_TAG_NAMES)]})
    return out


async def fetch_rms_label_groups() -> Any:
    if not RMS_API_BASE_URL:
        raise IntegrationError("RMS_API_BASE_URL not configured")
    url = f"{RMS_API_BASE_URL}/api/label-groups"
    headers: Dict[str, str] = {}
    if RMS_API_KEY:
        headers["api-key"] = RMS_API_KEY
        headers["x-api-key"] = RMS_API_KEY
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, headers=headers or None)
        r.raise_for_status()
        payload = r.json()
    groups = _normalize_rms_groups(payload)
    return _filter_rms_groups(groups)


def _extract_account_items_total(payload: Any) -> Tuple[List[Dict[str, Any]], Optional[int]]:
    if isinstance(payload, list):
        return payload, len(payload)
    if not isinstance(payload, dict):
        return [], None
    for key in ("items", "rows", "list", "data"):
        val = payload.get(key)
        if isinstance(val, list):
            total = payload.get("total") or payload.get("Total") or payload.get("count") or payload.get("Count")
            try:
                return val, int(total) if total is not None else None
            except Exception:
                return val, None
    inner = payload.get("data")
    if isinstance(inner, dict):
        for key in ("items", "rows", "list"):
            val = inner.get(key)
            if isinstance(val, list):
                total = inner.get("total") or inner.get("Total") or payload.get("total") or payload.get("Total")
                try:
                    return val, int(total) if total is not None else None
                except Exception:
                    return val, None
    return [], None


async def search_account_users(
    keyword: str, skip: int = 0, limit: int = 100, access_token: Optional[str] = None
) -> Dict[str, Any]:
    if not ACCOUNT_API_BASE_URL:
        raise IntegrationError("ACCOUNT_API_BASE_URL not configured")
    url = f"{ACCOUNT_API_BASE_URL}/web/api/users"
    page_size = max(1, int(limit))
    offset = max(1, int(skip) // page_size + 1)
    params = {"Keyword": keyword, "Offset": offset, "PageSize": page_size}
    headers: Dict[str, str] = {}
    if access_token:
        token = str(access_token).strip()
        if token.lower().startswith("bearer "):
            token = token.split(" ", 1)[1].strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, params=params, headers=headers or None)
        r.raise_for_status()
        payload = r.json()
    items, total = _extract_account_items_total(payload)
    if total is None:
        total = len(items)
    return {"items": items, "total": total}


def pick_best_account_user(keyword: str, items: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not items:
        return None
    kw = (keyword or "").strip()

    def get_str(obj: Dict[str, Any], *keys: str) -> str:
        for k in keys:
            v = obj.get(k)
            if v is not None and str(v).strip():
                return str(v).strip()
        return ""

    exact = []
    for it in items:
        uid = get_str(it, "userId", "UserId", "userid", "id", "ID")
        uname = get_str(it, "userName", "UserName", "username", "name")
        if kw and (uid == kw or uname == kw):
            exact.append(it)
    return exact[0] if exact else items[0]


def normalize_account_user(item: Dict[str, Any]) -> Dict[str, Optional[str]]:
    def get_str(*keys: str) -> Optional[str]:
        for k in keys:
            v = item.get(k)
            if v is None:
                continue
            s = str(v).strip()
            if s:
                return s
        return None

    return {
        "userId": get_str("userId", "UserId", "userid", "id", "ID"),
        "userName": get_str("userName", "UserName", "username", "name"),
        "email": get_str("email", "Email", "mail"),
        "phone": get_str("phone", "Phone", "mobile", "Mobile"),
    }
