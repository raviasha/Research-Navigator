"""Research Navigator · local Phase 1 application, run with a single Uvicorn process."""

import os
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import assurance, decisions, evidence, manuscript, pilot_lab, vader
from .evaluation import release
from .models import access
from .models import gateway as model_gateway
from .models.gateway import MODELS, RATES, Gateway, digest
from .workflow import project, scheduler
from .workflow.graph import check, nodes
from .workflow.store import Conflict, Store, now

load_dotenv(project.ROOT / ".env", override=False)


class Session(BaseModel):
    actor: str


class NewProject(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    private: bool = True


class Fixture(BaseModel):
    rules: list[str] = Field(max_length=3)


class Command(BaseModel):
    revision: int = Field(ge=1)
    action: str = Field(max_length=48)
    payload: dict = Field(default_factory=dict)


class Service:
    def __init__(self, home):
        self.store = Store(home)
        # RN_HOME isolates project versions. A second hosted workspace must not reset
        # the approved budget shared with all preflights and the main application.
        metered = os.getenv("RN_OFFLINE") != "1" and os.getenv("RN_ENABLE_OPENAI") == "1"
        self.gateway = Gateway(project.ROOT / ".local" if metered else home)
        self.rehearsals = decisions.pilot.rehearsals(home / "pilot")
        self.pool = ThreadPoolExecutor(max_workers=4)
        self.lock = threading.RLock()
        self.sessions = {}
        self.offline = os.getenv("RN_OFFLINE") == "1"

    def start(self):
        projects = self.store.context("demo", "Alex") if self.exists() else None
        if projects is None:
            self.store.save(
                dict(
                    project.initial("demo", "AI memory", False),
                    mandatory_review=True,
                    researcher_led=True,
                ),
                "Alex",
                "Created from template",
                create=True,
            )
            return
        for item in projects["projects"]:
            s = self.store.load(item["id"], "Alex")
            dirty = manuscript.recover(s)
            if (
                s.get("mandatory_review")
                and s.get("rounds")
                and s["rounds"][-1]["choice"] == "question"
            ):
                s["rounds"].append(
                    dict(
                        s["rounds"][-1],
                        choice="unanswered",
                        actor="System",
                        reason="Interrupted before a verified answer.",
                    )
                )
                dirty = True
            if s["running"]:
                dirty = True
                s["running"] = False
                if t := s.pop("active", None):
                    t.update(
                        status="failed",
                        error="Interrupted. Reconcile before retry.",
                        finished=now(),
                    )
                    s["attempts"].append(t)
                    if n := nodes(s).get(t["node"]):
                        n["status"] = "failed"
                        s["errors"][n["id"]] = t["error"]
            if stage := s["decisions"].get("running"):
                dirty = True
                s["decisions"] = decisions.complete(
                    s["decisions"], stage, {"status": "failed", "error": "Interrupted"}, stale=True
                )
            if (s.get("benchmark") or {}).get("status") == "running":
                dirty = True
                s["benchmark"].update(
                    status="failed", error="Interrupted. Inspect incomplete runs before restarting."
                )
            if dirty:
                self.store.save(s, "Alex", "System recovered interrupted work")

    def exists(self):
        with self.store.connection() as db:
            return db.execute("SELECT 1 FROM versions WHERE project='demo'").fetchone() is not None

    def view(self, s, actor):
        s = {**s, **self.store.context(s["id"], actor)}
        if s.get("planning"):
            from .workflow import planning
            s["planning_status"]=planning.status(s,self.store,actor)
        if s.get("assisted"):
            from .workflow.assisted import basis

            current = basis(s)
            s["assisted"] = [{**r, "stale": r["basis"] != current} for r in s["assisted"]]
        if s.get("iterative"):
            from .models.gateway import digest
            from .workflow import rounds

            s.pop("review_bases", None)
            s["review_queue"] = {
                k: {
                    "version": digest(s["results"][k]),
                    "questions": sum(
                        r["choice"] == "question" and r["node"] == k for r in s["rounds"]
                    ),
                    "question": rounds.QUESTIONS[project.nodes(s)[k]["kind"]],
                }
                for k in rounds.pending(s)
            }
        from .workflow.completeness import inventory

        s["coverage"] = {
            k: inventory(s, k) for k in project.ids(s, "synthesis") if k in s["results"]
        }
        s["checks"] = release.current_checks(s)
        s["lab"] = pilot_lab.view(s)
        if s.get("manuscript"):
            from copy import deepcopy

            s["manuscript"] = deepcopy(s["manuscript"])
            manuscript.refresh(s)
        if s.get("discovery"):
            from . import discovery

            s["discovery_analysis"] = discovery.analysis(s)
            s["discovery"] = {**s["discovery"], "prompt": discovery.prompt(s)}
        if s.get("benchmark"):
            from .evaluation.reviews import view

            s["benchmark"] = view(s["benchmark"], actor)
        if project.by_kind(s, "matrix") and project.by_kind(s, "graph"):
            checks = [
                evidence.reconcile(m, g, project.working_sources(s))
                for m in project.by_kind(s, "matrix")
                for g in project.by_kind(s, "graph")
            ]
            s["reconciliation"] = {
                field: list(dict.fromkeys(item for pair in checks for item in pair[field]))
                for field in ("blockers", "warnings")
            }
        from .assurance.catalogue import snapshot

        s["assurance_library"] = snapshot()
        budget = self.gateway.summary()
        return {
            **s,
            "rehearsals": self.rehearsals if s["id"] == "demo" and not s["private"] else [],
            "offline": self.offline,
            "models": MODELS,
            "model_rates": RATES,
            "budget": budget["settled"] + budget["reserved"],
            "budget_summary": budget,
            "example": assurance.example_rules(),
            "hosted": not self.offline and not s["private"] and bool(access.key()),
        }

    def answer_stage(self, pid, actor, snapshot):
        from copy import deepcopy

        from .workflow import dialogue

        s = deepcopy(snapshot)
        receipts = []
        question = s["rounds"][-1]
        route = question.get("assistant", "local")
        options = {"local_model": question["local_model"]} if question.get("local_model") else {}

        def dispatch(task, system, data):
            if route != "local":
                with self.lock:
                    latest = self.store.load(pid, actor)
                    check(
                        not self.offline
                        and not latest["private"]
                        and latest["mode"] == "live"
                        and latest["revision"] == snapshot["revision"]
                        and latest["rounds"][-1:] == [question]
                        and latest["sources"] == snapshot["sources"],
                        "The project changed before the hosted request.",
                    )
            return self.gateway.ask(route, task, system, data, s["private"], receipts, **options)

        dialogue.finish(s, dispatch)
        with self.lock:
            current = self.store.load(pid, actor)
            row = s["rounds"][-1]
            for receipt in receipts:
                receipt.update(
                    node=row["node"],
                    run_id=s["run_id"],
                    version="dialogue.v1",
                    candidate_hash=row["version"],
                )
            row["calls"] = [r["id"] for r in receipts]
            current["receipts"].extend(receipts)
            k = row["node"]
            if (
                current.get("rounds", [])[-1:] == snapshot["rounds"][-1:]
                and digest(current["results"].get(k)) == row["version"]
                and current.get("epochs", {}).get(k, 0) == row["epoch"]
                and current["sources"] == snapshot["sources"]
            ):
                current["rounds"].append(row)
                self.store.save(current, actor, "Evidence response · " + route)
            else:
                current.setdefault("late_dialogue", []).append(row)
                self.store.save(current, actor, "Quarantined late response")

    def mutate(self, pid, actor, c):
        with self.lock:
            s = self.store.load(pid, actor)
            if s["revision"] != c.revision:
                return JSONResponse(
                    {"detail": "A newer revision is available", "current": self.view(s, actor)}, 409
                )
            p = c.payload
            schedule = bench = False
            if c.action == "planning":
                from .workflow import planning

                planning.apply(s,actor,p,self.store,self.gateway)
            elif c.action == "benchmark":
                from .evaluation import reviews, runner

                if p["op"] in ("start", "retry"):
                    s["benchmark"] = runner.freeze(s, actor, p)
                    reviews.freeze(s["benchmark"])
                    bench = True
                else:
                    check((s.get("benchmark") or {}).get("status") == "ready", "No completed batch")
                    s["benchmark"] = reviews.apply(s["benchmark"], p["op"], p, actor)
            elif c.action.startswith("manuscript_"):
                manuscript.handle(s, c.action, p, actor, self)
                from .assurance.catalogue import run as record_rules

                if s.get("manuscript"):
                    record_rules(s, "manuscript", "verify", s["manuscript"], [], actor=actor)
            elif c.action == "vader":
                vader.apply(s, actor, p)
            elif c.action == "pilot_lab":
                pilot_lab.apply(s, actor, p)
            elif c.action == "check":
                release.record(s, p, actor)
            else:
                schedule = project.apply(s, actor, c.action, p, self.store, self.offline)
            pilot = c.action == "decisions" and p.get("op") == "authorise"
            if pilot:
                s["pilot_base"] = digest(s["approvals"])
            self.store.save(
                s,
                actor,
                ("Discovery · " + p["op"] if c.action == "discovery" else c.action)
                + (" · " + str(p["reason"]) if c.action != "benchmark" and p.get("reason") else ""),
            )
            if (
                c.action == "review_round"
                and p.get("choice") == "question"
                and s.get("mandatory_review")
                and p.get("assistant") != "manual"
                and (s["mode"] == "live" or p.get("local_advice") is True)
            ):
                self.pool.submit(self.answer_stage, pid, actor, s)
            if c.action == "manuscript_discover":
                self.pool.submit(manuscript.search_public, self, pid, actor, s)
            if c.action == "manuscript_audit":
                self.pool.submit(manuscript.review, self, pid, actor, s)
            if schedule:
                self.pool.submit(scheduler.run, self, pid, actor)
            if pilot:
                self.pool.submit(scheduler.pilot, self, pid, actor, s["decisions"]["running"])
            if bench:
                self.pool.submit(runner.run, self, pid, actor, s)
            return self.view(s, actor)


def create_app(home):
    service = Service(Path(home))

    @asynccontextmanager
    async def lifespan(app):
        service.start()
        yield
        service.pool.shutdown(wait=True)

    app = FastAPI(title="Research Navigator", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.state.service = service
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        if request.method == "POST" and (
            request.headers.get("sec-fetch-site") == "cross-site"
            or int(request.headers.get("content-length", 0)) > 17_000_000
        ):
            return JSONResponse({"detail": "Request rejected"}, 403)
        res = await call_next(request)
        res.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; connect-src 'self'"
        )
        res.headers["Cache-Control"] = "no-store"
        return res

    @app.exception_handler(PermissionError)
    async def forbidden(req, exc):
        return JSONResponse({"detail": str(exc)}, 403)

    @app.exception_handler(Conflict)
    async def stale(req, exc):
        return JSONResponse({"detail": "Revision conflict. Refresh and compare."}, 409)

    @app.exception_handler(ValidationError)
    async def invalid_schema(req, exc):
        first = exc.errors(include_input=False)[0]
        return JSONResponse({"detail": str(first["loc"]) + " · " + first["msg"]}, 422)

    @app.exception_handler(ValueError)
    async def invalid(req, exc):
        return JSONResponse({"detail": str(exc)[:500]}, 422)

    @app.exception_handler(KeyError)
    @app.exception_handler(IndexError)
    @app.exception_handler(AttributeError)
    @app.exception_handler(TypeError)
    async def missing(req, exc):
        return JSONResponse({"detail": "Incomplete or invalid action fields"}, 422)

    def actor(authorization: str = Header("")):
        who, expires = service.sessions.get(authorization, ("", 0))
        if expires < time.time():
            raise HTTPException(401, "Choose a demo account")
        return who

    member = Depends(actor)

    @app.get("/api/local-models")
    def local_models(user=member):
        return model_gateway.installed()

    @app.post("/api/assurance/fixture")
    def fixture(body: Fixture, user=member):
        from .evaluation.paired import replay

        return replay(body.rules)

    @app.get("/api/health")
    def health():
        return {"status": "ready"}

    @app.post("/api/session")
    def login(body: Session):
        if body.actor not in ("Alex", "Sam"):
            raise HTTPException(403, "Unknown demo account")
        token = secrets.token_urlsafe()
        service.sessions["Bearer " + token] = (body.actor, time.time() + 12 * 3600)
        return {"token": token}

    @app.post("/api/projects")
    def create(body: NewProject, user=member):
        s = project.initial(uuid4().hex, project.text(body.name, "Project", 100), body.private)
        s["mandatory_review"] = True
        s["researcher_led"] = True
        service.store.save(s, user, "Created project", True)
        return service.view(s, user)

    @app.get("/api/projects/{pid}")
    def read(pid: str, user=member):
        return service.view(service.store.load(pid, user), user)

    @app.get("/api/projects/{pid}/history/{revision}")
    def previous(pid: str, revision: int, user=member):
        return service.view(service.store.load(pid, user, revision), user)

    @app.post("/api/projects/{pid}")
    def write(pid: str, body: Command, user=member):
        return service.mutate(pid, user, body)

    @app.get("/api/projects/{pid}/export/{kind}")
    def export(pid: str, kind: str, user=member):
        return release.export(service.store.load(pid, user), kind)

    dist = project.ROOT / "apps/web/dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app(os.environ.get("RN_HOME", project.ROOT / ".local"))
