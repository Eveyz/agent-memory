"""Input validation and security utilities."""

import re
from typing import Any, Optional, List


class ValidationError(Exception):
    """Raised when input validation fails."""
    pass


def validate_user_id(user_id: str) -> str:
    """Validate user ID.

    Args:
        user_id: User identifier to validate

    Returns:
        Validated user ID

    Raises:
        ValidationError: If user ID is invalid
    """
    if not user_id:
        raise ValidationError("User ID cannot be empty")

    if len(user_id) > 256:
        raise ValidationError("User ID cannot exceed 256 characters")

    # Sanitize user ID to prevent SQL injection
    if not re.match(r'^[a-zA-Z0-9_-]+$', user_id):
        raise ValidationError("User ID contains invalid characters")

    return user_id


def validate_content(content: str, max_length: int = 10000) -> str:
    """Validate content string.

    Args:
        content: Content to validate
        max_length: Maximum allowed length

    Returns:
        Validated content

    Raises:
        ValidationError: If content is invalid
    """
    if not isinstance(content, str):
        raise ValidationError("Content must be a string")

    if len(content) > max_length:
        raise ValidationError(f"Content exceeds maximum length of {max_length}")

    return content.strip()


def validate_confidence(confidence: float) -> float:
    """Validate confidence score.

    Args:
        confidence: Confidence score (0.0 to 1.0)

    Returns:
        Validated confidence

    Raises:
        ValidationError: If confidence is invalid
    """
    if not isinstance(confidence, (int, float)):
        raise ValidationError("Confidence must be a number")

    if not 0.0 <= confidence <= 1.0:
        raise ValidationError("Confidence must be between 0.0 and 1.0")

    return float(confidence)


def validate_category(category: str, allowed_categories: Optional[List[str]] = None) -> str:
    """Validate fact category.

    Args:
        category: Category to validate
        allowed_categories: List of allowed categories

    Returns:
        Validated category

    Raises:
        ValidationError: If category is invalid
    """
    if not category:
        raise ValidationError("Category cannot be empty")

    default_allowed = ["identity", "skill", "preference", "goal", "constraint", "other"]
    allowed = allowed_categories or default_allowed

    if category not in allowed:
        raise ValidationError(f"Invalid category. Must be one of: {', '.join(allowed)}")

    return category.lower()


def sanitize_string(value: str, max_length: int = 1000) -> str:
    """Sanitize string for safe storage.

    Args:
        value: String to sanitize
        max_length: Maximum allowed length

    Returns:
        Sanitized string
    """
    if not isinstance(value, str):
        value = str(value)

    # Remove potential SQL injection patterns
    value = re.sub(r'["\';]', '', value)

    # Limit length
    return value[:max_length]


def validate_thread_id(thread_id: str) -> str:
    """Validate thread ID.

    Args:
        thread_id: Thread identifier to validate

    Returns:
        Validated thread ID

    Raises:
        ValidationError: If thread ID is invalid
    """
    if not thread_id:
        raise ValidationError("Thread ID cannot be empty")

    if len(thread_id) > 256:
        raise ValidationError("Thread ID cannot exceed 256 characters")

    return thread_id
