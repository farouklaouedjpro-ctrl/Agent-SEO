"""Content gap analysis and suggestion module."""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from collections import Counter
import re

logger = logging.getLogger(__name__)


@dataclass
class ContentGap:
    """Represents a content gap between site and competitors."""
    topic: str
    keyword: str
    competitor_coverage: float  # 0-1, percentage of competitors covering this topic
    search_volume_estimate: Optional[int] = None
    difficulty_estimate: Optional[int] = None
    content_type: str = 'article'  # 'article', 'guide', 'list', 'video', 'tool'
    priority: int = 1  # 1-5, 1 is highest
    suggested_title: Optional[str] = None
    suggested_outline: Optional[List[str]] = None
    rationale: Optional[str] = None


@dataclass
class ContentSuggestion:
    """A complete content suggestion with metadata."""
    title: str
    description: str
    target_keywords: List[str]
    content_type: str
    word_count_target: int
    outline: List[str]
    internal_linking_opportunities: List[str]
    competitive_advantage: str
    expected_impact: str
    priority_score: int  # 1-100


class ContentSuggestionEngine:
    """Analyzes content gaps and generates content suggestions."""

    # Common content types and their typical word counts
    CONTENT_TYPES = {
        'guide': {'min_words': 2000, 'max_words': 5000, 'typical': 3000},
        'article': {'min_words': 800, 'max_words': 2000, 'typical': 1200},
        'list': {'min_words': 1000, 'max_words': 3000, 'typical': 1500},
        'tutorial': {'min_words': 1500, 'max_words': 4000, 'typical': 2500},
        'comparison': {'min_words': 1000, 'max_words': 2500, 'typical': 1800},
        'review': {'min_words': 800, 'max_words': 2000, 'typical': 1200},
        'faq': {'min_words': 500, 'max_words': 2000, 'typical': 1000},
        'case_study': {'min_words': 1000, 'max_words': 3000, 'typical': 2000}
    }

    def __init__(self, llm_analyzer=None):
        self.llm_analyzer = llm_analyzer

    def analyze_content_gaps(
        self,
        site_content: Dict,
        competitor_contents: List[Dict],
        keywords: Dict
    ) -> List[ContentGap]:
        """
        Analyze content gaps between site and competitors.
        
        Args:
            site_content: Content analysis of the target site
            competitor_contents: List of competitor content analyses
            keywords: Keywords data with high_volume, long_tail, competitors
            
        Returns:
            List of identified content gaps
        """
        logger.info("Analyzing content gaps...")
        
        # Extract topics from site content
        site_topics = self._extract_topics(site_content)
        
        # Extract topics from competitor content
        competitor_topics = self._extract_competitor_topics(competitor_contents)
        
        # Identify gaps
        gaps = self._identify_gaps(site_topics, competitor_topics, keywords)
        
        # Prioritize gaps
        gaps = self._prioritize_gaps(gaps)
        
        return gaps

    def _extract_topics(self, content_data: Dict) -> Dict[str, float]:
        """Extract topics from content data with frequency."""
        topics = {}
        
        # From headings
        headings = content_data.get('headings', {})
        for level, texts in headings.items():
            for text in texts:
                words = self._extract_meaningful_words(text)
                for word in words:
                    topics[word] = topics.get(word, 0) + 1
        
        # From content text
        content_text = content_data.get('content_text', '')
        if content_text:
            words = self._extract_meaningful_words(content_text)
            word_counts = Counter(words)
            for word, count in word_counts.items():
                topics[word] = topics.get(word, 0) + count
        
        return topics

    def _extract_competitor_topics(self, competitor_contents: List[Dict]) -> Dict[str, float]:
        """Extract and aggregate topics from competitor contents."""
        all_topics = {}
        
        for content in competitor_contents:
            if content.get('error'):
                continue
                
            topics = self._extract_topics(content)
            for topic, count in topics.items():
                all_topics[topic] = all_topics.get(topic, 0) + 1
        
        # Normalize by number of competitors
        if competitor_contents:
            for topic in all_topics:
                all_topics[topic] = all_topics[topic] / len(competitor_contents)
        
        return all_topics

    def _extract_meaningful_words(self, text: str) -> List[str]:
        """Extract meaningful words from text."""
        # Simple keyword extraction (in production, use NLP)
        stop_words = {
            'le', 'la', 'les', 'un', 'une', 'des', 'et', 'ou', 'de', 'du', 'au',
            'the', 'a', 'an', 'and', 'or', 'of', 'to', 'in', 'for', 'on', 'with',
            'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had'
        }
        
        # Clean and tokenize
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()
        
        # Filter stop words and short words
        meaningful = [
            word for word in words
            if len(word) > 3 and word not in stop_words
        ]
        
        return meaningful

    def _identify_gaps(
        self,
        site_topics: Dict[str, float],
        competitor_topics: Dict[str, float],
        keywords: Dict
    ) -> List[ContentGap]:
        """Identify content gaps."""
        gaps = []
        
        # Topics covered by competitors but not by site
        for topic, competitor_score in competitor_topics.items():
            site_score = site_topics.get(topic, 0)
            
            # If competitors cover this topic but site doesn't
            if competitor_score > 0.5 and site_score == 0:
                gap = ContentGap(
                    topic=topic,
                    keyword=topic,
                    competitor_coverage=competitor_score,
                    content_type=self._determine_content_type(topic),
                    priority=self._calculate_gap_priority(topic, competitor_score, keywords),
                    rationale=f"Covered by {int(competitor_score * 100)}% of competitors"
                )
                gaps.append(gap)
        
        # Add keyword-based gaps
        for keyword_type in ['high_volume', 'long_tail']:
            keyword_list = keywords.get(keyword_type, [])
            for keyword in keyword_list:
                # Check if keyword is covered
                keyword_words = keyword.lower().split()
                covered = False
                for word in keyword_words:
                    if word in site_topics:
                        covered = True
                        break
                
                if not covered:
                    gap = ContentGap(
                        topic=keyword,
                        keyword=keyword,
                        competitor_coverage=0.3,  # Default assumption
                        content_type=self._determine_content_type(keyword),
                        priority=2 if keyword_type == 'high_volume' else 3,
                        rationale=f"Important {keyword_type.replace('_', ' ')} keyword not covered"
                    )
                    gaps.append(gap)
        
        return gaps

    def _determine_content_type(self, topic: str) -> str:
        """Determine appropriate content type for a topic."""
        topic_lower = topic.lower()
        
        if any(word in topic_lower for word in ['comment', 'how to', 'guide', 'tutorial']):
            return 'guide'
        elif any(word in topic_lower for word in ['meilleur', 'best', 'comparatif', 'comparison']):
            return 'comparison'
        elif any(word in topic_lower for word in ['avis', 'review', 'test']):
            return 'review'
        elif any(word in topic_lower for word in ['liste', 'top', 'tips']):
            return 'list'
        elif '?' in topic:
            return 'faq'
        else:
            return 'article'

    def _calculate_gap_priority(
        self,
        topic: str,
        competitor_coverage: float,
        keywords: Dict
    ) -> int:
        """Calculate priority for a content gap."""
        priority = 5  # Default low priority
        
        # Check if topic is in high-volume keywords
        high_volume = keywords.get('high_volume', [])
        if any(topic in kw.lower() for kw in high_volume):
            priority = 1
        
        # Check if topic is in long-tail keywords
        long_tail = keywords.get('long_tail', [])
        if any(topic in kw.lower() for kw in long_tail):
            priority = min(priority, 2)
        
        # Adjust based on competitor coverage
        if competitor_coverage > 0.8:
            priority = min(priority, 2)
        elif competitor_coverage > 0.6:
            priority = min(priority, 3)
        
        return priority

    def _prioritize_gaps(self, gaps: List[ContentGap]) -> List[ContentGap]:
        """Prioritize content gaps."""
        return sorted(gaps, key=lambda x: (x.priority, -x.competitor_coverage))

    def generate_content_suggestions(
        self,
        gaps: List[ContentGap],
        site_url: str,
        metier: str,
        max_suggestions: int = 5
    ) -> List[ContentSuggestion]:
        """Generate content suggestions based on identified gaps."""
        suggestions = []
        
        for gap in gaps[:max_suggestions]:
            suggestion = self._generate_suggestion_for_gap(gap, site_url, metier)
            if suggestion:
                suggestions.append(suggestion)
        
        return suggestions

    def _generate_suggestion_for_gap(
        self,
        gap: ContentGap,
        site_url: str,
        metier: str
    ) -> Optional[ContentSuggestion]:
        """Generate a content suggestion for a specific gap."""
        try:
            # Generate title
            title = self._generate_title(gap, metier)
            
            # Generate outline
            outline = self._generate_outline(gap, metier)
            
            # Calculate word count target
            content_type_info = self.CONTENT_TYPES.get(gap.content_type, self.CONTENT_TYPES['article'])
            word_count_target = content_type_info['typical']
            
            # Calculate priority score
            priority_score = self._calculate_suggestion_priority(gap)
            
            suggestion = ContentSuggestion(
                title=title,
                description=self._generate_description(gap, metier),
                target_keywords=[gap.keyword] + self._extract_related_keywords(gap),
                content_type=gap.content_type,
                word_count_target=word_count_target,
                outline=outline,
                internal_linking_opportunities=self._suggest_internal_links(gap, site_url),
                competitive_advantage=self._identify_competitive_advantage(gap),
                expected_impact=self._estimate_impact(gap),
                priority_score=priority_score
            )
            
            return suggestion
            
        except Exception as e:
            logger.error(f"Error generating suggestion for gap {gap.topic}: {e}")
            return None

    def _generate_title(self, gap: ContentGap, metier: str) -> str:
        """Generate a compelling title for the content."""
        templates = {
            'guide': f"Guide Complet: {gap.topic.title()} pour {metier}",
            'article': f"{gap.topic.title()}: Tout ce qu'il faut savoir",
            'list': f"Top 10 des {gap.topic.title()} pour {metier}",
            'comparison': f"Comparatif {gap.topic.title()}: Meilleures options",
            'review': f"Avis sur {gap.topic.title()}: Guide d'achat",
            'faq': f"FAQ: Questions fréquentes sur {gap.topic.title()}",
            'tutorial': f"Tutorial: Comment {gap.topic.title()}",
            'case_study': f"Étude de cas: {gap.topic.title()} réussi"
        }
        
        return templates.get(gap.content_type, f"{gap.topic.title()}: Guide pour {metier}")

    def _generate_description(self, gap: ContentGap, metier: str) -> str:
        """Generate a description for the content."""
        return f"Un contenu {gap.content_type} complet sur {gap.topic} pour les professionnels du {metier}. " \
               f"Couvrant les aspects essentiels et les meilleures pratiques."

    def _generate_outline(self, gap: ContentGap, metier: str) -> List[str]:
        """Generate a content outline."""
        base_outline = [
            "Introduction au sujet",
            "Pourquoi c'est important pour votre métier",
            "Les concepts clés à comprendre",
            "Meilleures pratiques et conseils",
            "Erreurs à éviter",
            "Études de cas ou exemples concrets",
            "Outils et ressources utiles",
            "Conclusion et prochaines étapes"
        ]
        
        # Customize based on content type
        if gap.content_type == 'guide':
            return [
                "Introduction complète",
                "Comprendre les fondamentaux",
                "Étape par étape détaillé",
                "Outils nécessaires",
                "Conseils avancés",
                "Ressources complémentaires",
                "FAQ",
                "Checklist de mise en œuvre"
            ]
        elif gap.content_type == 'comparison':
            return [
                "Introduction aux options",
                "Critères de comparaison",
                "Analyse détaillée option 1",
                "Analyse détaillée option 2",
                "Tableau comparatif",
                "Recommandations par cas d'usage",
                "Conclusion et classement"
            ]
        
        return base_outline

    def _extract_related_keywords(self, gap: ContentGap) -> List[str]:
        """Extract related keywords for the gap."""
        # Simple implementation - in production, use keyword research API
        base_keyword = gap.keyword
        related = [
            f"{base_keyword} conseils",
            f"meilleur {base_keyword}",
            f"{base_keyword} pas cher",
            f"comment {base_keyword}",
            f"{base_keyword} 2026"
        ]
        return related[:3]

    def _suggest_internal_links(self, gap: ContentGap, site_url: str) -> List[str]:
        """Suggest internal linking opportunities."""
        # This would analyze existing site content
        return [
            f"Page service principale",
            f"Blog article connexe",
            f"Page témoignages clients"
        ]

    def _identify_competitive_advantage(self, gap: ContentGap) -> str:
        """Identify potential competitive advantage."""
        advantages = [
            "Contenu plus complet que la moyenne",
            "Perspective unique basée sur l'expérience",
            "Exemples concrets et cas pratiques",
            "Mise à jour régulière avec les dernières tendances",
            "Focus sur les besoins spécifiques du métier"
        ]
        return advantages[hash(gap.topic) % len(advantages)]

    def _estimate_impact(self, gap: ContentGap) -> str:
        """Estimate potential impact of the content."""
        if gap.competitor_coverage > 0.8:
            return "Impact élevé - Sujet très couvert par les concurrents"
        elif gap.competitor_coverage > 0.5:
            return "Impact moyen - Opportunité de se démarquer"
        else:
            return "Impact modéré - Sujet de niche à explorer"

    def _calculate_suggestion_priority(self, gap: ContentGap) -> int:
        """Calculate priority score (1-100) for a suggestion."""
        score = 50  # Base score
        
        # Adjust based on gap priority (1-5 scale)
        score += (6 - gap.priority) * 10
        
        # Adjust based on competitor coverage
        score += int(gap.competitor_coverage * 30)
        
        # Cap between 1-100
        return max(1, min(100, score))

    def generate_content_calendar(
        self,
        suggestions: List[ContentSuggestion],
        weeks: int = 12
    ) -> Dict:
        """Generate a content calendar from suggestions."""
        calendar = {}
        
        for i, suggestion in enumerate(suggestions):
            week = (i % weeks) + 1
            if week not in calendar:
                calendar[week] = []
            
            calendar[week].append({
                'title': suggestion.title,
                'type': suggestion.content_type,
                'priority': suggestion.priority_score,
                'word_count': suggestion.word_count_target,
                'keywords': suggestion.target_keywords[:3]
            })
        
        return {
            'calendar': calendar,
            'total_weeks': weeks,
            'total_content_pieces': len(suggestions),
            'estimated_total_words': sum(s.word_count_target for s in suggestions)
        }