import traceback
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import Base, engine
from app.routers import agent, interactions, hcp, materials


Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First HCP CRM", version="0.1.0")


@app.exception_handler(Exception)
async def catch_all_errors(request: Request, exc: Exception):
    with open("error_log.txt", "a") as f:
        f.write(f"\n--- ERROR on {request.method} {request.url} ---\n")
        f.write(traceback.format_exc())
        f.write("\n")
    return JSONResponse(status_code=500, content={"detail": str(exc)})


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent.router)
app.include_router(interactions.router)
app.include_router(hcp.router)
app.include_router(materials.router)


@app.get("/health")
def health():
    return {"status": "ok"}