"""
Charts component for SEO Agent Streamlit app.
Provides visualization functions using Plotly and Streamlit charts.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import streamlit as st
from typing import Dict, List, Optional


def create_score_chart(score: int, title: str = "Score SEO") -> go.Figure:
    """
    Create a gauge chart for score visualization.

    Args:
        score: Score value (0-100)
        title: Chart title

    Returns:
        Plotly figure object
    """
    # Determine color based on score
    if score >= 80:
        color = "#28a745"  # Green
    elif score >= 60:
        color = "#20c997"  # Teal
    elif score >= 40:
        color = "#ffc107"  # Yellow
    else:
        color = "#dc3545"  # Red

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title, 'font': {'size': 20}},
        number={'suffix': "/100", 'font': {'size': 40}},
        gauge={
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
            'bar': {'color': color},
            'bgcolor': "white",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, 40], 'color': '#ffcccc'},
                {'range': [40, 60], 'color': '#fff3cd'},
                {'range': [60, 80], 'color': '#d4edda'},
                {'range': [80, 100], 'color': '#c3e6cb'}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': score
            }
        }
    ))

    fig.update_layout(
        height=250,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        font={'color': "darkblue", 'family': "Arial"}
    )

    return fig


def create_comparison_chart(data: Dict, title: str = "Comparaison") -> go.Figure:
    """
    Create a comparison bar chart.

    Args:
        data: Dictionary with categories as keys and scores as values
        title: Chart title

    Returns:
        Plotly figure object
    """
    categories = list(data.keys())
    values = list(data.values())

    # Color gradient based on values
    colors = []
    for v in values:
        if v >= 80:
            colors.append('#28a745')
        elif v >= 60:
            colors.append('#20c997')
        elif v >= 40:
            colors.append('#ffc107')
        else:
            colors.append('#dc3545')

    fig = go.Figure(data=[
        go.Bar(
            x=categories,
            y=values,
            marker_color=colors,
            text=values,
            textposition='auto',
            texttemplate='%{text}/100'
        )
    ])

    fig.update_layout(
        title=title,
        yaxis=dict(range=[0, 100], title="Score"),
        xaxis_title="Catégories",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )

    return fig


def create_radar_chart(scores: Dict, title: str = "Analyse SEO") -> go.Figure:
    """
    Create a radar chart for multiple score dimensions.

    Args:
        scores: Dictionary with dimension names and scores
        title: Chart title

    Returns:
        Plotly figure object
    """
    categories = list(scores.keys())
    values = list(scores.values())

    # Close the polygon
    categories.append(categories[0])
    values.append(values[0])

    fig = go.Figure(data=go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself',
        fillcolor='rgba(255, 107, 53, 0.3)',
        line_color='#FF6B35',
        marker=dict(size=8, color='#FF6B35')
    ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )
        ),
        title=title,
        height=350,
        margin=dict(l=50, r=50, t=50, b=50),
        paper_bgcolor='rgba(0,0,0,0)'
    )

    return fig


def create_trend_chart(data: pd.DataFrame, x_col: str, y_col: str,
                       title: str = "Tendance") -> go.Figure:
    """
    Create a line chart for trends.

    Args:
        data: Pandas DataFrame with data
        x_col: Column name for x-axis
        y_col: Column name for y-axis
        title: Chart title

    Returns:
        Plotly figure object
    """
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=data[x_col],
        y=data[y_col],
        mode='lines+markers',
        line=dict(color='#FF6B35', width=3),
        marker=dict(size=8, color='#FF6B35'),
        fill='tozeroy',
        fillcolor='rgba(255, 107, 53, 0.1)'
    ))

    fig.update_layout(
        title=title,
        xaxis_title=x_col,
        yaxis_title=y_col,
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )

    return fig


def create_competitor_chart(competitors: List[Dict]) -> go.Figure:
    """
    Create a chart comparing competitors.

    Args:
        competitors: List of competitor data dictionaries

    Returns:
        Plotly figure object
    """
    if not competitors:
        return None

    domains = [c.get('domain', 'Unknown')[:20] for c in competitors[:10]]
    word_counts = [c.get('analysis', {}).get('word_count', 0) for c in competitors[:10]]

    fig = go.Figure(data=[
        go.Bar(
            x=domains,
            y=word_counts,
            marker_color='#FF6B35',
            text=word_counts,
            textposition='auto'
        )
    ])

    fig.update_layout(
        title="Nombre de mots par concurrent",
        yaxis_title="Nombre de mots",
        xaxis_title="Domaine",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )

    return fig


def create_keyword_chart(keywords: Dict) -> go.Figure:
    """
    Create a chart for keyword distribution.

    Args:
        keywords: Dictionary with keyword types and lists

    Returns:
        Plotly figure object
    """
    categories = []
    counts = []

    for category, kw_list in keywords.items():
        if isinstance(kw_list, list):
            categories.append(category.replace('_', ' ').title())
            counts.append(len(kw_list))

    if not categories:
        return None

    fig = go.Figure(data=[go.Pie(
        labels=categories,
        values=counts,
        hole=.3,
        marker_colors=['#FF6B35', '#F7931E', '#FFC107', '#28a745', '#20c997']
    )])

    fig.update_layout(
        title="Distribution des mots-clés",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)'
    )

    return fig


def display_score_metrics(results: Dict):
    """Display score metrics using Streamlit native components."""

    page_results = results.get('page_results', {})
    homepage = page_results.get('Accueil', page_results.get('Homepage', {}))

    if not homepage:
        return

    # Calculate scores
    speed = homepage.get('speed', {})
    mobile = homepage.get('mobile', {})
    content = homepage.get('content', {})

    perf_score = speed.get('performance_score', 0) or 0
    mobile_score = 100 if mobile.get('is_mobile_friendly') else 30

    # Content score based on basic checks
    content_score = 50
    if content.get('title'):
        content_score += 10
    if content.get('meta_description'):
        content_score += 10
    headings = content.get('headings', {})
    if headings.get('h1'):
        content_score += 10
    content_score = min(100, content_score)

    # Display metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**⚡ Performance**")
        st.progress(perf_score / 100)
        st.caption(f"{perf_score}/100")

    with col2:
        st.markdown("**📱 Mobile**")
        st.progress(mobile_score / 100)
        st.caption(f"{mobile_score}/100")

    with col3:
        st.markdown("**📝 Contenu**")
        st.progress(content_score / 100)
        st.caption(f"{content_score}/100")


def display_interactive_score(results: Dict):
    """Display interactive score gauge using Plotly."""

    global_score = results.get('global_score', 0)
    fig = create_score_chart(global_score, "Score SEO Global")
    st.plotly_chart(fig, use_container_width=True)


def display_comparison_dashboard(results: Dict):
    """Display comparison dashboard with multiple charts."""

    page_results = results.get('page_results', {})

    # Collect scores per page
    page_scores = {}
    for page_name, page_data in page_results.items():
        speed = page_data.get('speed', {})
        perf = speed.get('performance_score')
        if isinstance(perf, (int, float)):
            page_scores[page_name] = perf

    if page_scores:
        fig = create_comparison_chart(page_scores, "Performance par Page")
        st.plotly_chart(fig, use_container_width=True)
