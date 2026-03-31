# SEO Agent V2 - Streamlit Web Interface

Interface web moderne pour l'agent SEO v2. Permet aux visiteurs de tester l'analyse SEO sans inscription.

## 🚀 Démarrage Rapide

### Installation locale

```bash
# Cloner le repository
git clone <your-repo>
cd Agent\ SEO/streamlit_app

# Installer les dépendances
pip install -r requirements.txt

# Configurer les variables d'environnement
cp .env.example .env
# Éditer .env et ajouter vos clés API

# Lancer l'application
streamlit run app.py
```

### Configuration des Variables d'Environnement

| Variable | Obligatoire | Description |
|----------|-------------|-------------|
| `GROQ_API_KEY` | Oui | Clé API Groq pour l'analyse LLM |
| `PAGESPEED_API_KEY` | Non | Clé API Google PageSpeed Insights |
| `BACKLINK_API_PROVIDER` | Non | Fournisseur: ahrefs, semrush, ou moz |
| `BACKLINK_API_KEY` | Non | Clé API pour l'analyse des backlinks |

## 📦 Déploiement sur Streamlit Cloud

### Étape 1: Préparer le Repository

```bash
# S'assurer que la structure est correcte
streamlit_app/
├── app.py
├── requirements.txt
├── .streamlit/
│   └── config.toml
└── .env.example
```

### Étape 2: Déployer

1. Push du code sur GitHub
2. Aller sur [share.streamlit.io](https://share.streamlit.io)
3. Connecter votre repository GitHub
4. Spécifier `streamlit_app/app.py` comme main file
5. Ajouter les variables d'environnement dans Settings

### Étape 3: Variables d'Environnement sur Streamlit Cloud

Dans les Settings de votre app Streamlit:

```
GROQ_API_KEY = gsk_xxxxx
PAGESPEED_API_KEY = xxxxx  # optionnel
```

## 🏗️ Architecture

```
streamlit_app/
├── app.py                 # Application principale
├── requirements.txt       # Dépendances
├── .env.example          # Variables d'environnement
├── .streamlit/
│   └── config.toml       # Configuration Streamlit
├── components/           # Modules réutilisables
│   ├── analysis.py       # Logique d'analyse
│   ├── display.py        # Affichage des résultats
│   └── charts.py         # Graphiques Plotly
└── utils/                # Utilitaires
    ├── helpers.py        # Fonctions helpers
    └── validators.py     # Validation URL
```

## ✨ Fonctionnalités

### Interface
- 📊 Tableau de bord avec scores visuels
- 📈 Graphiques interactifs (Plotly)
- 🎨 Thème professionnel bleu/orange
- 📱 Design responsive

### Analyse
- 🔍 Analyse complète ou rapide
- 🔧 Analyse technique détaillée
- 📝 Suggestions de contenu
- 🏆 Analyse concurrentielle
- 🔗 Analyse des backlinks (avec API)

### Export
- 📥 Téléchargement JSON
- 📥 Téléchargement CSV
- 📄 Rapport formaté

## 🧪 Tests

### URLs de Test
- Google: `https://www.google.com`
- GitHub: `https://github.com`
- Wikipedia: `https://www.wikipedia.org`

### Métriques de Performance
- Démarrage: < 3 secondes
- Analyse: < 30 secondes
- Taille bundle: optimisé

## 🔧 Dépannage

### Erreur "Module not found"
```bash
pip install -r requirements.txt
```

### Erreur d'analyse
Vérifiez que `GROQ_API_KEY` est configuré dans `.env` ou les settings Streamlit Cloud.

### Timeout
Les analyses longues peuvent échouer. Réessayez ou utilisez l'analyse rapide.

## 📝 License

Propriétaire - Utilisation pour portfolio uniquement.
