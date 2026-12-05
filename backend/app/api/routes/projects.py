from concurrent.futures import ThreadPoolExecutor
from typing import List

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    DocumentOut,
    ExtractDocumentResponse,
    ProjectCreateRequest,
    ProjectOut,
    ProjectSummaryOut,
)
from app.services.text_extraction_service import TextExtractionService

router = APIRouter(prefix="/api/projects", tags=["Projects"])
_text_extractor = TextExtractionService()


@router.post("/extract-document", response_model=ExtractDocumentResponse)
async def extract_document_preview(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
) -> ExtractDocumentResponse:
    content = await file.read()
    extracted = await run_in_threadpool(
        _text_extractor.extract, file.filename or "upload.txt", content
    )
    return ExtractDocumentResponse(
        filename=extracted.filename,
        file_type=extracted.file_type,
        file_size_bytes=extracted.file_size_bytes,
        extracted_text=extracted.extracted_text,
    )


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ProjectOut:
    project = repo.create_project(
        user_id=current_user["id"],
        title=payload.title,
        raw_request=payload.raw_request,
    )
    if payload.document:
        repo.create_document(
            project_id=project["id"],
            user_id=current_user["id"],
            filename=payload.document.filename,
            file_type=payload.document.file_type,
            file_size_bytes=payload.document.file_size_bytes,
            extracted_text=payload.document.extracted_text,
        )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project["id"],
        event_type="PROJECT_CREATED",
        summary=f"Created project '{project['title']}'.",
    )
    return ProjectOut(**project)


@router.post("/{project_id}/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_project_document(
    project_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> DocumentOut:
    project = await run_in_threadpool(repo.get_project_for_user, project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    content = await file.read()
    extracted = await run_in_threadpool(
        _text_extractor.extract, file.filename or "upload.txt", content
    )
    doc = await run_in_threadpool(
        repo.create_document,
        project_id=project_id,
        user_id=current_user["id"],
        filename=extracted.filename,
        file_type=extracted.file_type,
        file_size_bytes=extracted.file_size_bytes,
        extracted_text=extracted.extracted_text,
    )
    await run_in_threadpool(
        repo.create_audit_log,
        user_id=current_user["id"],
        project_id=project_id,
        event_type="DOCUMENT_UPLOADED",
        summary=f"Uploaded document '{extracted.filename}' ({extracted.file_type}).",
    )
    return DocumentOut(**doc)


@router.get("/{project_id}/documents", response_model=List[DocumentOut])
def list_project_documents(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[DocumentOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    docs = repo.list_documents_for_project(project_id, current_user["id"])
    return [DocumentOut(**d) for d in docs]


@router.get("", response_model=List[ProjectSummaryOut])
def list_projects(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[ProjectSummaryOut]:
    projects = repo.list_projects_for_user(current_user["id"], limit=limit, offset=offset)
    if not projects:
        return []

    project_ids = [p["id"] for p in projects]
    aggregates = repo.list_project_summary_aggregates(current_user["id"], project_ids)

    summaries: List[ProjectSummaryOut] = []
    for p in projects:
        stats = aggregates.get(p["id"], {})
        summaries.append(
            ProjectSummaryOut(
                **p,
                requirement_counts=stats.get(
                    "requirement_counts",
                    {"CONFIRMED": 0, "MISSING": 0, "AMBIGUOUS": 0, "CONFLICTING": 0},
                ),
                open_questions_count=stats.get("open_questions_count", 0),
                latest_brief_version=stats.get("latest_brief_version"),
            )
        )
    return summaries


@router.get("/{project_id}", response_model=ProjectSummaryOut)
def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ProjectSummaryOut:
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_proj = pool.submit(repo.get_project_for_user, project_id, current_user["id"])
        f_agg = pool.submit(repo.list_project_summary_aggregates, current_user["id"], [project_id])
        project = f_proj.result()
        if not project:
            raise NotFoundError("Project not found.")
        stats = f_agg.result().get(project_id, {})

    return ProjectSummaryOut(
        **project,
        requirement_counts=stats.get(
            "requirement_counts",
            {"CONFIRMED": 0, "MISSING": 0, "AMBIGUOUS": 0, "CONFLICTING": 0},
        ),
        open_questions_count=stats.get("open_questions_count", 0),
        latest_brief_version=stats.get("latest_brief_version"),
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> None:
    deleted = repo.delete_project(project_id, current_user["id"])
    if not deleted:
        raise NotFoundError("Project not found.")
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=None,
        event_type="PROJECT_DELETED",
        summary=f"Deleted project {project_id}.",
        metadata={"deleted_project_id": project_id},
    )
