"""Agent endpoints — controlled tool-based agents."""

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import AuthDep
from app.database.session import get_db
from app.models.agent import Agent, AgentTask
from app.modules.rag.engine import RAGEngine
from app.modules.search.service import SearchService
from app.schemas.document import SearchRequest

router = APIRouter(prefix="/agents", tags=["agents"])

# Seed agents (created on first access)
DEFAULT_AGENTS = [
    {
        "name": "research",
        "description": "Search local knowledge, collect information, generate research reports.",
        "configuration": {"tools": ["search", "summarize"], "max_iterations": 5},
    },
    {
        "name": "knowledge",
        "description": "Find related notes, suggest organization, identify duplicates.",
        "configuration": {"tools": ["search", "list_notes"], "max_iterations": 5},
    },
    {
        "name": "coding",
        "description": "Read-only coding analysis — explain architecture, analyze errors.",
        "configuration": {"tools": ["search"], "max_iterations": 5, "read_only": True},
    },
    {
        "name": "task",
        "description": "Create and organize tasks, generate daily summaries.",
        "configuration": {"tools": ["search"], "max_iterations": 3},
    },
]


async def ensure_agents(db: AsyncSession) -> list[Agent]:
    result = await db.execute(select(Agent))
    existing = {a.name: a for a in result.scalars().all()}
    for spec in DEFAULT_AGENTS:
        if spec["name"] not in existing:
            agent = Agent(
                name=spec["name"],
                description=spec["description"],
                configuration=spec["configuration"],
            )
            db.add(agent)
            existing[spec["name"]] = agent
    await db.commit()
    return list(existing.values())


@router.get("")
async def list_agents(
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list[dict]:
    agents = await ensure_agents(db)
    return [
        {
            "id": str(a.id),
            "name": a.name,
            "description": a.description,
            "enabled": a.enabled,
            "configuration": a.configuration,
        }
        for a in agents
    ]


@router.post("/{agent_id}/execute")
async def execute_agent(
    agent_id: uuid.UUID,
    payload: dict[str, Any],
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    if not agent.enabled:
        raise HTTPException(status_code=400, detail="Agent disabled")

    task = AgentTask(
        agent_id=agent.id,
        task_type=payload.get("task_type", "general"),
        input=payload,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(task)
    await db.flush()

    try:
        query = payload.get("query") or payload.get("input") or ""
        output: dict[str, Any] = {"agent": agent.name, "query": query}

        if agent.name in ("research", "knowledge", "coding"):
            search = SearchService(db)
            results = await search.search(
                SearchRequest(query=query, top_k=8, mode="hybrid")
            )
            output["search_results"] = [
                {
                    "title": r.title,
                    "path": r.source_path,
                    "snippet": r.snippet[:200],
                    "score": r.score,
                }
                for r in results.results
            ]

            rag = RAGEngine(db)
            answer, sources = await rag.answer(
                query=query,
                mode="research" if agent.name == "research" else "knowledge",
            )
            output["answer"] = answer
            output["sources"] = sources

        elif agent.name == "task":
            output["message"] = (
                f"Task recorded: {query}. "
                "Full task management will persist to memories/tasks category."
            )

        task.status = "completed"
        task.output = output
        task.completed_at = datetime.now(timezone.utc)
        await db.commit()
        return {
            "task_id": str(task.id),
            "status": "completed",
            "output": output,
        }
    except Exception as e:
        task.status = "failed"
        task.error = str(e)
        task.completed_at = datetime.now(timezone.utc)
        await db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks")
async def list_tasks(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> list[dict]:
    stmt = (
        select(AgentTask)
        .order_by(AgentTask.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    tasks = result.scalars().all()
    return [
        {
            "id": str(t.id),
            "agent_id": str(t.agent_id),
            "task_type": t.task_type,
            "status": t.status,
            "error": t.error,
            "started_at": t.started_at.isoformat() if t.started_at else None,
            "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        }
        for t in tasks
    ]


@router.get("/tasks/{task_id}")
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    result = await db.execute(select(AgentTask).where(AgentTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "id": str(task.id),
        "agent_id": str(task.agent_id),
        "task_type": task.task_type,
        "input": task.input,
        "output": task.output,
        "status": task.status,
        "error": task.error,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
    }


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: str = AuthDep,
) -> dict:
    result = await db.execute(select(AgentTask).where(AgentTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status not in ("pending", "running"):
        raise HTTPException(status_code=400, detail="Task not cancellable")
    task.status = "cancelled"
    task.completed_at = datetime.now(timezone.utc)
    await db.commit()
    return {"status": "cancelled"}
