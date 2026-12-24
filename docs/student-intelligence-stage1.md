# Student intelligence foundation — Stage 1

## Existing architecture inspected

- The browser tutor is a static `index.html` / `static/app.js` client with account-keyed `localStorage` for profiles and chat history.
- `web_server.py` verifies Google ID tokens, validates chat payloads, and passes a `ResponseProfile` to `core/response_engine.py`. It does not persist browser profile data.
- The Windows desktop app uses PySide6, QSettings for profile preferences, and the existing SQLite conversation manager.
- The current response engine already supports subject, depth, board, learner level, language, difficulty, and goals; current curriculum alignment is explicitly not verified.

## Stage 1 changes

1. `core/student_profile.py` defines a versioned, validated `StudentProfile` shared by browser requests and desktop response context. It preserves the existing `education_level` alias and includes display name, class, board, session, stream, learner-selected subjects, preferred language, preferences, goals, and empty-by-default activity evidence collections.
2. `core/curriculum.py` defines the versioned curriculum catalog interface. It supports Classes 6–12 as selectable levels and configurable boards/sessions, but returns `not_loaded` and no chapters because this repository does not contain authoritative board/session syllabi.
3. Browser onboarding and editing retain the existing account-keyed local storage and add the new profile fields. Legacy profiles are normalized into the new schema. The server validates the shared structure before it reaches the tutor prompt.
4. Desktop Settings stores the same profile fields locally and the tutor response context consumes them. No learner identifier is sent into AI prompt text.
5. `/api/curriculum` exposes the catalog version and explicit syllabus availability so later Subjects work can attach verified, versioned curriculum data without inventing chapter lists.

## Data and privacy boundaries

- Profile and conversation data stay in the signed-in browser's local storage; profile requests are validated and used for the response but are not persisted by the web server.
- The desktop profile remains in the local QSettings store. Existing API-key handling is unchanged.
- Assessment, mastery, and revision fields are structures for future real app activity. They start empty; the profile service does not fabricate analytics.
- Board, session, and learner-entered subject names are preferences, not proof of curriculum coverage. No syllabus source or chapter data is bundled in this stage.

## Follow-on architecture

Curriculum data should be added as separate versioned, source-attributed files after official syllabus material is available. Study, Practice, and analytics modules should write dated evidence through dedicated services and should not infer mastery from profile text or AI answers alone. The browser profile remains device-local unless a separately reviewed account-storage design is introduced.
