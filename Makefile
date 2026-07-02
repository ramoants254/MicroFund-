.PHONY: up down build logs shell-be shell-db migrate makemigrations seed test test-be lint createsuperuser

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

shell-be:
	docker compose exec backend python manage.py shell

shell-db:
	docker compose exec postgres psql -U microfund microfund

migrate:
	docker compose exec backend python manage.py migrate

makemigrations:
	docker compose exec backend python manage.py makemigrations

seed:
	docker compose exec backend python manage.py loaddata fixtures/dev_seed.json

test: test-be

test-be:
	docker compose exec backend pytest --cov=. --cov-report=term-missing

lint:
	docker compose exec backend black . --check && isort . --check-only

createsuperuser:
	docker compose exec backend python manage.py createsuperuser