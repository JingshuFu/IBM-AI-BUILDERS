"""Run the local repair operations desk on a loopback interface."""

import argparse
import logging
import re
import sqlite3
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from uuid import uuid4

import db
import desk_dashboard
import desk_founder
import desk_jobs
import desk_operations
from desk_ui import esc, one, path

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / ".previews"
ASSETS = {
    "base.css": (SHARED / "base.css", "text/css"),
    "workspace.css": (SHARED / "workspace.css", "text/css"),
    "graphite-field.webp": (SHARED / "graphite-field.webp", "image/webp"),
    "overview.js": (SHARED / "overview.js", "text/javascript"),
    "desk.css": (ROOT / "static/desk.css", "text/css"),
    "desk.js": (ROOT / "static/desk.js", "text/javascript"),
}
MODULES = {page: module for module in (desk_dashboard, desk_founder, desk_jobs, desk_operations)
           for page in module.PAGES}
NAV = {"": "Overview", "founder": "Founder guide", "intake": "Repair intake", "equipment": "Equipment lookup"}
TOOLS = {"calendar": "Technician calendar", "follow-ups": "Team follow-ups", "customers": "Customers & properties",
         "workflows": "Company workflows", "stock": "Stock & suppliers", "daily": "Daily figures",
         "knowledge": "Company knowledge", "agents": "Agent catalog", "import": "Import records"}


def navigation(ws, page, items):
    links = []
    for slug, label in items.items():
        current = ' aria-current="page"' if slug == page else ''
        links.append(f'<a href="{esc(path(ws,slug))}"{current}>{esc(label)}</a>')
    return ''.join(links)


def document(title, body, company=None, page=None):
    ws = company["id"] if company else None
    name = company["name"] if company else "Service operations"
    scope = ("Toronto · Sample workspace" if company["is_sample"] else "Company workspace") if ws else "Local workspace directory"
    nav = (f'<nav class="workspace-nav" aria-label="Workspace">{navigation(ws,page,NAV)}</nav>' if ws else '')
    tools = (f'<details id="maple-workspace-tools"><summary>Workspace tools</summary>'
             f'<div class="desk-directory">{navigation(ws,page,TOOLS)}</div></details>' if ws else '')
    is_home = page == "" and ws
    heading = "" if is_home else f'<h1>{esc(title)}</h1>'
    section = 'id="maple-operations" class="page is-overview"' if is_home else 'class="page desk-content"'
    return f"""<!doctype html><html lang="en" data-theme="dark"><head><meta charset="utf-8">
      <meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark light">
      <title>{esc(title)} · {esc(name)}</title><link rel="icon" href="data:,">
      <script>try{{if(localStorage.getItem("maple-appearance")==="light")document.documentElement.dataset.theme="light"}}catch{{}}</script>
      <link rel="stylesheet" href="/assets/base.css"><link rel="stylesheet" href="/assets/workspace.css">
      <link rel="stylesheet" href="/assets/desk.css"><script src="/assets/overview.js" defer></script>
      <script src="/assets/desk.js" defer></script></head><body><main id="maple-repair-preview">
      <header class="workspace-header workspace-topbar"><a class="mast workspace-wordmark" href="{esc(path(ws) if ws else '/workspaces')}">
      <span class="workspace-mark" aria-hidden="true"></span><span><strong class="brand">{esc(name)}</strong>
      <span class="scope">{esc(scope)}</span></span></a>{nav}<div class="workspace-account">
      <button type="button" id="maple-theme" aria-label="Change theme"></button>
      <a class="desk-switch" href="/workspaces">Workspaces</a></div></header>
      <section {section}>{heading}{body}{tools}</section></main></body></html>"""


def workspace_directory(conn):
    links = []
    for row in conn.execute("SELECT * FROM workspaces ORDER BY is_sample DESC, name, created_at"):
        kind = "Toronto sample" if row["is_sample"] else "Company"
        links.append(f'<a class="entry desk-record" href="{path(row["id"])}"><strong>{esc(row["name"])}</strong>'
                     f'<small>{kind} · {esc(row["id"])}</small></a>')
    return "Workspaces", f"""<div class="cols"><section class="box"><h3>Open a workspace</h3>{''.join(links)}</section>
        <form class="box" method="post" action="/workspaces"><h3>Start a company</h3>
        <label class="field">Company name<input type="text" name="name" maxlength="100" required></label>
        <button class="action">Create workspace</button></form></div>"""


