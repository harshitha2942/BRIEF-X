from typing import List

from fastapi import APIRouter, Depends

from app.core.errors import NotFoundError, ValidationFailureError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import QuestionAnswerRequest, QuestionOut, QuestionStatus

router = APIRouter(tags=["Clarifications"])


@router.get("/api/projects/{project_id}/questions", response_model=List[QuestionOut])
def list_questions(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[QuestionOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    questions = repo.list_questions_for_project(project_id, current_user["id"])
    return [QuestionOut(**q) for q in questions]


@router.post("/api/questions/{question_id}/answer", response_model=QuestionOut)
def answer_question(
    question_id: str,
    payload: QuestionAnswerRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> QuestionOut:
    existing = repo.get_question_for_user(question_id, current_user["id"])
    if not existing:
        raise NotFoundError("Clarification question not found.")

    if payload.skip:
        updates = {
            "status": QuestionStatus.SKIPPED.value,
            "user_answer": payload.answer.strip() if payload.answer else None,
        }
        action = "QUESTION_SKIPPED"
    else:
        answer_text = (payload.answer or "").strip()
        if not answer_text:
            raise ValidationFailureError("Answer cannot be empty unless skipping the question.")
        updates = {
            "user_answer": answer_text,
            "status": QuestionStatus.ANSWERED.value,
        }
        action = "QUESTION_ANSWERED"

    updated = repo.update_question(question_id, current_user["id"], updates)
    if not updated:
        raise NotFoundError("Clarification question not found.")

    repo.create_decision(
        project_id=existing["project_id"],
        requirement_id=existing.get("requirement_id"),
        user_id=current_user["id"],
        action=action,
        previous_value=existing.get("user_answer") or existing.get("status"),
        new_value=updated.get("user_answer") or updated.get("status"),
        note=existing["question_text"],
    )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=existing["project_id"],
        event_type=action,
        summary=f"{action} for {existing.get('related_requirement_code') or 'project'}.",
    )
    return QuestionOut(**updated)
