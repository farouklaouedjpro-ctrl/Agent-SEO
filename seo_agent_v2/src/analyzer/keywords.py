"""Keyword database and management module."""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class KeywordDatabase:
    """Manages keyword data with support for local and API-based retrieval."""

    def __init__(self, api_key: Optional[str] = None, api_provider: str = 'semrush'):
        self.api_key = api_key
        self.api_provider = api_provider

    def get_keywords_for_business(self, metier: str, custom_keywords: Optional[Dict] = None) -> Dict:
        """Get keywords for a given business type."""
        if custom_keywords:
            keywords = custom_keywords
        else:
            keywords = self._load_default_keywords()

        metier_lower = metier.lower()

        # Search in predefined keywords
        for key, value in keywords.items():
            if key in metier_lower or metier_lower in key:
                return value

        # Generate keywords based on business type
        return self._generate_keywords(metier)

    def _load_default_keywords(self) -> Dict:
        """Load default keyword database."""
        return {
            'plombier': {
                'high_volume': ['plombier', 'plomberie', 'dépannage plombier', 'urgence plombier', 'installation sanitaire'],
                'long_tail': ['plombier pas cher près de moi', "réparation fuite d'eau", 'débouchage canalisation', 'installation chauffe-eau', 'rénovation salle de bain'],
                'competitors': ['artisan plombier', 'entreprise plomberie', 'professionnel plombier']
            },
            'restaurant': {
                'high_volume': ['restaurant', 'resto', 'dîner', 'déjeuner', 'réservation restaurant'],
                'long_tail': ['restaurant italien paris', 'menu végétarien', 'restaurant romantic', 'brunch dimanche', 'livraison repas'],
                'competitors': ['meilleur restaurant', 'restaurant avis', 'restaurant pas cher']
            },
            'dentiste': {
                'high_volume': ['dentiste', 'dentaire', 'soin dentaire', 'dentiste urgence', 'consultation dentiste'],
                'long_tail': ['dentiste pas cher', 'dentiste enfants', 'blanchiment dentaire', 'prothèse dentaire', 'orthodontiste'],
                'competitors': ['cabinet dentaire', 'clinique dentaire', 'docteur dentiste']
            },
            'default': {
                'high_volume': ['service', 'prestation', 'professionnel', 'entreprise', 'devis'],
                'long_tail': ['service pas cher', 'meilleur professionnel', 'devis gratuit', 'avis clients', 'proche de chez moi'],
                'competitors': ['entreprise leader', 'professionnel qualifié', 'service premium']
            }
        }

    def _generate_keywords(self, metier: str) -> Dict:
        """Generate keywords dynamically for a business type."""
        return {
            'high_volume': [
                metier,
                f'{metier} professionnel',
                f'entreprise {metier}',
                f'{metier} qualifié',
                f'service {metier}'
            ],
            'long_tail': [
                f'{metier} pas cher',
                f'meilleur {metier}',
                f'{metier} près de moi',
                f'devis {metier}',
                f'{metier} avis'
            ],
            'competitors': [
                f'prestataire {metier}',
                f'expert {metier}',
                f'spécialiste {metier}'
            ]
        }

    def fetch_real_keywords(self, seed_keyword: str, country: str = 'fr') -> Optional[Dict]:
        """Fetch real keywords from an API."""
        if not self.api_key:
            logger.warning("No API key configured for keyword fetching")
            return None

        if self.api_provider == 'semrush':
            return self._fetch_semrush_keywords(seed_keyword, country)
        elif self.api_provider == 'ahrefs':
            return self._fetch_ahrefs_keywords(seed_keyword, country)
        elif self.api_provider == 'dataforseo':
            return self._fetch_dataforseo_keywords(seed_keyword, country)

        return None

    def _fetch_semrush_keywords(self, keyword: str, country: str) -> Optional[Dict]:
        """Fetch keywords from SEMrush API."""
        # Implementation placeholder
        # See: https://www.semrush.com/api-documentation/
        logger.info(f"SEMrush API call for: {keyword}")
        return None

    def _fetch_ahrefs_keywords(self, keyword: str, country: str) -> Optional[Dict]:
        """Fetch keywords from Ahrefs API."""
        # Implementation placeholder
        # See: https://ahrefs.com/keyword-explorer
        logger.info(f"Ahrefs API call for: {keyword}")
        return None

    def _fetch_dataforseo_keywords(self, keyword: str, country: str) -> Optional[Dict]:
        """Fetch keywords from DataForSEO API."""
        # Implementation placeholder
        # See: https://dataforseo.com/apis/keyword-data
        logger.info(f"DataForSEO API call for: {keyword}")
        return None

    def analyze_keyword_relevance(self, keyword: str, page_content: str) -> Dict:
        """Analyze keyword relevance to page content."""
        keyword_lower = keyword.lower()
        content_lower = page_content.lower()

        # Count occurrences
        word_count = content_lower.count(keyword_lower)

        # Check in key elements
        in_title = keyword_lower in content_lower[:200]  # Title area
        in_headings = keyword_lower in content_lower[:1000]  # Headings area

        # Calculate density (approximate)
        total_words = len(content_lower.split())
        density = (word_count / total_words * 100) if total_words > 0 else 0

        return {
            'keyword': keyword,
            'occurrences': word_count,
            'density_percent': round(density, 2),
            'in_title_area': in_title,
            'in_headings_area': in_headings,
            'relevance_score': self._calculate_relevance_score(word_count, density, in_title, in_headings)
        }

    def _calculate_relevance_score(
        self,
        occurrences: int,
        density: float,
        in_title: bool,
        in_headings: bool
    ) -> int:
        """Calculate keyword relevance score."""
        score = 0

        if occurrences > 0:
            score += 20
        if occurrences > 3:
            score += 20
        if 1 <= density <= 3:  # Optimal density range
            score += 30
        if in_title:
            score += 15
        if in_headings:
            score += 15

        return min(100, score)
