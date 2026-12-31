"""Scout's web server. Start it with:  uvicorn scout.server:app --reload

Pages:
    /                  the book's website (always public)
    /book              the free-book form posts here; download links are /book/<token>/pdf or /epub
    /admin/signups.csv the list of readers who asked for the book (needs SCOUT_ADMIN_PASSWORD)
    /admin/readers     everyone who asked for the free book: search, delete, download (needs SCOUT_ADMIN_PASSWORD)
    /admin/recordings  where the owner records the saved questions (needs SCOUT_ADMIN_PASSWORD)
    /admin/research    where the owner sends Archie to research fresh facts, and checks and publishes them
    /admin/login       the owner signs in here, with SCOUT_ADMIN_PASSWORD
    /demo              the Scout page itself (password-protected unless DEMO_MODE is on)
    /examples/<name>   the saved questions' finished reports (always public, never call Claude)
    /privacy           what the live demo stores (always public)
    /robots.txt, /sitemap.xml, /llms.txt   for search engines and AI assistants (see seo.py)
"""
import csv
import hashlib
import hmac
import html
import inspect
import io
import ipaddress
import logging
import re
import secrets
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, quote

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from starlette.middleware.gzip import GZipMiddleware

from . import config, examples, library, seo, sourcing, store
from .graph import run_research

# Refuse to start, with a clear message, if the live demo is missing a safety setting.
config.check_settings()

STATIC = Path(__file__).resolve().parent / "static"
SITE = STATIC / "site"
VISITOR_COOKIE = "scout_visitor"
log = logging.getLogger("scout")


def tidy_demo_data() -> None:
    """Delete demo questions after KEEP_DEMO_DAYS, and visitor fingerprints after their day."""
    store.delete_old_jobs(config.KEEP_DEMO_DAYS)
    store.forget_old_fingerprints()


@asynccontextmanager
async def lifespan(_app):
    if config.DEMO_MODE:
        tidy_demo_data()
        store.fail_unfinished_jobs("Scout restarted before this question finished. Please try again.")
    stop = threading.Event()
    if config.RESEARCH_EVERY_DAYS:   # off unless the owner asks for it: each round costs money
        threading.Thread(target=sourcing.keep_watch, args=(stop,), name="scout-archie-watch", daemon=True).start()
    yield
    stop.set()


app = FastAPI(title="Scout", lifespan=lifespan)
basic = HTTPBasic(auto_error=False)


@app.middleware("http")
async def site_rules(request: Request, call_next):
    """Send www.buildingscout.info to buildingscout.info, so everyone uses one address
    (and one set of cookies), and keep private pages out of search results."""
    host = request.headers.get("host", "")
    if host.lower().startswith("www."):
        target = f"https://{host[4:]}{request.url.path}" + (f"?{request.url.query}" if request.url.query else "")
        return RedirectResponse(target, status_code=301)
    response = await call_next(request)
    if request.url.path.startswith(seo.PRIVATE_PATHS):
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


class AnswerHeadRequests:
    """Answer HEAD requests ("does this page exist, and what is it?") like GET, without the page itself.
    Search engines, link checkers and preview tools send them; FastAPI alone would refuse them.
    Private pages are left alone, so checking a download link never counts as a download."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "HEAD" or scope["path"].startswith(seo.PRIVATE_PATHS):
            return await self.inner(scope, receive, send)

        async def send_headers_only(message):
            if message["type"] == "http.response.body":
                if message.get("more_body", False):
                    return  # skip the page's content...
                message = {"type": "http.response.body", "body": b"", "more_body": False}  # ...and end cleanly
            await send(message)

        await self.inner({**scope, "method": "GET"}, receive, send_headers_only)


def compression_settings() -> dict:
    """Pages, styles and scripts are squeezed on the way out (the Agent Library's robots shrink to
    about a quarter). Zips, pictures and fonts are already squeezed, so Starlette sends them as they
    are, and so are the free book's PDF and EPUB. (Older Starlette versions can't skip types: they
    then squeeze those too, which does no harm.)"""
    settings = {"minimum_size": 1000, "compresslevel": 6}
    skip = inspect.signature(GZipMiddleware.__init__).parameters.get("exclude_content_types")
    if skip is not None:
        settings["exclude_content_types"] = (*skip.default, "application/pdf", "application/epub+zip")
    return settings


app.add_middleware(AnswerHeadRequests)
# Added last, so it's the outermost layer: a HEAD answer has no page to squeeze, so it keeps the page's
# plain headers, including its length.
app.add_middleware(GZipMiddleware, **compression_settings())


def require_password(credentials: HTTPBasicCredentials | None = Depends(basic)):
    """If SCOUT_PASSWORD is set, ask the browser for it (username: scout).

    The live demo (DEMO_MODE) is public, so it never asks.
    """
    if config.DEMO_MODE or not config.PASSWORD:
        return
    ok = credentials is not None and secrets.compare_digest(
        credentials.username.encode() + b":" + credentials.password.encode(),
        b"scout:" + config.PASSWORD.encode(),
    )
    if not ok:
        raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Basic"})


class Question(BaseModel):
    question: str = Field(max_length=5000)  # refuse absurdly long requests before doing anything


# ------------------------------------------------------------ live demo helpers
class RunSlots:
    """Counts how many demo questions are running, so only MAX_CONCURRENT run at once."""

    def __init__(self):
        self.running = 0
        self._lock = threading.Lock()

    def try_take(self) -> bool:
        with self._lock:
            if self.running >= config.MAX_CONCURRENT:
                return False
            self.running += 1
            return True

    def give_back(self) -> None:
        with self._lock:
            self.running = max(0, self.running - 1)


slots = RunSlots()


def visitor_ip(request: Request) -> str:
    """The visitor's internet address.

    On Railway every request arrives through Railway's own proxy, which passes
    the visitor's real address in the X-Real-IP header. Only the live demo
    trusts that header; anywhere else it could be faked.
    """
    if config.DEMO_MODE:
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            return real_ip
    return request.client.host if request.client else "unknown"


def visitor_network(ip: str) -> str:
    """The part of an address that identifies one household or phone.

    A home on IPv6 gets a whole block of addresses (a /64) and can hop between
    them, so the whole block counts as one visitor.
    """
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if address.version == 6:
        if address.ipv4_mapped is not None:  # an IPv4 address written the IPv6 way
            return str(address.ipv4_mapped)
        return str(ipaddress.ip_network(f"{address}/64", strict=False))
    return str(address)


def ip_fingerprint(ip: str, day: str) -> str:
    """A one-way code made from the address, today's date and a secret salt.

    It can tell whether two questions came from the same address on the same
    day. Only someone with the salt could work out which address made it, and
    because the date is mixed in, one day's codes can't be matched with the
    next day's. Fingerprints are wiped once their day is over, and the address
    itself is never stored or logged.
    """
    return hmac.new(config.IP_SALT.encode(), f"{ip}|{day}".encode(), hashlib.sha256).hexdigest()


def cookie_visitor_id(request: Request) -> str | None:
    """The visitor's ID from their cookie, if they have a valid one."""
    vid = request.cookies.get(VISITOR_COOKIE, "")
    return vid if re.fullmatch(r"[A-Za-z0-9_-]{16,64}", vid) else None


