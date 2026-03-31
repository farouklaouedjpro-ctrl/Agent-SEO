"""
Display component for SEO Agent Streamlit app.
Handles rendering of analysis results with visual elements.
"""

import streamlit as st
from typing import Dict, Optional


def display_dashboard(results: Dict):
    """Display the main dashboard with key metrics."""

    st.header("📊 Tableau de Bord")

    # Global score display
    global_score = results.get('global_score', 0)

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        _display_score_card("SEO Global", global_score, "/100")

    # Get homepage data for detailed metrics
    page_results = results.get('page_results', {})
    homepage = page_results.get('Accueil', page_results.get('Homepage', {}))

    if homepage:
        speed = homepage.get('speed', {})
        mobile = homepage.get('mobile', {})
        content = homepage.get('content', {})
        backlink_data = results.get('backlink_data', {})

        with col2:
            perf_score = speed.get('performance_score', 'N/A')
            _display_metric_card("⚡ Performance", str(perf_score), "/100")

        with col3:
            is_mobile = mobile.get('is_mobile_friendly', False)
            status = "✅ Oui" if is_mobile else "❌ Non"
            _display_metric_card("📱 Mobile", status, "")

        with col4:
            total_backlinks = backlink_data.get('backlink_profile', {}).get('total_backlinks', 'N/A')
            _display_metric_card("🔗 Backlinks", str(total_backlinks), "")

        with col5:
            # Content suggestions count
            content_suggestions = results.get('content_suggestions', {})
            suggestions_count = content_suggestions.get('summary', {}).get('suggestions_generated', 0)
            _display_metric_card("💡 Suggestions", str(suggestions_count), "")

    # Recommendations summary
    recommendations = results.get('recommendations', [])
    if recommendations:
        high = len([r for r in recommendations if r.get('priority') == 'high'])
        medium = len([r for r in recommendations if r.get('priority') == 'medium'])
        low = len([r for r in recommendations if r.get('priority') == 'low'])

        st.markdown("---")

        rec_col1, rec_col2, rec_col3 = st.columns(3)

        with rec_col1:
            st.metric("🔴 Haute Priorité", high, delta=None if high == 0 else "Action requise")

        with rec_col2:
            st.metric("🟡 Priorité Moyenne", medium)

        with rec_col3:
            st.metric("🟢 Basse Priorité", low)


