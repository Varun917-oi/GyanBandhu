import unittest

from core.response_engine import (
    ResponseProfile,
    build_system_prompt,
    detect_intent,
    detect_subject,
    infer_depth,
    resolve_subject,
)
from core.student_profile import StudentProfile


class ResponseEngineTests(unittest.TestCase):
    def test_detects_subjects_from_question_cues(self):
        cases = {
            "Solve this quadratic equation: x^2 - 5x + 6 = 0": "Mathematics",
            "Explain Newton's laws of motion": "Physics",
            "Balance this chemical reaction": "Chemistry",
            "How does photosynthesis work?": "Biology",
            "What caused the French Revolution?": "History",
            "Write a Python function to sort a list": "Programming",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(detect_subject(question), expected)

    def test_explicit_subject_overrides_auto_detection(self):
        self.assertEqual(resolve_subject("Solve 2 + 2", "Physics"), "Physics")
        self.assertEqual(resolve_subject("Solve 2 + 2", "Auto Detect"), "Mathematics")

    def test_depth_auto_selects_by_question_complexity(self):
        self.assertEqual(infer_depth("What is a cell?"), "Quick")
        self.assertEqual(infer_depth("Explain how cells produce energy."), "Standard")
        self.assertEqual(infer_depth("Compare and contrast cell respiration step by step."), "Detailed")

    def test_detects_intent_without_misclassifying_code_as_writing(self):
        self.assertEqual(detect_intent("Write a Python function to sort a list"), "code generation")
        self.assertEqual(detect_intent("Compare mitosis and meiosis"), "comparison")

    def test_prompt_respects_learning_profile(self):
        prompt = build_system_prompt(
            "Solve the equation",
            ResponseProfile(
                subject="Mathematics", depth="Detailed", marks="5",
                education_level="Class 10", board="CBSE", language="Hindi",
                difficulty="Beginner", exam_mode=True,
                goals="Become a software engineer",
            ),
        )
        self.assertIn("Detected or selected subject: Mathematics", prompt)
        self.assertIn("Response depth: Detailed", prompt)
        self.assertIn("approximately 5 marks", prompt)
        self.assertIn("Class 10", prompt)
        self.assertIn("Become a software engineer", prompt)
        self.assertIn("do not force unrelated answers to fit these goals", prompt)
        self.assertIn("Respond in Hindi", prompt)
        self.assertIn("Do not provide hidden chain-of-thought", prompt)

    def test_socratic_teaching_mode_guides_without_revealing_answer(self):
        prompt = build_system_prompt("Solve this equation", ResponseProfile(teaching_mode="Socratic Teaching"))
        self.assertIn("one focused question or hint at a time", prompt)
        self.assertIn("Teaching mode: Socratic Teaching", prompt)

    def test_prompt_uses_shared_profile_without_claiming_unverified_curriculum(self):
        student = StudentProfile.from_dict({
            "student_id": "local-student-id", "class_level": "Class 9", "board": "CBSE",
            "academic_session": "2025-2026", "stream": "Science",
            "subjects": ["Mathematics", "Biology"],
            "learning_preferences": "Use simple worked examples",
        })
        prompt = build_system_prompt("Explain cells", ResponseProfile(student_profile=student))
        self.assertIn("Class 9", prompt)
        self.assertIn("2025-2026", prompt)
        self.assertIn("Mathematics, Biology", prompt)
        self.assertIn("Do not claim exact syllabus alignment", prompt)
        self.assertNotIn("local-student-id", prompt)


if __name__ == "__main__":
    unittest.main()