def visitor_id(request: Request, response: Response) -> str:
    """A random ID kept in a cookie, so each visitor sees only their own questions."""
    vid = cookie_visitor_id(request) or secrets.token_urlsafe(18)
    https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        VISITOR_COOKIE, vid, max_age=config.KEEP_DEMO_DAYS * 86400,
        httponly=True, samesite="lax", secure=https, path="/",
    )
    return vid


def max_question_chars() -> int:
    return config.DEMO_QUESTION_MAX_CHARS if config.DEMO_MODE else config.QUESTION_MAX_CHARS


REFUSALS = {
    "visitor": (429, "You've used your {n} questions for today. Come back tomorrow, or have a look at the example reports."),
    "daily": (429, "The demo has answered all the questions it can afford today. It resets overnight. "
                   "Meanwhile, you can watch Scout answer one of the saved questions, free."),
    "busy": (503, "Scout is busy with someone else's question. Please try again in a minute."),
    "budget": (429, "The demo has used up this month's research budget, so it's resting until the 1st. "
                    "Meanwhile, you can watch Scout answer one of the saved questions, free."),
    "saved_only": (403, "The demo shows saved questions only. Pick one above to watch Scout at work."),
}
NO_COOKIE = ("Scout needs a cookie to show you your report. Please allow cookies for this site, "
             "reload the page and try again.")


def refusal(reason: str) -> HTTPException:
    if not config.DEMO_MODE:  # your own copy keeps its original wording
        return HTTPException(429, "Scout has reached today's question limit. Try again tomorrow.")
    status, message = REFUSALS[reason]
    headers = {"Retry-After": "60"} if reason == "busy" else None
    return HTTPException(status, message.format(n=config.PER_VISITOR_LIMIT), headers=headers)


def public(job: dict) -> dict:
    """A job as the page sees it, without the private columns."""
    return {k: v for k, v in job.items() if k not in ("visitor_id", "ip_hash")}


# -------------------------------------------------------------------- the work
def run_job(job_id: str, question: str, holds_slot: bool = False) -> None:
    time_limit = config.RUN_TIME_LIMIT_SECONDS if config.DEMO_MODE else None
    try:
        state = run_research(
            question, on_progress=lambda msg: store.add_progress(job_id, msg), time_limit=time_limit
        )
        store.finish_job(job_id, state["report"])
    except TimeoutError:
        store.fail_job(job_id, "Scout ran out of time on this question, so it stopped to keep costs down. "
                               "A narrower question usually works better.")
    except Exception as exc:  # show the error on the page rather than failing silently
        log.exception("Research job %s failed", job_id)
        if config.DEMO_MODE:  # strangers don't need to see the details of an API error
            store.fail_job(job_id, "Something went wrong while Scout was researching this. Please try again later.")
        else:
            store.fail_job(job_id, f"{type(exc).__name__}: {exc}")
    finally:
        if holds_slot:
            slots.give_back()


# ----------------------------------------------------------------------- pages
@app.get("/health")
def health():
    return {"ok": True}


@app.get("/")
def home():
    page = (SITE / "index.html").read_text(encoding="utf-8")
    page = page.replace("{{FAQ_HTML}}", seo.faq_html()).replace("{{JSON_LD}}", seo.home_json_ld())
    robots, buttons, count = library_teaser()
    return HTMLResponse(page.replace("{{AGENT_ROBOTS}}", robots).replace("{{AGENT_BUTTONS}}", buttons)
                            .replace("{{AGENT_COUNT}}", count))


def library_teaser() -> tuple[str, str, str]:
    """The home page's "Meet the Agent Library": its robots, a button for each section and the
    number of agents. A mistake in scout/library/agents.json (a missing comma, say) only breaks the
    library's own pages: the home page still works, counting the robots' files instead, with no
    robots and one button to the library."""
    try:
        return library.teaser()
    except Exception:
        log.exception("Couldn't read the Agent Library for the home page; check scout/library/agents.json")
        return ("", '<a class="btn btn-clay" href="/agents">Browse the agents</a>',
                str(len(list((library.LIBRARY / "robots").glob("*.svg")))))


# Search engines' "prove you own this site" files, such as Google Search Console's
# google<code>.html. Put the file Google gives you in scout/static/site/ and it's served here.
VERIFY_FILE = re.compile(r"google[0-9a-f]{8,32}\.html")


@app.get("/{name}.html")
def site_verification(name: str):
    filename = f"{name}.html"
    if not VERIFY_FILE.fullmatch(filename) or not (SITE / filename).is_file():
        return FileResponse(STATIC / "not_found.html", status_code=404)
    return FileResponse(SITE / filename, media_type="text/html; charset=utf-8")


GTM_ID = re.compile(r"GTM-[A-Z0-9]{4,12}")


