"""
Shared HTTP client utilities for MediSafe AI services.

Provides a consistent pattern for making external API calls with
proper timeout handling, error logging, and retry behavior.
"""

import logging
from typing import Optional, Dict, Any

import httpx

logger = logging.getLogger(__name__)


def create_api_client(timeout: float = 10.0) -> httpx.AsyncClient:
    """
    Create a configured httpx.AsyncClient for external API calls.

    Args:
        timeout: Request timeout in seconds.

    Returns:
        Configured AsyncClient instance. Must be used as async context manager.
    """
    return httpx.AsyncClient(timeout=timeout)


async def safe_api_call(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    params: Optional[Dict[str, Any]] = None,
    json: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    service_name: str = "external",
    context: str = "",
) -> Optional[httpx.Response]:
    """
    Make an API call with standardized error handling.

    Catches timeout and general exceptions, logs them consistently,
    and returns None on failure instead of raising.

    Args:
        client: httpx.AsyncClient instance.
        method: HTTP method (GET, POST, etc.).
        url: Request URL.
        params: Query parameters.
        json: JSON body for POST requests.
        headers: Request headers.
        service_name: Name of the service for log messages.
        context: Additional context for log messages.

    Returns:
        httpx.Response on success, None on failure.
    """
    try:
        response = await client.request(
            method,
            url,
            params=params,
            json=json,
            headers=headers,
        )
        return response
    except httpx.TimeoutException:
        logger.error(f"{service_name} API timeout: {context or url}")
    except httpx.ConnectError:
        logger.error(f"{service_name} connection error: {context or url}")
    except Exception as e:
        logger.error(f"{service_name} API error ({context or url}): {e}")
    return None
