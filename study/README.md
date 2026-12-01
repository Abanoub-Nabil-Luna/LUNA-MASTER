# Study modules

This folder contains the maintained study subsystem:

- `loky_study_suite.py` — study workspace, source management, notes, quizzes, flashcards, plans, progress and spaced repetition.
- `loky_study_local.py` — offline, source-grounded question and study-material generation.
- `loky_study_prompt.py` — Arabic study-mode system prompt and learner-context assembly.
- `loky_media_study_tools.py` — study exports, exam/PDF tools and related media utilities.
- `loky_streak.py` — study streak tracking used by the suite.

The application data remains in the project-level `study_data/` directory. `main.py`, pytest and PyInstaller add this folder to their module search paths so existing absolute imports remain compatible.