class DeskHandler(BaseHTTPRequestHandler):
    def respond(self, status, data=b"", mime="text/html; charset=utf-8", location=None):
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        if location is not None:
            self.send_header("Location", location)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def read_fields(self):
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            raise ValueError("Submit this action using its workspace form.")
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 2_000_000:
            raise ValueError("The submitted form is empty or exceeds 2 MB.")
        return parse_qs(self.rfile.read(size).decode("utf-8"), keep_blank_values=True, max_num_fields=1500)

    def handle_page(self):
        company = None
        page = None
        host = self.headers.get("Host", "")
        allowed = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        if host not in allowed:
            return self.respond(403, "Open the desk from localhost.", "text/plain")
        post = self.command == "POST"
        if post and (self.headers.get("Sec-Fetch-Site") == "cross-site" or
                     self.headers.get("Origin", "http://" + host) != "http://" + host):
            return self.respond(403, "Open this form from the local desk.", "text/plain")
        try:
            target = urlsplit(self.path)
            route = unquote(target.path)
            if not post and route in ("/", "/repair-workspace.html"):
                return self.respond(303, location=path("COMP-01"))
            if not post and route.startswith("/assets/"):
                file, mime = ASSETS[route.removeprefix("/assets/")]
                return self.respond(200, file.read_bytes(), mime)
            params = self.read_fields() if post else parse_qs(target.query, keep_blank_values=True, max_num_fields=100)
            with closing(db.get_conn(self.server.db_path)) as conn, conn:
                if route == "/workspaces":
                    if post:
                        name = one(params, "name").strip()
                        if not 1 <= len(name) <= 100:
                            raise ValueError("Enter a company name of 1 to 100 characters.")
                        ws = "WS-" + uuid4().hex
                        conn.execute("INSERT INTO workspaces(id,name) VALUES(?,?)", (ws, name))
                        result = path(ws, "founder")
                    else:
                        result = workspace_directory(conn)
                else:
                    match = re.fullmatch(r"/w/([^/]+)/([a-z-]*)/?", route)
                    if not match or match[2] not in MODULES:
                        raise KeyError(route)
                    ws, page = match.groups()
                    company = conn.execute("SELECT * FROM workspaces WHERE id=?", (ws,)).fetchone()
                    if not company:
                        raise KeyError(ws)
                    module = MODULES[page]
                    result = module.submit(conn, ws, page, params) if post else module.show(conn, ws, page, params)
            if isinstance(result, str):
                return self.respond(303, location=result)
            title, fragment = result
            return self.respond(200, document(title, fragment, company, page))
        except KeyError:
            status, detail = 404, "This workspace or page could not be found."
        except (ValueError, sqlite3.IntegrityError) as exc:
            status = 400
            detail = str(exc) if isinstance(exc, ValueError) else "These records conflict with a saved change. Reload and review them."
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            logging.exception("Unable to render workspace request")
            status, detail = 500, "The workspace could not complete this request."
        back = path(company["id"], page or "") if company else "/workspaces"
        body = f'<div class="box"><p>{esc(detail)}</p><a class="outline" href="{esc(back)}">Return to workspace</a></div>'
        return self.respond(status, document(HTTPStatus(status).phrase, body, company))

    do_GET = do_HEAD = do_POST = handle_page


def make_server(port, db_path):
    with closing(db.get_or_init(db_path)) as conn, conn:
        desk_jobs.init_schema(conn)
    server = ThreadingHTTPServer(("127.0.0.1", port), DeskHandler)
    server.db_path = db_path
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8510)
    parser.add_argument("--db", type=Path, default=db.DB_PATH)
    args = parser.parse_args()
    with make_server(args.port, args.db) as server:
        print(f"Operations desk: http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
