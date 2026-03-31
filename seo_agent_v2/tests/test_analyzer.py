"""Tests for analyzer modules."""

import pytest
from unittest.mock import Mock, patch

from src.analyzer.technical import TechnicalAnalyzer
from src.analyzer.keywords import KeywordDatabase
from src.analyzer.competitor import CompetitorAnalyzer


class TestTechnicalAnalyzer:
    """Test suite for TechnicalAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create a TechnicalAnalyzer instance."""
        return TechnicalAnalyzer()

    def test_check_mobile_friendly_with_viewport(self, analyzer):
        """Test mobile-friendliness check with proper viewport."""
        html = '''
        <html>
            <head>
                <meta name="viewport" content="width=device-width, initial-scale=1">
            </head>
            <body></body>
        </html>
        '''
        result = analyzer.check_mobile_friendly(html)

        assert result['has_viewport_meta'] is True
        assert result['proper_viewport'] is True
        assert result['is_mobile_friendly'] is True

    def test_check_mobile_friendly_without_viewport(self, analyzer):
        """Test mobile-friendliness check without viewport."""
        html = '<html><body></body></html>'
        result = analyzer.check_mobile_friendly(html)

        assert result['has_viewport_meta'] is False
        assert result['is_mobile_friendly'] is False

    def test_analyze_security_https(self, analyzer):
        """Test security analysis for HTTPS URL."""
        result = analyzer.analyze_security("https://example.com")

        assert result['https_enabled'] is True
        assert result['security_score'] == 100
        assert len(result['recommendations']) == 0

    def test_analyze_security_http(self, analyzer):
        """Test security analysis for HTTP URL."""
        result = analyzer.analyze_security("http://example.com")

        assert result['https_enabled'] is False
        assert result['security_score'] == 0
        assert len(result['recommendations']) > 0

    def test_analyze_schemas_jsonld(self, analyzer):
        """Test schema detection with JSON-LD."""
        html = '''
        <html>
            <head>
                <script type="application/ld+json">
                {"@type": "Organization", "name": "Test"}
                </script>
            </head>
            <body></body>
        </html>
        '''
        result = analyzer.analyze_schemas(html)

        assert result['has_structured_data'] is True
        assert result['schema_count'] == 1
        assert 'Organization' in result['schemas_found']['json_ld']

    def test_analyze_schemas_microdata(self, analyzer):
        """Test schema detection with Microdata."""
        html = '''
        <html>
            <body>
                <div itemscope itemtype="http://schema.org/Product">
                    <span itemprop="name">Test Product</span>
                </div>
            </body>
        </html>
        '''
        result = analyzer.analyze_schemas(html)

        assert result['has_structured_data'] is True
        assert 'Product' in result['schemas_found']['microdata']

    @patch('requests.get')
    def test_local_speed_analysis(self, mock_get, analyzer):
        """Test local speed analysis."""
        mock_response = Mock()
        mock_response.content = b'<html><body>Test content</body></html>'
        mock_response.text = '<html><body>Test content</body></html>'
        mock_get.return_value = mock_response

        result = analyzer._local_speed_analysis("https://example.com")

        assert 'performance_score' in result
        assert 'load_time_seconds' in result


class TestKeywordDatabase:
    """Test suite for KeywordDatabase."""

    @pytest.fixture
    def keyword_db(self):
        """Create a KeywordDatabase instance."""
        return KeywordDatabase()

    def test_get_keywords_plombier(self, keyword_db):
        """Test getting keywords for plombier."""
        keywords = keyword_db.get_keywords_for_business("plombier")

        assert 'high_volume' in keywords
        assert 'long_tail' in keywords
        assert 'plombier' in keywords['high_volume']

    def test_get_keywords_restaurant(self, keyword_db):
        """Test getting keywords for restaurant."""
        keywords = keyword_db.get_keywords_for_business("restaurant")

        assert 'high_volume' in keywords
        assert 'restaurant' in keywords['high_volume']

    def test_get_keywords_unknown(self, keyword_db):
        """Test getting keywords for unknown business type."""
        keywords = keyword_db.get_keywords_for_business("unknown_business")

        assert 'high_volume' in keywords
        assert 'unknown_business' in keywords['high_volume'][0]

    def test_analyze_keyword_relevance_high(self, keyword_db):
        """Test keyword relevance analysis with high relevance."""
        content = "This is a test page about plombier services. " * 10
        result = keyword_db.analyze_keyword_relevance("plombier", content)

        assert result['occurrences'] > 0
        assert result['relevance_score'] > 0

    def test_analyze_keyword_relevance_low(self, keyword_db):
        """Test keyword relevance analysis with low relevance."""
        content = "This is a random page with no relevant keywords."
        result = keyword_db.analyze_keyword_relevance("xyznonexistent", content)

        assert result['occurrences'] == 0
        assert result['relevance_score'] == 0

    def test_calculate_relevance_score(self, keyword_db):
        """Test relevance score calculation."""
        # High score scenario
        score = keyword_db._calculate_relevance_score(
            occurrences=5,
            density=2.0,
            in_title=True,
            in_headings=True
        )
        assert score == 100

        # Low score scenario
        score = keyword_db._calculate_relevance_score(
            occurrences=0,
            density=0,
            in_title=False,
            in_headings=False
        )
        assert score == 0


class TestCompetitorAnalyzer:
    """Test suite for CompetitorAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create a CompetitorAnalyzer instance."""
        return CompetitorAnalyzer()

    def test_compare_with_competitors_empty(self, analyzer):
        """Test comparison with no competitors."""
        result = analyzer.compare_with_competitors({}, [])

        assert 'error' in result

    def test_compare_with_competitors_valid(self, analyzer):
        """Test comparison with valid competitors."""
        my_page = {
            'title_length': 55,
            'word_count': 800,
            'image_count': 5,
            'internal_links': 10
        }

        competitors = [
            {
                'title_length': 50,
                'word_count': 600,
                'image_count': 3,
                'internal_links': 8
            },
            {
                'title_length': 60,
                'word_count': 1000,
                'image_count': 7,
                'internal_links': 12
            }
        ]

        result = analyzer.compare_with_competitors(my_page, competitors)

        assert 'comparison' in result
        assert 'word_count' in result['comparison']
        assert result['comparison']['word_count']['mine'] == 800
