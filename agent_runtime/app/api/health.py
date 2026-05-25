from fastapi import APIRouter, Request


router = APIRouter()


@router.get("/health")
def health(request: Request):
    db_ok = True
    try:
        request.app.state.db.execute("SELECT 1").fetchone()
    except Exception:
        db_ok = False
    return {"ok": db_ok, "db": db_ok}