@app.get("/site-consent.js")
def site_consent():
    """The cookie banner and, once a visitor accepts, Google Tag Manager (see static/site/consent.js)."""
    gtm_id = config.GTM_ID if GTM_ID.fullmatch(config.GTM_ID) else ""  # anything odd switches it off
    script = (SITE / "consent.js").read_text(encoding="utf-8").replace("{{GTM_ID}}", gtm_id)
    return Response(script, media_type="text/javascript; charset=utf-8", headers={"Cache-Control": "no-cache"})


@app.get("/robots.txt")
def robots():
    return Response(seo.robots_txt(), media_type="text/plain; charset=utf-8")


@app.get("/sitemap.xml")
def sitemap():
    return Response(seo.sitemap_xml(), media_type="application/xml")


@app.get("/sitemap-agents.xml")
def agents_sitemap():
    return Response(seo.agents_sitemap_xml(), media_type="application/xml")


@app.get("/llms.txt")
def llms():
    return Response(seo.llms_txt(), media_type="text/plain; charset=utf-8")


# The website's pictures. "no-cache" makes browsers check for a newer copy each time (a quick
# "has it changed?" question), so a new cover or photo shows up straight away.
SITE_IMAGES = {"book-cover.jpg": "book-cover.jpg", "cover.jpg": "book-cover.jpg",  # old address, same cover
               "og-image.jpg": "og-image.jpg", "author.jpg": "author.jpg"}


@app.get("/{name}.jpg")
def site_image(name: str):
    filename = SITE_IMAGES.get(f"{name}.jpg")
    if filename is None:
        return FileResponse(STATIC / "not_found.html", status_code=404)
    return FileResponse(SITE / filename, headers={"Cache-Control": "no-cache"})


@app.get("/demo", dependencies=[Depends(require_password)])
def demo(request: Request):
    page = FileResponse(STATIC / "index.html")
    if config.DEMO_MODE and config.LIVE_QUESTIONS:  # the cookie is only needed to show visitors their own questions
        visitor_id(request, page)
    return page


@app.get("/examples/{name}")
def example_page(name: str):
    if name not in examples.EXAMPLES:
        return FileResponse(STATIC / "not_found.html", status_code=404)
    saved = examples.load(name)
    if saved is None:
        return FileResponse(STATIC / "coming_soon.html")
    # The report is written into the page here, so search engines and AI assistants that don't run
    # JavaScript can read it. The page's script then shows it fully formatted.
    question = saved.get("question") or examples.EXAMPLES[name]
    page = (STATIC / "example.html").read_text(encoding="utf-8")
    for key, value in {
        "TITLE": html.escape(f"{question} · Example report by Scout"),
        "DESCRIPTION": html.escape(seo.plain_summary(saved.get("report", "")) or question),
        "CANONICAL": html.escape(f"{seo.site()}/examples/{name}"),
        "QUESTION": html.escape(question),
        "REPORT": seo.report_html(saved.get("report", "")),
        "JSON_LD": seo.report_json_ld(name, saved),
    }.items():
        page = page.replace("{{" + key + "}}", value)
    return HTMLResponse(page)


@app.get("/privacy")
def privacy():
    return FileResponse(STATIC / "privacy.html")


# ------------------------------------------------------------ the Agent Library
# Free, ready-made agents to download (see scout/library.py and docs/agent-library.md). The pages
# are built from scout/library/agents.json on every visit, and "no-cache" makes browsers check for
# a newer copy each time, so an edited agent shows up at once. The fixed addresses come before
# /agents/{slug}, so a file such as /agents/library.css is never taken for an agent's name.
NO_CACHE = {"Cache-Control": "no-cache"}


@app.get("/agents")
def agent_library():
    return HTMLResponse(library.library_page(), headers=NO_CACHE)


@app.get("/agents/library.css")
def agent_library_styles():
    return FileResponse(library.PAGES / "library.css", media_type="text/css; charset=utf-8", headers=NO_CACHE)


@app.get("/agents/robots.css")
def agent_robot_styles():
    return FileResponse(library.LIBRARY / "robots.css", media_type="text/css; charset=utf-8", headers=NO_CACHE)


@app.get("/agents/library.js")
def agent_library_script():
    return FileResponse(library.PAGES / "library.js", media_type="text/javascript; charset=utf-8", headers=NO_CACHE)


def no_such_agent() -> FileResponse:
    return FileResponse(STATIC / "not_found.html", status_code=404)


