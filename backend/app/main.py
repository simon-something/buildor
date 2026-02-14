import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.llm.client import LLMClient
from app.parts_db.db import PartsDB
from app.pipeline.orchestrator import Orchestrator, PipelineEvent
from app.storage.projects import ProjectStore

logger = logging.getLogger(__name__)

# In-memory stores for active pipeline runs
# project_id -> asyncio.Queue of PipelineEvent
_project_queues: dict[str, asyncio.Queue] = {}
# project_id -> dict of collected stage results
_project_results: dict[str, dict] = {}
# project_id -> original build prompt (needed for refinement)
_project_prompts: dict[str, str] = {}

# Shared resources initialised at startup
_llm_client: LLMClient | None = None
_parts_db: PartsDB | None = None
_project_store: ProjectStore | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise shared resources on startup."""
    global _llm_client, _parts_db, _project_store

    _parts_db = PartsDB(db_path=settings.database_path)
    await _parts_db.initialize()
    await _parts_db.seed()

    _llm_client = LLMClient(
        api_key=settings.openrouter_api_key,
        model=settings.openrouter_model,
        base_url=settings.openrouter_base_url,
    )

    _project_store = ProjectStore(base_path=settings.projects_path)

    yield

    # Cleanup
    if _llm_client:
        await _llm_client.close()


app = FastAPI(title="Buildor", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class BuildRequest(BaseModel):
    prompt: str


class RefineRequest(BaseModel):
    prompt: str


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/build")
async def start_build(req: BuildRequest):
    """Accept a build prompt, start the pipeline in the background, return project_id."""
    project_id = str(uuid.uuid4())
    queue: asyncio.Queue[PipelineEvent | None] = asyncio.Queue()
    _project_queues[project_id] = queue
    _project_results[project_id] = {}
    _project_prompts[project_id] = req.prompt

    asyncio.create_task(_run_pipeline(project_id, req.prompt, queue))
    return {"project_id": project_id}


async def _run_pipeline(
    project_id: str,
    prompt: str,
    queue: asyncio.Queue,
) -> None:
    """Execute the orchestrator and push events onto the project's queue."""
    orchestrator = Orchestrator(_llm_client, _parts_db)
    results: dict[str, dict] = {}

    try:
        async for event in orchestrator.run(prompt, project_id):
            await queue.put(event)
            # Collect completed stage data for storage
            if event.status == "completed" and event.data is not None and event.stage != "complete":
                results[event.stage] = event.data
    except Exception as e:
        logger.exception("Pipeline failed unexpectedly")
        await queue.put(PipelineEvent(stage="pipeline", status="error", error=str(e)))
    finally:
        # Persist results
        _project_results[project_id] = results
        try:
            await _project_store.save_project(project_id, results)
        except Exception:
            logger.exception("Failed to save project %s", project_id)
        # Signal end-of-stream
        await queue.put(None)


@app.get("/api/build/{project_id}/stream")
async def stream_build(project_id: str):
    """SSE endpoint that streams pipeline events for a given project."""
    queue = _project_queues.get(project_id)
    if queue is None:
        raise HTTPException(status_code=404, detail="Project not found")

    async def event_generator():
        while True:
            event = await queue.get()
            if event is None:
                # Stream finished
                break
            event_name = "complete" if event.stage == "complete" else "stage_update"
            payload = {"stage": event.stage, "status": event.status}
            if event.data is not None:
                payload["data"] = event.data
            if event.error is not None:
                payload["error"] = event.error
            yield {"event": event_name, "data": json.dumps(payload)}

    return EventSourceResponse(event_generator())


@app.get("/api/projects/{project_id}/download")
async def download_project(project_id: str):
    """Return a ZIP archive of all project outputs."""
    try:
        zip_bytes = await _project_store.create_zip(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Project not found")
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={project_id}.zip"},
    )


@app.post("/api/projects/{project_id}/refine")
async def refine(project_id: str, req: RefineRequest):
    """Accept a refinement prompt, re-run the pipeline with updated constraints."""
    original_prompt = _project_prompts.get(project_id)
    if original_prompt is None:
        raise HTTPException(status_code=404, detail="Project not found")

    queue: asyncio.Queue[PipelineEvent | None] = asyncio.Queue()
    _project_queues[project_id] = queue
    _project_results[project_id] = {}

    asyncio.create_task(
        _run_refine_pipeline(project_id, original_prompt, req.prompt, queue)
    )
    return {"project_id": project_id}


async def _run_refine_pipeline(
    project_id: str,
    original_prompt: str,
    refinement_prompt: str,
    queue: asyncio.Queue,
) -> None:
    """Execute the orchestrator refinement and push events onto the project's queue."""
    orchestrator = Orchestrator(_llm_client, _parts_db)
    results: dict[str, dict] = {}

    try:
        async for event in orchestrator.refine(
            original_prompt, refinement_prompt, project_id
        ):
            await queue.put(event)
            if (
                event.status == "completed"
                and event.data is not None
                and event.stage != "complete"
            ):
                results[event.stage] = event.data
    except Exception as e:
        logger.exception("Refine pipeline failed unexpectedly")
        await queue.put(
            PipelineEvent(stage="pipeline", status="error", error=str(e))
        )
    finally:
        _project_results[project_id] = results
        try:
            await _project_store.save_project(project_id, results)
        except Exception:
            logger.exception("Failed to save refined project %s", project_id)
        await queue.put(None)
