"""
Analysis component for SEO Agent Streamlit app.
Integrates with the existing SEO agent v2 backend.
"""

import os
import sys
import logging
from typing import Dict, Optional
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SEOAnalyzer:
    """
    Wrapper class for the SEO Agent v2 that provides
    a simplified interface for Streamlit.
    """

    def __init__(self):
        """Initialize the SEO analyzer with the agent backend."""
        self._agent = None
        self._initialized = False

    def _init_agent(self):
        """Lazy initialization of the SEO agent."""
        if self._agent is None:
            try:
                # Import SEO agent modules
                from dotenv import load_dotenv
                load_dotenv()

                # Add seo_agent_v2 to path
                seo_agent_path = Path(__file__).parent.parent.parent / "seo_agent_v2"
                if str(seo_agent_path) not in sys.path:
                    sys.path.insert(0, str(seo_agent_path))

                from main import SEOAgent, load_config

                # Load configuration
                config_path = seo_agent_path / "config" / "settings.yaml"
                if config_path.exists():
                    config = load_config(str(config_path))
                else:
                    config = load_config()

                # Initialize agent
                self._agent = SEOAgent(config)
                self._initialized = True
                logger.info("SEO Agent initialized successfully")

            except ImportError as e:
                logger.error(f"Failed to import SEO agent: {e}")
                raise Exception(
                    "Impossible de charger l'agent SEO. "
                    "Vérifiez que les dépendances sont installées."
                )
            except Exception as e:
                logger.error(f"Failed to initialize SEO agent: {e}")
                raise Exception(f"Erreur d'initialisation: {str(e)}")

    def quick_analysis(self, url: str, metier: str) -> Dict:
        """
        Run a quick analysis (homepage only).

        Args:
            url: Website URL to analyze
            metier: Business type/specialty

        Returns:
            Dictionary with analysis results
        """
        self._init_agent()

        try:
            # Analyze only homepage
            result = self._agent.analyze_page(url, "Accueil", metier)

            # Calculate simple score
            score = self._calculate_quick_score(result)

            return {
                'url': url,
                'metier': metier,
                'analysis_type': 'quick',
                'page_results': {'Accueil': result},
                'global_score': score,
                'timestamp': self._get_timestamp()
            }

        except Exception as e:
            logger.error(f"Quick analysis failed: {e}")
            raise Exception(f"Erreur lors de l'analyse rapide: {str(e)}")

    def technical_analysis(self, url: str) -> Dict:
        """
        Run technical analysis only.

        Args:
            url: Website URL to analyze

        Returns:
            Dictionary with technical analysis results
        """
        self._init_agent()

        try:
            # Fetch content
            content = self._agent.fetcher.fetch_page(url)

            if content.get('error'):
                raise Exception(content['error'])

            # Technical analysis
            tech = self._agent.tech_analyzer
            speed = tech.analyze_page_speed(url)
            mobile = tech.check_mobile_friendly(content.get('html', '') or content.get('content_text', ''))
            security = tech.analyze_security(url)
            schemas = tech.analyze_schemas(content.get('html', '') or content.get('content_text', ''))

            # Sitemap and robots
            from urllib.parse import urlparse
            parsed_url = urlparse(url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}/"
            sitemap_robots = tech.analyze_sitemap_robots(base_url)

            page_result = {
                'page_name': 'Accueil',
                'url': url,
                'content': content,
                'speed': speed,
                'mobile': mobile,
                'security': security,
                'schemas': schemas,
                'sitemap_robots': sitemap_robots
            }

            score = self._calculate_tech_score(speed, mobile, security, schemas)

            return {
                'url': url,
                'analysis_type': 'technical',
                'page_results': {'Accueil': page_result},
                'global_score': score,
                'timestamp': self._get_timestamp()
            }

        except Exception as e:
            logger.error(f"Technical analysis failed: {e}")
            raise Exception(f"Erreur lors de l'analyse technique: {str(e)}")

    def full_analysis(self, url: str, metier: str) -> Dict:
        """
        Run complete analysis.

        Args:
            url: Website URL to analyze
            metier: Business type/specialty

        Returns:
            Dictionary with full analysis results
        """
        self._init_agent()

        try:
            # Run full analysis
            results = self._agent.run_full_analysis(url, metier)

            # Calculate global score from report
            global_score = self._extract_score_from_report(results.get('report', ''))

            # Add timestamp
            results['timestamp'] = self._get_timestamp()
            results['analysis_type'] = 'full'
            results['global_score'] = global_score

            return results

        except Exception as e:
            logger.error(f"Full analysis failed: {e}")
            raise Exception(f"Erreur lors de l'analyse complète: {str(e)}")

    def _calculate_quick_score(self, page_result: Dict) -> int:
        """Calculate a simple score from quick analysis."""
        score = 50  # Base score

        # Performance
        speed = page_result.get('speed', {})
        perf = speed.get('performance_score')
        if isinstance(perf, (int, float)):
            score = (score + perf) / 2

        # Mobile friendly
        mobile = page_result.get('mobile', {})
        if mobile.get('is_mobile_friendly'):
            score += 10

        # Content checks
        content = page_result.get('content', {})
        if content.get('title'):
            score += 5
        if content.get('meta_description'):
            score += 5

        return min(100, max(0, int(score)))

    def _calculate_tech_score(self, speed: Dict, mobile: Dict,
                              security: Dict, schemas: Dict) -> int:
        """Calculate technical score from components."""
        score = 0
        factors = 0

        # Performance (30%)
        perf = speed.get('performance_score')
        if isinstance(perf, (int, float)):
            score += perf * 0.3
            factors += 0.3

        # Mobile (25%)
        if mobile.get('is_mobile_friendly'):
            score += 75 * 0.25
        else:
            score += 30 * 0.25
        factors += 0.25

        # Security (25%)
        if security.get('https'):
            score += 80 * 0.25
        else:
            score += 20 * 0.25
        factors += 0.25

        # Schemas (20%)
        schema_count = schemas.get('schema_count', 0)
        if schema_count > 0:
            score += min(100, schema_count * 20) * 0.2
        factors += 0.2

        if factors > 0:
            return int(score / factors)
        return 50

    def _extract_score_from_report(self, report: str) -> int:
        """Extract score from LLM-generated report."""
        import re

        # Look for score pattern in report
        patterns = [
            r'(\d{1,3})/100',
            r'score[:\s]*(\d{1,3})',
            r'(\d{1,3})\s*/\s*100'
        ]

        for pattern in patterns:
            match = re.search(pattern, report, re.IGNORECASE)
            if match:
                score = int(match.group(1))
                if 0 <= score <= 100:
                    return score

        return 50  # Default score

    def _get_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime
        return datetime.now().isoformat()

    def close(self):
        """Clean up resources."""
        if self._agent:
            try:
                self._agent.close()
            except:
                pass
