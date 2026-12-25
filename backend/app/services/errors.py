class OrderError(Exception):
    """A request we refuse, with a reason the user (or the AI) can act on."""

    status = 409  # conflicts with the current state or a safety rule


class NotFound(OrderError):
    status = 404
