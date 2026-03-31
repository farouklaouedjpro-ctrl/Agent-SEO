"""Technical SEO analysis module."""

import time
import json
import logging
from typing import Dict, Optional, List

import requests
from bs4 import BeautifulSoup

from ..errors.exceptions import NetworkError, ParsingError
from ..errors import retry_on_error
from .sitemap import SitemapAnalyzer
from .structured_data import StructuredDataValidator, SchemaValidationResult

logger = logging.getLogger(__name__)


class TechnicalAnalyzer:
    """Performs technical SEO analysis on web pages."""

    def __init__(self, pagespeed_api_key: Optional[str] = None):
        self.pagespeed_api_key = pagespeed_api_key
        self.structured_data_validator = StructuredDataValidator()

    @retry_on_error(max_retries=2, exceptions=(requests.RequestException,))
    def analyze_page_speed(self, url: str) -> Dict:
        """Analyze page speed via PageSpeed Insights API or locally."""
        if not self.pagespeed_api_key:
            return self._local_speed_analysis(url)

        try:
            api_url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
            params = {
                'url': url,
                'key': self.pagespeed_api_key,
                'strategy': 'mobile',
                'category': ['performance', 'accessibility', 'seo', 'best-practices']
            }

            response = requests.get(api_url, params=params, timeout=60)
            data = response.json()

            if 'lighthouseResult' in data:
                lr = data['lighthouseResult']
                return {
                    'performance_score': lr['categories'].get('performance', {}).get('score', 0) * 100,
                    'seo_score': lr['categories'].get('seo', {}).get('score', 0) * 100,
                    'accessibility_score': lr['categories'].get('accessibility', {}).get('score', 0) * 100,
                    'first_contentful_paint': lr['audits'].get('first-contentful-paint', {}).get('displayValue', 'N/A'),
                    'speed_index': lr['audits'].get('speed-index', {}).get('displayValue', 'N/A'),
                    'largest_contentful_paint': lr['audits'].get('largest-contentful-paint', {}).get('displayValue', 'N/A'),
                    'total_blocking_time': lr['audits'].get('total-blocking-time', {}).get('displayValue', 'N/A'),
                    'cumulative_layout_shift': lr['audits'].get('cumulative-layout-shift', {}).get('displayValue', 'N/A')
                }

        except Exception as e:
            logger.error(f"PageSpeed API error: {e}")
            return self._local_speed_analysis(url)

        return {}

    def _local_speed_analysis(self, url: str) -> Dict:
        """Perform local speed analysis without API."""
        try:
            start = time.time()
            response = requests.get(url, timeout=15)
            load_time = time.time() - start

            soup = BeautifulSoup(response.text, 'html.parser')

            scripts = len(soup.find_all('script', src=True))
            stylesheets = len(soup.find_all('link', attrs={'rel': 'stylesheet'}))
            images = len(soup.find_all('img'))
            html_size_kb = len(response.content) / 1024

            score = 100
            if load_time > 3:
                score -= 30
            elif load_time > 2:
                score -= 15
            elif load_time > 1:
                score -= 5

            if scripts > 10:
                score -= 20
            elif scripts > 5:
                score -= 10

            if html_size_kb > 500:
                score -= 15
            elif html_size_kb > 200:
                score -= 10

            return {
                'performance_score': max(0, score),
                'load_time_seconds': round(load_time, 2),
                'html_size_kb': round(html_size_kb, 1),
                'scripts_count': scripts,
                'stylesheets_count': stylesheets,
                'images_count': images,
                'note': 'Local analysis (PageSpeed API not configured)'
            }

        except Exception as e:
            logger.error(f"Local speed analysis error: {e}")
            return {'error': str(e)}

    def check_mobile_friendly(self, html: str) -> Dict:
        """Check mobile-friendliness of HTML content."""
        try:
            soup = BeautifulSoup(html, 'html.parser')
        except Exception as e:
            raise ParsingError(f"Failed to parse HTML: {e}")

        viewport = soup.find('meta', attrs={'name': 'viewport'})
        has_viewport = bool(viewport)
        viewport_content = viewport.get('content', '') if viewport else ''

        proper_viewport = 'width=device-width' in viewport_content

        styles = soup.find_all('style')
        has_media_queries = any('@media' in (style.string or '') for style in styles)

        images = soup.find_all('img')
        responsive_images = sum(
            1 for img in images
            if img.get('srcset') or 'max-width' in str(img.get('style', ''))
        )

        mobile_score = 0
        if has_viewport:
            mobile_score += 40
        if proper_viewport:
            mobile_score += 30
        if has_media_queries:
            mobile_score += 20
        if responsive_images > 0:
            mobile_score += 10

        return {
            'mobile_friendly_score': mobile_score,
            'has_viewport_meta': has_viewport,
            'proper_viewport': proper_viewport,
            'has_media_queries': has_media_queries,
            'responsive_images': responsive_images,
            'is_mobile_friendly': mobile_score >= 70
        }

    def analyze_security(self, url: str) -> Dict:
        """Analyze security aspects of URL."""
        is_https = url.startswith('https://')

        from urllib.parse import urlparse
        parsed = urlparse(url)

        return {
            'https_enabled': is_https,
            'domain': parsed.netloc,
            'has_www': parsed.netloc.startswith('www.'),
            'security_score': 100 if is_https else 0,
            'recommendations': [] if is_https else ['Enable SSL/TLS certificate']
        }

    def analyze_schemas(self, html: str) -> Dict:
        """Detect and validate structured data schemas (JSON-LD, Microdata, RDFa)."""
        try:
            soup = BeautifulSoup(html, 'html.parser')
        except Exception as e:
            raise ParsingError(f"Failed to parse HTML: {e}")

        schemas = {
            'json_ld_types': [],
            'json_ld_data': [],  # Raw JSON-LD data for validation
            'microdata': [],
            'rdfa': []
        }

        # JSON-LD
        for script in soup.find_all('script', attrs={'type': 'application/ld+json'}):
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    schemas['json_ld_types'].append(data.get('@type', 'Unknown'))
                    schemas['json_ld_data'].append(data)
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            schemas['json_ld_types'].append(item.get('@type', 'Unknown'))
                            schemas['json_ld_data'].append(item)
            except json.JSONDecodeError:
                pass

        # Microdata
        for item in soup.find_all(attrs={'itemtype': True}):
            itemtype = item.get('itemtype', '')
            if 'schema.org' in itemtype:
                schemas['microdata'].append(itemtype.split('/')[-1])

        # Validate structured data
        validation_data = None
        if schemas['json_ld_data']:
            validation_data = self.structured_data_validator.validate_all_schemas(schemas['json_ld_data'])

        return {
            'has_structured_data': len(schemas['json_ld_types']) > 0 or len(schemas['microdata']) > 0,
            'schemas_found': schemas,
            'schema_count': len(schemas['json_ld_types']) + len(schemas['microdata']),
            'validation': validation_data
        }

    def analyze_page(self, url: str, html: str) -> Dict:
        """Perform complete technical analysis on a page."""
        return {
            'speed': self.analyze_page_speed(url),
            'mobile': self.check_mobile_friendly(html),
            'security': self.analyze_security(url),
            'schemas': self.analyze_schemas(html)
        }

    def analyze_sitemap_robots(self, base_url: str) -> Dict:
        """Analyze sitemap.xml and robots.txt files."""
        try:
            sitemap_analyzer = SitemapAnalyzer()
            return sitemap_analyzer.analyze(base_url)
        except Exception as e:
            logger.error(f"Sitemap/robots analysis error: {e}")
            return {
                'error': str(e),
                'robots_txt': {'error': str(e)},
                'sitemap': {'error': str(e)},
                'recommendations': [],
                'score': 0
            }
