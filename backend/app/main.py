from fastapi import FastAPI


app = FastAPI(title="Дебиторская задолженность")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
