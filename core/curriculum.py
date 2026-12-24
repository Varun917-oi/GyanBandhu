"""Versioned curriculum catalog contract; intentionally contains no invented syllabus."""
from dataclasses import dataclass

from core.student_profile import SUPPORTED_CLASS_LEVELS

CATALOG_VERSION = "curriculum-catalog-v1"


@dataclass(frozen=True)
class CurriculumStatus:
    board: str
    academic_session: str
    class_level: str
    catalog_version: str = CATALOG_VERSION
    syllabus_status: str = "not_loaded"
    subjects: tuple[str, ...] = ()
    chapters: tuple[str, ...] = ()
    message: str = "No authoritative syllabus data is bundled for this board and session. Exact chapter alignment is unavailable."

    def to_dict(self):
        return {
            "board": self.board,
            "academic_session": self.academic_session,
            "class_level": self.class_level,
            "catalog_version": self.catalog_version,
            "syllabus_status": self.syllabus_status,
            "subjects": list(self.subjects),
            "chapters": list(self.chapters),
            "message": self.message,
        }


class CurriculumCatalog:
    """Resolve a learner's curriculum selection without asserting unsupported data."""

    def describe(self, board: str = "", academic_session: str = "", class_level: str = "") -> CurriculumStatus:
        return CurriculumStatus(
            board=board.strip(),
            academic_session=academic_session.strip(),
            class_level=class_level.strip(),
        )

    @staticmethod
    def options():
        return {
            "catalog_version": CATALOG_VERSION,
            "class_levels": list(SUPPORTED_CLASS_LEVELS),
            "board_entry": "configurable",
            "academic_session_entry": "configurable",
            "syllabus_data_available": False,
            "message": "Curriculum metadata is not yet loaded from an authoritative board source; no chapter coverage is claimed.",
        }
