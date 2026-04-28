# Data Directory

This directory stores rubric definitions and labeled datasets used for benchmarking and
fine-tuning rubric-based artifact evaluators.

## Expected Inputs
- `*.json` rubric files defining the scoring schema for a skill
- Artifact files such as `.png`, `.jpg`, `.jpeg`, `.txt`, or `.md`
- Label tables in `.csv` format linking artifact identifiers to rubric scores

## Suggested Rubric Schema
Each rubric JSON file should include:
- `rubric_version`
- `skill`
- `description`
- `levels` with `score`, `label`, and `descriptor`
- `artifact_types`
- `evaluation_modalities`

See [sample_rubric.json](/C:/Users/asus/OneDrive/Desktop/C4GT_2026/issue-2-ai-skill-evaluator/data/sample_rubric.json) for a starter example.
