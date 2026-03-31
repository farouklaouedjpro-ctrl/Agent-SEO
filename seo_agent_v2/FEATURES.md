# SEO Agent v2 - New Features Documentation

## Overview
This document describes the new features added to the SEO Agent v2 to address the main improvement axes.

## 1. Sitemap and robots.txt Analysis

### Module: `SitemapAnalyzer`
- **Location**: `src/analyzer/sitemap.py`
- **Functionality**:
  - Fetches and parses `robots.txt` files
  - Extracts directives, user-agents, and sitemap references
  - Validates `robots.txt` for common SEO issues
  - Fetches and parses `sitemap.xml` files
  - Validates sitemap structure and content
  - Detects sitemap indexes and regular sitemaps
  - Calculates compliance score (0-100)

### Integration
- Added to `TechnicalAnalyzer` as `analyze_sitemap_robots()` method
- Integrated in page analysis for homepage only (to avoid duplicate analysis)
- Results included in LLM context for comprehensive reporting

### Configuration
No additional configuration required. Works automatically with any URL.

## 2. Structured Data Validation

### Module: `StructuredDataValidator`
- **Location**: `src/analyzer/structured_data.py`
- **Functionality**:
  - Validates JSON-LD structured data against Schema.org requirements
  - Checks for required and recommended properties per schema type
  - Determines rich result eligibility (Product, Article, LocalBusiness, etc.)
  - Provides specific validation rules for 9 common schema types
  - Generates detailed validation reports with errors, warnings, and recommendations
  - Calculates validation score (0-100)

### Supported Schema Types
1. Product
2. Article
3. LocalBusiness
4. Organization
5. Person
6. Event
7. Recipe
8. FAQPage
9. BreadcrumbList
10. WebSite

### Integration
- Enhanced `TechnicalAnalyzer.analyze_schemas()` to include validation
- Validation results added to LLM context
- Detailed validation data available in analysis results

## 3. Backlink Analysis

### Module: `BacklinkAnalyzer`
- **Location**: `src/analyzer/backlinks.py`
- **Functionality**:
  - Supports multiple API providers: Ahrefs, SEMrush, Moz
  - Fetches backlink profile data including:
    - Total backlinks count
    - Unique referring domains
    - Domain authority/spam score
    - Top anchor texts
    - Recent and lost backlinks
  - Calculates backlink quality score (0-100)
  - Provides actionable recommendations
  - Supports competitor backlink gap analysis (requires API)

### Configuration
Set environment variables for API access:
```bash
export BACKLINK_API_PROVIDER="ahrefs"  # or "semrush", "moz"
export BACKLINK_API_KEY="your_api_key"
```

### Fallback Mode
When no API is configured, provides basic analysis with placeholder data and recommendations for API configuration.

### Integration
- Added as separate method `analyze_backlinks()` in SEOAgent
- Integrated in full analysis workflow
- Backlink recommendations included in final report

## 4. Content Gap Analysis & Suggestions

### Module: `ContentSuggestionEngine`
- **Location**: `src/analyzer/content_suggestions.py`
- **Functionality**:
  - Analyzes content gaps between site and competitors
  - Extracts topics from site and competitor content
  - Identifies uncovered keywords and topics
  - Prioritizes content gaps based on:
    - Keyword importance (high-volume vs long-tail)
    - Competitor coverage percentage
    - Search volume estimates
  - Generates detailed content suggestions with:
    - Compelling titles
    - Content outlines
    - Target word counts
    - Internal linking opportunities
    - Competitive advantages
  - Creates content calendars (12-week planning)
  - Calculates priority scores (1-100)

### Content Types Supported
- Guides (2000-5000 words)
- Articles (800-2000 words)
- Lists (1000-3000 words)
- Tutorials (1500-4000 words)
- Comparisons (1000-2500 words)
- Reviews (800-2000 words)
- FAQs (500-2000 words)
- Case Studies (1000-3000 words)

### Integration
- Added as `generate_content_suggestions()` method in SEOAgent
- Integrated in full analysis workflow
- Content suggestions included in final report
- Gap analysis based on competitor data from existing analysis

## Usage Examples

### 1. Sitemap/robots.txt Analysis
```python
from src.analyzer import SitemapAnalyzer

analyzer = SitemapAnalyzer()
results = analyzer.analyze("https://example.com")
print(results['score'])  # Compliance score 0-100
print(results['recommendations'])  # Actionable recommendations
```

### 2. Structured Data Validation
```python
from src.analyzer import TechnicalAnalyzer

tech_analyzer = TechnicalAnalyzer()
schemas = tech_analyzer.analyze_schemas(html_content)
validation = schemas['validation']
print(validation['summary']['rich_result_eligible'])  # Number eligible for rich results
```

### 3. Backlink Analysis
```python
from src.analyzer import BacklinkAnalyzer

backlink_analyzer = BacklinkAnalyzer(api_provider='ahrefs', api_key='your_key')
profile = backlink_analyzer.analyze_backlinks('example.com')
print(profile['total_backlinks'])
print(profile['recommendations'])
```

### 4. Content Suggestions
```python
from src.analyzer import ContentSuggestionEngine

engine = ContentSuggestionEngine()
gaps = engine.analyze_content_gaps(site_content, competitor_contents, keywords)
suggestions = engine.generate_content_suggestions(gaps, 'https://example.com', 'plombier')
for suggestion in suggestions:
    print(f"{suggestion.title} - Priority: {suggestion.priority_score}")
```

## Environment Variables

### Required for Full Functionality
- `GROQ_API_KEY`: For LLM analysis (already required)
- `PAGESPEED_API_KEY`: For detailed PageSpeed analysis (optional)

### Optional for Enhanced Features
- `BACKLINK_API_PROVIDER`: 'ahrefs', 'semrush', or 'moz'
- `BACKLINK_API_KEY`: API key for chosen provider

## Dependencies
All new modules use existing dependencies. No additional packages required.

## Testing
Run tests with:
```bash
pytest seo_agent_v2/tests/
```

## Future Enhancements
1. Integration with Google Search Console API
2. Real-time SERP tracking
3. Content performance prediction
4. Automated content brief generation
5. Competitor content calendar analysis