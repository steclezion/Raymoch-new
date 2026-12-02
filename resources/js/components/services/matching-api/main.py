"""Development entry point for the Matching Engine API."""

import uvicorn


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        http="h11",
        reload=True,
    )
