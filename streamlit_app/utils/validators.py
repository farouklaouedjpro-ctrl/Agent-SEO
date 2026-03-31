"""
Validation utilities for SEO Agent Streamlit app.
Provides URL validation and input sanitization.
"""

import re
from urllib.parse import urlparse
from typing import Tuple


# List of blocked IPs/ranges for SSRF protection
BLOCKED_RANGES = [
    '127.0.0.0/8',    # Loopback
    '10.0.0.0/8',     # Private network
    '172.16.0.0/12',  # Private network
    '192.168.0.0/16', # Private network
    '169.254.0.0/16', # Link-local
    '0.0.0.0/8',      # Current network
    '::1',            # IPv6 loopback
    'fc00::/7',       # IPv6 private
    'fe80::/10',      # IPv6 link-local
]

# Maximum URL length
MAX_URL_LENGTH = 2048


def validate_url(url: str) -> Tuple[bool, str]:
    """
    Validate and sanitize a URL for analysis.

    Args:
        url: The URL string to validate

    Returns:
        Tuple of (is_valid, sanitized_url_or_error_message)
    """
    # Check if empty
    if not url or not url.strip():
        return False, "L'URL ne peut pas être vide"

    url = url.strip()

    # Check length
    if len(url) > MAX_URL_LENGTH:
        return False, f"L'URL est trop longue (max {MAX_URL_LENGTH} caractères)"

    # Add https:// if missing
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    # Parse URL
    try:
        parsed = urlparse(url)
    except Exception as e:
        return False, f"Format d'URL invalide: {str(e)}"

    # Validate scheme
    if parsed.scheme not in ('http', 'https'):
        return False, "Le schéma doit être http ou https"

    # Validate hostname
    if not parsed.hostname:
        return False, "Nom d'hôte manquant"

    # Check for private/local addresses (SSRF protection)
    if _is_private_url(parsed.hostname):
        return False, "Les adresses locales/privées ne sont pas autorisées"

    # Validate hostname format
    if not _is_valid_hostname(parsed.hostname):
        return False, "Format d'hôte invalide"

    # Clean up URL
    sanitized = _sanitize_url(url, parsed)

    return True, sanitized


def _is_private_url(hostname: str) -> bool:
    """
    Check if the hostname resolves to a private/local address.

    Args:
        hostname: The hostname to check

    Returns:
        True if the address is private/local
    """
    # Check for localhost
    if hostname.lower() in ('localhost', '127.0.0.1', '::1'):
        return True

    # Check for common local domains
    if hostname.lower().endswith('.local') or hostname.lower().endswith('.localhost'):
        return True

    # Try to resolve and check IP
    try:
        import socket
        ip = socket.gethostbyname(hostname)

        # Check against private ranges
        for blocked_range in BLOCKED_RANGES:
            if '/' in blocked_range:
                if _ip_in_range(ip, blocked_range):
                    return True
            elif ip == blocked_range:
                return True

    except socket.gaierror:
        # Can't resolve - might be invalid but not necessarily private
        pass

    return False


def _ip_in_range(ip: str, cidr: str) -> bool:
    """
    Check if an IP is within a CIDR range.

    Args:
        ip: IP address string
        cidr: CIDR notation (e.g., '10.0.0.0/8')

    Returns:
        True if IP is in range
    """
    try:
        import ipaddress
        return ipaddress.ip_address(ip) in ipaddress.ip_network(cidr, strict=False)
    except:
        return False


def _is_valid_hostname(hostname: str) -> bool:
    """
    Validate hostname format.

    Args:
        hostname: The hostname to validate

    Returns:
        True if hostname is valid format
    """
    # Basic hostname validation
    if len(hostname) > 253:
        return False

    # Allow IP addresses
    try:
        import ipaddress
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        pass

    # Validate as hostname
    hostname_pattern = re.compile(
        r'^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)*'
        r'[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?$'
    )

    return bool(hostname_pattern.match(hostname))


def _sanitize_url(url: str, parsed) -> str:
    """
    Sanitize URL by removing unnecessary components.

    Args:
        url: Original URL
        parsed: Parsed URL object

    Returns:
        Sanitized URL
    """
    # Start with basic reconstruction
    sanitized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

    # Add query string if present (but be careful with sensitive params)
    if parsed.query:
        # Filter out potentially sensitive parameters
        sensitive_params = ['token', 'key', 'secret', 'password', 'auth', 'session']
        query_parts = parsed.query.split('&')
        safe_parts = []

        for part in query_parts:
            param_name = part.split('=')[0].lower() if '=' in part else ''
            if not any(s in param_name for s in sensitive_params):
                safe_parts.append(part)

        if safe_parts:
            sanitized += '?' + '&'.join(safe_parts)

    # Remove trailing slash for consistency
    sanitized = sanitized.rstrip('/')

    return sanitized


def sanitize_input(text: str, max_length: int = 500) -> str:
    """
    Sanitize user input text.

    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Strip whitespace
    text = text.strip()

    # Limit length
    if len(text) > max_length:
        text = text[:max_length]

    # Remove control characters
    text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')

    return text


def validate_metier(metier: str) -> Tuple[bool, str]:
    """
    Validate business type input.

    Args:
        metier: Business type string

    Returns:
        Tuple of (is_valid, sanitized_or_error)
    """
    if not metier or not metier.strip():
        return False, "Le métier ne peut pas être vide"

    sanitized = sanitize_input(metier, max_length=100)

    if len(sanitized) < 2:
        return False, "Le métier doit contenir au moins 2 caractères"

    return True, sanitized


def is_safe_port(port: int) -> bool:
    """
    Check if a port number is safe to access.

    Args:
        port: Port number

    Returns:
        True if port is safe
    """
    # Block common internal services
    unsafe_ports = {
        20, 21, 22, 23, 25, 53, 110, 111, 135, 139, 143,
        445, 512, 513, 514, 548, 556, 631, 993, 995, 1723,
        3306, 3389, 5900, 5901, 6000, 6001, 6665, 6666, 6667,
        6668, 6669, 6697
    }

    return port not in unsafe_ports and 1 <= port <= 65535