def zip_download(content: bytes, filename: str) -> Response:
    return Response(content, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"', **NO_CACHE})


@app.get("/agents/download-all")
def download_every_agent():
    return zip_download(library.library_zip(), "agent-library.zip")


@app.get("/agents/download/{section}")
def download_a_section(section: str):
    """/agents/download/life and /agents/download/work: one section's agents in one zip."""
    found = library.section_zip(section)   # None for anything that isn't exactly a section's id
    return no_such_agent() if found is None else zip_download(*found)


@app.get("/agents/{slug}")
def one_agent(slug: str):
    page = library.agent_page(slug)  # None for anything that isn't exactly an agent's name
    return no_such_agent() if page is None else HTMLResponse(page, headers=NO_CACHE)


@app.get("/agents/{slug}/download")
def download_agent(slug: str):
    agent = library.Catalogue().find(slug)
    return no_such_agent() if agent is None else zip_download(library.agent_zip(agent), f"{agent['slug']}.zip")


@app.get("/agents/{slug}/SKILL.md")
def agent_instructions(slug: str):
    """The agent's instructions, to read in the browser."""
    agent = library.Catalogue().find(slug)
    if agent is None:
        return no_such_agent()
    return FileResponse(library.instructions(agent), media_type="text/plain; charset=utf-8", headers=NO_CACHE)


@app.get("/agents/{rest:path}")
def anything_else_in_the_library(rest: str):
    """/agents/ and /agents/<agent>/ (with a slash at the end, as some apps add) go to the page, like
    /demo/ does. Any other address under /agents, such as /agents/../x or /agents/a/b, gets the
    friendly 404 page."""
    page = rest.removesuffix("/")
    if rest.endswith("/") or rest == "":
        if page == "":
            return RedirectResponse("/agents", status_code=301)
        if "/" not in page and library.Catalogue().find(page):
            return RedirectResponse(f"/agents/{page}", status_code=301)
    return no_such_agent()


# --------------------------------------------------------------- the free book
FONT_FILE = re.compile(r"outfit-latin-(400|500|700|800)-normal\.woff2")
EDITIONS = {"pdf": ("Building-Scout.pdf", "application/pdf"), "epub": ("Building-Scout.epub", "application/epub+zip")}
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
LONGEST_FORM = 10_000  # bytes; the real form is a few hundred


def fill_page(template: str, status_code: int = 200, **values: str) -> HTMLResponse:
    """A page from scout/static with its {{PLACEHOLDERS}} filled in. Values are escaped, so a
    name typed into the form shows as text and can never add anything to the page."""
    text = (STATIC / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", html.escape(value))
    return HTMLResponse(text, status_code=status_code)


def book_problem(title: str, message: str, status_code: int) -> HTMLResponse:
    return fill_page("book_problem.html", status_code, TITLE=title, MESSAGE=message)


def spreadsheet_safe(value: str) -> str:
    """Stop a 'name' like =HYPERLINK(...) from running as a formula when the list is opened in Excel."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


@app.get("/fonts/{name}")
def font(name: str):
    if not FONT_FILE.fullmatch(name):
        raise HTTPException(404, "No such font.")
    return FileResponse(STATIC / "fonts" / name, media_type="font/woff2",
                        headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/book")
def book_form():
    return RedirectResponse("/#free", status_code=303)


@app.post("/book")
async def ask_for_book(request: Request):
    if int(request.headers.get("content-length") or 0) > LONGEST_FORM:
        return book_problem("That was more than the form expects", "Please go back and try again.", 413)
    body = await request.body()
    if len(body) > LONGEST_FORM:
        return book_problem("That was more than the form expects", "Please go back and try again.", 413)
    form = {key: values[0] for key, values in parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True).items()}
    first_name = " ".join(form.get("first_name", "").split())
    surname = " ".join(form.get("surname", "").split())
    email = form.get("email", "").strip()

    if form.get("website"):  # a hidden box people never see; only robots fill it in
        return book_problem("Something went wrong", "Please go back and try again.", 400)
    if not (1 <= len(first_name) <= 60 and 1 <= len(surname) <= 60):
        return book_problem("Please add your name", "The book needs your first name and surname. Go back and fill them in.", 400)
    if len(email) > 254 or not EMAIL.fullmatch(email):
        return book_problem("Please check your email address",
                            f"\u201c{email}\u201d doesn't look like an email address. Go back and check it.", 400)

    token = store.save_signup(first_name, surname, email, email_ok=form.get("email_ok") == "yes")
    return fill_page("book_ready.html", FIRST_NAME=first_name,
                     PDF_URL=f"/book/{token}/pdf", EPUB_URL=f"/book/{token}/epub")


@app.get("/book/{token}/{edition}")
def download_book(token: str, edition: str):
    signup = store.find_signup(token) if edition in EDITIONS else None
    if signup is None:
        return book_problem("This download link doesn't work",
                            "It may have been replaced by a newer one. Fill in the form again for a fresh link.", 404)
    made = datetime.fromisoformat(signup["token_created_at"])
    if store.utcnow() - made > timedelta(days=config.BOOK_LINK_DAYS):
        return book_problem("This download link has expired",
                            f"Links work for {config.BOOK_LINK_DAYS} days. Fill in the form again for a new one.", 410)
    filename, media_type = EDITIONS[edition]
    path = config.BOOK_DIR / filename
    if not path.exists():
        return book_problem("The book isn't quite ready", "Please try again a little later.", 503)
    store.count_download(token)
    return FileResponse(path, media_type=media_type, filename=filename, headers={"Cache-Control": "private, no-store"})


# ------------------------------------------------------- the owner's sign-in
# The owner signs in on a normal web page with SCOUT_ADMIN_PASSWORD and gets a cookie that lasts
# ADMIN_SIGN_IN_HOURS. (The browser's own pop-up sign-in box doesn't appear in many phone and
# in-app browsers.) Programs can still send the username admin and the password with each request.
ADMIN_COOKIE = "scout_admin"
ADMIN_SIGN_IN_HOURS = 12
ADMIN_PAGES = ("/admin/readers", "/admin/recordings", "/admin/research", "/admin/spend", "/admin/signups.csv")
WRONG_PASSWORD_LIMIT = 10    # this many wrong passwords...
WRONG_PASSWORD_MINUTES = 15  # ...within this many minutes pauses signing in, so nobody can guess forever


class SignInNeeded(Exception):
    """Someone opened an owner's page without signing in: send them to the sign-in page."""

    def __init__(self, page: str):
        self.page = page


class WrongPasswords:
    """Remembers when recent wrong admin passwords were tried."""

    def __init__(self):
        self.lock = threading.Lock()
        self.times: list[float] = []

    def _recent(self) -> list[float]:
        cutoff = time.monotonic() - WRONG_PASSWORD_MINUTES * 60
        self.times = [t for t in self.times if t > cutoff]
        return self.times

    def paused(self) -> bool:
        with self.lock:
            return len(self._recent()) >= WRONG_PASSWORD_LIMIT

    def add(self) -> None:
        with self.lock:
            self._recent().append(time.monotonic())


wrong_passwords = WrongPasswords()


def is_admin_password(password: str) -> bool:
    """True for the right password, unless signing in is paused after too many wrong ones."""
    if wrong_passwords.paused():
        return False
    if secrets.compare_digest(password.encode(), config.ADMIN_PASSWORD.encode()):
        return True
    wrong_passwords.add()
    return False


def admin_ticket(expires: int) -> str:
    """The signed-in cookie: when it runs out, plus a code only the password can make.
    Nobody can forge one, and changing the password signs everyone out."""
    code = hmac.new(config.ADMIN_PASSWORD.encode(), f"signed in until {expires}".encode(), hashlib.sha256).hexdigest()
    return f"{expires}.{code}"


def signed_in(request: Request) -> bool:
    ticket = request.cookies.get(ADMIN_COOKIE, "")
    expires = ticket.partition(".")[0]
    if not (expires.isdigit() and len(expires) < 15 and int(expires) > time.time()):
        return False
    return secrets.compare_digest(ticket.encode(), admin_ticket(int(expires)).encode())


def require_admin(request: Request, credentials: HTTPBasicCredentials | None = Depends(basic)):
    """The owner's pages. Without SCOUT_ADMIN_PASSWORD, they don't exist."""
    if not config.ADMIN_PASSWORD:
        raise HTTPException(404)
    if signed_in(request):
        return
    if credentials is None:
        raise SignInNeeded(request.url.path)
    right = secrets.compare_digest(credentials.username.encode(), b"admin") & is_admin_password(credentials.password)
    if not right:
        raise HTTPException(401, headers={"WWW-Authenticate": 'Basic realm="Building Scout admin"'})


@app.exception_handler(SignInNeeded)
async def go_and_sign_in(_request: Request, exc: SignInNeeded):
    return RedirectResponse(f"/admin/login?next={quote(exc.page, safe='/')}", status_code=303)


def is_https(request: Request) -> bool:
    """Railway's front door handles https and passes the request on, saying so in a header."""
    return request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip() == "https"


def sign_in_page(next_page: str, message: str = "", status_code: int = 200) -> HTMLResponse:
    page = fill_page("admin_login.html", status_code, NEXT=next_page, MESSAGE=message)
    page.headers["Cache-Control"] = "no-store"
    return page


@app.get("/admin")
def admin_home():
    return RedirectResponse("/admin/readers", status_code=303)


@app.get("/admin/login")
def admin_login_page(request: Request, next: str = ""):
    if not config.ADMIN_PASSWORD:
        raise HTTPException(404)
    page = next if next in ADMIN_PAGES else "/admin/readers"  # never send the owner anywhere else
    if signed_in(request):
        return RedirectResponse(page, status_code=303)
    return sign_in_page(page)


@app.post("/admin/login")
async def admin_sign_in(request: Request):
    if not config.ADMIN_PASSWORD:
        raise HTTPException(404)
    body = await request.body()
    if len(body) > LONGEST_FORM:
        raise HTTPException(413, "That form is too large.")
    form = {k: v[0] for k, v in parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True).items()}
    page = form.get("next", "") if form.get("next", "") in ADMIN_PAGES else "/admin/readers"
    if wrong_passwords.paused():
        return sign_in_page(page, f"Too many wrong passwords. Please wait {WRONG_PASSWORD_MINUTES} minutes, then try again.", 429)
    if not is_admin_password(form.get("password", "")):
        return sign_in_page(page, "That password isn't right. It's the SCOUT_ADMIN_PASSWORD you set in Railway, "
                                  "and capital letters matter.", 401)
    response = RedirectResponse(page, status_code=303)
    expires = int(time.time()) + ADMIN_SIGN_IN_HOURS * 3600
    response.set_cookie(ADMIN_COOKIE, admin_ticket(expires), max_age=ADMIN_SIGN_IN_HOURS * 3600, path="/admin",
                        httponly=True, samesite="lax", secure=is_https(request))
    return response


@app.get("/admin/logout")
def admin_sign_out():
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(ADMIN_COOKIE, path="/admin")
    return response


@app.get("/admin/spend", dependencies=[Depends(require_admin)])
def demo_spend():
    """What the live demo has spent on the Claude API this month, against its budget."""
    spent = store.spend_this_month()
    return {"month": store.this_month(), "spent_usd": round(spent, 4),
            "budget_usd": config.MONTHLY_BUDGET_USD,
            "accepting_questions": spent + config.QUESTION_RESERVE_USD <= config.MONTHLY_BUDGET_USD}


@app.get("/admin/signups.csv", dependencies=[Depends(require_admin)])
def signups_csv(only: str = ""):
    """The readers who asked for the book, as a spreadsheet. ?only=email_ok gives just the people
    who are happy to get emails."""
    out = io.StringIO()
    sheet = csv.writer(out)
    sheet.writerow(["First name", "Surname", "Email", "Happy to get emails", "First asked", "Last asked", "Downloads"])
    readers = store.list_signups()
    if only == "email_ok":
        readers = [r for r in readers if r["email_ok"]]
    for row in readers:
        sheet.writerow([spreadsheet_safe(row["first_name"]), spreadsheet_safe(row["surname"]),
                        spreadsheet_safe(row["email"]), "yes" if row["email_ok"] else "no",
                        row["created_at"], row["updated_at"], row["downloads"]])
    name = "building-scout-readers-happy-to-get-emails.csv" if only == "email_ok" else "building-scout-readers.csv"
    return Response(out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})


