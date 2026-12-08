# Smart Social Network <sup>v1.3.0</sup>

Self-hosted social platform built with Django: profiles, friends, real-time chats, posts, media libraries, a news section and a built-in smart password manager.

The project is a solo experiment: one developer, about six months of work a few hours a day, no team and no external funding. The goal was to check how far a single person can take a full-featured social platform without cutting corners on architecture, security or UI.

![Smart Social Network](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/smart_social_network.png)

---

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.0+-green?logo=django)](https://djangoproject.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue?logo=postgresql)](https://postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-Cache_&_Broker-red?logo=redis)](https://redis.io)
[![Celery](https://img.shields.io/badge/Celery-Task_Queue-green)](https://docs.celeryq.dev)
[![WebSocket](https://img.shields.io/badge/WebSocket-Real--time-yellow)](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)
[![Ubuntu](https://img.shields.io/badge/Ubuntu-Recommended-orange?logo=ubuntu)](https://ubuntu.com)
[![UIkit](https://img.shields.io/badge/UIkit-3-blue)](https://getuikit.com)
[![TOTP](https://img.shields.io/badge/2FA-TOTP-green)](https://datatracker.ietf.org/doc/html/rfc6238)
[![License](https://img.shields.io/badge/License-BSD_3_Clause-lightgrey)](LICENSE)
[![Project Status](https://img.shields.io/badge/Status-Active_Development-yellow)](https://github.com/smartlegionlab/smart-social-network)
[![Dev.to Article](https://img.shields.io/badge/Article-dev.to-black?logo=dev.to)](https://dev.to/smartlegionlab/what-it-takes-to-build-a-modern-social-network-in-django-24dd)
[![GitHub release (latest by date)](https://img.shields.io/github/v/release/smartlegionlab/smart-social-network)](https://github.com/smartlegionlab/smart-social-network/)
[![GitHub stars](https://img.shields.io/github/stars/smartlegionlab/smart-social-network?style=social)](https://github.com/smartlegionlab/smart-social-network/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/smartlegionlab/smart-social-network?style=social)](https://github.com/smartlegionlab/smart-social-network/network/members)
![GitHub top language](https://img.shields.io/github/languages/top/smartlegionlab/smart-social-network)

---

## Disclaimer

By using this software, you agree to the full disclaimer terms.

Summary: software is provided "AS IS" without warranty. You assume all risks.

Full legal disclaimer: [DISCLAIMER.md](https://github.com/smartlegionlab/smart-social-network/blob/master/DISCLAIMER.md)

---

## Table of Contents

1. [Key Features](#key-features)
2. [Architecture & Tech Stack](#architecture--tech-stack)
3. [Quick Start](#quick-start)
4. [Authentication & Security](#authentication--security)
5. [Social Features](#social-features)
6. [Real-Time Communication](#real-time-communication)
7. [Media Management](#media-management)
8. [Administration](#administration)
9. [System Monitoring](#system-monitoring)
10. [License](#license)
11. [Disclaimer](#disclaimer)

---

## Key Features

### Authentication
- Registration and login with mandatory email confirmation
- TOTP two-factor authentication compatible with any authenticator app
- Backup codes for account recovery
- Password recovery by email with single-use tokens
- Session management with login history, IP and user agent tracking

### User Profiles
- Customizable profiles with avatar upload, drag and drop, instant preview and reset to default
- Real-time online and offline status
- Profile visits tracking with management
- Friends system with incoming and outgoing requests
- Granular profile visibility settings

### Content
- Personal wall for user posts
- Rich text posts with an emoji picker (51+ emojis, search and recent list)
- Likes, comments, editing and deletion

### Messaging
- Real-time chats over WebSocket
- Group chats and direct messages
- Message editing with instant synchronization
- Mute, archive, delete and restore
- Typing indicators
- Sections for active, archived and deleted chats

### Media
- Audio player with visualization and playlists
- Image gallery with UIkit lightbox, comments, likes and privacy controls
- Document storage with visibility settings
- Cross-user media sharing
- Like statistics and counters

### Applications
- Application hub for built-in tools
- Smart Password Manager: deterministic passwords generated from a secret phrase
- Import and export of password metadata in JSON
- QR codes for mobile clients

### Other
- User search with instant results
- News section with admin-published articles and engagement metrics
- Visit tracking: who visited you and whom you visited
- Notification center with bulk actions
- Live counters for new posts, messages, friend requests and visits

---

## Architecture & Tech Stack

### Backend
- Django 5 - full-stack web framework
- PostgreSQL 15+ - relational database
- Redis - cache and message broker
- Celery - asynchronous task queue
- Django Channels - WebSocket support

### Frontend
- UIkit 3 - component framework and design system
- Server-rendered Django templates
- Vanilla JavaScript for interactivity, jQuery only where third-party widgets require it
- Dark theme with responsive layout
- WebSocket client for live counters and notifications

### Security
- TOTP two-factor authentication
- Email confirmation of registration and password recovery
- Abuse protection for registration and password recovery endpoints
- CSRF protection, session-based CSRF tokens
- Parameterized queries through the Django ORM
- Custom middleware protecting the admin panel at request level

---

## Quick Start

### System Requirements

- Ubuntu 22.04 LTS or 24.04 LTS (other distributions work with the equivalent packages)
- Python 3.10 or newer
- PostgreSQL 15 or newer
- Redis 6 or newer
- PyCharm Professional or Visual Studio Code (optional)

### Install System Packages

```bash
sudo apt update

sudo apt install -y python3 python3-venv python3-dev build-essential
sudo apt install -y postgresql postgresql-contrib
sudo apt install -y redis-server
```

Enable and start the services:

```bash
sudo systemctl enable --now postgresql
sudo systemctl enable --now redis-server
redis-cli ping
```

`redis-cli ping` must return `PONG`.

### Database Setup

```bash
sudo -u postgres psql
```

Execute:

```sql
CREATE DATABASE smart_social_network_db
    OWNER postgres
    ENCODING 'UTF-8'
    LC_COLLATE 'en_US.UTF-8'
    LC_CTYPE 'en_US.UTF-8'
    TEMPLATE template0;

ALTER USER postgres WITH PASSWORD 'postgres';

\q
```

### Project Installation

```bash
git clone https://github.com/smartlegionlab/smart-social-network.git
cd smart-social-network

python3 -m venv venv
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

### Environment Configuration

Create `.env` in the project root:

```ini
DJANGO_ENV=development
SECRET_KEY=your-generated-secret-key-here
DEBUG=True

DB_NAME=smart_social_network_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

REDIS_URL=redis://localhost:6379/1
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

DEBUG_TOOLBAR_ENABLED=True

SITE_NAME=Smart Social Network

EMAIL_ON=False
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=no-reply@example.com
EMAIL_HOST_PASSWORD=your-smtp-password
DEFAULT_FROM_EMAIL=no-reply@example.com
```

Generate a secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Notes:

- With `EMAIL_ON=False` messages are printed to the console, which is enough for local development. Registration and password recovery links appear in the server log.
- With `EMAIL_ON=True` SMTP settings from `.env` are used.

### Database Initialization

```bash
python manage.py migrate

python manage.py loaddata data/fixtures/cities.json
python manage.py loaddata data/fixtures/emoji.json
python manage.py loaddata data/fixtures/release_notes.json

python manage.py createsuperuser
```

### Running

Terminal 1, Django server:

```bash
python manage.py runserver
```

Terminal 2, Celery worker:

```bash
celery -A smart_social_network worker --loglevel=info
```

Terminal 3, Celery beat (optional):

```bash
celery -A smart_social_network beat --loglevel=info
```

Open http://localhost:8000

Django admin is available at http://localhost:8000/admin

### PyCharm Configuration

- Database user: `postgres`
- Database password: `postgres`
- Database name: `smart_social_network_db`
- Host: `localhost`
- Port: `5432`

---

## Authentication & Security

### Email Confirmation
- A confirmation link is sent on registration and valid for 24 hours
- Unconfirmed accounts cannot sign in
- The link can be resent with a limit of three requests per hour
- HTML email templates match the application theme

### Two-Factor Authentication
- TOTP with a 30-second step, compatible with Aegis, FreeOTP, Google Authenticator, Microsoft Authenticator and 1Password
- QR code and manual secret for setup
- Eight-character backup codes, stored as bcrypt hashes, each valid once
- Three attempts per login session
- Disabling 2FA requires the current password

### Password Management
- Password recovery by email with single-use tokens
- Request limit of three per hour per address
- Password generator with rate limiting
- Password change requires the current password

### Session Security
- Login history with IP address, user agent and timestamps
- Session storage in Redis
- CSRF tokens stored in the session
- Secure cookie flags in production mode

### Privacy
- Visit history management
- Content visibility settings
- Profile blocking and reporting

---

## Social Features

### Interaction
- Friends system with request management
- Profile visits with timestamps
- Likes and comments on posts, images and articles
- Notification center with read and delete actions

### Content
- Rich text editor with emoji picker
- Post creation, editing and deletion
- Comment threads
- Wall cleanup with a single action

### Discovery
- Instant user search by name and username
- City reference with 2500+ entries
- News feed with published articles

---

## Real-Time Communication

### Chats
- Instant message delivery over WebSocket
- Group and private conversations
- Message editing synchronized across clients
- Typing indicators

### Notifications
- Live alerts for messages, friend requests, visits, likes and comments

### Counters
- Online status of users
- Unread message, request, visit and notification counters
- Live updates without page reload

---

## Media Management

### Audio
- Player with visualization
- Playlists and cross-user sharing
- Popularity tracking

### Images
- Uploads with validation
- Comments, likes and privacy controls
- Gallery with lightbox and inline actions
- External sharing

### Documents
- Upload with type validation and size checks
- Permission-based sharing
- Visibility settings

---

## Administration

The Django admin and the custom admin panel are protected at request level by middleware.

### Django Admin
- User management
- Content moderation
- System configuration

### Custom Admin Panel
- User profiles with full details
- Login history with IP analysis and geolocation lookup
- User reports workflow
- Reference data: cities and emoji
- Bulk user import and export
- Site configuration: name, description, contacts

### Moderation
- User reports with assignment, statuses and resolution
- Content review
- User blocking
- Appeal handling

---

## System Monitoring

The admin panel shows live server metrics:

```
System boot time: 17.09.2025 20:33:14
CPU number of physical cores: 6
CPU number of logical cores: 12
CPU load system wide: 13.2%
Memory (total): 15.5gb
Memory (available): 10.8gb
Memory (free): 5.6gb
Memory (in use): 4.2gb
Memory (percentage of load): 30.3%
Disk: Total: 145.5gb | Busy: 32.0gb | Available: 112.5gb | Utilization percentage: 22.2%
```

### Performance
- N+1 query elimination in list views
- Redis caching for counters and configuration
- Prefetch and select_related in feed queries
- Static assets served by the web server in production

---

## Project Layout

```
apps/
  admin_panel/            custom admin panel
  app_hub/                application hub
  articles/               news and articles
  audio_files/            audio library
  auth_logs/              login history
  chats/                  real-time messaging
  core/                   shared models, services, utilities
  friends/                friends and requests
  notices/                notification center
  posts/                  user walls
  references/             cities and emoji
  reports/                user reports
  smart_password_manager/ smart password manager
  user_files/             documents
  user_images/            image gallery
  users/                  accounts, profiles, authentication
  visits/                 profile visits
data/fixtures/            initial reference data
static/                   CSS, UIkit, third-party assets
templates/                base layout, emails, shared partials
smart_social_network/     settings, URLs, ASGI and WSGI
```

---

## Tests

The project ships with a test suite covering authentication, two-factor authentication, profiles, posts, chats, friends, visits, notifications, articles, media, documents, reports, the admin panel and template integrity.

```bash
python manage.py test
```

The suite uses SQLite, in-memory cache and the local memory email backend, so it does not require PostgreSQL, Redis or an SMTP server.

---

## License

BSD 3-Clause License

Copyright (c) 2025, Alexander Suvorov

---

**Created by Alexander Suvorov**

[![GitHub](https://img.shields.io/badge/GitHub-@smartlegionlab-blue?logo=github)](https://github.com/smartlegionlab)
[![Email](https://img.shields.io/badge/Email-smartlegiondev@gmail.com-blue?logo=mail.ru)](mailto:smartlegiondev@gmail.com)

---

## Images

![Smart Social Network](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/smart_social_network.png)

![Smart Social Network Auth](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/auth.png)

![Smart Social Network Profile](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/profile.png)

![Smart Social Network Wall](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/wall.png)

![Smart Social Network Chats](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/chats.png)

![Smart Social Network Messages](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/messages.png)

![Smart Social Network Friends](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/friends.png)

![Smart Social Network Visits](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/visits.png)

![Smart Social Network Notifications](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/notifications.png)

![Smart Social Network Search](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/search.png)

![Smart Social Network Articles](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/articles.png)

![Smart Social Network Article](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/article.png)

![Smart Social Network Audio](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/audio.png)

![Smart Social Network Images](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/images.png)

![Smart Social Network Docs](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/docs.png)

![Smart Social Network Apps](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/apps.png)

![Smart Social Network Smart Password Manager](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/smart-pass-man.png)

![Smart Social Network Smart Password Generator](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/smart-password.png)

![Smart Social Network 2FA](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/tg-2fa.png)

![Smart Social Network User Profile](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/user-profile.png)

![Smart Social Network User Report](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/user-report.png)

![Smart Social Network Admin Articles](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/admin-articles.png)

![Smart Social Network Admin References](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/admin-references.png)

![Smart Social Network Admin Reports](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/admin-reports.png)

![Smart Social Network Admin Site Config](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/admin-site-config.png)

![Smart Social Network Admin System](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/admin-system.png)

![Smart Social Network Admin Users](https://github.com/smartlegionlab/smart-social-network/raw/master/data/images/admin-users.png)
