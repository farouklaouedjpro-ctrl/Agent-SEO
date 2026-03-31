"""Report generation module for SEO analysis results."""

import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Generates SEO reports from analysis results."""

    def __init__(self, language: str = 'fr'):
        self.language = language

    def generate_page_report(self, page_data: Dict) -> str:
        """Generate a report for a single page analysis."""
        if page_data.get('error'):
            return f"❌ Error analyzing page: {page_data['error']}"

        content = page_data.get('content', {})
        technical = page_data.get('technical', {})
        speed = page_data.get('speed', {})
        mobile = page_data.get('mobile', {})
        schemas = page_data.get('schemas', {})

        report = f"""
## Page Analysis: {page_data.get('page_name', 'Unknown')}
**URL:** {page_data.get('url', 'N/A')}

### Content
- **Title:** {content.get('title', 'Not found') or 'Not found'}
- **Meta Description:** {content.get('meta_description', 'Not found') or 'Not found'}
- **Word Count:** {content.get('technical', {}).get('word_count', 0)}
- **H1:** {', '.join(content.get('headings', {}).get('h1', ['None']))}

### Technical SEO
- **Performance Score:** {speed.get('performance_score', 'N/A')}/100
- **Mobile Friendly:** {'✅ Yes' if mobile.get('is_mobile_friendly') else '❌ No'}
- **HTTPS:** {'✅ Yes' if technical.get('https') else '❌ No'}
- **Structured Data:** {schemas.get('schema_count', 0)} schemas found

### Images
- **Total Images:** {len(content.get('images', []))}
- **Images without Alt:** {sum(1 for img in content.get('images', []) if not img.get('has_alt'))}

### Links
- **Internal Links:** {len(content.get('links', {}).get('internal', []))}
- **External Links:** {len(content.get('links', {}).get('external', []))}
"""
        return report

    def generate_competitor_report(self, competitor_data: Dict) -> str:
        """Generate a competitor analysis report."""
        report = "\n## Competitor Analysis\n"

        for keyword, data in competitor_data.get('competitors_by_keyword', {}).items():
            report += f"\n### Keyword: {keyword}\n"

            if not data:
                report += "- No competitors found\n"
                continue

            for comp in data:
                analysis = comp.get('analysis', {})
                report += f"""
**{comp.get('rank', '?')}. {comp.get('domain', 'Unknown')}**
- Title Length: {analysis.get('title_length', 0)} chars
- Word Count: {analysis.get('word_count', 0)}
- Images: {analysis.get('image_count', 0)}
- Internal Links: {analysis.get('internal_links', 0)}
"""
        return report

    def generate_executive_summary(
        self,
        url: str,
        metier: str,
        page_results: Dict,
        competitor_data: Optional[Dict] = None
    ) -> str:
        """Generate an executive summary report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

        # Calculate overall scores
        scores = []
        for page_data in page_results.values():
            if page_data.get('speed', {}).get('performance_score'):
                scores.append(page_data['speed']['performance_score'])

        avg_score = sum(scores) / len(scores) if scores else 0

        report = f"""
# SEO Analysis Report
**Generated:** {timestamp}
**Site:** {url}
**Business:** {metier}

## Executive Summary

**Overall SEO Score:** {avg_score:.0f}/100

### Pages Analyzed: {len(page_results)}

"""
        # Add page summaries
        for page_name, page_data in page_results.items():
            if page_data.get('error'):
                report += f"- ❌ {page_name}: Error\n"
            else:
                score = page_data.get('speed', {}).get('performance_score', 'N/A')
                mobile = '✅' if page_data.get('mobile', {}).get('is_mobile_friendly') else '❌'
                report += f"- **{page_name}**: Score {score}/100 | Mobile {mobile}\n"

        # Add competitor summary
        if competitor_data:
            report += "\n### Competitor Overview\n"
            for keyword, comps in competitor_data.get('competitors_by_keyword', {}).items():
                report += f"- **{keyword}**: {len(comps)} competitors analyzed\n"

        return report

    def generate_recommendations(self, page_results: Dict) -> List[Dict]:
        """Generate prioritized recommendations based on analysis."""
        recommendations = []

        for page_name, page_data in page_results.items():
            if page_data.get('error'):
                continue

            # Check title
            title = page_data.get('content', {}).get('title')
            if not title:
                recommendations.append({
                    'priority': 'high',
                    'page': page_name,
                    'issue': 'Missing title tag',
                    'recommendation': 'Add a unique, descriptive title tag (50-60 characters)'
                })
            elif len(title) > 60:
                recommendations.append({
                    'priority': 'medium',
                    'page': page_name,
                    'issue': f'Title too long ({len(title)} chars)',
                    'recommendation': 'Shorten title to 50-60 characters'
                })

            # Check meta description
            meta = page_data.get('content', {}).get('meta_description')
            if not meta:
                recommendations.append({
                    'priority': 'high',
                    'page': page_name,
                    'issue': 'Missing meta description',
                    'recommendation': 'Add a compelling meta description (150-160 characters)'
                })

            # Check mobile
            if not page_data.get('mobile', {}).get('is_mobile_friendly'):
                recommendations.append({
                    'priority': 'high',
                    'page': page_name,
                    'issue': 'Not mobile-friendly',
                    'recommendation': 'Ensure viewport meta tag and responsive design'
                })

            # Check images
            images = page_data.get('content', {}).get('images', [])
            missing_alt = sum(1 for img in images if not img.get('has_alt'))
            if missing_alt > 0:
                recommendations.append({
                    'priority': 'medium',
                    'page': page_name,
                    'issue': f'{missing_alt} images missing alt text',
                    'recommendation': 'Add descriptive alt text to all images'
                })

            # Check performance
            score = page_data.get('speed', {}).get('performance_score', 100)
            if score < 50:
                recommendations.append({
                    'priority': 'high',
                    'page': page_name,
                    'issue': f'Poor performance ({score}/100)',
                    'recommendation': 'Optimize images, reduce scripts, enable caching'
                })

        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 3))

        return recommendations

    def format_recommendations(self, recommendations: List[Dict]) -> str:
        """Format recommendations for display."""
        if not recommendations:
            return "✅ No major issues found!"

        report = "\n## Recommendations\n"

        high = [r for r in recommendations if r['priority'] == 'high']
        medium = [r for r in recommendations if r['priority'] == 'medium']
        low = [r for r in recommendations if r['priority'] == 'low']

        if high:
            report += "\n### 🔴 High Priority\n"
            for r in high:
                report += f"- **{r['page']}**: {r['issue']}\n  - {r['recommendation']}\n"

        if medium:
            report += "\n### 🟡 Medium Priority\n"
            for r in medium:
                report += f"- **{r['page']}**: {r['issue']}\n  - {r['recommendation']}\n"

        if low:
            report += "\n### 🟢 Low Priority\n"
            for r in low:
                report += f"- **{r['page']}**: {r['issue']}\n  - {r['recommendation']}\n"

        return report
