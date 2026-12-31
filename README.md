# LUMORA

**Your space. Your journey. Your growth.**

![LUMORA](academy/static/brand/logo.svg)

LUMORA is a multi-user learning platform designed to help learners organise their study programmes, follow structured curricula, practise questions, track performance, and stay accountable.

It provides independent learning workspaces for multiple users while allowing them to explicitly share selected learning progress.

---

## ✨ Features

### Personal Learning Dashboard
- Personalised learner workspaces.
- Overview of active learning programmes.
- Weekly learning progress.
- Recent activity and performance.
- Learning goals and consistency tracking.

### Structured Curricula
- Organised programmes with weekly and daily learning schedules.
- Lessons, learning resources and activities.
- Progress tracking at activity and programme levels.
- Curriculum-based quizzes.

### Question Banks & Practice
- Subject-specific question collections.
- MCQ, MSQ, NAT, SQL and comprehension-based questions.
- Topic and week-based filtering.
- Practice mode with explanations and hints.
- Test mode with results and performance history.

### Progress & Analytics
- Learning activity tracking.
- Quiz performance history.
- Programme completion tracking.
- Personal learning statistics.

### Shared Learning
- Independent learner accounts.
- Explicitly shared programmes and progress.
- Shared dashboard for mutual accountability.
- Private resources remain private unless explicitly shared.

---

## 👥 Learner Workspaces

Each learner has a private dashboard. Assigned programmes appear independently of personal question banks. For example, one learner can follow the GSoC roadmap while another prepares for end-term assessments. They can sign in on the same device using separate accounts.

Brand assets live in [academy/static/brand](academy/static/brand/). The shared [Jinja branding module](academy/templates/brand.html) supplies the web name, tagline and logo. The web palette is defined at the top of [app.css](academy/static/css/app.css). Existing curriculum titles and internal storage identifiers stay unchanged.

Resource ownership is enforced through authenticated user identity and database-level access policies.

---

## 📚 Learning Content

### Question Banks

The platform includes three prepared question banks:

| Subject | Questions |
|---|---:|
| Modern Application Development I (MAD1) | 192 |
| Database Management Systems (DBMS) | 192 |
| Programming, Data Structures and Algorithms (PDSA) | 192 |
| **Total** | **576** |

Question records preserve their content, answers, explanations, difficulty, topic associations and provenance metadata.

### GSoC 2027 Preparation

The GSoC preparation programme follows a structured 12-week learning roadmap.

- 84 daily learning sessions.
- Approximately 90 minutes per day.
- Progressive lessons and practical exercises.
- Weekly quizzes.
- Git, GitHub, Python, APIs, databases and open-source contribution workflows.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python / Flask |
| Frontend | HTML, CSS, JavaScript, Jinja |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth |
| Database Security | PostgreSQL Row Level Security |
| Hosting & Deployment | Railway |
| Version Control | Git and GitHub |

Supabase serves as the central database and authentication provider, while Railway hosts the application.

The application no longer depends on a locally hosted SQLite database or a local-to-cloud synchronisation system.

---

## 🏗️ Architecture

```text
                 LEARNERS
                    |
          +---------+---------+
          |                   |
       Navendu             Vaishnavi
          |                   |
          +---------+---------+
                    |
              Railway Hosting
                    |
              Flask Application
                    |
              Supabase Services
                    |
          +---------+---------+
          |                   |
      PostgreSQL         Supabase Auth
          |
     Row Level Security
          |
   Independent Learner Data
          |
   Explicitly Shared Resources
```

### Core Principles

1. **Explicit ownership:** Every learning resource belongs to a clearly identified learner.
2. **Data isolation:** Private learner data is protected at the database level.
3. **Controlled sharing:** Shared visibility does not imply ownership transfer.
4. **Centralised persistence:** Supabase is the source of truth.
5. **Simplicity:** Prefer straightforward implementations over unnecessary infrastructure.

---

## 🔐 Security

Security is built around Supabase authentication and PostgreSQL Row Level Security.

- Authenticated user identity determines resource access.
- Private learner data is isolated.
- Sharing permissions are explicit.
- Database policies enforce access restrictions.
- Service-role credentials are never exposed to the browser.
- Access to learner resources is governed by ownership and permissions.

---

## Windows desktop setup

Install Python 3.11 or newer with Tcl/Tk, then double-click `setup_windows.bat`.
Select **Start setup** to prepare the virtual environment, install packages,
verify the launcher and create the LUMORA desktop shortcut. Use **Show details**
to inspect the log. If a step fails, correct the issue and select **Retry setup**.

Keep the project folder in place. The shortcut opens the hosted workspace in
your default browser. You can close the launcher afterwards.

For terminal setup, run `setup_windows.bat -Console`. To choose another shortcut
folder, run `setup_windows.bat -DesktopDir "C:\Path To Folder"`.

## 🚀 Deployment

The application is deployed using Railway, with Supabase providing the database and authentication infrastructure.

The deployment requires appropriate environment configuration for:
- Supabase project URL.
- Supabase public/anonymous key.
- Server-side credentials where required.
- Application-specific configuration.

Secrets should be configured through Railway environment variables and must never be committed to the repository.

---

## 🎯 Project Goals

The long-term goal is to build a practical learning environment that combines:

- Structured learning roadmaps.
- Active question practice.
- Measurable progress.
- Personal learning analytics.
- Collaborative accountability.
- Flexible programme management.

LUMORA brings lessons, practice and progress together in one personal workspace.

---

## 📌 Project Information

| | |
|---|---|
| Project | LUMORA |
| Platform | Cloud-hosted Web Application |
| Backend | Flask |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth |
| Hosting | Railway |
| Source Control | GitHub |

---

*Built with curiosity, persistence, and an unreasonable number of debugging sessions.*