def _display_score_card(label: str, score: int, suffix: str = ""):
    """Display a score card with color coding."""

    if isinstance(score, (int, float)):
        if score >= 80:
            color = "#28a745"  # Green
            emoji = "🟢"
        elif score >= 60:
            color = "#20c997"  # Teal
            emoji = "🔵"
        elif score >= 40:
            color = "#ffc107"  # Yellow
            emoji = "🟡"
        else:
            color = "#dc3545"  # Red
            emoji = "🔴"

        st.markdown(f"""
        <div style="text-align: center; padding: 1rem;">
            <h3 style="margin: 0; color: {color}; font-size: 2rem;">
                {emoji} {score}{suffix}
            </h3>
            <p style="margin: 0; color: #666;">{label}</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.metric(label, str(score))


def _display_metric_card(label: str, value: str, suffix: str = ""):
    """Display a metric card."""
    st.markdown(f"""
    <div style="text-align: center; padding: 1rem; background: #f8f9fa; border-radius: 10px;">
        <h3 style="margin: 0; font-size: 1.2rem;">{value}{suffix}</h3>
        <p style="margin: 0; color: #666; font-size: 0.9rem;">{label}</p>
    </div>
    """, unsafe_allow_html=True)


def display_score_gauge(score: int, label: str = "Score"):
    """Display a score gauge using progress bar."""

    col1, col2 = st.columns([3, 1])

    with col1:
        st.progress(score / 100)

    with col2:
        if score >= 80:
            st.success(f"**{score}/100**")
        elif score >= 60:
            st.info(f"**{score}/100**")
        elif score >= 40:
            st.warning(f"**{score}/100**")
        else:
            st.error(f"**{score}/100**")


def display_status_badge(status: bool, label: str, true_text: str = "Oui", false_text: str = "Non"):
    """Display a status badge."""

    if status:
        st.success(f"✅ {label}: {true_text}")
    else:
        st.error(f"❌ {label}: {false_text}")


def display_metric_row(metrics: list):
    """
    Display a row of metrics.

    Args:
        metrics: List of tuples (label, value, suffix)
    """
    cols = st.columns(len(metrics))

    for i, (label, value, suffix) in enumerate(metrics):
        with cols[i]:
            st.metric(label, value, suffix)


def display_analysis_summary(results: Dict):
    """Display a summary of the analysis."""

    st.subheader("📋 Résumé de l'Analyse")

    url = results.get('url', 'N/A')
    metier = results.get('metier', 'N/A')
    analysis_type = results.get('analysis_type', 'N/A')

    col1, col2, col3 = st.columns(3)

    with col1:
        st.info(f"**🌐 Site:** {url}")

    with col2:
        st.info(f"**💼 Métier:** {metier}")

    with col3:
        type_labels = {
            'quick': 'Rapide',
            'technical': 'Technique',
            'full': 'Complète'
        }
        st.info(f"**📊 Type:** {type_labels.get(analysis_type, analysis_type)}")


def display_error_summary(page_results: Dict):
    """Display errors from page analysis."""

    errors = []

    for page_name, page_data in page_results.items():
        if page_data.get('error'):
            errors.append((page_name, page_data['error']))

        content = page_data.get('content', {})
        if content.get('error'):
            errors.append((page_name, content['error']))

    if errors:
        with st.expander("⚠️ Erreurs détectées", expanded=False):
            for page_name, error in errors:
                st.error(f"**{page_name}**: {error}")


def display_technical_details(tech_data: Dict):
    """Display detailed technical analysis."""

    with st.expander("🔧 Détails Techniques", expanded=False):

        # Speed metrics
        speed = tech_data.get('speed', {})
        if speed:
            st.markdown("### ⚡ Métriques de Performance")

            metrics = [
                ("Score Performance", speed.get('performance_score', 'N/A'), "/100"),
                ("First Contentful Paint", speed.get('first_contentful_paint', 'N/A'), ""),
                ("Largest Contentful Paint", speed.get('largest_contentful_paint', 'N/A'), ""),
                ("Time to Interactive", speed.get('time_to_interactive', 'N/A'), ""),
            ]

            display_metric_row([m for m in metrics if m[1] != 'N/A'])

        # Mobile metrics
        mobile = tech_data.get('mobile', {})
        if mobile:
            st.markdown("### 📱 Métriques Mobiles")

            col1, col2 = st.columns(2)

            with col1:
                display_status_badge(
                    mobile.get('is_mobile_friendly', False),
                    "Mobile Friendly"
                )

            with col2:
                display_status_badge(
                    mobile.get('has_viewport_meta', False),
                    "Viewport Meta"
                )

        # Security metrics
        security = tech_data.get('security', {})
        if security:
            st.markdown("### 🔒 Sécurité")

            col1, col2 = st.columns(2)

            with col1:
                display_status_badge(
                    security.get('https', False),
                    "HTTPS"
                )

            with col2:
                hsts = security.get('hsts', False)
                display_status_badge(hsts, "HSTS")

        # Structured data
        schemas = tech_data.get('schemas', {})
        if schemas:
            st.markdown("### 📊 Données Structurées")

            schema_count = schemas.get('schema_count', 0)
            st.metric("Schémas détectés", schema_count)


def display_content_summary(content_data: Dict):
    """Display content analysis summary."""

    if content_data.get('error'):
        st.error(f"Erreur: {content_data['error']}")
        return

    with st.expander("📝 Détails du Contenu", expanded=False):

        # Basic info
        st.markdown("### 📋 Informations de Base")

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**Titre:** {content_data.get('title', 'Non trouvé') or 'Non trouvé'}")
            meta = content_data.get('meta_description', 'Non trouvé') or 'Non trouvé'
            st.write(f"**Meta Description:** {meta[:100]}...")

        with col2:
            technical = content_data.get('technical', {})
            st.write(f"**Nombre de mots:** {technical.get('word_count', 0)}")
            st.write(f"**Temps de lecture:** ~{technical.get('word_count', 0) // 200} min")

        # Headings structure
        st.markdown("### 📑 Structure des Titres")

        headings = content_data.get('headings', {})

        col1, col2, col3 = st.columns(3)

        with col1:
            h1_list = headings.get('h1', [])
            st.write(f"**H1:** {len(h1_list)}")
            for h in h1_list[:2]:
                st.caption(f"- {h[:50]}...")

        with col2:
            h2_list = headings.get('h2', [])
            st.write(f"**H2:** {len(h2_list)}")

        with col3:
            h3_list = headings.get('h3', [])
            st.write(f"**H3:** {len(h3_list)}")

        # Images
        st.markdown("### 🖼️ Images")

        images = content_data.get('images', [])
        missing_alt = sum(1 for img in images if not img.get('has_alt'))

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total Images", len(images))

        with col2:
            st.metric("Avec Alt", len(images) - missing_alt)

        with col3:
            st.metric("Sans Alt", missing_alt, delta=None if missing_alt == 0 else "⚠️")

        # Links
        st.markdown("### 🔗 Liens")

        links = content_data.get('links', {})

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Liens Internes", len(links.get('internal', [])))

        with col2:
            st.metric("Liens Externes", len(links.get('external', [])))


def format_results_for_display(results: Dict) -> Dict:
    """
    Format raw results for better display.

    Args:
        results: Raw analysis results

    Returns:
        Formatted results dictionary
    """
    formatted = results.copy()

    # Ensure all expected keys exist
    defaults = {
        'global_score': 0,
        'page_results': {},
        'competitor_data': {},
        'backlink_data': {},
        'content_suggestions': {},
        'recommendations': [],
        'report': ''
    }

    for key, default in defaults.items():
        if key not in formatted:
            formatted[key] = default

    return formatted
