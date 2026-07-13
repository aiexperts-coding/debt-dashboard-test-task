.PHONY: install test dev

install:
	powershell -ExecutionPolicy Bypass -File scripts/setup.ps1

test:
	powershell -ExecutionPolicy Bypass -File scripts/verify.ps1

dev:
	powershell -ExecutionPolicy Bypass -File scripts/start.ps1
