"""
CampusAI — Multi-Agent University AI Assistant.

FastAPI application entrypoint. Wires together configuration, logging,
database initialization, the agent registry (which registers tools and
builds each agent's LangGraph workflow), and the API routers.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.registry import agent_registry
from app.api import routes_agents, routes_chat, routes_health, routes_ingestion
from app.config import settings
from app.database import init_db
from app.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CampusAI — Multi-Agent University AI Assistant",
    description=(
        "A production-style, authentication-free POC backend demonstrating six "
        "specialized university AI agents collaborating over shared data, with "
        "real CRUD operations, bulk ingestion, and RAG-powered document search."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    logger.info("Starting %s (env=%s)", settings.app_name, settings.app_env)
    init_db()
    agent_registry.initialize()
    logger.info("CampusAI startup complete. %d agents ready.", len(agent_registry.all_agents()))


app.include_router(routes_health.router)
app.include_router(routes_agents.router)
app.include_router(routes_chat.router)
app.include_router(routes_ingestion.router)


@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "agents_endpoint": "/agents",
    }
