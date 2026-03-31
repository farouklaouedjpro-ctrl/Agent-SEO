#!/usr/bin/env python3
"""SEO Agent v2 - Main entry point with modular architecture."""

import os
import sys
import yaml
import logging
import traceback
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv
load_dotenv()  # load .env file

from src.fetcher import ContentFetcher
from src.analyzer import TechnicalAnalyzer, CompetitorAnalyzer, KeywordDatabase, BacklinkAnalyzer, ContentSuggestionEngine
from src.cache import CacheManager
from src.reporter import ReportGenerator
from src.llm import LLMAnalyzer
from src.errors.exceptions import SEOAgentError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/settings.yaml") -> Dict:
    """Load configuration from YAML file."""
    config_file = Path(config_path)

    if not config_file.exists():
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return get_default_config()

    with open(config_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def get_default_config() -> Dict:
    """Return default configuration."""
    return {
        'llm': {
            'provider': 'groq',
            'model': 'llama-3.1-8b-instant',
            'temperature': 0.3
        },
        'cache': {
            'enabled': True,
            'ttl_seconds': 3600,
            'max_size_mb': 100,
            'directory': '.cache'
        },
        'fetcher': {
            'timeout': 15,
            'max_retries': 3,
            'rate_limit_per_minute': 30
        },
        'pages': [
            {'name': 'Accueil', 'path': ''},
            {'name': 'À propos', 'path': '/about'},
            {'name': 'Services', 'path': '/services'},
            {'name': 'Contact', 'path': '/contact'}
        ]
    }


class SEOAgent:
    """Main SEO Agent class orchestrating all modules."""

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or load_config()
        self._initialize_components()

    def _initialize_components(self):
        """Initialize all agent components."""
        # Cache
        cache_config = self.config.get('cache', {})
        self.cache = CacheManager(
            cache_dir=cache_config.get('directory', '.cache'),
            ttl_seconds=cache_config.get('ttl_seconds', 3600),
            max_size_mb=cache_config.get('max_size_mb', 100),
            enabled=cache_config.get('enabled', True)
        )

        # Fetcher
        fetcher_config = self.config.get('fetcher', {})
        self.fetcher = ContentFetcher(
            timeout=fetcher_config.get('timeout', 15),
            max_retries=fetcher_config.get('max_retries', 3),
            rate_limit=fetcher_config.get('rate_limit_per_minute', 30),
            cache=self.cache
        )

        # Technical Analyzer
        pagespeed_key = os.environ.get('PAGESPEED_API_KEY')
        self.tech_analyzer = TechnicalAnalyzer(pagespeed_api_key=pagespeed_key)

        # Competitor Analyzer
        self.competitor_analyzer = CompetitorAnalyzer(fetcher=self.fetcher)

        # Keyword Database
        self.keyword_db = KeywordDatabase()
        
        # Backlink Analyzer
        backlink_api_provider = os.environ.get('BACKLINK_API_PROVIDER')  # 'ahrefs', 'semrush', 'moz'
        backlink_api_key = os.environ.get('BACKLINK_API_KEY')
        self.backlink_analyzer = BacklinkAnalyzer(
            api_provider=backlink_api_provider,
            api_key=backlink_api_key
        )

        # Report Generator
        self.report_generator = ReportGenerator()

        # LLM Analyzer
        groq_key = os.environ.get('GROQ_API_KEY')
        llm_config = self.config.get('llm', {})
        self.llm_analyzer = LLMAnalyzer(
            api_key=groq_key,
            model=llm_config.get('model', 'llama-3.1-8b-instant'),
            temperature=llm_config.get('temperature', 0.3)
        )

    def analyze_page(self, url: str, page_name: str, metier: str) -> Dict:
        """Analyze a single page."""
        logger.info(f"Analyzing page: {page_name} ({url})")

        result = {
            'page_name': page_name,
            'url': url,
            'content': None,
            'technical': None,
            'speed': None,
            'mobile': None,
            'security': None,
            'schemas': None,
            'sitemap_robots': None,
            'llm_analysis': None,
            'error': None
        }

        try:
            # Fetch content
            content = self.fetcher.fetch_page(url)
            result['content'] = content

            if content.get('error'):
                result['error'] = content['error']
                return result

            # Technical analysis
            result['speed'] = self.tech_analyzer.analyze_page_speed(url)
            result['mobile'] = self.tech_analyzer.check_mobile_friendly(content.get('html', ''))
            result['security'] = self.tech_analyzer.analyze_security(url)
            result['schemas'] = self.tech_analyzer.analyze_schemas(content.get('html', ''))
            
            # Sitemap and robots.txt analysis (only for homepage to avoid重复)
            if page_name.lower() in ['accueil', 'homepage', 'home', '']:
                parsed_url = urlparse(url)
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}/"
                result['sitemap_robots'] = self.tech_analyzer.analyze_sitemap_robots(base_url)
            else:
                result['sitemap_robots'] = {'skipped': 'Only analyzed for homepage'}

            # LLM analysis
            schemas_data = result['schemas']
            validation_data = schemas_data.get('validation', {})
            validation_summary = validation_data.get('summary', {}) if validation_data else {}
            
            context = {
                'content': content,
                'images_without_alt': sum(1 for img in content.get('images', []) if not img.get('has_alt')),
                'total_images': len(content.get('images', [])),
                'internal_links': len(content.get('links', {}).get('internal', [])),
                'external_links': len(content.get('links', {}).get('external', [])),
                'performance_score': result['speed'].get('performance_score', 'N/A'),
                'mobile_friendly': result['mobile'].get('is_mobile_friendly', False),
                'schema_count': schemas_data.get('schema_count', 0),
                'schema_validation_score': validation_data.get('score', 'N/A') if validation_data else 'N/A',
                'schema_valid_count': validation_summary.get('valid_schemas', 0),
                'schema_invalid_count': validation_summary.get('invalid_schemas', 0),
                'schema_rich_result_eligible': validation_summary.get('rich_result_eligible', 0),
                'has_viewport': result['mobile'].get('has_viewport_meta', False),
                'sitemap_robots_score': result.get('sitemap_robots', {}).get('score', 'N/A') if result.get('sitemap_robots') and not result['sitemap_robots'].get('skipped') else 'N/A'
            }

            result['llm_analysis'] = self.llm_analyzer.analyze_page(
                url=url,
                page_name=page_name,
                metier=metier,
                context=context
            )

        except SEOAgentError as e:
            logger.error(f"Error analyzing {url}: {e}")
            result['error'] = str(e)
        except Exception as e:
            logger.error(f"Unexpected error analyzing {url}: {e}")
            result['error'] = f"Unexpected error: {str(e)}"

        return result

    def analyze_competition(self, metier: str) -> Dict:
        """Analyze competition for a business type."""
        logger.info(f"Analyzing competition for: {metier}")

        keywords = self.keyword_db.get_keywords_for_business(metier)
        results = {
            'business_keywords': keywords,
            'competitors_by_keyword': {}
        }

        for keyword in keywords.get('high_volume', [])[:3]:
            logger.info(f"Searching competitors for: {keyword}")
            comp_data = self.competitor_analyzer.analyze_keyword_competition(
                keyword=keyword,
                num_competitors=5
            )
            results['competitors_by_keyword'][keyword] = comp_data.get('competitors', [])

        return results

    def analyze_backlinks(self, domain: str, competitors: Optional[List[str]] = None) -> Dict:
        """Analyze backlink profile for a domain."""
        logger.info(f"Analyzing backlinks for: {domain}")
        
        # Basic backlink analysis
        backlink_data = self.backlink_analyzer.analyze_backlinks(domain)
        
        # If competitors provided, do competitor gap analysis
        competitor_gap = None
        if competitors and self.backlink_analyzer.api_provider:
            competitor_gap = self.backlink_analyzer.get_competitor_backlinks(
                domain=domain,
                competitors=competitors,
                limit=50
            )
        
        return {
            'domain': domain,
            'backlink_profile': backlink_data,
            'competitor_gap': competitor_gap,
            'score': backlink_data.get('score', 0),
            'recommendations': backlink_data.get('recommendations', [])
        }

    def generate_content_suggestions(
        self,
        url: str,
        metier: str,
        page_results: Dict,
        competitor_data: Optional[Dict] = None
    ) -> Dict:
        """Generate content suggestions based on content gap analysis."""
        logger.info(f"Generating content suggestions for {url}")
        
        # Initialize content suggestion engine
        content_engine = ContentSuggestionEngine(llm_analyzer=self.llm_analyzer)
        
        # Get site content from homepage
        site_content = page_results.get('Accueil', {}).get('content', {})
        if not site_content or site_content.get('error'):
            logger.warning("No valid homepage content for gap analysis")
            return {
                'error': 'No valid homepage content',
                'suggestions': [],
                'gaps': []
            }
        
        # Get competitor contents
        competitor_contents = []
        if competitor_data and competitor_data.get('competitors_by_keyword'):
            for keyword, comps in competitor_data['competitors_by_keyword'].items():
                for comp in comps[:2]:  # Take top 2 competitors per keyword
                    if comp.get('analysis') and not comp['analysis'].get('error'):
                        competitor_contents.append(comp['analysis'])
        
        # Get keywords
        keywords = {}
        if competitor_data and competitor_data.get('business_keywords'):
            keywords = competitor_data['business_keywords']
        else:
            # Get keywords from keyword database
            keyword_db = KeywordDatabase()
            keywords = keyword_db.get_keywords_for_business(metier)
        
        # Analyze content gaps
        gaps = content_engine.analyze_content_gaps(
            site_content=site_content,
            competitor_contents=competitor_contents,
            keywords=keywords
        )
        
        # Generate content suggestions
        suggestions = content_engine.generate_content_suggestions(
            gaps=gaps,
            site_url=url,
            metier=metier,
            max_suggestions=5
        )
        
        # Generate content calendar
        calendar = content_engine.generate_content_calendar(suggestions, weeks=12)
        
        return {
            'gaps': [
                {
                    'topic': gap.topic,
                    'keyword': gap.keyword,
                    'competitor_coverage': gap.competitor_coverage,
                    'content_type': gap.content_type,
                    'priority': gap.priority,
                    'rationale': gap.rationale
                }
                for gap in gaps[:10]  # Top 10 gaps
            ],
            'suggestions': [
                {
                    'title': suggestion.title,
                    'description': suggestion.description,
                    'content_type': suggestion.content_type,
                    'word_count_target': suggestion.word_count_target,
                    'target_keywords': suggestion.target_keywords,
                    'outline': suggestion.outline,
                    'priority_score': suggestion.priority_score,
                    'competitive_advantage': suggestion.competitive_advantage
                }
                for suggestion in suggestions
            ],
            'content_calendar': calendar,
            'summary': {
                'total_gaps_identified': len(gaps),
                'high_priority_gaps': len([g for g in gaps if g.priority <= 2]),
                'suggestions_generated': len(suggestions),
                'estimated_word_count': sum(s.word_count_target for s in suggestions)
            }
        }

    def generate_report(
        self,
        url: str,
        metier: str,
        page_results: Dict,
        competitor_data: Optional[Dict] = None
    ) -> str:
        """Generate comprehensive report."""
        return self.llm_analyzer.generate_report(
            url=url,
            metier=metier,
            pages_summary=self._format_pages_summary(page_results),
            competitor_summary=self._format_competitor_summary(competitor_data)
        )

    def _format_pages_summary(self, page_results: Dict) -> str:
        """Format page results for report."""
        summary = ""
        for page_name, result in page_results.items():
            if result.get('content') and not result['content'].get('error'):
                summary += f"""
### {page_name}
- Titre: {result['content'].get('title', 'N/A')}
- Mots: {result['content'].get('technical', {}).get('word_count', 0)}
- Performance: {result.get('speed', {}).get('performance_score', 'N/A')}/100
- Mobile-friendly: {result.get('mobile', {}).get('is_mobile_friendly', False)}
- Schémas: {result.get('schemas', {}).get('schema_count', 0)}
"""
        return summary

    def _format_competitor_summary(self, competitor_data: Optional[Dict]) -> str:
        """Format competitor data for report."""
        if not competitor_data:
            return "No competitor data available"

        summary = ""
        for keyword, comps in competitor_data.get('competitors_by_keyword', {}).items():
            summary += f"\n**{keyword}**: {len(comps)} concurrents analysés"
            for comp in comps[:2]:
                if comp.get('analysis'):
                    summary += f"\n  - {comp['domain']}: {comp['analysis'].get('word_count', 0)} mots"
        return summary

    def run_full_analysis(self, url: str, metier: str) -> Dict:
        """Run complete analysis for a website."""
        logger.info(f"Starting full analysis for {url}")

        # Analyze pages
        pages_config = self.config.get('pages', [
            {'name': 'Accueil', 'path': ''},
            {'name': 'À propos', 'path': '/about'},
            {'name': 'Services', 'path': '/services'},
            {'name': 'Contact', 'path': '/contact'}
        ])

        page_results = {}
        for page in pages_config:
            full_url = url.rstrip('/') + page['path']
            result = self.analyze_page(full_url, page['name'], metier)
            page_results[page['name']] = result

        # Analyze competition
        competitor_data = self.analyze_competition(metier)
        
        # Analyze backlinks
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        # Extract competitors from competitor_data if available
        competitors = []
        if competitor_data and competitor_data.get('competitors_by_keyword'):
            for keyword, comps in competitor_data['competitors_by_keyword'].items():
                for comp in comps[:2]:  # Take top 2 competitors per keyword
                    if comp.get('domain') and comp['domain'] not in competitors:
                        competitors.append(comp['domain'])
        
        backlink_data = self.analyze_backlinks(domain, competitors[:5] if competitors else None)

        # Generate content suggestions
        content_suggestions = self.generate_content_suggestions(
            url=url,
            metier=metier,
            page_results=page_results,
            competitor_data=competitor_data
        )

        # Generate report
        report = self.generate_report(url, metier, page_results, competitor_data)

        # Generate recommendations
        recommendations = self.report_generator.generate_recommendations(page_results)
        
        # Add backlink recommendations
        if backlink_data and backlink_data.get('recommendations'):
            for rec in backlink_data['recommendations']:
                recommendations.append({
                    'category': 'backlinks',
                    **rec
                })
        
        # Add content gap recommendations
        if content_suggestions and content_suggestions.get('suggestions'):
            recommendations.append({
                'category': 'content_gaps',
                'type': 'info',
                'message': f"{content_suggestions['summary']['high_priority_gaps']} high-priority content gaps identified",
                'details': 'Consider creating content for these topics to compete with rivals',
                'priority': 2
            })

        return {
            'url': url,
            'metier': metier,
            'page_results': page_results,
            'competitor_data': competitor_data,
            'backlink_data': backlink_data,
            'content_suggestions': content_suggestions,
            'report': report,
            'recommendations': recommendations
        }

    def close(self):
        """Clean up resources."""
        self.fetcher.close()


