from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import PlainTextResponse
from pyinstrument import Profiler

CallNext = Callable[[Request], Awaitable[Response]]


async def profile(
    request: Request,
    call_next: CallNext,
) -> Response:
    """Return the profile of requests that have a `profile` query parameter.

    Args:
        request (Request):
            The incoming request.

        call_next (CallNext):
            The rest of the application.

    Returns:
        Response:
            The normal response, or the profile as text.
    """
    if "profile" not in request.query_params:
        return await call_next(request)
    with Profiler(async_mode="enabled") as profiler:
        await call_next(request)
    return PlainTextResponse(
        profiler.output_text(),
    )
