"""Map Hugging Face Hub / inference errors to FastAPI HTTP errors."""
from fastapi import HTTPException
from huggingface_hub.errors import HfHubHTTPError, InferenceTimeoutError

_TOKEN_HELP = (
    "Set HUGGING_FACE_HUB_TOKEN or HF_TOKEN in backend/.env — "
    "https://huggingface.co/settings/tokens (free tier)."
)

_RATE_HELP = (
    "Hugging Face rate-limited or model is busy (429). Wait a minute and retry, "
    "or pick a lighter HF_MODEL in .env."
)


def http_exception_for_hf(exc: BaseException) -> HTTPException:
    if isinstance(exc, InferenceTimeoutError):
        return HTTPException(
            status_code=504,
            detail=(
                "Model timed out or is still loading on Hugging Face. "
                "Wait 20–60s and try again (common on free inference)."
            ),
        )
    if isinstance(exc, HfHubHTTPError):
        code = exc.response.status_code
        if code == 401 or code == 403:
            return HTTPException(
                status_code=401,
                detail=f"Hugging Face rejected the token. {_TOKEN_HELP}",
            )
        if code == 429:
            return HTTPException(status_code=429, detail=_RATE_HELP)
        if code == 503:
            return HTTPException(
                status_code=503,
                detail=(
                    "Hugging Face inference is unavailable or the model is cold-starting. "
                    "Retry shortly."
                ),
            )
        if code is not None and code >= 500:
            return HTTPException(
                status_code=502,
                detail=f"Hugging Face service error (HTTP {code}). Retry later.",
            )
        return HTTPException(
            status_code=502,
            detail=f"Hugging Face request failed (HTTP {code}): {exc!s}",
        )
    return HTTPException(
        status_code=502,
        detail=f"Model request failed: {exc!s}",
    )
