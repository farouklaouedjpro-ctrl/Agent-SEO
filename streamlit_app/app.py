"""
SEO Agent V2 - Streamlit Web Interface
Main application file for interactive SEO analysis.
"""

import streamlit as st
import sys
import os
from pathlib import Path
from datetime import datetime
import json

# Add parent directory to path to import SEO agent modules
sys.path.insert(0, str(Path(__file__).parent.parent / "seo_agent_v2"))

from components.analysis import SEOAnalyzer
from components.display import display_dashboard, format_results_for_display
from components.charts import create_score_chart, create_comparison_chart
from utils.validators import validate_url, sanitize_input
from utils.helpers import format_analysis_type, get_demo_urls

# Page configuration
st.set_page_config(
    page_title="SEO Agent - Analyse Gratuite",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #FF6B35 0%, #F7931E 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .main-header h1 {
        color: white;
        margin: 0;
    }
    .main-header p {
        color: white;
        opacity: 0.9;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        text-align: center;
    }
    .score-excellent { color: #28a745; }
    .score-good { color: #20c997; }
    .score-fair { color: #ffc107; }
    .score-poor { color: #dc3545; }
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #FF6B35 0%, #F7931E 100%);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = None
if 'analysis_running' not in st.session_state:
    st.session_state.analysis_running = False
if 'analysis_count' not in st.session_state:
    st.session_state.analysis_count = 0


def main():
    """Main application entry point."""

    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🔍 SEO Agent V2</h1>
        <p>Analyse SEO gratuite et instantanée de votre site web</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar configuration
    with st.sidebar:
        st.markdown("### 🔍 SEO Agent V2")
        st.markdown("---")

        st.header("📊 Configuration")

        # URL input with validation
        url_input = st.text_input(
            "🌐 URL du site",
            placeholder="https://example.com",
            help="Entrez l'URL complète de votre site web"
        )

        # Auto-add https:// if missing
        if url_input and not url_input.startswith(('http://', 'https://')):
            url_input = 'https://' + url_input

        # Business type input
        metier = st.text_input(
            "💼 Votre métier/spécialité",
            placeholder="plombier, restaurant, dentiste...",
            help="Indiquez votre activité professionnelle"
        )

        # Analysis type selection
        analysis_type = st.selectbox(
            "📋 Type d'analyse",
            options=["Complète", "Rapide", "Technique uniquement"],
            index=0,
            help="Choisissez le niveau de détail de l'analyse"
        )

        st.markdown("---")

        # Demo URLs for quick testing
        st.subheader("🎯 Sites de démo")
        demo_urls = get_demo_urls()
        selected_demo = st.selectbox(
            "Choisir un site démo",
            options=[""] + list(demo_urls.keys()),
            format_func=lambda x: "Sélectionner..." if x == "" else x
        )

        if selected_demo:
            url_input = demo_urls[selected_demo]
            st.info(f"URL démo: {url_input}")

        st.markdown("---")

        # Analyze button
        analyze_button = st.button(
            "🚀 Lancer l'analyse",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.analysis_running
        )

        # Analysis info
        st.markdown("""
        <div style="font-size: 0.85rem; color: #666;">
            <p>⏱️ Temps estimé: 15-30 secondes</p>
            <p>🔒 Aucune inscription requise</p>
            <p>📥 Rapport téléchargeable</p>
        </div>
        """, unsafe_allow_html=True)

    # Main content area
    if analyze_button and url_input and metier:
        # Validate URL
        is_valid, validated_url = validate_url(url_input)

        if not is_valid:
            st.error(f"❌ URL invalide: {validated_url}")
        else:
            # Run analysis
            run_analysis(validated_url, metier, analysis_type)

    elif analyze_button:
        if not url_input:
            st.error("❌ Veuillez entrer une URL")
        if not metier:
            st.error("❌ Veuillez indiquer votre métier")

    # Display results if available
    elif st.session_state.analysis_results:
        display_analysis_results()

    else:
        # Welcome screen
        display_welcome_screen()


def run_analysis(url: str, metier: str, analysis_type: str):
    """Execute SEO analysis with progress tracking."""

    st.session_state.analysis_running = True

    # Progress indicators
    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        # Initialize analyzer
        analyzer = SEOAnalyzer()

        # Step 1: Initialize
        status_text.text("🔧 Initialisation de l'analyse...")
        progress_bar.progress(10)

        # Step 2: Fetch and analyze
        status_text.text("🌐 Récupération du contenu...")
        progress_bar.progress(20)

        status_text.text("📊 Analyse technique en cours...")
        progress_bar.progress(40)

        # Run analysis based on type
        if analysis_type == "Rapide":
            results = analyzer.quick_analysis(url, metier)
        elif analysis_type == "Technique uniquement":
            results = analyzer.technical_analysis(url)
        else:
            results = analyzer.full_analysis(url, metier)

        progress_bar.progress(80)
        status_text.text("📝 Génération du rapport...")

        # Store results
        st.session_state.analysis_results = results
        st.session_state.analysis_count += 1

        progress_bar.progress(100)
        status_text.text("✅ Analyse terminée !")

        # Rerun to display results
        st.rerun()

    except Exception as e:
        st.error(f"❌ Erreur lors de l'analyse: {str(e)}")
        st.session_state.analysis_running = False

    finally:
        progress_bar.empty()
        status_text.empty()


def display_analysis_results():
    """Display the analysis results."""

    results = st.session_state.analysis_results

    # Action buttons
    col1, col2, col3, col4 = st.columns([1, 1, 1, 2])

    with col1:
        if st.button("🔄 Nouvelle analyse", use_container_width=True):
            st.session_state.analysis_results = None
            st.rerun()

    with col2:
        # Download JSON
        json_data = json.dumps(results, ensure_ascii=False, indent=2)
        st.download_button(
            label="📥 JSON",
            data=json_data,
            file_name=f"seo_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True
        )

    with col3:
        # Download CSV (simplified)
        csv_data = results_to_csv(results)
        st.download_button(
            label="📥 CSV",
            data=csv_data,
            file_name=f"seo_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.markdown("---")

    # Display dashboard and results
    display_dashboard(results)

    st.markdown("---")

    # Detailed tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🔧 Technique",
        "📝 Contenu",
        "🏆 Concurrents",
        "🔗 Backlinks",
        "💡 Suggestions",
        "📄 Rapport"
    ])

    with tab1:
        display_technical_tab(results)

    with tab2:
        display_content_tab(results)

    with tab3:
        display_competitor_tab(results)

    with tab4:
        display_backlinks_tab(results)

    with tab5:
        display_suggestions_tab(results)

    with tab6:
        display_report_tab(results)


def display_technical_tab(results: dict):
    """Display technical analysis tab."""
    st.subheader("🔧 Analyse Technique")

    page_results = results.get('page_results', {})

    for page_name, page_data in page_results.items():
        with st.expander(f"📄 {page_name}", expanded=(page_name == "Accueil")):

            col1, col2, col3 = st.columns(3)

            # Performance score
            speed = page_data.get('speed') or {}
            perf_score = speed.get('performance_score', 'N/A') if speed else 'N/A'

            with col1:
                if isinstance(perf_score, (int, float)):
                    st.metric("⚡ Performance", f"{perf_score}/100")
                    st.progress(perf_score / 100)
                else:
                    st.metric("⚡ Performance", "N/A")

            # Mobile friendly
            mobile = page_data.get('mobile') or {}
            with col2:
                is_mobile = mobile.get('is_mobile_friendly', False) if mobile else False
                st.metric("📱 Mobile", "✅ Oui" if is_mobile else "❌ Non")

            # Security
            security = page_data.get('security') or {}
            content = page_data.get('content') or {}
            technical = content.get('technical') or {}
            with col3:
                https = (security.get('https', False) if security else False) or technical.get('https', False)
                st.metric("🔒 HTTPS", "✅ Oui" if https else "❌ Non")

            # Schemas
            schemas = page_data.get('schemas') or {}
            schema_count = schemas.get('schema_count', 0) if schemas else 0
            st.info(f"📊 Schémas structurés détectés: {schema_count}")


def display_content_tab(results: dict):
    """Display content analysis tab."""
    st.subheader("📝 Analyse du Contenu")

    page_results = results.get('page_results', {})

    for page_name, page_data in page_results.items():
        with st.expander(f"📄 {page_name}", expanded=(page_name == "Accueil")):
            content = page_data.get('content') or {}

            if content.get('error'):
                st.error(f"Erreur: {content['error']}")
                continue

            if not content:
                st.info("Aucune donnée de contenu disponible")
                continue

            col1, col2 = st.columns(2)

            with col1:
                st.markdown("**Informations de base**")
                st.write(f"- **Titre:** {content.get('title', 'Non trouvé') or 'Non trouvé'}")
                st.write(f"- **Meta description:** {(content.get('meta_description', 'Non trouvé') or 'Non trouvé')[:100]}...")

                technical = content.get('technical') or {}
                st.write(f"- **Nombre de mots:** {technical.get('word_count', 0)}")

            with col2:
                st.markdown("**Structure**")
                headings = content.get('headings') or {}
                st.write(f"- **H1:** {', '.join(headings.get('h1', ['Aucun']))[:50]}")
                st.write(f"- **H2:** {len(headings.get('h2', []))} titres")

                images = content.get('images') or []
                missing_alt = sum(1 for img in images if not img.get('has_alt'))
                st.write(f"- **Images:** {len(images)} ({missing_alt} sans alt)")

                links = content.get('links') or {}
                st.write(f"- **Liens internes:** {len(links.get('internal', []))}")
                st.write(f"- **Liens externes:** {len(links.get('external', []))}")


def display_competitor_tab(results: dict):
    """Display competitor analysis tab."""
    st.subheader("🏆 Analyse Concurrentielle")

    competitor_data = results.get('competitor_data', {})
    business_keywords = competitor_data.get('business_keywords', {})

    if business_keywords:
        st.markdown("### 📌 Mots-clés suggérés")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Volume élevé:**")
            for kw in business_keywords.get('high_volume', [])[:5]:
                st.badge(kw, color="blue")

        with col2:
            st.markdown("**Longue traîne:**")
            for kw in business_keywords.get('long_tail', [])[:5]:
                st.badge(kw, color="green")

    st.markdown("---")
    st.markdown("### 🏅 Concurrents par mot-clé")

    competitors_by_keyword = competitor_data.get('competitors_by_keyword', {})

    if competitors_by_keyword:
        for keyword, comps in competitors_by_keyword.items():
            with st.expander(f"🔑 {keyword} ({len(comps)} concurrents)"):
                for comp in comps[:5]:
                    analysis = comp.get('analysis', {})
                    col1, col2, col3 = st.columns([3, 1, 1])

                    with col1:
                        st.write(f"**{comp.get('rank', '?')}. {comp.get('domain', 'Inconnu')}**")
                    with col2:
                        st.write(f"📝 {analysis.get('word_count', 0)} mots")
                    with col3:
                        st.write(f"🖼️ {analysis.get('image_count', 0)} images")
    else:
        st.info("Aucune donnée concurrentielle disponible")


def display_backlinks_tab(results: dict):
    """Display backlinks analysis tab."""
    st.subheader("🔗 Analyse des Backlinks")

    backlink_data = results.get('backlink_data', {})

    if backlink_data:
        # Backlink score
        score = backlink_data.get('score', 0)
        col1, col2 = st.columns(2)

        with col1:
            st.metric("📊 Score Backlinks", f"{score}/100")
            st.progress(score / 100)

        with col2:
            profile = backlink_data.get('backlink_profile', {})
            st.metric("🔗 Total Backlinks", profile.get('total_backlinks', 'N/A'))

        # Recommendations
        recommendations = backlink_data.get('recommendations', [])
        if recommendations:
            st.markdown("### 💡 Recommandations")
            for rec in recommendations:
                st.info(f"- {rec.get('message', rec) if isinstance(rec, dict) else rec}")
    else:
        st.info("""
        📊 **Analyse des backlinks**

        L'analyse des backlinks nécessite une clé API (Ahrefs, SEMrush, ou Moz).
        Configurez `BACKLINK_API_KEY` et `BACKLINK_API_PROVIDER` dans vos variables d'environnement.
        """)


def display_suggestions_tab(results: dict):
    """Display content suggestions tab."""
    st.subheader("💡 Suggestions de Contenu")

    content_suggestions = results.get('content_suggestions', {})

    if content_suggestions and not content_suggestions.get('error'):
        # Summary
        summary = content_suggestions.get('summary', {})
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("📊 Lacunes identifiées", summary.get('total_gaps_identified', 0))
        with col2:
            st.metric("🔴 Priorité haute", summary.get('high_priority_gaps', 0))
        with col3:
            st.metric("📝 Suggestions", summary.get('suggestions_generated', 0))

        st.markdown("---")

        # Content gaps
        gaps = content_suggestions.get('gaps', [])
        if gaps:
            st.markdown("### 🎯 Lacunes de contenu")
            for gap in gaps[:5]:
                with st.expander(f"📌 {gap.get('topic', 'Sujet')} - Priorité {gap.get('priority', '?')}"):
                    st.write(f"**Mot-clé:** {gap.get('keyword', 'N/A')}")
                    st.write(f"**Type de contenu:** {gap.get('content_type', 'N/A')}")
                    st.write(f"**Couverture concurrentielle:** {gap.get('competitor_coverage', 'N/A')}")
                    st.write(f"**Justification:** {gap.get('rationale', 'N/A')}")

        # Suggestions
        suggestions = content_suggestions.get('suggestions', [])
        if suggestions:
            st.markdown("### 📝 Idées de contenu")
            for suggestion in suggestions:
                with st.expander(f"📄 {suggestion.get('title', 'Titre')}"):
                    st.write(f"**Description:** {suggestion.get('description', '')}")
                    st.write(f"**Type:** {suggestion.get('content_type', 'N/A')}")
                    st.write(f"**Objectif mots:** {suggestion.get('word_count_target', 0)}")
                    st.write(f"**Mots-clés:** {', '.join(suggestion.get('target_keywords', []))}")

        # Content calendar
        calendar = content_suggestions.get('content_calendar', [])
        if calendar:
            st.markdown("### 📅 Calendrier éditorial")

            import pandas as pd
            df_calendar = pd.DataFrame(calendar)
            if not df_calendar.empty:
                st.dataframe(df_calendar, use_container_width=True)

    else:
        st.info("Aucune suggestion de contenu disponible. Lancez une analyse complète pour obtenir des suggestions.")


def display_report_tab(results: dict):
    """Display full report tab."""
    st.subheader("📄 Rapport Complet")

    report = results.get('report', '')

    if report:
        st.markdown(report)

        # Recommendations
        recommendations = results.get('recommendations', [])
        if recommendations:
            st.markdown("---")
            st.markdown("### 🎯 Recommandations Prioritaires")

            # Group by priority
            high = [r for r in recommendations if r.get('priority') == 'high']
            medium = [r for r in recommendations if r.get('priority') == 'medium']
            low = [r for r in recommendations if r.get('priority') == 'low']

            if high:
                st.markdown("#### 🔴 Haute Priorité")
                for r in high:
                    st.error(f"**{r.get('page', 'Général')}**: {r.get('issue', r.get('message', ''))} - {r.get('recommendation', '')}")

            if medium:
                st.markdown("#### 🟡 Priorité Moyenne")
                for r in medium:
                    st.warning(f"**{r.get('page', 'Général')}**: {r.get('issue', r.get('message', ''))} - {r.get('recommendation', '')}")

            if low:
                st.markdown("#### 🟢 Basse Priorité")
                for r in low:
                    st.info(f"**{r.get('page', 'Général')}**: {r.get('issue', r.get('message', ''))} - {r.get('recommendation', '')}")
    else:
        st.info("Aucun rapport disponible")


def results_to_csv(results: dict) -> str:
    """Convert results to CSV format."""
    import csv
    import io

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow(['Page', 'Metric', 'Value'])

    # Page results
    for page_name, page_data in results.get('page_results', {}).items():
        content = page_data.get('content') or {}
        speed = page_data.get('speed') or {}
        mobile = page_data.get('mobile') or {}

        writer.writerow([page_name, 'Title', content.get('title', 'N/A')])
        writer.writerow([page_name, 'Meta Description', content.get('meta_description', 'N/A')])
        writer.writerow([page_name, 'Performance Score', speed.get('performance_score', 'N/A')])
        writer.writerow([page_name, 'Mobile Friendly', mobile.get('is_mobile_friendly', False)])

    return output.getvalue()


def display_welcome_screen():
    """Display welcome screen with instructions."""

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("""
        ## 👋 Bienvenue sur SEO Agent V2

        **Analysez votre site web en quelques clics !**

        ### 🎯 Comment ça marche ?

        1. **Entrez l'URL** de votre site dans la barre latérale
        2. **Indiquez votre métier** (ex: plombier, restaurant, dentiste)
        3. **Choisissez le type d'analyse** souhaité
        4. **Cliquez sur "Lancer l'analyse"**

        ### 📊 Ce que vous obtiendrez :

        - **Score SEO global** sur 100
        - **Analyse technique** détaillée
        - **Recommandations** personnalisées
        - **Analyse concurrentielle**
        - **Suggestions de contenu**
        - **Rapport téléchargeable**

        ### ✨ Fonctionnalités :

        - ✅ Gratuite et sans inscription
        - ✅ Résultats en moins de 30 secondes
        - ✅ Compatible mobile
        - ✅ Export JSON/CSV

        ---

        **👉 Commencez maintenant en utilisant le formulaire à gauche !**
        """)

    # Demo section
    st.markdown("---")
    st.markdown("### 🎯 Essayez avec un site démo")
    st.markdown("Utilisez le sélecteur dans la barre latérale pour choisir un site de démonstration.")


if __name__ == "__main__":
    main()
