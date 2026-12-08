class APIError(Exception):
    """An explicitly safe error; never derive its message from an upstream body."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code

    def body(self) -> dict[str, dict[str, str]]:
        return {"error": {"code": self.code, "message": self.message}}


def unavailable() -> APIError:
    return APIError("ollama_unavailable", "The local AI service is unavailable.", 503)


def timed_out() -> APIError:
    return APIError("inference_timeout", "The AI request exceeded its time limit.", 504)


def invalid_upstream() -> APIError:
    return APIError(
        "invalid_upstream_response", "The AI service returned an invalid response.", 502
    )


def embed_model_unavailable() -> APIError:
    return APIError(
        "embedding_model_unavailable",
        "The configured embedding model is not installed in local Ollama.",
        503,
    )


def unauthorized(message: str = "Authentication is required.") -> APIError:
    return APIError("unauthorized", message, 401)


def forbidden(
    message: str = "You do not have permission to access this resource.",
) -> APIError:
    return APIError("forbidden", message, 403)


def not_found(
    code: str = "document_not_found", message: str = "Document not found."
) -> APIError:
    return APIError(code, message, 404)


def conflict(code: str, message: str) -> APIError:
    return APIError(code, message, 409)


def payload_too_large(message: str) -> APIError:
    return APIError("file_too_large", message, 413)


def unsupported_media(message: str) -> APIError:
    return APIError("unsupported_file_type", message, 415)


def unprocessable(code: str, message: str) -> APIError:
    return APIError(code, message, 422)
