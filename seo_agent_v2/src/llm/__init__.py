"""LLM integration module for AI-powered SEO analysis."""

import logging
from typing import Dict, Optional

from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class LLMAnalyzer:
    """Performs AI-powered SEO analysis using LLM."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "llama-3.1-8b-instant",
        temperature: float = 0.3
    ):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self._llm = None

    @property
    def llm(self):
        """Lazy initialization of LLM."""
        if self._llm is None:
            self._llm = ChatGroq(
                model=self.model,
                groq_api_key=self.api_key,
                temperature=self.temperature
            )
        return self._llm

    def analyze_page(self, url: str, page_name: str, metier: str, context: Dict) -> str:
        """Perform AI-powered analysis on a page."""
        prompt = ChatPromptTemplate.from_template("""Tu es un expert SEO Senior avec 15 ans d'expérience.
Tu audit des sites web pour des clients professionnels.

SITE: {url}
PAGE: {page_name}
MÉTIER: {metier}

Voici les données RÉELLES de la page:
{context}

Fournis un audit SEO complet basé sur ces données réelles:

## 📊 AUDIT TECHNIQUE
Analyse chaque élément technique avec des notes:
- Title tag: (présence, longueur 50-60 car., pertinence avec mot-clé)
- Meta description: (présence, longueur 150-160 car., CTA inclus?)
- Structure H1-H3: (hiérarchie correcte, présence H1 unique)
- Images: ({images_without_alt} images sans alt sur {total_images})
- Liens: ({internal_links} internes, {external_links} externes)
- Performance: ({performance_score}/100)
- Mobile: ({mobile_friendly})
- Schémas: ({schema_count} détectés)

## 🎯 OPTIMISATION MOTS-CLÉS POUR {metier_upper}
- Mot-clé principal suggéré
- Mots-clés secondaires
- Comment améliorer l'optimisation actuelle

## 📝 RECOMMANDATIONS ON-PAGE
(Donne des exemples CONCRETS d'amélioration)
- Title optimisé (exemple)
- Meta description optimisée (exemple)
- Suggestions de contenu

## 🔧 ACTIONS PRIORITAIRES
1. Urgent (cette semaine)
2. Important (ce mois)
3. Optionnel

Sois TRÈS précis et actionnable.""")

        chain = prompt | self.llm

        result = chain.invoke({
            "url": url,
            "page_name": page_name,
            "metier": metier,
            "metier_upper": metier.upper(),
            "context": self._format_context(context),
            "images_without_alt": context.get('images_without_alt', 0),
            "total_images": context.get('total_images', 0),
            "internal_links": context.get('internal_links', 0),
            "external_links": context.get('external_links', 0),
            "performance_score": context.get('performance_score', 'N/A'),
            "mobile_friendly": context.get('mobile_friendly', 'N/A'),
            "schema_count": context.get('schema_count', 0)
        })

        return result.content

    def generate_report(
        self,
        url: str,
        metier: str,
        pages_summary: str,
        competitor_summary: str
    ) -> str:
        """Generate executive report using LLM."""
        prompt = ChatPromptTemplate.from_template("""Tu es un consultant SEO Senior. Génère un rapport executive pour:

SITE: {url}
MÉTIER: {metier}

## DONNÉES PAR PAGE:
{pages_summary}

## DONNÉES CONCURRENTIELLES:
{competitor_summary}

Génère un rapport avec:

## 📈 SCORE SEO GLOBAL (sur 100)
Donne un score basé sur les données réelles.

## 🎯 RÉSUMÉ EXECUTIF (5 lignes max)
Points forts et faibles principaux.

## 🔴 PROBLÈMES CRITIQUES
 Liste les problèmes urgents à corriger.

## ✅ POINTS FORTS
Ce qui est bien fait.

## 📊 POSITIONNEMENT vs CONCURRENTS
Analyse comparative rapide.

## 📋 ROADMAP 30/60/90 JOURS
Actions concrètes par phase.

## 💡 RECOMMANDATIONS PRIORITAIRES
Top 5 des actions à faire immédiatement.

Sois concis, actionnable et basé sur les données.""")

        chain = prompt | self.llm

        result = chain.invoke({
            "url": url,
            "metier": metier,
            "pages_summary": pages_summary,
            "competitor_summary": competitor_summary
        })

        return result.content

    def _format_context(self, data: Dict) -> str:
        """Format analysis data for LLM context."""
        content = data.get('content', {})
        technical = content.get('technical', {})

        return f"""
CONTEXTE RÉEL DE LA PAGE:
- Titre: {content.get('title', 'Non trouvé')}
- Meta description: {content.get('meta_description', 'Non trouvé')}
- Nombre de mots: {technical.get('word_count', 0)}
- H1: {content.get('headings', {}).get('h1', ['Aucun'])}
- H2: {content.get('headings', {}).get('h2', ['Aucun'])}
- Images sans alt: {data.get('images_without_alt', 0)}/{data.get('total_images', 0)}
- Liens internes: {data.get('internal_links', 0)}
- Liens externes: {data.get('external_links', 0)}
- Viewport meta: {data.get('has_viewport', False)}
- Canonical: {technical.get('has_canonical', False)}
- HTTPS: {technical.get('https', False)}
- Schémas structurés: {data.get('schema_count', 0)}
- Score vitesse: {data.get('performance_score', 'N/A')}/100
- Mobile-friendly: {data.get('mobile_friendly', False)}

EXTRAIT DU CONTENU (500 premiers mots):
{content.get('content_text', '')[:1500]}
"""
