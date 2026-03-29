import uuid


def new_id() -> str:
    """Generate a new random UUID string."""
    return str(uuid.uuid4())


def slug_from_name(name: str) -> str:
    """Convert a display name to a URL-safe slug."""
    import re

    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug
