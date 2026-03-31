"""Backlink analysis module with API integration support."""

import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from ..errors.exceptions import NetworkError
from ..errors import retry_on_error

logger = logging.getLogger(__name__)


@dataclass
class BacklinkData:
    """Data structure for a single backlink."""
    source_url: str
    source_domain: str
    target_url: str
    anchor_text: str
    link_type: str  # 'dofollow', 'nofollow', 'ugc', 'sponsored'
    first_seen: Optional[str] = None
    last_seen: Optional[str] = None
    domain_authority: Optional[int] = None
    page_authority: Optional[int] = None


@dataclass
class BacklinkProfile:
    """Overall backlink profile for a domain."""
    domain: str
    total_backlinks: int
    unique_domains: int
    domain_authority: Optional[int] = None
    spam_score: Optional[float] = None
    follow_ratio: Optional[float] = None
    top_anchors: List[Dict] = None
    top_linked_pages: List[Dict] = None
    recent_backlinks: List[BacklinkData] = None
    lost_backlinks: List[BacklinkData] = None


class BacklinkAnalyzer:
    """Analyzes backlink profiles using various API providers."""

    # API configurations for different providers
    API_CONFIGS = {
        'ahrefs': {
            'base_url': 'https://api.ahrefs.com/v3',
            'endpoints': {
                'backlinks': '/site-explorer/backlinks',
                'refdomains': '/site-explorer/refdomains',
                'anchors': '/site-explorer/anchors'
            }
        },
        'semrush': {
            'base_url': 'https://api.semrush.com',
            'endpoints': {
                'backlinks': '/backlinks',
                'refdomains': '/refdomains'
            }
        },
        'moz': {
            'base_url': 'https://lsapi.seomoz.com/v2',
            'endpoints': {
                'links': '/links',
                'url_metrics': '/url-metrics'
            }
        }
    }

    def __init__(
        self,
        api_provider: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30
    ):
        self.api_provider = api_provider
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        
        if api_provider and api_key:
            self._configure_api_auth()

    def _configure_api_auth(self):
        """Configure API authentication based on provider."""
        if self.api_provider == 'ahrefs':
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_key}'
            })
        elif self.api_provider == 'semrush':
            self.session.params = {'key': self.api_key}
        elif self.api_provider == 'moz':
            self.session.headers.update({
                'Authorization': f'Basic {self.api_key}'
            })

    @retry_on_error(max_retries=2, exceptions=(requests.RequestException,))
    def analyze_backlinks(
        self,
        domain: str,
        limit: int = 100,
        include_lost: bool = True
    ) -> Dict:
        """
        Analyze backlinks for a domain.
        
        Args:
            domain: Domain to analyze (without protocol)
            limit: Maximum number of backlinks to retrieve
            include_lost: Whether to include lost backlinks
            
        Returns:
            Dictionary with backlink analysis results
        """
        domain = self._normalize_domain(domain)
        
        logger.info(f"Analyzing backlinks for {domain} using {self.api_provider or 'basic analysis'}")
        
        if self.api_provider and self.api_key:
            return self._analyze_via_api(domain, limit, include_lost)
        else:
            return self._analyze_basic(domain, limit)

    def _normalize_domain(self, domain: str) -> str:
        """Normalize domain input."""
        # Remove protocol and www
        domain = domain.replace('https://', '').replace('http://', '').replace('www.', '')
        # Remove trailing slash
        domain = domain.rstrip('/')
        return domain

    def _analyze_via_api(self, domain: str, limit: int, include_lost: bool) -> Dict:
        """Analyze backlinks using configured API."""
        try:
            if self.api_provider == 'ahrefs':
                return self._analyze_ahrefs(domain, limit, include_lost)
            elif self.api_provider == 'semrush':
                return self._analyze_semrush(domain, limit, include_lost)
            elif self.api_provider == 'moz':
                return self._analyze_moz(domain, limit, include_lost)
            else:
                raise ValueError(f"Unsupported API provider: {self.api_provider}")
        except Exception as e:
            logger.error(f"API analysis failed: {e}")
            return {
                'error': str(e),
                'domain': domain,
                'provider': self.api_provider,
                'fallback_used': True,
                **self._analyze_basic(domain, limit)
            }

    def _analyze_ahrefs(self, domain: str, limit: int, include_lost: bool) -> Dict:
        """Analyze using Ahrefs API."""
        config = self.API_CONFIGS['ahrefs']
        base_url = config['base_url']
        
        # Get backlinks
        backlinks_url = f"{base_url}{config['endpoints']['backlinks']}"
        params = {
            'target': domain,
            'target_type': 'domain',
            'limit': limit,
            'order_by': 'ahrefs_rank:desc'
        }
        
        response = self.session.get(backlinks_url, params=params, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        
        # Parse backlinks
        backlinks = []
        for item in data.get('backlinks', []):
            backlinks.append(BacklinkData(
                source_url=item.get('url_from', ''),
                source_domain=urlparse(item.get('url_from', '')).netloc,
                target_url=item.get('url_to', ''),
                anchor_text=item.get('anchor', ''),
                link_type=self._determine_link_type(item),
                first_seen=item.get('first_seen'),
                last_seen=item.get('last_seen')
            ))
        
        # Get referring domains
        refdomains_url = f"{base_url}{config['endpoints']['refdomains']}"
        refdomains_response = self.session.get(refdomains_url, params={'target': domain}, timeout=self.timeout)
        refdomains_data = refdomains_response.json()
        
        # Get anchors
        anchors_url = f"{base_url}{config['endpoints']['anchors']}"
        anchors_response = self.session.get(anchors_url, params={'target': domain, 'limit': 10}, timeout=self.timeout)
        anchors_data = anchors_response.json()
        
        # Build profile
        profile = BacklinkProfile(
            domain=domain,
            total_backlinks=data.get('stats', {}).get('backlinks', 0),
            unique_domains=refdomains_data.get('stats', {}).get('refdomains', 0),
            top_anchors=[{'anchor': a.get('anchor'), 'count': a.get('backlinks')} 
                        for a in anchors_data.get('anchors', [])[:10]],
            recent_backlinks=backlinks[:20]
        )
        
        return self._format_profile(profile)

    def _analyze_semrush(self, domain: str, limit: int, include_lost: bool) -> Dict:
        """Analyze using SEMrush API."""
        config = self.API_CONFIGS['semrush']
        base_url = config['base_url']
        
        # SEMrush uses different endpoint structure
        endpoint = f"{base_url}{config['endpoints']['backlinks']}"
        params = {
            'type': 'backlinks_overview',
            'target': domain,
            'target_type': 'root_domain',
            'display_limit': limit
        }
        
        response = self.session.get(endpoint, params=params, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        
        # Parse SEMrush response
        profile = BacklinkProfile(
            domain=domain,
            total_backlinks=data.get('backlinks', 0),
            unique_domains=data.get('ref_domains', 0),
            domain_authority=data.get('authority_score'),
            spam_score=data.get('toxic_score'),
            follow_ratio=self._calculate_follow_ratio(data)
        )
        
        return self._format_profile(profile)

    def _analyze_moz(self, domain: str, limit: int, include_lost: bool) -> Dict:
        """Analyze using Moz API."""
        config = self.API_CONFIGS['moz']
        base_url = config['base_url']
        
        # Get URL metrics
        metrics_url = f"{base_url}{config['endpoints']['url_metrics']}"
        params = {'url': f'https://{domain}'}
        
        response = self.session.get(metrics_url, params=params, timeout=self.timeout)
        response.raise_for_status()
        metrics_data = response.json()
        
        # Get links
        links_url = f"{base_url}{config['endpoints']['links']}"
        links_params = {
            'scope': 'domain',
            'target': domain,
            'limit': limit
        }
        
        links_response = self.session.get(links_url, params=links_params, timeout=self.timeout)
        links_data = links_response.json()
        
        # Parse Moz response
        profile = BacklinkProfile(
            domain=domain,
            total_backlinks=metrics_data.get('external_pages', 0),
            unique_domains=metrics_data.get('root_domains', 0),
            domain_authority=metrics_data.get('domain_authority'),
            spam_score=metrics_data.get('spam_score'),
            top_linked_pages=[{'url': link.get('url'), 'authority': link.get('page_authority')}
                            for link in links_data.get('results', [])[:10]]
        )
        
        return self._format_profile(profile)

    def _analyze_basic(self, domain: str, limit: int) -> Dict:
        """Basic backlink analysis without API."""
        # Note: This is a placeholder implementation
        # In production, you would crawl the web or use public datasets
        
        logger.warning(f"Using basic backlink analysis for {domain} (no API configured)")
        
        # Return mock data structure
        return {
            'domain': domain,
            'total_backlinks': 0,
            'unique_domains': 0,
            'domain_authority': None,
            'spam_score': None,
            'follow_ratio': None,
            'top_anchors': [],
            'top_linked_pages': [],
            'recent_backlinks': [],
            'provider': 'basic',
            'note': 'Limited data - configure API for detailed analysis',
            'recommendations': [
                {
                    'type': 'info',
                    'message': 'Configure API for detailed backlink analysis',
                    'details': 'Configure Ahrefs, SEMrush, or Moz API for detailed backlink analysis',
                    'priority': 2
                },
                {
                    'type': 'info',
                    'message': 'Backlink data helps identify link building opportunities',
                    'details': 'Backlink data helps identify link building opportunities',
                    'priority': 3
                },
                {
                    'type': 'info',
                    'message': 'Monitor competitor backlinks',
                    'details': 'Monitor competitor backlinks to find new linking opportunities',
                    'priority': 3
                }
            ]
        }

    def _determine_link_type(self, link_data: Dict) -> str:
        """Determine link type from API data."""
        if link_data.get('link_type') == 'nofollow':
            return 'nofollow'
        elif link_data.get('link_type') == 'redirect':
            return 'redirect'
        else:
            return 'dofollow'

    def _calculate_follow_ratio(self, data: Dict) -> float:
        """Calculate follow/nofollow ratio."""
        total = data.get('backlinks', 0)
        nofollow = data.get('nofollow_backlinks', 0)
        if total > 0:
            return round((total - nofollow) / total, 2)
        return 0.0

    def _format_profile(self, profile: BacklinkProfile) -> Dict:
        """Format backlink profile for output."""
        return {
            'domain': profile.domain,
            'total_backlinks': profile.total_backlinks,
            'unique_domains': profile.unique_domains,
            'domain_authority': profile.domain_authority,
            'spam_score': profile.spam_score,
            'follow_ratio': profile.follow_ratio,
            'top_anchors': profile.top_anchors or [],
            'top_linked_pages': profile.top_linked_pages or [],
            'recent_backlinks': [
                {
                    'source_url': bl.source_url,
                    'source_domain': bl.source_domain,
                    'anchor_text': bl.anchor_text,
                    'link_type': bl.link_type
                }
                for bl in (profile.recent_backlinks or [])[:10]
            ],
            'lost_backlinks': [
                {
                    'source_url': bl.source_url,
                    'source_domain': bl.source_domain,
                    'anchor_text': bl.anchor_text
                }
                for bl in (profile.lost_backlinks or [])[:10]
            ],
            'score': self._calculate_backlink_score(profile),
            'recommendations': self._generate_recommendations(profile)
        }

    def _calculate_backlink_score(self, profile: BacklinkProfile) -> int:
        """Calculate backlink quality score (0-100)."""
        score = 50  # Base score
        
        # Adjust based on metrics
        if profile.total_backlinks > 1000:
            score += 20
        elif profile.total_backlinks > 100:
            score += 10
        
        if profile.unique_domains > 50:
            score += 15
        elif profile.unique_domains > 10:
            score += 5
        
        if profile.domain_authority:
            if profile.domain_authority > 70:
                score += 15
            elif profile.domain_authority > 40:
                score += 5
        
        if profile.spam_score and profile.spam_score > 60:
            score -= 30
        
        if profile.follow_ratio and profile.follow_ratio > 0.8:
            score += 10
        
        return max(0, min(100, score))

    def _generate_recommendations(self, profile: BacklinkProfile) -> List[Dict]:
        """Generate backlink improvement recommendations."""
        recommendations = []
        
        if profile.total_backlinks < 100:
            recommendations.append({
                'type': 'critical',
                'message': 'Low backlink count',
                'details': 'Focus on building quality backlinks through content marketing and outreach',
                'priority': 1
            })
        
        if profile.unique_domains < 20:
            recommendations.append({
                'type': 'warning',
                'message': 'Limited referring domains',
                'details': 'Diversify your backlink sources to improve domain authority',
                'priority': 2
            })
        
        if profile.spam_score and profile.spam_score > 30:
            recommendations.append({
                'type': 'error',
                'message': 'High spam score detected',
                'details': 'Review and disavow toxic backlinks using Google Disavow Tool',
                'priority': 1
            })
        
        if profile.follow_ratio and profile.follow_ratio < 0.5:
            recommendations.append({
                'type': 'warning',
                'message': 'Low follow link ratio',
                'details': 'Many nofollow links - focus on earning editorial dofollow links',
                'priority': 3
            })
        
        # Sort by priority
        recommendations.sort(key=lambda x: x['priority'])
        
        return recommendations

    def get_competitor_backlinks(
        self,
        domain: str,
        competitors: List[str],
        limit: int = 50
    ) -> Dict:
        """
        Get backlinks that competitors have but the target domain doesn't.
        This helps identify link building opportunities.
        """
        if not self.api_provider or not self.api_key:
            return {
                'error': 'API not configured',
                'note': 'Configure Ahrefs or SEMrush API for competitor backlink analysis'
            }
        
        # This is a simplified implementation
        # In practice, you would compare backlink profiles
        
        return {
            'domain': domain,
            'competitors': competitors,
            'opportunities': [],
            'note': 'Competitor backlink gap analysis requires API access'
        }