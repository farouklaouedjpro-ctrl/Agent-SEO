"""Content fetching module with rate limiting and caching."""

import time
import logging
from typing import Dict, Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from ..errors.exceptions import (
    NetworkError,
    RateLimitError,
    ParsingError,
    ValidationError
)
from ..errors import retry_on_error, RateLimiter, CircuitBreaker
from ..cache import CacheManager

logger = logging.getLogger(__name__)


class ContentFetcher:
    """Fetches and parses web content with error handling and caching."""

    def __init__(
        self,
        timeout: int = 15,
        max_retries: int = 3,
        retry_delay: float = 2.0,
        user_agent: str = None,
        rate_limit: int = 30,
        cache: Optional[CacheManager] = None
    ):
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self.headers = {
            'User-Agent': user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7',
        }

        self.session = requests.Session()
        self.session.headers.update(self.headers)

        # Rate limiting
        self.rate_limiter = RateLimiter(requests_per_minute=rate_limit)

        # Circuit breaker
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            reset_timeout=60,
            name="content_fetcher"
        )

        # Cache
        self.cache = cache

    def validate_url(self, url: str) -> str:
        """Validate and normalize URL."""
        import re

        if not url:
            raise ValidationError("URL cannot be empty")

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        parsed = urlparse(url)

        # Check netloc exists and looks like a valid domain
        if not parsed.netloc or len(parsed.netloc) < 3:
            raise ValidationError(f"Invalid URL: {url}")

        # Basic domain validation (must contain at least one dot for TLD)
        domain_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}$'
        domain = parsed.netloc.split(':')[0]  # Remove port if present
        if not re.match(domain_pattern, domain):
            raise ValidationError(f"Invalid URL domain: {domain}")

        return url

    def _check_circuit(self):
        """Check if circuit breaker allows request."""
        if not self.circuit_breaker.can_execute():
            retry_after = self.circuit_breaker.get_retry_after()
            raise NetworkError(
                f"Circuit breaker open, service unavailable. Retry after {retry_after}s",
                retry_after=retry_after
            )

    @retry_on_error(max_retries=3, delay=1.0, exceptions=(requests.RequestException,))
    def _fetch_raw(self, url: str) -> requests.Response:
        """Make HTTP request with retry logic."""
        self._check_circuit()

        # Wait for rate limiter
        if not self.rate_limiter.acquire(timeout=60):
            raise RateLimitError(retry_after=60)

        try:
            response = self.session.get(
                url,
                timeout=self.timeout,
                allow_redirects=True
            )
            response.raise_for_status()
            self.circuit_breaker.record_success()
            return response

        except requests.Timeout as e:
            self.circuit_breaker.record_failure()
            raise NetworkError(f"Timeout after {self.timeout}s", url=url)

        except requests.ConnectionError as e:
            self.circuit_breaker.record_failure()
            raise NetworkError(f"Connection error: {str(e)}", url=url)

        except requests.HTTPError as e:
            self.circuit_breaker.record_failure()
            status_code = e.response.status_code if e.response else None

            if status_code == 429:
                retry_after = int(e.response.headers.get('Retry-After', 60))
                raise RateLimitError(retry_after=retry_after)

            raise NetworkError(
                f"HTTP {status_code}: {str(e)}",
                url=url,
                status_code=status_code
            )

    def _parse_html(self, html: str, url: str) -> Dict:
        """Parse HTML and extract SEO-relevant data."""
        try:
            soup = BeautifulSoup(html, 'html.parser')
        except Exception as e:
            raise ParsingError(f"Failed to parse HTML: {str(e)}", url=url)

        result = {
            'url': url,
            'title': None,
            'meta_description': None,
            'headings': {},
            'images': [],
            'links': {'internal': [], 'external': [], 'broken': []},
            'content_text': None,
            'technical': {}
        }

        # Title
        title_tag = soup.find('title')
        result['title'] = title_tag.get_text(strip=True) if title_tag else None

        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        result['meta_description'] = meta_desc.get('content', '') if meta_desc else None

        # Headings
        for level in range(1, 7):
            headings = soup.find_all(f'h{level}')
            if headings:
                result['headings'][f'h{level}'] = [h.get_text(strip=True) for h in headings[:5]]

        # Images
        for img in soup.find_all('img')[:20]:
            img_data = {
                'src': img.get('src', ''),
                'alt': img.get('alt', ''),
                'has_alt': bool(img.get('alt', '').strip())
            }
            result['images'].append(img_data)

        # Links
        parsed_base = urlparse(url)
        for link in soup.find_all('a', href=True)[:50]:
            href = link.get('href', '')
            if href.startswith(('javascript:', 'mailto:', 'tel:')):
                continue

            full_url = urljoin(url, href)
            parsed = urlparse(full_url)

            link_data = {
                'url': full_url,
                'text': link.get_text(strip=True)[:50],
                'rel': link.get('rel', [])
            }

            if parsed.netloc == parsed_base.netloc:
                result['links']['internal'].append(link_data)
            else:
                result['links']['external'].append(link_data)

        # Content text (cleaned)
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        result['content_text'] = soup.get_text(separator='\n', strip=True)[:5000]

        # Technical info
        result['technical'] = {
            'has_charset': bool(soup.find('meta', attrs={'charset': True})),
            'has_viewport': bool(soup.find('meta', attrs={'name': 'viewport'})),
            'has_favicon': bool(soup.find('link', attrs={'rel': 'icon'})),
            'has_canonical': bool(soup.find('link', attrs={'rel': 'canonical'})),
            'has_robots': bool(soup.find('meta', attrs={'name': 'robots'})),
            'word_count': len(result['content_text'].split()) if result['content_text'] else 0,
            'https': url.startswith('https://')
        }

        return result

    def fetch_page(self, url: str, use_cache: bool = True) -> Dict:
        """Fetch and parse a web page with caching support."""
        url = self.validate_url(url)

        # Check cache first
        if use_cache and self.cache:
            cached = self.cache.get("pages", url)
            if cached:
                logger.info(f"Cache hit for {url}")
                return cached

        result = {
            'url': url,
            'status_code': None,
            'load_time': None,
            'error': None,
            'html': None,  # Store raw HTML
            **self._parse_html('', url)  # Initialize with empty parsed data
        }

        try:
            start_time = time.time()
            response = self._fetch_raw(url)
            result['load_time'] = round(time.time() - start_time, 3)
            result['status_code'] = response.status_code
            result['html'] = response.text  # Store raw HTML for technical analysis

            # Parse the HTML
            parsed = self._parse_html(response.text, url)
            result.update(parsed)

            # Cache successful result
            if use_cache and self.cache and result['status_code'] == 200:
                self.cache.set("pages", url, result)

        except NetworkError as e:
            result['error'] = e.message
            result['status_code'] = e.details.get('status_code')

        except RateLimitError as e:
            result['error'] = str(e)
            logger.warning(f"Rate limit hit while fetching {url}")

        except ValidationError as e:
            result['error'] = str(e)

        except Exception as e:
            result['error'] = f"Unexpected error: {str(e)}"
            logger.error(f"Unexpected error fetching {url}: {e}")

        return result

    def close(self):
        """Close the session."""
        self.session.close()
