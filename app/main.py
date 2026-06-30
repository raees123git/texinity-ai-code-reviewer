from fastapi import FastAPI
import uvicorn
from app.routes import root, embeddings, github, chunker


app = FastAPI(title="AI Code Reviewer - MVP")

app.include_router(root.router)
app.include_router(chunker.router, prefix="/embeddings")
app.include_router(embeddings.router, prefix="/embeddings")
app.include_router(github.router, prefix="/github")

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)