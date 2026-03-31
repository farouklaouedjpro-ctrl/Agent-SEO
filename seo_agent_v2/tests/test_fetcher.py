"""Tests for ContentFetcher module."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import requests

from src.fetcher import ContentFetcher
from src.errors.exceptions import NetworkError, ValidationError


class TestContentFetcher:
    """Test suite for ContentFetcher."""

    @pytest.fixture
    def fetcher(self):
        """Create a ContentFetcher instance for testing."""
        return ContentFetcher(timeout=5, max_retries=1)

    def test_validate_url_with_https(self, fetcher):
        """Test URL validation with https prefix."""
        url = "https://example.com"
        result = fetcher.validate_url(url)
        assert result == url

    def test_validate_url_without_protocol(self, fetcher):
        """Test URL validation without protocol."""
        url = "example.com"
        result = fetcher.validate_url(url)
        assert result == "https://example.com"

    def test_validate_url_empty(self, fetcher):
        """Test URL validation with empty string."""
        with pytest.raises(ValidationError):
            fetcher.validate_url("")

    def test_validate_url_invalid(self, fetcher):
        """Test URL validation with invalid URL."""
        with pytest.raises(ValidationError):
            fetcher.validate_url("not a valid url")

    @patch('requests.Session.get')
    def test_fetch_page_success(self, mock_get, fetcher):
        """Test successful page fetch."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = '''
        <html>
            <head><title>Test Page</title></head>
            <body><h1>Hello World</h1></body>
        </html>
        '''
        mock_get.return_value = mock_response

        result = fetcher.fetch_page("https://example.com", use_cache=False)

        assert result['status_code'] == 200
        assert result['title'] == "Test Page"
        assert 'h1' in result['headings']

    @patch('requests.Session.get')
    def test_fetch_page_timeout(self, mock_get, fetcher):
        """Test page fetch timeout handling."""
        mock_get.side_effect = requests.Timeout("Timeout")

        result = fetcher.fetch_page("https://example.com", use_cache=False)

        assert result['error'] is not None

    @patch('requests.Session.get')
    def test_fetch_page_connection_error(self, mock_get, fetcher):
        """Test page fetch connection error handling."""
        mock_get.side_effect = requests.ConnectionError("Connection failed")

        result = fetcher.fetch_page("https://example.com", use_cache=False)

        assert result['error'] is not None

    def test_parse_html_with_images(self, fetcher):
        """Test HTML parsing with images."""
        html = '''
        <html>
            <head><title>Image Test</title></head>
            <body>
                <img src="test.jpg" alt="Test Image">
                <img src="no-alt.jpg">
            </body>
        </html>
        '''
        result = fetcher._parse_html(html, "https://example.com")

        assert len(result['images']) == 2
        assert result['images'][0]['has_alt'] is True
        assert result['images'][1]['has_alt'] is False

    def test_parse_html_with_links(self, fetcher):
        """Test HTML parsing with links."""
        html = '''
        <html>
            <body>
                <a href="https://example.com/page1">Internal</a>
                <a href="https://external.com">External</a>
            </body>
        </html>
        '''
        result = fetcher._parse_html(html, "https://example.com")

        assert len(result['links']['internal']) == 1
        assert len(result['links']['external']) == 1

    def test_parse_html_headings(self, fetcher):
        """Test HTML parsing with headings."""
        html = '''
        <html>
            <body>
                <h1>Main Title</h1>
                <h2>Subtitle 1</h2>
                <h2>Subtitle 2</h2>
            </body>
        </html>
        '''
        result = fetcher._parse_html(html, "https://example.com")

        assert 'h1' in result['headings']
        assert 'h2' in result['headings']
        assert len(result['headings']['h2']) == 2
