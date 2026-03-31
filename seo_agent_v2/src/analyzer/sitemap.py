"""Sitemap and robots.txt analysis module."""

import re
import logging
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from ..errors.exceptions import NetworkError, ParsingError
from ..errors import retry_on_error

logger = logging.getLogger(__name__)


class SitemapAnalyzer:
    """Analyzes robots.txt and sitemap files for SEO compliance."""

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (compatible; SEO-Analyzer/1.0)'
        }

    @retry_on_error(max_retries=2, exceptions=(requests.RequestException,))
    def fetch_robots_txt(self, base_url: str) -> Dict:
        """Fetch and parse robots.txt file."""
        robots_url = urljoin(base_url, '/robots.txt')
        
        try:
            response = requests.get(
                robots_url,
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            
            result = {
                'url': robots_url,
                'exists': False,
                'status_code': response.status_code,
                'content': None,
                'directives': [],
                'sitemap_references': [],
                'user_agents': {},
                'errors': [],
                'warnings': []
            }
            
            if response.status_code == 200:
                result['exists'] = True
                result['content'] = response.text
                self._parse_robots_txt(result)
            elif response.status_code == 404:
                result['errors'].append('robots.txt not found')
            else:
                result['errors'].append(f'HTTP {response.status_code} when fetching robots.txt')
                
            return result
            
        except requests.RequestException as e:
            logger.error(f"Error fetching robots.txt: {e}")
            return {
                'url': robots_url,
                'exists': False,
                'error': str(e),
                'errors': [f'Failed to fetch: {str(e)}']
            }

    def _parse_robots_txt(self, result: Dict) -> None:
        """Parse robots.txt content and extract directives."""
        content = result['content']
        if not content:
            return
            
        lines = content.split('\n')
        current_user_agent = '*'
        user_agents = {}
        sitemap_refs = []
        directives = []
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
                
            # Parse directive
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()
                
                directive = {
                    'line': line_num,
                    'key': key,
                    'value': value,
                    'raw': line
                }
                directives.append(directive)
                
                if key == 'user-agent':
                    current_user_agent = value
                    if current_user_agent not in user_agents:
                        user_agents[current_user_agent] = {
                            'allow': [],
                            'disallow': [],
                            'crawl-delay': None
                        }
                elif key == 'sitemap':
                    sitemap_refs.append({
                        'line': line_num,
                        'url': value
                    })
                elif key == 'disallow' and current_user_agent in user_agents:
                    user_agents[current_user_agent]['disallow'].append(value)
                elif key == 'allow' and current_user_agent in user_agents:
                    user_agents[current_user_agent]['allow'].append(value)
                elif key == 'crawl-delay' and current_user_agent in user_agents:
                    try:
                        user_agents[current_user_agent]['crawl-delay'] = float(value)
                    except ValueError:
                        result['warnings'].append(f'Invalid crawl-delay value: {value}')
        
        result['directives'] = directives
        result['user_agents'] = user_agents
        result['sitemap_references'] = sitemap_refs
        
        # Validate robots.txt
        self._validate_robots_txt(result)

    def _validate_robots_txt(self, result: Dict) -> None:
        """Validate robots.txt for common issues."""
        content = result['content']
        
        if not content:
            result['errors'].append('Empty robots.txt file')
            return
            
        # Check for common issues
        if 'Disallow:' in content and 'Allow:' not in content:
            result['warnings'].append('Only Disallow directives found, no Allow rules')
            
        # Check for sitemap references
        if not result['sitemap_references']:
            result['warnings'].append('No Sitemap directive found')
            
        # Check for user-agent specificity
        if '*' not in result['user_agents'] and len(result['user_agents']) > 0:
            result['warnings'].append('No wildcard User-agent (*) found')
            
        # Check forcrawl-delay
        for user_agent, rules in result['user_agents'].items():
            if rules['crawl-delay'] and rules['crawl-delay'] < 1:
                result['warnings'].append(f'Low crawl-delay ({rules["crawl-delay"]}) for {user_agent}')

    @retry_on_error(max_retries=2, exceptions=(requests.RequestException,))
    def fetch_sitemap(self, base_url: str, sitemap_url: Optional[str] = None) -> Dict:
        """Fetch and parse sitemap file."""
        if not sitemap_url:
            sitemap_url = urljoin(base_url, '/sitemap.xml')
            
        try:
            response = requests.get(
                sitemap_url,
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            
            result = {
                'url': sitemap_url,
                'exists': False,
                'status_code': response.status_code,
                'type': None,  # 'sitemap', 'sitemap_index', or 'unknown'
                'urls': [],
                'last_modified': None,
                'errors': [],
                'warnings': [],
                'stats': {
                    'total_urls': 0,
                    'valid_urls': 0,
                    'invalid_urls': 0,
                    'urls_with_lastmod': 0,
                    'urls_with_priority': 0,
                    'urls_with_changefreq': 0
                }
            }
            
            if response.status_code == 200:
                result['exists'] = True
                self._parse_sitemap(response.text, result)
            elif response.status_code == 404:
                result['errors'].append('Sitemap not found')
            else:
                result['errors'].append(f'HTTP {response.status_code} when fetching sitemap')
                
            return result
            
        except requests.RequestException as e:
            logger.error(f"Error fetching sitemap: {e}")
            return {
                'url': sitemap_url,
                'exists': False,
                'error': str(e),
                'errors': [f'Failed to fetch: {str(e)}']
            }

    def _parse_sitemap(self, xml_content: str, result: Dict) -> None:
        """Parse sitemap XML content."""
        try:
            soup = BeautifulSoup(xml_content, 'xml')
            
            # Check if it's a sitemap index
            sitemap_tags = soup.find_all('sitemap')
            if sitemap_tags:
                result['type'] = 'sitemap_index'
                result['stats']['total_urls'] = len(sitemap_tags)
                
                for sitemap in sitemap_tags:
                    loc = sitemap.find('loc')
                    lastmod = sitemap.find('lastmod')
                    
                    if loc:
                        url_data = {
                            'url': loc.text.strip(),
                            'type': 'sitemap_reference',
                            'lastmod': lastmod.text.strip() if lastmod else None
                        }
                        result['urls'].append(url_data)
                        
            else:
                # Regular sitemap
                result['type'] = 'sitemap'
                url_tags = soup.find_all('url')
                result['stats']['total_urls'] = len(url_tags)
                
                for url_tag in url_tags:
                    loc = url_tag.find('loc')
                    lastmod = url_tag.find('lastmod')
                    changefreq = url_tag.find('changefreq')
                    priority = url_tag.find('priority')
                    
                    if loc:
                        url_data = {
                            'url': loc.text.strip(),
                            'type': 'url',
                            'lastmod': lastmod.text.strip() if lastmod else None,
                            'changefreq': changefreq.text.strip() if changefreq else None,
                            'priority': priority.text.strip() if priority else None
                        }
                        result['urls'].append(url_data)
                        
                        # Update stats
                        if lastmod:
                            result['stats']['urls_with_lastmod'] += 1
                        if changefreq:
                            result['stats']['urls_with_changefreq'] += 1
                        if priority:
                            result['stats']['urls_with_priority'] += 1
                            
                        # Validate URL
                        if self._validate_url(loc.text.strip()):
                            result['stats']['valid_urls'] += 1
                        else:
                            result['stats']['invalid_urls'] += 1
                            result['warnings'].append(f'Invalid URL in sitemap: {loc.text.strip()}')
            
            # Set last modified from sitemap if available
            if result['urls']:
                for url_data in result['urls']:
                    if url_data.get('lastmod'):
                        result['last_modified'] = url_data['lastmod']
                        break
                        
            # Validate sitemap
            self._validate_sitemap(result)
            
        except Exception as e:
            result['errors'].append(f'Failed to parse sitemap XML: {str(e)}')
            logger.error(f"Sitemap parsing error: {e}")

    def _validate_url(self, url: str) -> bool:
        """Validate a URL for sitemap inclusion."""
        try:
            parsed = urlparse(url)
            return bool(parsed.scheme and parsed.netloc)
        except:
            return False

    def _validate_sitemap(self, result: Dict) -> None:
        """Validate sitemap for common SEO issues."""
        stats = result['stats']
        
        # Check for too many URLs (limit is 50,000 per sitemap)
        if stats['total_urls'] > 50000:
            result['errors'].append(f'Sitemap contains {stats["total_urls"]} URLs (limit: 50,000)')
            
        # Check for URLs without lastmod
        if stats['urls_with_lastmod'] < stats['total_urls'] * 0.5:
            result['warnings'].append(f'Only {stats["urls_with_lastmod"]}/{stats["total_urls"]} URLs have lastmod')
            
        # Check for invalid URLs
        if stats['invalid_urls'] > 0:
            result['warnings'].append(f'{stats["invalid_urls"]} invalid URLs found in sitemap')
            
        # Check for empty sitemap
        if stats['total_urls'] == 0:
            result['errors'].append('Sitemap contains no URLs')
            
        # Check for duplicate URLs
        urls = [url_data['url'] for url_data in result['urls']]
        if len(urls) != len(set(urls)):
            duplicates = len(urls) - len(set(urls))
            result['warnings'].append(f'{duplicates} duplicate URLs found in sitemap')

    def analyze(self, base_url: str) -> Dict:
        """Perform comprehensive sitemap and robots.txt analysis."""
        logger.info(f"Analyzing sitemap and robots.txt for {base_url}")
        
        # Ensure base_url ends with /
        if not base_url.endswith('/'):
            base_url = base_url + '/'
            
        # Analyze robots.txt
        robots_analysis = self.fetch_robots_txt(base_url)
        
        # Analyze sitemap
        sitemap_analysis = self.fetch_sitemap(base_url)
        
        # If robots.txt contains sitemap references, analyze them
        sitemap_references = robots_analysis.get('sitemap_references', [])
        additional_sitemaps = []
        
        for ref in sitemap_references[:3]:  # Limit to 3 additional sitemaps
            sitemap_url = ref['url']
            if sitemap_url != sitemap_analysis.get('url'):
                additional = self.fetch_sitemap(base_url, sitemap_url)
                additional_sitemaps.append(additional)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            robots_analysis,
            sitemap_analysis,
            additional_sitemaps
        )
        
        return {
            'robots_txt': robots_analysis,
            'sitemap': sitemap_analysis,
            'additional_sitemaps': additional_sitemaps,
            'recommendations': recommendations,
            'score': self._calculate_score(robots_analysis, sitemap_analysis)
        }

    def _generate_recommendations(
        self,
        robots: Dict,
        sitemap: Dict,
        additional_sitemaps: List[Dict]
    ) -> List[Dict]:
        """Generate SEO recommendations based on analysis."""
        recommendations = []
        
        # Robots.txt recommendations
        if not robots.get('exists'):
            recommendations.append({
                'type': 'critical',
                'category': 'robots.txt',
                'message': 'Create a robots.txt file',
                'details': 'A robots.txt file helps guide search engine crawlers.',
                'priority': 1
            })
        else:
            if robots.get('warnings'):
                for warning in robots['warnings']:
                    recommendations.append({
                        'type': 'warning',
                        'category': 'robots.txt',
                        'message': warning,
                        'priority': 2
                    })
                    
        # Sitemap recommendations
        if not sitemap.get('exists'):
            recommendations.append({
                'type': 'critical',
                'category': 'sitemap',
                'message': 'Create a sitemap.xml file',
                'details': 'A sitemap helps search engines discover all your pages.',
                'priority': 1
            })
        else:
            if sitemap.get('warnings'):
                for warning in sitemap['warnings']:
                    recommendations.append({
                        'type': 'warning',
                        'category': 'sitemap',
                        'message': warning,
                        'priority': 2
                    })
                    
            stats = sitemap.get('stats', {})
            if stats.get('total_urls', 0) > 50000:
                recommendations.append({
                    'type': 'critical',
                    'category': 'sitemap',
                    'message': 'Split sitemap into multiple files',
                    'details': f'Sitemap has {stats["total_urls"]} URLs (max 50,000 per sitemap)',
                    'priority': 1
                })
                
        # Additional sitemaps
        for additional in additional_sitemaps:
            if additional.get('errors'):
                for error in additional['errors']:
                    recommendations.append({
                        'type': 'warning',
                        'category': 'sitemap',
                        'message': f'Error in referenced sitemap: {error}',
                        'priority': 2
                    })
                    
        # Sort by priority
        recommendations.sort(key=lambda x: x['priority'])
        
        return recommendations

    def _calculate_score(self, robots: Dict, sitemap: Dict) -> int:
        """Calculate a score from 0-100 for sitemap/robots.txt analysis."""
        score = 100
        
        # Robots.txt scoring
        if not robots.get('exists'):
            score -= 30
        else:
            if robots.get('errors'):
                score -= len(robots['errors']) * 10
            if robots.get('warnings'):
                score -= len(robots['warnings']) * 5
            if not robots.get('sitemap_references'):
                score -= 10
                
        # Sitemap scoring
        if not sitemap.get('exists'):
            score -= 40
        else:
            stats = sitemap.get('stats', {})
            
            if stats.get('total_urls', 0) == 0:
                score -= 30
            elif stats.get('invalid_urls', 0) > 0:
                score -= 15
                
            if stats.get('urls_with_lastmod', 0) < stats.get('total_urls', 0) * 0.5:
                score -= 10
                
            if sitemap.get('errors'):
                score -= len(sitemap['errors']) * 10
            if sitemap.get('warnings'):
                score -= len(sitemap['warnings']) * 5
                
        return max(0, min(100, score))