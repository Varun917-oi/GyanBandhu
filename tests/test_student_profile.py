import unittest

from core.curriculum import CATALOG_VERSION, CurriculumCatalog
from core.student_profile import ProfileValidationError, StudentProfile, SUPPORTED_CLASS_LEVELS


class StudentProfileTests(unittest.TestCase):
    def test_profile_round_trip_keeps_shared_student_context(self):
        profile = StudentProfile.from_dict({
            "student_id": "student-1",
            "display_name": "Asha",
            "class_level": "Class 10",
            "board": "CBSE",
            "academic_session": "2025-2026",
            "stream": "Science",
            "subjects": ["Mathematics", "Physics"],
            "preferred_language": "English",
            "learning_preferences": "Worked examples",
            "goals": "Understand algebra",
        })
        restored = StudentProfile.from_dict(profile.to_dict())
        self.assertEqual(restored.student_id, "student-1")
        self.assertEqual(restored.class_level, "Class 10")
        self.assertEqual(restored.subjects, ("Mathematics", "Physics"))
        self.assertEqual(restored.schema_version, 2)

    def test_legacy_onboarding_profile_is_accepted(self):
        profile = StudentProfile.from_dict({"education_level": "Class 8", "goals": "Learn science"})
        self.assertEqual(profile.class_level, "Class 8")
        self.assertEqual(profile.goals, "Learn science")
        self.assertEqual(profile.assessment_history, ())

    def test_rejects_oversized_and_invalid_activity_data(self):
        with self.assertRaises(ProfileValidationError):
            StudentProfile.from_dict({"subjects": ["x"] * 26})
        with self.assertRaises(ProfileValidationError):
            StudentProfile.from_dict({"topic_mastery": [{
                "subject": "Math", "topic": "Fractions", "mastery": 1.5, "updated_at": "today",
            }]})

    def test_class_levels_cover_six_through_twelve(self):
        self.assertEqual(SUPPORTED_CLASS_LEVELS, tuple(f"Class {n}" for n in range(6, 13)))


class CurriculumCatalogTests(unittest.TestCase):
    def test_reports_missing_official_syllabus_without_inventing_chapters(self):
        catalog = CurriculumCatalog()
        result = catalog.describe("CBSE", "session entered by learner", "Class 10").to_dict()
        self.assertEqual(result["catalog_version"], CATALOG_VERSION)
        self.assertEqual(result["syllabus_status"], "not_loaded")
        self.assertEqual(result["chapters"], [])
        self.assertIn("authoritative", result["message"])


if __name__ == "__main__":
    unittest.main()
