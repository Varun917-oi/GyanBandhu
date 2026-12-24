"""Versioned shared learner profile and activity evidence model.

Profile input is learner-provided context, not verified academic records. Only
activity recorded by a future assessment module should populate evidence lists.
"""
from dataclasses import asdict, dataclass, field
import uuid
from typing import Any

PROFILE_SCHEMA_VERSION = 2
SUPPORTED_CLASS_LEVELS = tuple(f"Class {level}" for level in range(6, 13))


class ProfileValidationError(ValueError):
    """Raised when a profile exceeds the shared schema or field limits."""


@dataclass(frozen=True)
class AssessmentEvidence:
    subject: str
    topic: str
    assessed_at: str
    score: float
    maximum_score: float


@dataclass(frozen=True)
class TopicMastery:
    subject: str
    topic: str
    mastery: float
    updated_at: str


@dataclass(frozen=True)
class RevisionRequirement:
    subject: str
    topic: str
    due_at: str
    reason: str = ""


@dataclass(frozen=True)
class StudentProfile:
    student_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    display_name: str = ""
    class_level: str = ""
    board: str = ""
    academic_session: str = ""
    stream: str = ""
    subjects: tuple[str, ...] = ()
    preferred_language: str = "Auto"
    learning_preferences: str = ""
    goals: str = ""
    assessment_history: tuple[AssessmentEvidence, ...] = ()
    topic_mastery: tuple[TopicMastery, ...] = ()
    revision_requirements: tuple[RevisionRequirement, ...] = ()
    schema_version: int = PROFILE_SCHEMA_VERSION

    @property
    def education_level(self) -> str:
        """Compatibility alias for the original onboarding field."""
        return self.class_level

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["subjects"] = list(self.subjects)
        for field_name in ("assessment_history", "topic_mastery", "revision_requirements"):
            result[field_name] = [asdict(item) for item in getattr(self, field_name)]
        result["education_level"] = self.class_level
        return result

    @classmethod
    def from_dict(cls, raw: Any) -> "StudentProfile":
        if not isinstance(raw, dict):
            raise ProfileValidationError("Profile must be a JSON object.")

        def string(name: str, limit: int, default: str = "") -> str:
            value = raw.get(name, default)
            if not isinstance(value, str) or len(value) > limit:
                raise ProfileValidationError(f"{name.replace('_', ' ').title()} must be text no longer than {limit} characters.")
            return value.strip()

        student_id = string("student_id", 64, str(uuid.uuid4()))
        if not student_id:
            student_id = str(uuid.uuid4())
        if any(ord(char) < 32 for char in student_id):
            raise ProfileValidationError("Student ID contains invalid characters.")
        class_level = string("class_level", 40, string("education_level", 40))
        board = string("board", 80)
        academic_session = string("academic_session", 20)
        stream = string("stream", 60)
        display_name = string("display_name", 80)
        language = string("preferred_language", 40, "Auto") or "Auto"
        preferences = string("learning_preferences", 500)
        goals = string("goals", 500)

        subjects_raw = raw.get("subjects", [])
        if not isinstance(subjects_raw, list) or len(subjects_raw) > 25:
            raise ProfileValidationError("Subjects must be a list of at most 25 items.")
        subjects = []
        for subject in subjects_raw:
            if not isinstance(subject, str) or not subject.strip() or len(subject) > 80:
                raise ProfileValidationError("Each subject must be non-empty text no longer than 80 characters.")
            clean_subject = subject.strip()
            if clean_subject not in subjects:
                subjects.append(clean_subject)

        assessments = _parse_evidence(raw.get("assessment_history", []), AssessmentEvidence,
                                      ("subject", "topic", "assessed_at", "score", "maximum_score"))
        mastery = _parse_evidence(raw.get("topic_mastery", []), TopicMastery,
                                  ("subject", "topic", "mastery", "updated_at"))
        revisions = _parse_evidence(raw.get("revision_requirements", []), RevisionRequirement,
                                    ("subject", "topic", "due_at", "reason"))
        if len(assessments) > 100 or len(mastery) > 500 or len(revisions) > 250:
            raise ProfileValidationError("Learning activity history exceeds the supported limit.")

        return cls(student_id, display_name, class_level, board, academic_session, stream,
                   tuple(subjects), language, preferences, goals, assessments, mastery,
                   revisions, PROFILE_SCHEMA_VERSION)


def _parse_evidence(items: Any, record_type, fields: tuple[str, ...]):
    if not isinstance(items, list):
        raise ProfileValidationError("Learning activity records must be a list.")
    parsed = []
    for item in items:
        if not isinstance(item, dict):
            raise ProfileValidationError("Each learning activity record must be an object.")
        values = [item.get(name, "") for name in fields]
        if record_type is AssessmentEvidence:
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 for v in values[-2:]):
                raise ProfileValidationError("Assessment scores must be non-negative numbers.")
            if values[-1] <= 0 or values[-2] > values[-1]:
                raise ProfileValidationError("Assessment score must not exceed a positive maximum score.")
            values[-2:] = [float(v) for v in values[-2:]]
        elif record_type is TopicMastery:
            if not isinstance(values[2], (int, float)) or isinstance(values[2], bool) or not 0 <= values[2] <= 1:
                raise ProfileValidationError("Topic mastery must be between 0 and 1.")
            values[2] = float(values[2])
        text_indexes = {
            AssessmentEvidence: (0, 1, 2),
            TopicMastery: (0, 1, 3),
            RevisionRequirement: (0, 1, 2),
        }[record_type]
        for index in text_indexes:
            value = values[index]
            if not isinstance(value, str) or not value.strip() or len(value) > 100:
                raise ProfileValidationError("Learning activity text fields must be non-empty text no longer than 100 characters.")
        if record_type is RevisionRequirement and (not isinstance(values[3], str) or len(values[3]) > 200):
            raise ProfileValidationError("Revision reason must be text no longer than 200 characters.")
        parsed.append(record_type(*values))
    return tuple(parsed)
