"""Browser security headers on every response.

Written as plain ASGI so that streamed replies (chat, order status, MCP) pass through untouched.
"""

HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"strict-origin-when-cross-origin"),
    (b"strict-transport-security", b"max-age=31536000"),  # browsers ignore it over plain http
]
# Only our own scripts may run, and nobody may put the site in a frame.
POLICY = (
    b"content-security-policy",
    b"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    b"object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
)


class SecurityHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        # The API's own documentation page loads its scripts from elsewhere.
        extra = HEADERS if scope["path"] in ("/docs", "/redoc") else [*HEADERS, POLICY]

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                message = {**message, "headers": [*message["headers"], *extra]}
            await send(message)

        await self.app(scope, receive, send_with_headers)
