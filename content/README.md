# Curriculum content format

Curriculum is stored as files and is never edited by the application. This folder holds the 12-week GSoC Academy curriculum: Weeks 1–10 are ready, while Weeks 11–12 are outline placeholders. This document defines the format implemented by `academy/content.py`.

## Folder layout

```text
content/
  programme.json
  projects/
    project-01.md
  weeks/
    week-01/
      week.json
      w01-d01-cli-basics.md
      quiz-w01.json
    ...
    week-12/
      week.json
      ...
```

Paths inside JSON use forward slashes and are relative to `content/`. Absolute paths, `..`, and backslashes are rejected.

## Programme

`programme.json` describes the programme, lists its 12 weeks in order, and defines projects.

Required fields:

| Field | Rule |
|---|---|
| `id` | Non-empty string, e.g. `gsoc-academy` |
| `title` | Non-empty string |
| `description` | Non-empty string |
| `total_weeks` | Must be `12` |
| `days_per_week` | Must be `7` |
| `daily_minutes` | Must be `90` |
| `weeks` | Exactly 12 paths to week files, in week order |
| `projects` | List of project objects; may be empty |

Example structure:

```json
{
  "id": "gsoc-academy",
  "title": "GSoC Academy",
  "description": "A 12-week preparation programme for Google Summer of Code.",
  "total_weeks": 12,
  "days_per_week": 7,
  "daily_minutes": 90,
  "weeks": [
    "weeks/week-01/week.json",
    "weeks/week-02/week.json"
  ],
  "projects": []
}
```

The real file must list all 12 week files.

## Weeks and days

Each `week.json` describes one week and exactly seven days.

```json
{
  "week": 1,
  "title": "Foundations",
  "theme": "Getting comfortable with the command line and Git",
  "objectives": [
    "Use the terminal for everyday file operations",
    "Create a commit and explain what it records"
  ],
  "status": "outline",
  "days": [
    {
      "day": 1,
      "title": "Welcome and setup",
      "goal": "Check the local tools and run a first command.",
      "activities": [
        {
          "id": "w01-d01-lesson",
          "type": "lesson",
          "title": "How to use this programme",
          "minutes": 30
        }
      ]
    }
  ]
}
```

Rules:

- `week` is 1–12 and must match the week's position in `programme.json`.
- `status` is either `outline` or `ready`.
- `days` must contain exactly seven day objects.
- `day` numbering is global: Week 1 covers days 1–7, Week 2 covers days 8–14, through day 84 in Week 12.
- Every day must contain at least one activity.
- `objectives` must contain at least one non-empty string.
- The planned minutes for each day are summed by the validator. A total other than 90 minutes is reported as a **warning**, not an error. The 90-minute target is a planning guide, not a hard rule.

### Week status

- `outline`: planned structure only. Activities need an `id`, `type`, `title` and `minutes`. Content files and quiz files are not required, and the application will not make outline activities completable.
- `ready`: complete, reviewed content. Every activity must have its content file or quiz file, and that file must be valid.

The validator does not decide when a week has been manually reviewed. Only after review should its status be changed to `ready`.

## Activities

Every activity has:

| Field | Rule |
|---|---|
| `id` | Globally unique, stable, non-empty string |
| `type` | One of the types below |
| `title` | Non-empty string |
| `minutes` | Positive integer estimate |

Supported types:

| Type | Content reference | Notes |
|---|---|---|
| `lecture` | `file`: Markdown | Guided input, notes or external resource links |
| `lesson` | `file`: Markdown | Written explanation or walkthrough |
| `notes` | `file`: Markdown | Concise reference or revision notes |
| `exercise` | `file`: Markdown | Guided or independent practice, optionally with hints and a model answer in the Markdown |
| `review` | `file`: Markdown | Revision, catch-up or reflection task |
| `quiz` | `quiz`: JSON | Auto-graded quiz |
| `project_milestone` | `file`: Markdown plus `project_id` and `milestone_id` | One scheduled milestone of a defined project |

In a `ready` week:

- File-based activities require a non-empty `.md` file via `file`.
- Quizzes require a valid quiz file via `quiz`.
- Project milestones require `project_id` and `milestone_id` matching a project in `programme.json`, plus a Markdown `file`.

In an `outline` week, content references are optional and are not read. Project milestones still require valid `project_id` and `milestone_id` values so the plan can be checked.

### Example file-based activity

