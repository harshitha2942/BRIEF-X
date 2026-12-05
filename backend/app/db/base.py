from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class DatabaseRepository(ABC):
    """Abstract repository interface for BRIEFREADY persistence."""

    # --- Users ---
    @abstractmethod
    def create_user(
        self,
        email: str,
        full_name: str,
        password_hash: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    # --- Projects ---
    @abstractmethod
    def create_project(self, user_id: str, title: str, raw_request: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_projects_for_user(
        self, user_id: str, limit: int = 50, offset: int = 0
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def list_project_summary_aggregates(
        self, user_id: str, project_ids: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        pass

    @abstractmethod
    def get_project_for_user(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def update_project(self, project_id: str, user_id: str, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def delete_project(self, project_id: str, user_id: str) -> bool:
        pass

    # --- Documents ---
    @abstractmethod
    def create_document(
        self,
        project_id: str,
        user_id: str,
        filename: str,
        file_type: str,
        file_size_bytes: int,
        extracted_text: str,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_documents_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    # --- Requirements ---
    @abstractmethod
    def replace_requirements_for_project(
        self,
        project_id: str,
        user_id: str,
        requirements: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def list_requirements_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_requirement_for_user(self, requirement_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def update_requirement(
        self,
        requirement_id: str,
        user_id: str,
        fields: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        pass

    # --- Questions ---
    @abstractmethod
    def replace_questions_for_project(
        self,
        project_id: str,
        user_id: str,
        questions: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def list_questions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_question_for_user(self, question_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def update_question(
        self,
        question_id: str,
        user_id: str,
        fields: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        pass

    # --- Decisions ---
    @abstractmethod
    def create_decision(
        self,
        project_id: str,
        user_id: str,
        action: str,
        requirement_id: Optional[str] = None,
        previous_value: Optional[str] = None,
        new_value: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_decisions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    # --- Brief Versions ---
    @abstractmethod
    def create_brief_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        decision_note: Optional[str] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_brief_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_latest_brief_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    # --- Audit Logs ---
    @abstractmethod
    def create_audit_log(
        self,
        user_id: str,
        event_type: str,
        summary: str,
        project_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_audit_logs_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    # --- Project Scopes ---
    @abstractmethod
    def create_scope_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        decision_note: Optional[str] = None,
        approved_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_scope_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_latest_scope_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    # --- Project Proposals ---
    @abstractmethod
    def create_proposal_version(
        self,
        project_id: str,
        user_id: str,
        approval_status: str,
        content: Dict[str, Any],
        scope_version_id: Optional[str] = None,
        decision_note: Optional[str] = None,
        approved_at: Optional[str] = None,
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_proposal_versions_for_project(self, project_id: str, user_id: str) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_latest_proposal_version(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        pass