def main():
    """Main entry point for CLI usage."""
    print("=" * 60)
    print("🔍 SEO OPTIMIZER AGENT - VERSION 2.0")
    print("   Modular Architecture with Error Handling & Caching")
    print("=" * 60)

    # Load config
    config = load_config()

    # Initialize agent
    agent = SEOAgent(config)

    try:
        # User input
        url = input("\n🌐 URL du site à analyser: ").strip()
        if not url.startswith('http'):
            url = 'https://' + url

        metier = input("💼 Métier/Spécialité: ").strip()

        print("\n" + "=" * 60)
        print("OPTIONS D'ANALYSE")
        print("=" * 60)
        print("1. Analyse complète (pages + concurrents)")
        print("2. Analyse rapide (page d'accueil)")
        print("3. Analyse technique uniquement")
        print("4. Analyse concurrentielle uniquement")

        choix = input("\nChoix (1/2/3/4): ").strip()

        if choix == "1":
            # Full analysis
            print("\n🚀 Lancement de l'analyse complète...")
            results = agent.run_full_analysis(url, metier)

            print("\n" + "=" * 60)
            print("📈 RAPPORT SEO GLOBAL")
            print("=" * 60)
            print(results['report'])

            # Show recommendations
            recs = agent.report_generator.format_recommendations(results['recommendations'])
            print(recs)

        elif choix == "2":
            # Quick analysis
            print("\n🚀 Analyse rapide de la page d'accueil...")
            result = agent.analyze_page(url, "Page d'accueil", metier)

            print("\n" + "=" * 60)
            print("📄 ANALYSE DE LA PAGE D'ACCUEIL")
            print("=" * 60)
            print(result.get('llm_analysis', 'No analysis available'))

        elif choix == "3":
            # Technical analysis only
            print("\n📊 ANALYSE TECHNIQUE")
            print("=" * 60)

            content = agent.fetcher.fetch_page(url)
            if content.get('error'):
                print(f"❌ Erreur: {content['error']}")
            else:
                tech = agent.tech_analyzer
                tech_results = tech.analyze_page(url, content.get('html', ''))

                for category, data in tech_results.items():
                    print(f"\n{category.upper()}:")
                    for k, v in data.items():
                        print(f"  - {k}: {v}")

        elif choix == "4":
            # Competition analysis only
            print("\n🔍 ANALYSE CONCURRENTIELLE")
            print("=" * 60)

            comp_data = agent.analyze_competition(metier)

            if comp_data.get('business_keywords'):
                kw = comp_data['business_keywords']
                print("\n📌 Mots-clés suggérés:")
                print(f"  Principaux: {', '.join(kw.get('high_volume', [])[:5])}")
                print(f"  Longue traîne: {', '.join(kw.get('long_tail', [])[:3])}")

            for keyword, comps in comp_data.get('competitors_by_keyword', {}).items():
                print(f"\n📊 Concurrents pour '{keyword}':")
                for comp in comps:
                    print(f"  {comp.get('rank', '?')}. {comp.get('domain', 'Unknown')}")

        print("\n" + "=" * 60)
        print("✅ ANALYSE TERMINÉE")
        print("=" * 60)

    except KeyboardInterrupt:
        print("\n\n⚠️ Analyse interrompue par l'utilisateur")
    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"\n❌ Une erreur est survenue: {e}")
        traceback.print_exc()
    finally:
        agent.close()


if __name__ == "__main__":
    main()
