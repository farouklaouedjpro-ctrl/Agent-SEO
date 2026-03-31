import os
os.environ["OLLAMA_GPU"] = "cpu"

from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=os.environ.get("GROQ_API_KEY"),
    temperature=0.7
)

def analyser_page(url: str, metier: str, page_name: str):
    prompt = ChatPromptTemplate.from_template("""Tu es un expert SEO Senior avec 15 ans d'expérience.
Tu audit des sites web complets pour des clients professionnels.

SITE: {url}
PAGE: {page_name}
METIER: {metier}

Analyse cette page du site et fournis un audit SEO complet et professionnel.

## 📊 AUDIT TECHNIQUE
- Title tag (présence, longueur 50-60 car., pertinence)
- Meta description (présence, longueur, CTA)
- Balises H1, H2, H3 (structure, hiérarchie)
- Images (alt texts manquants, taille optimisée)
- Links (internes, externes, broken)
- SSL/Security
- Vitesse de chargement (estimateur)
- Mobile-friendly
- Schema.org/JSON-LD

## 🎯 MOTS-CLÉS SPÉCIFIQUES AU MÉTIER
Pour le métier de "{metier}", liste:
- 10 mots-clés principaux à fort volume
- 5 mots-clés de longue traîne
- 5 expressions concurrentes à cibler
- Comment les intégrer naturellement

## 📝 OPTIMISATION ON-PAGE
- Titre optimisé (avec mot-clé principal)
- Meta description optimisée (avec CTA)
- Contenu suggestions d'amélioration
- Densité de mots-clés recommandée

## 🔗 STRATÉGIE DE LIENS
- Suggestions de liens internes
- Prospects pour backlinks
- Anchor texts optimisés

## 🚀 PLAN D'ACTION PRIORISÉ
1. Actions critiques (à faire cette semaine)
2. Actions importantes (ce mois)
3. Optimisations continues

Sois TRÈS précis, actionnable et professionnel. Donne du code HTML concrêt.""")
    
    chain = prompt | llm
    result = chain.invoke({
        "url": url,
        "page_name": page_name,
        "metier": metier
    })
    return result.content

def analyser_multi_pages(url: str, metier: str):
    pages = [
        ("Accueil", ""),
        ("À propos / About", "/about"),
        ("Services / Offres", "/services"),
        ("Blog / Actualités", "/blog"),
        ("Contact", "/contact")
    ]
    
    print(f"\n🌐 Analyse de {len(pages)} pages du site...\n")
    
    all_results = {}
    
    for i, (page_name, path) in enumerate(pages):
        full_url = url.rstrip('/') + path
        print(f"  📄 Analyse de la page {i+1}/{len(pages)}: {page_name}...")
        
        try:
            result = analyser_page(full_url, metier, page_name)
            all_results[page_name] = result
        except Exception as e:
            all_results[page_name] = f"Erreur lors de l'analyse: {str(e)}"
    
    return all_results

def generer_rapport_global(url: str, metier: str, results: dict):
    prompt = ChatPromptTemplate.from_template("""Tu es un expert SEO. Génère un rapport executive récapitulatif pour le site: {url}
Métier ciblé: {metier}

Voici les analyses de chaque page:
{analyses}

Génère un RAPPORT GLOBAL avec:
## 📈 SCORE SEO GLOBAL (sur 100)
## 🎯 RÉSUMÉ EXECUTIVE (5 lignes max)
## 🔴 PROBLÈMES CRITIQUES À CORRIGER
## ✅ POINTS FORTS À CONSERVER
## 📋 ROADMAP SEO 30/60/90 JOURS
## 💡 RECOMMANDATIONS PRIORITAIRES

Sois concis et actionnable.""")
    
    analyses_str = ""
    for page, result in results.items():
        analyses_str += f"\n\n=== {page.upper()} ===\n{result}\n"
    
    chain = prompt | llm
    result = chain.invoke({
        "url": url,
        "metier": metier,
        "analyses": analyses_str
    })
    return result.content

def main():
    print("=" * 60)
    print("🔍 SEO OPTIMIZER AGENT - VERSION AVANCÉE")
    print("=" * 60)
    
    url = input("\n🌐 URL du site à analyser: ").strip()
    metier = input("💼 Métier/Spécialité: ").strip()
    
    print("\n" + "=" * 60)
    print("OPTIONS D'ANALYSE")
    print("=" * 60)
    print("1. Analyse complète (toutes les pages)")
    print("2. Analyse rapide (page d'accueil uniquement)")
    print("3. Analyse personnalisée (pages au choix)")
    
    choix = input("\nChoix (1/2/3): ").strip()
    
    if choix == "1":
        results = analyser_multi_pages(url, metier)
        
        print("\n" + "=" * 60)
        print("📄 RÉSULTATS PAR PAGE")
        print("=" * 60)
        
        for page, result in results.items():
            print(f"\n{'='*50}")
            print(f"📄 {page}")
            print(f"{'='*50}")
            print(result)
        
        print("\n" + "=" * 60)
        print("📊 GÉNÉRATION DU RAPPORT GLOBAL...")
        print("=" * 60)
        
        rapport = generer_rapport_global(url, metier, results)
        
        print("\n" + "=" * 60)
        print("📈 RAPPORT SEO GLOBAL")
        print("=" * 60)
        print(rapport)
        
    elif choix == "2":
        result = analyser_page(url, metier, "Page d'accueil")
        print("\n" + "=" * 60)
        print("📄 ANALYSE - PAGE D'ACCUEIL")
        print("=" * 60)
        print(result)
        
    elif choix == "3":
        pages_input = input("Pages à analyser (séparées par virgule): ")
        pages = [p.strip() for p in pages_input.split(',')]
        
        results = {}
        for page in pages:
            print(f"\n📄 Analyse de: {page}...")
            results[page] = analyser_page(url + page, metier, page)
        
        for page, result in results.items():
            print(f"\n{'='*50}")
            print(f"📄 {page}")
            print(f"{'='*50}")
            print(result)
    
    print("\n" + "=" * 60)
    print("✅ ANALYSE TERMINÉE")
    print("=" * 60)

if __name__ == "__main__":
    main()
