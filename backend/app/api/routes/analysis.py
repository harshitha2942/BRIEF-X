from concurrent.futures import ThreadPoolExecutor
import threading
import uuid
from typing import Dict

from fastapi import APIRouter, Depends, Query

from app.core.errors import AIProviderUnavailableError, AIResponseValidationError, NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    AnalysisOut,
    ProjectOut,
    ProjectStatus,
    QuestionOut,
    RequirementOut,
)
from app.services.ai.base import LLMProvider
from app.services.ai.factory import get_llm_provider
from app.services.classification_service import ClassificationService
from app.services.contradiction_detection_service import ContradictionDetectionService
from app.services.question_generation_service import QuestionGenerationService
from app.services.requirement_extraction_service import RequirementExtractionService
from app.services.validation_service import ValidationService

router = APIRouter(prefix="/api/projects", tags=["Analysis"])

_extractor = RequirementExtractionService()
_classifier = ClassificationService()
_contradictions = ContradictionDetectionService()
_question_gen = QuestionGenerationService()
_validator = ValidationService()

_ANALYSIS_LOCKS_GUARD = threading.Lock()
_ANALYSIS_LOCKS: Dict[str, threading.Lock] = {}


def _get_project_lock(project_id: str) -> threading.Lock:
    with _ANALYSIS_LOCKS_GUARD:
        lock = _ANALYSIS_LOCKS.get(project_id)
        if lock is None:
            lock = threading.Lock()
            _ANALYSIS_LOCKS[project_id] = lock
        return lock


@router.post("/{project_id}/analyze", response_model=AnalysisOut)
def analyze_project(
    project_id: str,
    force: bool = Query(default=False),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
    llm: LLMProvider = Depends(get_llm_provider),
) -> AnalysisOut:
    # Per-project lock prevents duplicate concurrent Gemini calls from accidental double-clicks
    with _get_project_lock(project_id):
        project = repo.get_project_for_user(project_id, current_user["id"])
        if not project:
            raise NotFoundError("Project not found.")

        # Reuse valid existing analysis unless force=true or previous analysis failed/draft
        if not force and project.get("status") in (
            ProjectStatus.ANALYZED.value,
            ProjectStatus.NEEDS_CLARIFICATION.value,
            ProjectStatus.VALIDATED.value,
            ProjectStatus.BRIEF_APPROVED.value,
        ):
            existing_reqs = repo.list_requirements_for_project(project_id, current_user["id"])
            if existing_reqs:
                existing_qs = repo.list_questions_for_project(project_id, current_user["id"])
                _, _, validation_res = _validator.validate_project(
                    project, existing_reqs, existing_qs
                )
                return AnalysisOut(
                    project=ProjectOut(**project),
                    requirements=[RequirementOut(**r) for r in existing_reqs],
                    questions=[QuestionOut(**q) for q in existing_qs],
                    validation=validation_res,
                )

        raw_request = project["raw_request"]
        try:
            normalized_text, llm_payload = _extractor.extract_and_classify(llm, raw_request)
        except (AIProviderUnavailableError, AIResponseValidationError) as exc:
            repo.update_project(
                project_id,
                current_user["id"],
                {"status": ProjectStatus.ANALYSIS_FAILED.value, "last_error": exc.message},
            )
            repo.create_audit_log(
                user_id=current_user["id"],
                project_id=project_id,
                event_type="ANALYSIS_FAILED",
                summary=exc.message,
            )
            raise

        prepared_reqs = _classifier.prepare_requirements(
            llm_payload.requirements,
            raw_request=raw_request,
            normalized_request=normalized_text,
        )
        # Pre-assign stable UUIDs so questions and in-memory validation run before single DB write
        for r in prepared_reqs:
            if not r.get("id"):
                r["id"] = str(uuid.uuid4())

        det_conflicts = _contradictions.detect_deterministic_conflicts(raw_request, prepared_reqs)
        code_map = {r["code"]: r for r in prepared_reqs}
        for conflict in det_conflicts:
            ca = code_map.get(conflict["code_a"])
            cb = code_map.get(conflict["code_b"])
            if ca and cb:
                if conflict["code_b"] not in ca["conflict_with"]:
                    ca["conflict_with"].append(conflict["code_b"])
                if conflict["code_a"] not in cb["conflict_with"]:
                    cb["conflict_with"].append(conflict["code_a"])
                if ca["status"] == "CONFIRMED" and cb["status"] == "CONFIRMED":
                    ca["needs_human_review"] = True
                    cb["needs_human_review"] = True
                    if "POTENTIAL_CONFLICT" not in ca["validation_flags"]:
                        ca["validation_flags"].append("POTENTIAL_CONFLICT")
                    if "POTENTIAL_CONFLICT" not in cb["validation_flags"]:
                        cb["validation_flags"].append("POTENTIAL_CONFLICT")

        built_questions = _question_gen.build_questions(llm_payload.questions, prepared_reqs)
        for q in built_questions:
            if not q.get("id"):
                q["id"] = str(uuid.uuid4())

        # Run deterministic validation in memory BEFORE writing once to DB
        in_mem_project = {**project, "normalized_request": normalized_text, "last_error": None}
        validated_reqs, validated_qs, validation_res = _validator.validate_project(
            in_mem_project, prepared_reqs, built_questions
        )

        persisted_reqs = repo.replace_requirements_for_project(
            project_id, current_user["id"], validated_reqs
        )
        persisted_questions = repo.replace_questions_for_project(
            project_id, current_user["id"], validated_qs
        )

        has_open_qs = any(q.get("status") == "OPEN" for q in persisted_questions)
        new_status = (
            ProjectStatus.NEEDS_CLARIFICATION.value if has_open_qs else ProjectStatus.ANALYZED.value
        )
        final_project = repo.update_project(
            project_id,
            current_user["id"],
            {
                "normalized_request": normalized_text,
                "status": new_status,
                "completeness_score": validation_res.completeness.score,
                "completeness_breakdown": validation_res.completeness.model_dump(),
                "last_error": None,
            },
        )
        repo.create_audit_log(
            user_id=current_user["id"],
            project_id=project_id,
            event_type="ANALYSIS_COMPLETED",
            summary=(
                f"Analyzed request via {llm.provider_name}: {len(persisted_reqs)} requirements, "
                f"{len(persisted_questions)} clarification questions, completeness {validation_res.completeness.score}%."
            ),
        )

        return AnalysisOut(
            project=ProjectOut(**final_project),
            requirements=[RequirementOut(**r) for r in persisted_reqs],
            questions=[QuestionOut(**q) for q in persisted_questions],
            validation=validation_res,
        )


@router.get("/{project_id}/analysis", response_model=AnalysisOut)
def get_analysis(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> AnalysisOut:
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_proj = pool.submit(repo.get_project_for_user, project_id, current_user["id"])
        f_reqs = pool.submit(repo.list_requirements_for_project, project_id, current_user["id"])
        f_qs = pool.submit(repo.list_questions_for_project, project_id, current_user["id"])
        project = f_proj.result()
        if not project:
            raise NotFoundError("Project not found.")
        reqs = f_reqs.result()
        questions = f_qs.result()

    _, _, validation_res = _validator.validate_project(project, reqs, questions)
    return AnalysisOut(
        project=ProjectOut(**project),
        requirements=[RequirementOut(**r) for r in reqs],
        questions=[QuestionOut(**q) for q in questions],
        validation=validation_res,
    )
