# Group Management Backend

Django REST API for the Group Management application.

## Stack

- Django 4.2
- Django REST Framework
- JWT Authentication (SimpleJWT)
- SQLite
- django-cors-headers

## Features

- Custom user model with roles: `admin`, `permanent`, `temporary`
- Admin-only user CRUD + enable/disable
- Profile management for all members
- Text-only group chat
- Food posts and polls with voting
- Expense entries with automatic per-person calculation
- Treat records and upcoming birthday banners

## Setup

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
cp .env.example .env
uv run python manage.py migrate
uv run python manage.py seed_data
uv run python manage.py runserver
```

API runs at `http://127.0.0.1:8000`.

## Demo Logins

| Role     | Username | Password   |
| -------- | -------- | ---------- |
| Admin    | admin    | admin123   |
| Member   | alice    | member123  |

## API Endpoints

| Method | Endpoint | Description |
| ------ | -------- | ----------- |
| POST | `/api/auth/login/` | Login |
| GET/PATCH | `/api/auth/profile/` | Profile |
| GET | `/api/auth/members/` | Active members list |
| CRUD | `/api/auth/users/` | User management (admin) |
| CRUD | `/api/chat/messages/` | Chat messages |
| CRUD | `/api/food/posts/` | Food posts |
| CRUD | `/api/food/polls/` | Food polls + vote/close |
| CRUD | `/api/expenses/entries/` | Expense records |
| CRUD | `/api/treats/records/` | Treat records |
| GET | `/api/treats/records/birthdays/` | Upcoming birthdays |