# ---------------------------------------------------------------- readers
READERS_SHOWN = 500  # the most a page lists at once; search finds the rest


def readers_check() -> str:
    """A code the delete buttons send back, so another website can't press them for you."""
    return hmac.new(config.ADMIN_PASSWORD.encode(), b"delete a reader", hashlib.sha256).hexdigest()


def when(stamp: str) -> str:
    """2026-11-16T07:41:49+00:00 as 16 Nov 2026, 07:41 (UTC)."""
    try:
        return datetime.fromisoformat(stamp).strftime("%-d %b %Y, %H:%M")
    except ValueError:
        return stamp


@app.get("/admin/readers", dependencies=[Depends(require_admin)])
def readers_page(q: str = "", done: str = ""):
    """Everyone who asked for the free book, newest first, with totals and a search box."""
    everyone = store.list_signups()
    week_ago = (store.utcnow() - timedelta(days=7)).isoformat(timespec="seconds")
    totals = {
        "READERS": len(everyone),
        "HAPPY": sum(1 for r in everyone if r["email_ok"]),
        "THIS_WEEK": sum(1 for r in everyone if r["created_at"] >= week_ago),
        "DOWNLOADS": sum(r["downloads"] for r in everyone),
    }
    search = " ".join(q.split())[:100]
    shown = list(reversed(everyone))
    if search:
        words = search.lower().split()
        shown = [r for r in shown
                 if all(w in f'{r["first_name"]} {r["surname"]} {r["email"]}'.lower() for w in words)]
    more = len(shown) - READERS_SHOWN
    rows = []
    for r in shown[:READERS_SHOWN]:
        # Readers typed these themselves, so everything is escaped and only ever shown as text.
        name = html.escape(f'{r["first_name"]} {r["surname"]}')
        email = html.escape(r["email"])
        happy = '<span class="yes">Yes</span>' if r["email_ok"] else "No"
        rows.append(
            "<tr>"
            f'<td data-label="Name">{name}</td>'
            f'<td data-label="Email"><a href="mailto:{email}">{email}</a></td>'
            f'<td data-label="Happy to get emails">{happy}</td>'
            f'<td data-label="First asked">{html.escape(when(r["created_at"]))}</td>'
            f'<td data-label="Last asked">{html.escape(when(r["updated_at"]))}</td>'
            f'<td data-label="Downloads">{r["downloads"]}</td>'
            f'<td><form method="post" action="/admin/readers/delete" class="delete" data-name="{name}">'
            f'<input type="hidden" name="check" value="{readers_check()}">'
            f'<input type="hidden" name="reader" value="{html.escape(r["email_key"])}">'
            f'<button class="small" aria-label="Delete {name}">Delete</button></form></td>'
            "</tr>"
        )
    if not everyone:
        note = "Nobody has asked for the book yet. When someone fills in the form on the website, they'll appear here."
    elif search and not shown:
        note = "Nobody matches that search."
    elif more > 0:
        note = f"Showing the newest {READERS_SHOWN}. Search to find the other {more}, or download the spreadsheet."
    else:
        note = ""
    message = {"deleted": "Deleted. That reader's details and download links are gone.",
               "missing": "That reader had already been deleted."}.get(done, "")
    page = (STATIC / "admin_readers.html").read_text(encoding="utf-8")
    values = {k: f"{v:,}" for k, v in totals.items()}
    values.update({
        "SEARCH": html.escape(search),
        "ROWS": "\n".join(rows),
        "NOTE": html.escape(note),
        "MESSAGE": html.escape(message),
        "TABLE_HIDDEN": "" if rows else "hidden",
    })
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)  # every value above is built from escaped text
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.post("/admin/readers/delete", dependencies=[Depends(require_admin)])
async def delete_reader(request: Request):
    """Delete one reader, for example when they ask to have their details removed."""
    body = await request.body()
    if len(body) > LONGEST_FORM:
        raise HTTPException(413, "That form is too large.")
    form = {k: v[0] for k, v in parse_qs(body.decode("utf-8", "replace")).items()}
    if not secrets.compare_digest(form.get("check", ""), readers_check()):
        raise HTTPException(403, "Please go back to the readers page, reload it and try again.")
    gone = store.delete_signup(form.get("reader", ""))
    return RedirectResponse(f"/admin/readers?done={'deleted' if gone else 'missing'}", status_code=303)


