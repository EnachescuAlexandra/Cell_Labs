"""Isolated WP-B live engine harness. Semantic validation is explicitly mocked."""
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.simulation import create_router


def mock_semantic_validator(definition, state):
    """CP0 test double. Engine executable-state checks still apply at execution."""


app = FastAPI(title="WP-B harness with mock semantic validation")
app.include_router(create_router(mock_semantic_validator))


@app.exception_handler(RequestValidationError)
async def invalid_request(request, error):
    return JSONResponse(status_code=422, content={"error": {"message": "Invalid request.", "details": [
        {"field": '.'.join(map(str, item['loc'])), "message": item['msg']} for item in error.errors()]}})


@app.get('/api/wp-b/harness')
def identity():
    return {"engine": "reference", "semantic_validation": "mock", "production_integration": False}
