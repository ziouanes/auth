# EST Salé Digital Workspace - Auth Service

The authentication microservice of the EST Salé Digital Workspace (ENT), a school platform built as a set of microservices. This service delegates login to Keycloak using OAuth2, validates the resulting JWT access tokens, and stores user profiles in Cassandra. It was developed as part of a 2025 student project (LP).

## Features

- **Login through Keycloak**: `POST /auth/login` forwards the username and password to Keycloak's token endpoint (OAuth2 Resource Owner Password Credentials flow) and returns the token response (access token, refresh token, expiry).
- **JWT validation**: protected endpoints verify the bearer token's RS256 signature against Keycloak's JWKS (fetched at startup), as well as its issuer and audience.
- **User profiles in Cassandra**: create, read, update and delete users with role, department and student/teacher IDs. Passwords are hashed with bcrypt.
- **Role-based rules**: users can update only their own profile unless they are admins; only admins can delete users.
- **Keycloak bootstrap script** (`keycloak_init.py`): creates the `est-sale` realm, the `est-sale-client` client and two test users (`student1`, `teacher1`), and prints the client secret to configure.
- **Cassandra bootstrap**: the keyspace, `users` table and indexes are created automatically, with connection retries at startup.
- Helper scripts to seed an admin user in Cassandra (`seed_user.py`) and to test the Cassandra connection (`test_cassandra.py`), plus an end-to-end login test (`test_auth_flow.py`).

## Tech Stack

- Python 3.11
- FastAPI 0.104 and Uvicorn
- Keycloak 22 (OAuth2 / OpenID Connect) backed by PostgreSQL 16
- Apache Cassandra 4.1 (`cassandra-driver`)
- python-jose (JWT), passlib/bcrypt, httpx, python-keycloak
- Pydantic 2
- pytest and requests for tests
- Docker and Docker Compose

## Project Structure

```
docker-compose.yml                 # Postgres, Keycloak, keycloak-init, Cassandra, auth-service
microservices/auth-service/
├── app/
│   ├── main.py                    # FastAPI app and endpoints
│   ├── database/cassandra.py      # Cassandra connection manager
│   ├── models/user.py             # Pydantic models
│   └── repositories/user_repository.py
├── keycloak_init.py               # Realm, client and test users setup
├── seed_user.py                   # Seed an admin user in Cassandra
├── test_auth_flow.py              # End-to-end login test
├── test_cassandra.py              # Cassandra connection test
├── requirements.txt
└── Dockerfile
```

## Getting Started

### Prerequisites

- Docker and Docker Compose

### Run with Docker Compose

1. Create the shared Docker network (it is declared as external):

   ```bash
   docker network create est-sale-network
   ```

2. Start the services:

   ```bash
   docker compose up -d --build
   ```

3. The `keycloak-init` container creates the realm, client and test users and prints the client secret in its logs:

   ```bash
   docker compose logs keycloak-init
   ```

   Copy `.env.example` to `.env` (next to `docker-compose.yml`) and set that value as `KEYCLOAK_CLIENT_SECRET` there. Docker Compose reads it into the `auth-service` container, and `.env` is ignored by git. Then restart the service:

   ```bash
   docker compose up -d auth-service
   ```

4. Services:
   - Keycloak admin console: `http://localhost:8180` (admin credentials are set in `docker-compose.yml`; change them for any non-local use)
   - Auth Service API: `http://localhost:8001` (interactive docs at `/docs`)

### Configuration

The auth service reads these environment variables:

| Variable | Description |
| --- | --- |
| `KEYCLOAK_SERVER_URL` | Keycloak base URL |
| `KEYCLOAK_REALM` | Realm name (default `est-sale`) |
| `KEYCLOAK_CLIENT_ID` | Client ID (default `est-sale-client`) |
| `KEYCLOAK_CLIENT_SECRET` | Client secret from Keycloak |
| `CASSANDRA_HOST`, `CASSANDRA_PORT` | Cassandra connection |
| `CASSANDRA_KEYSPACE` | Keyspace (default `est_sale`) |
| `CASSANDRA_USERNAME`, `CASSANDRA_PASSWORD` | Optional Cassandra credentials |

### Run locally without Docker

```bash
cd microservices/auth-service
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Keycloak and Cassandra must be reachable with the environment variables above.

## API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/auth/login` | No | Log in with `username` and `password` (form data); returns Keycloak tokens |
| `POST` | `/users/` | No | Create a user profile in Cassandra |
| `GET` | `/users/me` | Bearer | Current user's profile (or token data if no profile exists) |
| `GET` | `/users/{user_id}` | Bearer | Get a user by ID |
| `PUT` | `/users/{user_id}` | Bearer | Update a user (self or admin) |
| `DELETE` | `/users/{user_id}` | Bearer | Delete a user (admin only) |

### Example

Get a token (form-encoded):

```bash
curl -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=student1&password=<password>"
```

Call a protected endpoint:

```bash
curl http://localhost:8001/users/me -H "Authorization: Bearer <access_token>"
```

The test users' passwords are defined in `keycloak_init.py`.

## Tests

With the stack running:

```bash
cd microservices/auth-service
AUTH_BASE_URL=http://localhost:8001 pytest test_auth_flow.py
```

The test logs in, calls `/users/me` and checks that a wrong password is rejected. The username and password can be overridden with the `TEST_USERNAME` and `TEST_PASSWORD` environment variables.

## Project Context

The repository also includes the project brief notes (`Projet LP TA 2025.text`, `info.text`) describing the wider ENT architecture: microservices for authentication, user management, courses, file storage (MinIO), messaging, calendar, forum and exams, built with FastAPI, Cassandra, Docker and Kubernetes on a private cloud.