```json
{
  "id": "w01-d01-lesson",
  "type": "lesson",
  "title": "How to use this programme",
  "minutes": 30,
  "file": "weeks/week-01/w01-d01-lesson.md"
}
```

### Example quiz activity

```json
{
  "id": "w01-d07-quiz",
  "type": "quiz",
  "title": "Week 1 check",
  "minutes": 25,
  "quiz": "weeks/week-01/quiz-w01.json"
}
```

## Quizzes

A quiz file includes its answer key. **Answer keys must never be sent to the browser before submission.** Only the allowlisted quiz-taking response may be returned before submission.

```json
{
  "id": "quiz-w01",
  "title": "Week 1 check",
  "pass_percentage": 70,
  "questions": [
    {
      "id": "q1",
      "type": "single_choice",
      "prompt": "Which command shows the working tree status?",
      "points": 2,
      "explanation": "git status reports the working tree and index.",
      "options": [
        {"id": "a", "text": "git log"},
        {"id": "b", "text": "git status"}
      ],
      "answer": "b"
    },
    {
      "id": "q2",
      "type": "multi_choice",
      "prompt": "Select the Git commands.",
      "points": 2,
      "explanation": "git add and git branch are Git commands.",
      "options": [
        {"id": "a", "text": "git add"},
        {"id": "b", "text": "not-a-command"},
        {"id": "c", "text": "git branch"}
      ],
      "answer": ["a", "c"]
    },
    {
      "id": "q3",
      "type": "true_false",
      "prompt": "A commit records a snapshot.",
      "points": 1,
      "explanation": "A commit records a snapshot of tracked changes.",
      "answer": true
    },
    {
      "id": "q4",
      "type": "short_answer",
      "prompt": "Type the command to show status.",
      "points": 1,
      "explanation": "git status is the command.",
      "accepted_answers": ["git status"]
    }
  ]
}
```

Quiz rules:

- `id` is globally unique across ready quizzes.
- `pass_percentage` is an integer from 1 to 100.
- Questions have unique IDs within the quiz, a non-empty `prompt`, positive integer `points`, and a non-empty `explanation`.
- `single_choice`: at least two options; `answer` is exactly one option ID.
- `multi_choice`: at least two options; `answer` is a non-empty list of unique option IDs. There is no partial credit in the planned v1 scoring.
- `true_false`: no options; `answer` is a boolean.
- `short_answer`: no options and no `answer`; `accepted_answers` is a non-empty list of accepted strings.
- Option IDs should be neutral (`a`, `b`, `c`); correctness is expressed only by the `answer` field.

### Scoring rules (v1)

- Submitted answers are validated and scored on the server against the quiz snapshot.
- `single_choice` answers are one option ID string; `multi_choice` answers are lists of unique option IDs; `true_false` answers are JSON booleans; `short_answer` answers are strings.
- `multi_choice` questions receive full points only when the selected set exactly matches the answer set. There is no partial credit in v1.
- `short_answer` comparison is case-insensitive, ignores leading/trailing whitespace, collapses internal whitespace and applies Unicode NFKC normalization. A match with any entry in `accepted_answers` earns full points.
- Questions omitted from a submission are treated as unanswered and score zero.
- Each correct question earns all of its `points`; an attempt passes when `score * 100 >= pass_percentage * max_score`.

## Projects

Projects are defined in `programme.json`. Each project has a Markdown brief and one or more milestones:

```json
{
  "id": "project-01",
  "title": "Developer Workflow Starter",
  "description": "Practise the basic Git and CLI workflow.",
  "technologies": ["Git", "CLI"],
  "difficulty": "Beginner",
  "learning_outcomes": ["Make a commit", "Inspect history"],
  "deliverables": ["A small repository with two commits"],
  "brief_file": "projects/project-01.md",
  "milestones": [
    {"id": "m1", "title": "Initialise and commit"},
    {"id": "m2", "title": "Inspect history"}
  ]
}
```

Rules:

- Project IDs and milestone IDs are unique.
- `brief_file` must exist and be non-empty.
- Each milestone must be scheduled as exactly one `project_milestone` activity somewhere in the 12 weeks.
- A `project_milestone` activity references `project_id` and `milestone_id` and has its own Markdown `file`.

## Validation

Run from the project root:

```powershell
python -m academy.validate_content content
```

The validator checks the entire structure, all referenced files, quiz definitions, project milestone scheduling, ID uniqueness and day-minute warnings. Errors prevent the content pack from loading.
