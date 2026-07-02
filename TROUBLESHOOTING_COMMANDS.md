# Microfund Troubleshooting Commands

## General Docker and Docker Compose Commands
List running containers:
```bash
docker ps -a
```

Check Docker Compose services:
```bash
docker-compose ps
```

View all container logs:
```bash
docker-compose logs
```

View specific container logs:
```bash
docker-compose logs <container_name>  # e.g. postgres, backend, frontend, celery-worker, celery-beat
```

View recent logs (last X seconds):
```bash
docker-compose logs --since=20s <container_name>
```

View live logs:
```bash
docker-compose logs -f <container_name>
```

Shut down containers and remove volumes:
```bash
docker-compose down -v
```

Prune unused Docker volumes:
```bash
docker volume prune -f
```

Start containers detached:
```bash
docker-compose up -d
```

Restart containers:
```bash
docker-compose restart
```

## PostgreSQL Specific Commands
Connect to postgres container and list databases:
```bash
docker exec microfund-postgres-1 psql -U microfund -c "\l"
```

Connect to postgres container and list users:
```bash
docker exec microfund-postgres-1 psql -U microfund -c "\du"
```

Check active database connections (pg_stat_activity):
```bash
docker exec microfund-postgres-1 psql -U microfund -d microfund -c "SELECT pid, usename, application_name, client_addr, client_port, datname FROM pg_stat_activity;"
```

## Backend (Django) Commands
Run Django migrations:
```bash
docker-compose exec backend python manage.py migrate
```

Check environment variables inside backend container:
```bash
docker exec microfund-backend-1 env
```

Check environment variables inside celery worker container:
```bash
docker exec microfund-celery-worker-1 env
```

## Frontend (Next.js) Commands
Check frontend logs:
```bash
docker-compose logs frontend
```

## Summary of Previous Fix
1. Identified mismatch in .env file: POSTGRES_USER was set to microfund-admin instead of microfund (as per .env.example)
2. Fixed the .env file
3. Reset containers and volumes completely to pick up changes:
   - docker-compose down -v
   - docker volume prune -f
   - docker-compose up -d
4. Applied Django migrations
