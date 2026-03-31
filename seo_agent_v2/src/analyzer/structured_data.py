"""Structured data validation module for Schema.org compliance."""

import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SchemaValidationResult:
    """Result of schema validation."""
    schema_type: str
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    recommendations: List[str]
    missing_required: List[str]
    missing_recommended: List[str]
    rich_result_eligible: bool
    rich_result_types: List[str]


class StructuredDataValidator:
    """Validates structured data (JSON-LD, Microdata) against Schema.org requirements."""

    # Common Schema.org types and their required/recommended properties
    SCHEMA_REQUIREMENTS = {
        'Product': {
            'required': ['name', 'description'],
            'recommended': ['image', 'sku', 'brand', 'offers', 'aggregateRating', 'review'],
            'rich_results': ['Product'],
            'required_for_rich_results': ['name', 'image', 'offers']
        },
        'Article': {
            'required': ['headline', 'author', 'datePublished'],
            'recommended': ['image', 'dateModified', 'publisher', 'description'],
            'rich_results': ['Article', 'NewsArticle'],
            'required_for_rich_results': ['headline', 'image', 'datePublished', 'author']
        },
        'LocalBusiness': {
            'required': ['name', 'address'],
            'recommended': ['telephone', 'openingHours', 'image', 'url', 'geo', 'priceRange'],
            'rich_results': ['LocalBusiness'],
            'required_for_rich_results': ['name', 'address', 'telephone']
        },
        'Organization': {
            'required': ['name'],
            'recommended': ['url', 'logo', 'contactPoint', 'sameAs', 'address'],
            'rich_results': ['Organization'],
            'required_for_rich_results': ['name', 'url', 'logo']
        },
        'Person': {
            'required': ['name'],
            'recommended': ['image', 'url', 'jobTitle', 'worksFor'],
            'rich_results': ['Person'],
            'required_for_rich_results': ['name', 'image']
        },
        'Event': {
            'required': ['name', 'startDate', 'location'],
            'recommended': ['endDate', 'description', 'image', 'offers', 'organizer'],
            'rich_results': ['Event'],
            'required_for_rich_results': ['name', 'startDate', 'location', 'image']
        },
        'Recipe': {
            'required': ['name', 'recipeIngredient', 'recipeInstructions'],
            'recommended': ['image', 'author', 'datePublished', 'prepTime', 'cookTime', 'nutrition'],
            'rich_results': ['Recipe'],
            'required_for_rich_results': ['name', 'image', 'recipeIngredient', 'recipeInstructions']
        },
        'FAQPage': {
            'required': ['mainEntity'],
            'recommended': ['description'],
            'rich_results': ['FAQ'],
            'required_for_rich_results': ['mainEntity']
        },
        'BreadcrumbList': {
            'required': ['itemListElement'],
            'recommended': ['description'],
            'rich_results': ['Breadcrumb'],
            'required_for_rich_results': ['itemListElement']
        },
        'WebSite': {
            'required': ['name', 'url'],
            'recommended': ['potentialAction', 'publisher'],
            'rich_results': ['Sitelinks Searchbox'],
            'required_for_rich_results': ['name', 'url', 'potentialAction']
        }
    }

    def __init__(self):
        pass

    def validate_json_ld(self, json_ld_data: Dict) -> SchemaValidationResult:
        """Validate a single JSON-LD object."""
        schema_type = json_ld_data.get('@type', 'Unknown')
        
        errors = []
        warnings = []
        recommendations = []
        missing_required = []
        missing_recommended = []
        rich_result_eligible = False
        rich_result_types = []

        # Get requirements for this schema type
        requirements = self.SCHEMA_REQUIREMENTS.get(schema_type, {})
        
        if not requirements:
            warnings.append(f"No validation rules defined for schema type: {schema_type}")
            return SchemaValidationResult(
                schema_type=schema_type,
                is_valid=True,  # Assume valid if we don't know the rules
                errors=errors,
                warnings=warnings,
                recommendations=recommendations,
                missing_required=missing_required,
                missing_recommended=missing_recommended,
                rich_result_eligible=False,
                rich_result_types=[]
            )

        # Check required properties
        for prop in requirements.get('required', []):
            if prop not in json_ld_data or not json_ld_data[prop]:
                missing_required.append(prop)
                errors.append(f"Missing required property: {prop}")

        # Check recommended properties
        for prop in requirements.get('recommended', []):
            if prop not in json_ld_data or not json_ld_data[prop]:
                missing_recommended.append(prop)
                recommendations.append(f"Add recommended property: {prop}")

        # Check for rich result eligibility
        required_for_rich = requirements.get('required_for_rich_results', [])
        if all(prop in json_ld_data and json_ld_data[prop] for prop in required_for_rich):
            rich_result_eligible = True
            rich_result_types = requirements.get('rich_results', [])

        # Additional validations based on schema type
        additional_errors, additional_warnings = self._validate_schema_specific(json_ld_data, schema_type)
        errors.extend(additional_errors)
        warnings.extend(additional_warnings)

        is_valid = len(errors) == 0

        return SchemaValidationResult(
            schema_type=schema_type,
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            recommendations=recommendations,
            missing_required=missing_required,
            missing_recommended=missing_recommended,
            rich_result_eligible=rich_result_eligible,
            rich_result_types=rich_result_types
        )

    def _validate_schema_specific(self, data: Dict, schema_type: str) -> tuple:
        """Perform schema-type-specific validations."""
        errors = []
        warnings = []

        if schema_type == 'Product':
            # Validate offers
            offers = data.get('offers')
            if offers:
                if isinstance(offers, dict):
                    if 'price' not in offers and 'priceCurrency' not in offers:
                        errors.append("Product offers should include price and priceCurrency")
                elif isinstance(offers, list):
                    for i, offer in enumerate(offers):
                        if 'price' not in offer and 'priceCurrency' not in offer:
                            errors.append(f"Product offer {i} should include price and priceCurrency")

        elif schema_type == 'Article':
            # Validate date format
            date_published = data.get('datePublished')
            if date_published and not self._is_valid_date(date_published):
                warnings.append("datePublished should be in ISO 8601 format")

        elif schema_type == 'LocalBusiness':
            # Validate address
            address = data.get('address')
            if address and isinstance(address, dict):
                if 'streetAddress' not in address:
                    warnings.append("Address should include streetAddress")
                if 'addressLocality' not in address:
                    warnings.append("Address should include addressLocality")
                if 'postalCode' not in address:
                    warnings.append("Address should include postalCode")

        elif schema_type == 'FAQPage':
            # Validate mainEntity
            main_entity = data.get('mainEntity')
            if main_entity:
                if not isinstance(main_entity, list):
                    errors.append("FAQPage mainEntity should be an array")
                else:
                    for i, item in enumerate(main_entity):
                        if 'name' not in item or 'acceptedAnswer' not in item:
                            errors.append(f"FAQ item {i} should have name and acceptedAnswer")
                        elif 'text' not in item.get('acceptedAnswer', {}):
                            errors.append(f"FAQ item {i} acceptedAnswer should have text")

        return errors, warnings

    def _is_valid_date(self, date_str: str) -> bool:
        """Check if date string is in ISO 8601 format."""
        import re
        # Basic ISO 8601 pattern
        pattern = r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?)?$'
        return bool(re.match(pattern, str(date_str)))

    def validate_all_schemas(self, schemas_data: List[Dict]) -> Dict:
        """Validate all schemas found in a page."""
        results = []
        summary = {
            'total_schemas': len(schemas_data),
            'valid_schemas': 0,
            'invalid_schemas': 0,
            'rich_result_eligible': 0,
            'schema_types': {},
            'total_errors': 0,
            'total_warnings': 0
        }

        for schema_data in schemas_data:
            result = self.validate_json_ld(schema_data)
            results.append(result)

            # Update summary
            schema_type = result.schema_type
            summary['schema_types'][schema_type] = summary['schema_types'].get(schema_type, 0) + 1
            
            if result.is_valid:
                summary['valid_schemas'] += 1
            else:
                summary['invalid_schemas'] += 1
            
            if result.rich_result_eligible:
                summary['rich_result_eligible'] += 1
            
            summary['total_errors'] += len(result.errors)
            summary['total_warnings'] += len(result.warnings)

        # Generate recommendations
        recommendations = self._generate_validation_recommendations(results, summary)

        return {
            'results': results,
            'summary': summary,
            'recommendations': recommendations
        }

    def _generate_validation_recommendations(self, results: List[SchemaValidationResult], summary: Dict) -> List[Dict]:
        """Generate recommendations based on validation results."""
        recommendations = []

        # General recommendations
        if summary['total_schemas'] == 0:
            recommendations.append({
                'type': 'critical',
                'message': 'No structured data found',
                'details': 'Add JSON-LD structured data to help search engines understand your content',
                'priority': 1
            })

        if summary['invalid_schemas'] > 0:
            recommendations.append({
                'type': 'error',
                'message': f'{summary["invalid_schemas"]} invalid schema(s) found',
                'details': 'Fix validation errors to ensure proper rich result eligibility',
                'priority': 2
            })

        # Specific recommendations for each schema
        for result in results:
            if not result.is_valid and result.errors:
                for error in result.errors[:2]:  # Limit to 2 errors per schema
                    recommendations.append({
                        'type': 'error',
                        'message': f'{result.schema_type}: {error}',
                        'details': f'Fix this error in your {result.schema_type} schema',
                        'priority': 3
                    })

            if not result.rich_result_eligible and result.schema_type in self.SCHEMA_REQUIREMENTS:
                missing = result.missing_required + result.missing_recommended
                if missing:
                    recommendations.append({
                        'type': 'warning',
                        'message': f'{result.schema_type} not eligible for rich results',
                        'details': f'Missing properties: {", ".join(missing[:3])}',
                        'priority': 4
                    })

        # Sort by priority
        recommendations.sort(key=lambda x: x['priority'])

        return recommendations

    def calculate_score(self, validation_data: Dict) -> int:
        """Calculate a score from 0-100 for structured data validation."""
        summary = validation_data.get('summary', {})
        
        if summary.get('total_schemas', 0) == 0:
            return 0

        score = 100
        
        # Deduct for invalid schemas
        invalid_ratio = summary.get('invalid_schemas', 0) / summary['total_schemas']
        score -= invalid_ratio * 50
        
        # Deduct for schemas not eligible for rich results
        if summary['total_schemas'] > 0:
            non_eligible_ratio = (summary['total_schemas'] - summary.get('rich_result_eligible', 0)) / summary['total_schemas']
            score -= non_eligible_ratio * 30
        
        # Deduct for errors and warnings
        score -= min(20, summary.get('total_errors', 0) * 2)
        score -= min(10, summary.get('total_warnings', 0))
        
        return max(0, min(100, int(score)))