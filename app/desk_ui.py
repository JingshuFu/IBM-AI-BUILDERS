"""URL and HTML helpers for the independent operations desk."""

from html import escape
from urllib.parse import quote, urlencode


def esc(value):
    return escape(str(value) if value is not None else "", quote=True)


def one(params, key, default=""):
    values = params.get(key)
    return values[0] if values else default


def path(ws, page="", **query):
    url = f"/w/{quote(str(ws), safe='')}/{quote(page, safe='')}"
    return url + ("?" + urlencode(query, doseq=True) if query else "")
