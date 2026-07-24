"""Celery tasks for safe repository acquisition."""

import asyncio
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from repolens_api.acquisition.errors import AcquisitionError
from repolens_api.acquisition.git import GitRepositoryClient
from repolens_api.acquisition.processes import SubprocessRunner
from repolens_api.acquisition.service import RepositoryAcquisitionService
from repolens_api.acquisition.workspace import WorkspaceManager
from repolens_api.analysis_results import (
    ANALYSIS_RESULT_SCHEMA_VERSION,
    AnalysisResultPersistenceError,
    AnalysisResultSerializationError,
    PersistableAnalysisResult,
    ScoredAnalysisOutput,
)
from repolens_api.celery_app import celery_app
from repolens_api.code_structure.errors import SourceStructureError
from repolens_api.code_structure.service import CodeStructureService
from repolens_api.database import create_engine, session_factory
from repolens_api.inventory.content import SafeContentReader
from repolens_api.inventory.errors import InventoryError, RepositoryAnalysisFailed
from repolens_api.inventory.service import InventoryService
from repolens_api.quality_findings.errors import QualityAnalysisError
from repolens_api.quality_findings.service import QualityFindingsService
from repolens_api.repository_urls import InvalidRepositoryUrl, parse_repository_url
from repolens_api.scoring.errors import ScoringError
from repolens_api.scoring.service import RepositoryScoringService
from repolens_api.services import (
    claim_analysis_for_processing,
    fail_claimed_analysis,
    finalize_analysis_with_result,
)
from repolens_api.settings import get_settings

AnalysisWork = Callable[[UUID, str], Awaitable[PersistableAnalysisResult]]
SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


class CeleryTaskRequest(Protocol):
    """Typed subset of Celery request metadata used for redelivery ownership."""

    id: str


class BoundCeleryTask(Protocol):
    """Typed subset of a bound Celery task."""

    request: CeleryTaskRequest


async def _analyze_repository(
    analysis_id: UUID,
    canonical_url: str,
) -> PersistableAnalysisResult:
    """Acquire and inventory one repository before its workspace is removed."""
    settings = get_settings()
    acquisition = RepositoryAcquisitionService(
        workspaces=WorkspaceManager(settings.workspace_root),
        git=GitRepositoryClient(SubprocessRunner()),
        limits=settings.acquisition_limits(),
    )
    inventory_limits = settings.inventory_limits()
    content_reader = SafeContentReader(inventory_limits)
    inventory = InventoryService(inventory_limits, content_reader=content_reader)
    code_structure = CodeStructureService(
        settings.source_structure_limits(),
        content_reader=content_reader,
    )
    quality_findings = QualityFindingsService(
        settings.quality_limits(),
        content_reader=content_reader,
    )
    scoring = RepositoryScoringService(settings.scoring_limits())
    async with acquisition.acquire_workspace(analysis_id, canonical_url) as repository_root:
        inventory_analysis = inventory.analyze_with_files(repository_root)
        structure_result = code_structure.analyze(
            repository_root,
            inventory_analysis.files,
        )
        quality_result = quality_findings.analyze(
            repository_root,
            inventory=inventory_analysis.result,
            files=inventory_analysis.files,
            directories=inventory_analysis.directories,
            manifests=inventory_analysis.manifest_facts,
            structure=structure_result,
        )
        health_score = scoring.score(
            inventory=inventory_analysis.result,
            structure=structure_result,
            quality=quality_result,
        )
        return ScoredAnalysisOutput(
            schema_version=ANALYSIS_RESULT_SCHEMA_VERSION,
            inventory=inventory_analysis.result,
            code_structure=structure_result,
            quality_findings=quality_result,
            health_score=health_score,
        )


async def process_analysis(
    analysis_id: UUID,
    processing_token: str,
    *,
    sessions: SessionFactory = session_factory,
    work: AnalysisWork = _analyze_repository,
) -> None:
    """Claim, analyze, clean, and atomically finalize one analysis."""
    async with sessions() as claim_session:
        claim = await claim_analysis_for_processing(
            claim_session,
            analysis_id,
            processing_token,
        )
    if claim is None:
        return

    try:
        try:
            identity = parse_repository_url(claim.repository.canonical_url)
        except InvalidRepositoryUrl as exc:
            raise AcquisitionError from exc
        if identity.canonical_url != claim.repository.canonical_url:
            raise AcquisitionError
        inventory_result = await work(claim.id, claim.repository.canonical_url)
    except (
        AcquisitionError,
        InventoryError,
        SourceStructureError,
        QualityAnalysisError,
        ScoringError,
    ) as exc:
        await _record_failure(
            sessions,
            analysis_id,
            processing_token,
            error_code=exc.code.value,
            error_message=exc.public_message,
        )
        return
    except Exception:
        failure = RepositoryAnalysisFailed()
        await _record_failure(
            sessions,
            analysis_id,
            processing_token,
            error_code=failure.code.value,
            error_message=failure.public_message,
        )
        return

    settings = get_settings()
    try:
        async with sessions() as finalization_session:
            await finalize_analysis_with_result(
                finalization_session,
                analysis_id,
                processing_token,
                inventory_result,
                schema_version=inventory_result.schema_version,
                max_result_bytes=settings.max_result_bytes,
            )
    except (AnalysisResultSerializationError, AnalysisResultPersistenceError) as exc:
        await _record_failure(
            sessions,
            analysis_id,
            processing_token,
            error_code=exc.code.value,
            error_message=exc.public_message,
        )


async def _record_failure(
    sessions: SessionFactory,
    analysis_id: UUID,
    processing_token: str,
    *,
    error_code: str,
    error_message: str,
) -> None:
    async with sessions() as failure_session:
        await fail_claimed_analysis(
            failure_session,
            analysis_id,
            processing_token,
            error_code=error_code,
            error_message=error_message,
        )


async def _process_with_task_engine(analysis_id: UUID, processing_token: str) -> None:
    """Run a task with an engine owned by its one asyncio event loop."""
    task_engine = create_engine(get_settings().database_url)
    task_sessions = async_sessionmaker(task_engine, expire_on_commit=False)
    try:
        await process_analysis(
            analysis_id,
            processing_token,
            sessions=task_sessions,
        )
    finally:
        await task_engine.dispose()


@celery_app.task(bind=True, name="repolens.process_analysis")  # type: ignore[untyped-decorator]
def process_analysis_task(task: BoundCeleryTask, analysis_id: str) -> None:
    """Celery entry point containing only the analysis identifier payload."""
    processing_token = str(task.request.id)
    asyncio.run(_process_with_task_engine(UUID(analysis_id), processing_token))


def enqueue_analysis(analysis_id: UUID) -> None:
    """Publish one analysis job to Celery."""
    process_analysis_task.delay(str(analysis_id))
