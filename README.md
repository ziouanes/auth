# EST Salé Digital Workspace - Auth Service

This project implements the Auth Service for EST Salé's Digital Workspace using Keycloak, OAuth2, and Cassandra.

## Structure

- `docker-compose.yml`: Main services (Keycloak, Postgres, Cassandra)
- `microservices/auth-service`: Auth Service implementation

## Requirements

- Docker
- Docker Compose

## How to Run

1. Start the infrastructure services:

```bash
docker-compose up -d
```

2. Run the Auth Service:

```bash
cd microservices/auth-service
docker-compose up -d
```

3. The services will be available at:
   - Keycloak: http://localhost:8180
   - Auth Service API: http://localhost:8001

## Test Users

Two test users are created automatically:

1. Student:
   - Username: `student1`
   - Password: `password123`

2. Teacher:
   - Username: `teacher1`
   - Password: `password123`

## API Endpoints

- `POST /token`: Get authentication token
- `GET /users/me`: Get current user info
- `POST /refresh-token`: Refresh an access token

## Example Usage

Get a token:

```bash
curl -X POST http://localhost:8000/token -d "username=student1&password=password123&grant_type=password" -H "Content-Type: application/x-www-form-urlencoded"
```

Get user info with token:

```bash
curl -X GET http://localhost:8000/users/me -H "Authorization: Bearer YOUR_TOKEN_HERE"
``` 