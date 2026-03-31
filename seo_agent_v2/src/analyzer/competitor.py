"""Competitor analysis module."""

import logging
from typing import Dict, List, Optional
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from ..fetcher import ContentFetcher
from ..errors.exceptions import NetworkError

logger = logging.getLogger(__name__)


class CompetitorAnalyzer:
    """Analyzes competitors in search results."""

    def __init__(self, fetcher: Optional[ContentFetcher] = None):
        self.fetcher = fetcher or ContentFetcher()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

    def get_top_competitors(self, keyword: str, num_results: int = 5) -> List[Dict]:
        """Fetch top competitors for a keyword from search results."""
        try:
            # Using DuckDuckGo Lite (no API key required)
            url = "https://lite.duckduckgo.com/lite/"
            params = {'q': keyword, 'kl': 'fr-fr'}

            response = requests.get(
                url,
                params=params,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')
            competitors = []

            results = soup.select('.result-link')[:num_results]

            for i, result in enumerate(results):
                link = result.get('href', '')
                title = result.get_text(strip=True)

                if link and 'duckduckgo' not in link:
                    competitors.append({
                        'rank': i + 1,
                        'url': link,
                        'title': title,
                        'domain': urlparse(link).netloc
                    })

            return competitors

        except requests.RequestException as e:
            logger.error(f"Error searching competitors for '{keyword}': {e}")
            return []

    def analyze_competitor_page(self, url: str) -> Dict:
        """Analyze a competitor's page for SEO metrics."""
        data = self.fetcher.fetch_page(url, use_cache=True)

        if data.get('error'):
            return {'error': data['error']}

        return {
            'url': url,
            'title': data.get('title', ''),
            'title_length': len(data.get('title') or ''),
            'meta_description': data.get('meta_description', ''),
            'meta_length': len(data.get('meta_description') or ''),
            'word_count': data.get('technical', {}).get('word_count', 0),
            'h1_count': len(data.get('headings', {}).get('h1', [])),
            'has_schema': data.get('technical', {}).get('has_canonical', False),
            'image_count': len(data.get('images', [])),
            'images_without_alt': sum(1 for img in data.get('images', []) if not img.get('has_alt')),
            'internal_links': len(data.get('links', {}).get('internal', [])),
            'external_links': len(data.get('links', {}).get('external', []))
        }

    def compare_with_competitors(self, my_page: Dict, competitors: List[Dict]) -> Dict:
        """Compare my page metrics with competitors."""
        if not competitors:
            return {'error': 'No competitors to compare'}

        # Filter out competitors with errors
        valid_competitors = [c for c in competitors if 'error' not in c]

        if not valid_competitors:
            return {'error': 'All competitor analyses failed'}

        stats = {
            'avg_title_length': sum(c.get('title_length', 0) for c in valid_competitors) / len(valid_competitors),
            'avg_meta_length': sum(c.get('meta_length', 0) for c in valid_competitors) / len(valid_competitors),
            'avg_word_count': sum(c.get('word_count', 0) for c in valid_competitors) / len(valid_competitors),
            'avg_image_count': sum(c.get('image_count', 0) for c in valid_competitors) / len(valid_competitors),
            'avg_internal_links': sum(c.get('internal_links', 0) for c in valid_competitors) / len(valid_competitors),
            'avg_h1_count': sum(c.get('h1_count', 0) for c in valid_competitors) / len(valid_competitors)
        }

        my_stats = {
            'title_length': my_page.get('title_length', 0),
            'meta_length': my_page.get('meta_length', 0),
            'word_count': my_page.get('word_count', 0),
            'image_count': my_page.get('image_count', 0),
            'internal_links': my_page.get('internal_links', 0),
            'h1_count': my_page.get('h1_count', 0)
        }

        comparison = {}
        for key, avg_val in stats.items():
            my_key = key.replace('avg_', '')
            my_val = my_stats.get(my_key, 0)

            if avg_val > 0:
                diff_pct = round(((my_val - avg_val) / avg_val) * 100, 1)
                comparison[my_key] = {
                    'mine': my_val,
                    'competitors_avg': round(avg_val, 1),
                    'difference_pct': diff_pct,
                    'status': 'above' if diff_pct > 10 else ('below' if diff_pct < -10 else 'average')
                }

        return {
            'comparison': comparison,
            'competitors_analyzed': len(valid_competitors),
            'statistics': stats
        }

    def analyze_keyword_competition(self, keyword: str, num_competitors: int = 5) -> Dict:
        """Full competition analysis for a keyword."""
        logger.info(f"Analyzing competition for keyword: {keyword}")

        competitors = self.get_top_competitors(keyword, num_competitors)
        logger.info(f"Found {len(competitors)} competitors")

        analyzed_competitors = []
        for comp in competitors:
            logger.info(f"Analyzing: {comp['domain']}")
            analysis = self.analyze_competitor_page(comp['url'])

            if 'error' not in analysis:
                comp['analysis'] = analysis
                analyzed_competitors.append(comp)
            else:
                logger.warning(f"Failed to analyze {comp['domain']}: {analysis['error']}")

        return {
            'keyword': keyword,
            'total_competitors': len(competitors),
            'analyzed_competitors': len(analyzed_competitors),
            'competitors': analyzed_competitors
        }