# ---------------------------------------------------------- saved questions
class Recorder:
    """Records the saved questions for real, one at a time, in the background, when the owner asks.

    Only one batch runs at once. A run is skipped if this month's budget can't cover it.
    """

    def __init__(self):
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None
        self.waiting: list[str] = []
        self.now: str | None = None
        self.problems: dict[str, str] = {}  # what went wrong with a question in the latest batch

    def busy(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def start(self, names: list[str]) -> bool:
        with self.lock:
            if self.busy() or not names:
                return False
            self.waiting, self.problems = list(names), {}
            self.thread = threading.Thread(target=self._work, name="scout-recorder", daemon=True)
            self.thread.start()
            return True

    def _work(self) -> None:
        while True:
            with self.lock:
                if not self.waiting:
                    self.now = None
                    return
                name = self.now = self.waiting.pop(0)
            if store.spend_this_month() + config.QUESTION_RESERVE_USD > config.MONTHLY_BUDGET_USD:
                self.problems[name] = "Not recorded: this month's budget is used up."
                continue
            try:
                store.save_recording(name, examples.record(name))
            except TimeoutError:
                self.problems[name] = "Not recorded: Scout ran out of time. Try this one again."
            except Exception as exc:
                log.exception("Recording %s failed", name)
                self.problems[name] = f"Not recorded: something went wrong ({type(exc).__name__}). Try again later."


recorder = Recorder()


def recording_check() -> str:
    """A code the record buttons send back, so another website can't press them for you."""
    return hmac.new(config.ADMIN_PASSWORD.encode(), b"record the saved questions", hashlib.sha256).hexdigest()


def cents(n: int) -> str:
    return f"about {n * examples.CENTS_PER_RUN} US cents"


@app.get("/admin/recordings", dependencies=[Depends(require_admin)])
def recordings_page():
    """The owner's page for recording the saved questions that visitors can replay for free."""
    busy = recorder.busy()
    rows, missing = [], []
    for name, question in examples.EXAMPLES.items():
        saved = examples.load(name)
        if busy and name == recorder.now:
            status = '<span class="tag busy">Recording now…</span>'
        elif busy and name in recorder.waiting:
            status = '<span class="tag">Waiting its turn</span>'
        elif name in recorder.problems:
            status = f'<span class="tag problem">{html.escape(recorder.problems[name])}</span>'
        elif saved:
            made = (saved.get("made_at") or "")[:10]
            took = f", took {saved['took_seconds']:.0f} seconds" if saved.get("took_seconds") else ""
            status = (f'<span class="tag ok">Saved {html.escape(made)}{html.escape(took)}</span> '
                      f'<a href="/demo#saved-{name}">Watch it</a> · <a href="/examples/{name}">Read it</a>')
        else:
            status = '<span class="tag">Not recorded yet</span>'
        if not saved:
            missing.append(name)
        again = "" if busy else (
            f'<form method="post"><input type="hidden" name="check" value="{recording_check()}">'
            f'<button class="small" name="which" value="{name}">{"Record again" if saved else "Record"}</button></form>')
        rows.append(f"<li><p class=\"q\">{html.escape(question)}</p><p>{status}</p>{again}</li>")

    if busy:
        actions = "<p>Recording… each question takes a minute or two. This page refreshes itself.</p>"
    else:
        buttons = []
        if missing:
            buttons.append(f'<button name="which" value="missing">Record the {len(missing)} missing '
                           f'question{"s" if len(missing) != 1 else ""} ({cents(len(missing))})</button>')
        buttons.append(f'<button class="secondary" name="which" value="all">Record all {len(examples.EXAMPLES)} '
                       f'again ({cents(len(examples.EXAMPLES))})</button>')
        actions = (f'<form method="post" class="buttons"><input type="hidden" name="check" value="{recording_check()}">'
                   + "".join(buttons) + "</form>")
    spent = store.spend_this_month()
    page = (STATIC / "admin_recordings.html").read_text(encoding="utf-8")
    for key, value in {
        "REFRESH": '<meta http-equiv="refresh" content="10">' if busy else "",
        "ROWS": "\n".join(rows),
        "ACTIONS": actions,
        "SPEND": f"${spent:.2f} of ${config.MONTHLY_BUDGET_USD:.2f}" if config.DEMO_MODE else "not counted (not the live demo)",
    }.items():
        page = page.replace("{{" + key + "}}", value)  # every value above is built from escaped text
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.post("/admin/recordings", dependencies=[Depends(require_admin)])
async def record_saved_questions(request: Request):
    """Start recording. This spends real money, about 10 cents a question."""
    body = await request.body()
    if len(body) > LONGEST_FORM:
        raise HTTPException(413, "That form is too large.")
    form = {k: v[0] for k, v in parse_qs(body.decode("utf-8", "replace")).items()}
    if not secrets.compare_digest(form.get("check", ""), recording_check()):
        raise HTTPException(403, "Please go back to the recordings page, reload it and press the button again.")
    which = form.get("which", "")
    if which == "all":
        names = list(examples.EXAMPLES)
    elif which == "missing":
        names = [n for n in examples.EXAMPLES if examples.load(n) is None]
    elif which in examples.EXAMPLES:
        names = [which]
    else:
        raise HTTPException(400, "Unknown choice.")
    recorder.start(names)
    return RedirectResponse("/admin/recordings", status_code=303)


# ------------------------------------------------- the Agent Library's research
def research_check() -> str:
    """A code the research buttons send back, so another website can't press them for you."""
    return hmac.new(config.ADMIN_PASSWORD.encode(), b"research for the agents", hashlib.sha256).hexdigest()


def research_form(team: str, buttons: str, inside: str = "", draft_at: str = "") -> str:
    return (f'<form method="post"><input type="hidden" name="check" value="{research_check()}">'
            f'<input type="hidden" name="team" value="{html.escape(team)}">'
            f'<input type="hidden" name="draft_at" value="{html.escape(draft_at)}">{inside}<p class="buttons">{buttons}</p></form>')


def fact_html(fact: dict) -> str:
    """One fact and its link. The words came from the web, so they're escaped and only shown as text."""
    return (f'{html.escape(fact["claim"])} <a href="{html.escape(fact["source_url"])}" target="_blank" '
            f'rel="noopener nofollow">{html.escape(fact["source_title"])}</a>')


@app.get("/admin/research", dependencies=[Depends(require_admin)])
def research_page(done: str = ""):
    """The owner's page for Archie, the background researcher: start him, then check and publish what he found."""
    archie, busy = sourcing.archie, sourcing.archie.busy()
    topics, notes = sourcing.topics(), store.fresh_notes()
    rows = []
    for team, topic in topics.items():
        mine = notes.get(team, {})
        draft, published = mine.get("draft"), mine.get("published")
        if busy and team == archie.now:
            status = '<span class="tag busy">Researching now…</span>'
        elif busy and team in archie.waiting:
            status = '<span class="tag">Waiting its turn</span>'
        elif team in archie.problems:
            status = f'<span class="tag problem">{html.escape(archie.problems[team])}</span>'
        elif draft:
            status = '<span class="tag problem">Ready for you to check</span>'
        elif published:
            status = f'<span class="tag ok">On the website, found {html.escape(library.day(mine["published_at"]))}</span>'
        else:
            status = '<span class="tag">Nothing yet</span>'
        parts = [f'<h2>{html.escape(topic["name"])}</h2><p>{status}</p>']
        if draft:
            facts = "".join(f'<li><input type="checkbox" name="keep" value="{i}" id="{team}-{i}" checked>'
                            f'<label for="{team}-{i}">Keep</label> <span>{fact_html(fact)}</span></li>' for i, fact in enumerate(draft))
            parts.append(research_form(
                team, '<button name="do" value="publish">Publish the ticked facts</button>'
                      '<button class="secondary" name="do" value="discard">Throw these away</button>',
                f'<p>Found {html.escape(when(mine["draft_at"]))} (UTC). Open each link, and untick anything the page doesn\'t back up.</p>'
                f'<ul class="facts">{facts}</ul>', mine["draft_at"]))
        if published:
            parts.append(f'<details><summary>{len(published)} on the website now</summary><ul>'
                         + "".join(f"<li>{fact_html(fact)}</li>" for fact in published) + "</ul>"
                         + research_form(team, '<button class="small" name="do" value="unpublish">Take these off the website</button>')
                         + "</details>")
        if not busy:
            parts.append(research_form(team, f'<button class="small" name="do" value="research">'
                                             f'{"Research again" if draft or published else "Research"}</button>'))
        rows.append(f'<li>{"".join(parts)}</li>')

    # The big button leaves alone any team with a draft waiting, so it never throws away unread work.
    ready = [team for team in topics if not notes.get(team, {}).get("draft")]
    if busy:
        actions = "<p>Archie is researching… each team takes a minute or two. Refresh this page to see how he's doing.</p>"
    elif ready:
        actions = research_form("all", f'<button name="do" value="research">Research {len(ready)} '
                                       f'team{"s" if len(ready) != 1 else ""} (about {len(ready) * sourcing.CENTS_PER_TEAM} US cents)</button>')
    else:
        actions = "<p>Every team has facts waiting for you to check below.</p>"
    days = config.RESEARCH_EVERY_DAYS
    spent = store.spend_this_month()
    page = (STATIC / "admin_research.html").read_text(encoding="utf-8")
    for key, value in {
        "MESSAGE": {"published": "Published. The facts are on the website and in the downloads.",
                    "discarded": "Thrown away.", "unpublished": "Taken off the website.",
                    "changed": "Those facts have changed since you opened the page, so nothing was done. Here's the latest.",
                    "none": "Nothing was ticked, so nothing was published."}.get(done, ""),
        "SCHEDULE": (f"Archie also does a round by himself every {days} day{'s' if days != 1 else ''}, skipping any team with facts "
                     "waiting for you." if days else "Archie only works when you press a button. To have him do a round by himself, set "
                     "SCOUT_RESEARCH_EVERY_DAYS in Railway to a number of days, such as 30."),
        "SPEND": f"${spent:.2f} of ${config.MONTHLY_BUDGET_USD:.2f}" if config.DEMO_MODE else "not counted (not the live demo)",
        "ACTIONS": actions,
        "ROWS": "\n".join(rows),
    }.items():
        page = page.replace("{{" + key + "}}", value)  # every value above is built from escaped text
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.post("/admin/research", dependencies=[Depends(require_admin)])
async def research_buttons(request: Request):
    """Send Archie to research (this spends real money), or publish, throw away or take down what he found."""
    body = await request.body()
    if len(body) > LONGEST_FORM:
        raise HTTPException(413, "That form is too large.")
    fields = parse_qs(body.decode("utf-8", "replace"))
    form = {k: v[0] for k, v in fields.items()}
    if not secrets.compare_digest(form.get("check", "").encode(), research_check().encode()):
        raise HTTPException(403, "Please go back to the research page, reload it and press the button again.")
    team, action, draft_at, topics = form.get("team", ""), form.get("do", ""), form.get("draft_at", ""), sourcing.topics()
    if team not in topics and not (team == "all" and action == "research"):
        raise HTTPException(400, "Unknown team.")
    notes, done = store.fresh_notes(), ""
    if action == "research":
        sourcing.archie.start([team] if team != "all" else [t for t in topics if not notes.get(t, {}).get("draft")])
    elif action == "publish":
        ticked = set(fields.get("keep", []))
        facts = [f for i, f in enumerate(notes.get(team, {}).get("draft") or []) if str(i) in ticked]
        done = "none" if not ticked else "published" if facts and store.publish_notes(team, draft_at, facts) else "changed"
    elif action == "discard":
        done = "discarded" if store.discard_draft_notes(team, draft_at) else "changed"
    elif action == "unpublish":
        store.unpublish_notes(team)
        done = "unpublished"
    else:
        raise HTTPException(400, "Unknown choice.")
    return RedirectResponse("/admin/research" + (f"?done={done}" if done else ""), status_code=303)


# ------------------------------------------------------------------------- API
@app.get("/api/settings")
def settings():
    """What the Scout page needs to know about how this copy is set up."""
    ready = set(examples.recorded())
    return {
        "demo": config.DEMO_MODE,
        "fake": config.FAKE_MODE,
        "live": config.LIVE_QUESTIONS,  # off: visitors can only watch the saved questions
        "max_chars": max_question_chars(),
        "per_visitor": config.PER_VISITOR_LIMIT,
        # "recorded" ones have a saved run the page can replay, which costs nothing
        "examples": [{"name": n, "question": q, "recorded": n in ready} for n, q in examples.EXAMPLES.items()],
    }


@app.get("/api/examples/{name}")
def example_data(name: str):
    data = examples.load(name)
    if data is None:
        raise HTTPException(404, "No such example report.")
    return data


@app.post("/api/research", dependencies=[Depends(require_password)])
def start_research(body: Question, background: BackgroundTasks, request: Request):
    if not config.LIVE_QUESTIONS:  # the demo is replaying saved questions only, so nothing is spent
        raise refusal("saved_only")
    question = body.question.strip()
    longest = max_question_chars()
    if not config.QUESTION_MIN_CHARS <= len(question) <= longest:
        raise HTTPException(400, f"Please write a question between {config.QUESTION_MIN_CHARS} and {longest} characters long.")

    if not config.DEMO_MODE:
        job_id, reason = store.try_create_job(question, config.DAILY_LIMIT)
        if job_id is None:
            raise refusal(reason)
        background.add_task(run_job, job_id, question)
        return {"id": job_id}

    # The page gets its cookie when it loads. Without one, the visitor could never see their
    # report, so refuse before the question counts or costs anything.
    vid = cookie_visitor_id(request)
    if vid is None:
        raise HTTPException(400, NO_COOKIE)
    tidy_demo_data()
    # Stop before the month's budget: keep enough headroom for the question to finish.
    if store.spend_this_month() + config.QUESTION_RESERVE_USD > config.MONTHLY_BUDGET_USD:
        raise refusal("budget")
    got_slot = slots.try_take()
    try:
        job_id, reason = store.try_create_job(
            question,
            config.DAILY_LIMIT,
            visitor_id=vid,
            ip_hash=ip_fingerprint(visitor_network(visitor_ip(request)), store.today()),
            per_visitor_limit=config.PER_VISITOR_LIMIT,
            can_start=got_slot,
        )
    except BaseException:
        if got_slot:
            slots.give_back()
        raise
    if job_id is None:
        if got_slot:
            slots.give_back()
        raise refusal(reason)
    background.add_task(run_job, job_id, question, holds_slot=True)
    return {"id": job_id}


@app.get("/api/research/{job_id}", dependencies=[Depends(require_password)])
def get_research(job_id: str, request: Request):
    job = store.get_job(job_id)
    if job is None or (config.DEMO_MODE and (job["visitor_id"] is None
                                             or job["visitor_id"] != cookie_visitor_id(request))):
        raise HTTPException(404, "No such research job.")
    return public(job)


@app.get("/api/history", dependencies=[Depends(require_password)])
def history(request: Request):
    if config.DEMO_MODE:
        mine = cookie_visitor_id(request)
        return store.list_jobs(visitor_id=mine) if mine else []
    return store.list_jobs()
