.PHONY: install test dev up down

install:
	python -m pip install -e "backend[dev]"
	npm --prefix frontend install

test:
	python -m pytest backend/tests -q
	npm --prefix frontend test -- --run

dev:
	docker compose up --build

up:
	docker compose up --build -d

down:
	docker compose down
