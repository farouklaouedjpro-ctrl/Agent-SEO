import os
import time
import json
import requests
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate

# Configuration
os.environ["OLLAMA_GPU"] = "cpu"

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=os.environ.get("GROQ_API_KEY"),
    temperature=0.3
)

# ==============================================================================
# MODULE 1: RÉCUPÉRATION RÉELLE DU CONTENU
# ==============================================================================

class ContentFetcher:
    """Récupère le contenu réel des pages web."""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def fetch_page(self, url: str) -> Dict:
        """Récupère une page et extrait son contenu structuré."""
        result = {
            'url': url,
            'status_code': None,
            'html': None,
            'title': None,
            'meta_description': None,
            'headings': {},
            'content_text': None,
            'images': [],
            'links': {'internal': [], 'external': [], 'broken': []},
            'technical': {},
            'load_time': None,
            'error': None
        }
        
        try:
            start_time = time.time()
            response = self.session.get(url, timeout=15, allow_redirects=True)
            result['load_time'] = round(time.time() - start_time, 3)
            result['status_code'] = response.status_code
            
            if response.status_code != 200:
                result['error'] = f"HTTP {response.status_code}"
                return result
            
            result['html'] = response.text
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Title
            title_tag = soup.find('title')
            result['title'] = title_tag.get_text(strip=True) if title_tag else None
            
            # Meta description
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            result['meta_description'] = meta_desc.get('content', '') if meta_desc else None
            
            # Headings
            for level in range(1, 7):
                headings = soup.find_all(f'h{level}')
                if headings:
                    result['headings'][f'h{level}'] = [h.get_text(strip=True) for h in headings[:5]]
            
            # Images
            for img in soup.find_all('img')[:20]:
                img_data = {
                    'src': img.get('src', ''),
                    'alt': img.get('alt', ''),
                    'has_alt': bool(img.get('alt', '').strip())
                }
                result['images'].append(img_data)
            
            # Links
            parsed_base = urlparse(url)
            for link in soup.find_all('a', href=True)[:50]:
                href = link.get('href', '')
                if href.startswith(('javascript:', 'mailto:', 'tel:')):
                    continue
                
                full_url = urljoin(url, href)
                parsed = urlparse(full_url)
                
                link_data = {
                    'url': full_url,
                    'text': link.get_text(strip=True)[:50],
                    'rel': link.get('rel', [])
                }
                
                if parsed.netloc == parsed_base.netloc:
                    result['links']['internal'].append(link_data)
                else:
                    result['links']['external'].append(link_data)
            
            # Content text (cleaned)
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            result['content_text'] = soup.get_text(separator='\n', strip=True)[:5000]
            
            # Technical info
            result['technical'] = {
                'has_charset': bool(soup.find('meta', attrs={'charset': True})),
                'has_viewport': bool(soup.find('meta', attrs={'name': 'viewport'})),
                'has_favicon': bool(soup.find('link', attrs={'rel': 'icon'})),
                'has_canonical': bool(soup.find('link', attrs={'rel': 'canonical'})),
                'has_robots': bool(soup.find('meta', attrs={'name': 'robots'})),
                'word_count': len(result['content_text'].split()) if result['content_text'] else 0,
                'https': url.startswith('https://')
            }
            
        except requests.exceptions.Timeout:
            result['error'] = "Timeout (>15s)"
        except requests.exceptions.ConnectionError:
            result['error'] = "Erreur de connexion"
        except Exception as e:
            result['error'] = str(e)
        
        return result

# ==============================================================================
# MODULE 2: ANALYSE TECHNIQUE AVANCÉE
# ==============================================================================

class TechnicalAnalyzer:
    """Analyse technique avancée des pages web."""
    
    @staticmethod
    def analyze_page_speed(url: str, api_key: Optional[str] = None) -> Dict:
        """Analyse la vitesse via PageSpeed Insights API."""
        if not api_key:
            # Utilise une analyse locale simplifiée
            return TechnicalAnalyzer._local_speed_analysis(url)
        
        try:
            api_url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
            params = {
                'url': url,
                'key': api_key,
                'strategy': 'mobile',
                'category': ['performance', 'accessibility', 'seo', 'best-practices']
            }
            
            response = requests.get(api_url, params=params, timeout=60)
            data = response.json()
            
            if 'lighthouseResult' in data:
                lr = data['lighthouseResult']
                return {
                    'performance_score': lr['categories'].get('performance', {}).get('score', 0) * 100,
                    'seo_score': lr['categories'].get('seo', {}).get('score', 0) * 100,
                    'accessibility_score': lr['categories'].get('accessibility', {}).get('score', 0) * 100,
                    'first_contentful_paint': lr['audits'].get('first-contentful-paint', {}).get('displayValue', 'N/A'),
                    'speed_index': lr['audits'].get('speed-index', {}).get('displayValue', 'N/A'),
                    'largest_contentful_paint': lr['audits'].get('largest-contentful-paint', {}).get('displayValue', 'N/A'),
                    'total_blocking_time': lr['audits'].get('total-blocking-time', {}).get('displayValue', 'N/A'),
                    'cumulative_layout_shift': lr['audits'].get('cumulative-layout-shift', {}).get('displayValue', 'N/A')
                }
            
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    @staticmethod
    def _local_speed_analysis(url: str) -> Dict:
        """Analyse de vitesse locale basique."""
        try:
            start = time.time()
            response = requests.get(url, timeout=15)
            load_time = time.time() - start
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Compter les ressources
            scripts = len(soup.find_all('script', src=True))
            stylesheets = len(soup.find_all('link', attrs={'rel': 'stylesheet'}))
            images = len(soup.find_all('img'))
            
            # Estimer la taille du HTML
            html_size_kb = len(response.content) / 1024
            
            # Score basique
            score = 100
            if load_time > 3:
                score -= 30
            elif load_time > 2:
                score -= 15
            elif load_time > 1:
                score -= 5
            
            if scripts > 10:
                score -= 20
            elif scripts > 5:
                score -= 10
            
            if html_size_kb > 500:
                score -= 15
            elif html_size_kb > 200:
                score -= 10
            
            return {
                'performance_score': max(0, score),
                'load_time_seconds': round(load_time, 2),
                'html_size_kb': round(html_size_kb, 1),
                'scripts_count': scripts,
                'stylesheets_count': stylesheets,
                'images_count': images,
                'note': 'Analyse locale (PageSpeed API non configurée)'
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    @staticmethod
    def check_mobile_friendly(html: str) -> Dict:
        """Vérifie le mobile-friendliness."""
        soup = BeautifulSoup(html, 'html.parser')
        
        viewport = soup.find('meta', attrs={'name': 'viewport'})
        has_viewport = bool(viewport)
        viewport_content = viewport.get('content', '') if viewport else ''
        
        # Vérifier si le viewport est correctement configuré
        proper_viewport = 'width=device-width' in viewport_content
        
        # Vérifier les médias queries dans le CSS
        styles = soup.find_all('style')
        has_media_queries = any('@media' in style.string for style in styles if style.string)
        
        # Vérifier les images responsives
        images = soup.find_all('img')
        responsive_images = sum(1 for img in images if img.get('srcset') or 'max-width' in str(img.get('style', '')))
        
        mobile_score = 0
        if has_viewport:
            mobile_score += 40
        if proper_viewport:
            mobile_score += 30
        if has_media_queries:
            mobile_score += 20
        if responsive_images > 0:
            mobile_score += 10
        
        return {
            'mobile_friendly_score': mobile_score,
            'has_viewport_meta': has_viewport,
            'proper_viewport': proper_viewport,
            'has_media_queries': has_media_queries,
            'responsive_images': responsive_images,
            'is_mobile_friendly': mobile_score >= 70
        }
    
    @staticmethod
    def analyze_security(url: str) -> Dict:
        """Analyse les aspects de sécurité."""
        is_https = url.startswith('https://')
        parsed = urlparse(url)
        
        return {
            'https_enabled': is_https,
            'domain': parsed.netloc,
            'has_www': parsed.netloc.startswith('www.'),
            'security_score': 100 if is_https else 0,
            'recommendations': [] if is_https else ['Activer le certificat SSL/TLS']
        }
    
    @staticmethod
    def analyze_schemas(html: str) -> Dict:
        """Détecte les schémas structurés (JSON-LD, Microdata, RDFa)."""
        soup = BeautifulSoup(html, 'html.parser')
        
        schemas = {
            'json_ld': [],
            'microdata': [],
            'rdfa': []
        }
        
        # JSON-LD
        for script in soup.find_all('script', attrs={'type': 'application/ld+json'}):
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    schemas['json_ld'].append(data.get('@type', 'Unknown'))
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            schemas['json_ld'].append(item.get('@type', 'Unknown'))
            except:
                pass
        
        # Microdata
        for item in soup.find_all(attrs={'itemtype': True}):
            itemtype = item.get('itemtype', '')
            if 'schema.org' in itemtype:
                schemas['microdata'].append(itemtype.split('/')[-1])
        
        return {
            'has_structured_data': len(schemas['json_ld']) > 0 or len(schemas['microdata']) > 0,
            'schemas_found': schemas,
            'schema_count': len(schemas['json_ld']) + len(schemas['microdata'])
        }

# ==============================================================================
# MODULE 3: BASE DE DONNÉES DE MOTS-CLÉS
# ==============================================================================

class KeywordDatabase:
    """Gestion des mots-clés avec options d'API réelles."""
    
    # Mots-clés prédéfinis par métier (base locale)
    PREDEFINED_KEYWORDS = {
        'plombier': {
            'high_volume': ['plombier', 'plomberie', 'dépannage plombier', 'urgence plombier', 'installation sanitaire'],
            'long_tail': ['plombier pas cher près de moi', 'réparation fuite d\'eau', 'débouchage canalisation', 'installation chauffe-eau', 'rénovation salle de bain'],
            'competitors': ['artisan plombier', 'entreprise plomberie', 'professionnel plombier']
        },
        'restaurant': {
            'high_volume': ['restaurant', 'resto', 'dîner', 'déjeuner', 'réservation restaurant'],
            'long_tail': ['restaurant italien paris', 'menu végétarien', 'restaurant romantic', 'brunch dimanche', 'livraison repas'],
            'competitors': ['meilleur restaurant', 'restaurant avis', 'restaurant pas cher']
        },
        'dentiste': {
            'high_volume': ['dentiste', 'dentaire', 'soin dentaire', 'dentiste urgence', 'consultation dentiste'],
            'long_tail': ['dentiste pas cher', 'dentiste enfants', 'blanchiment dentaire', 'prothèse dentaire', 'orthodontiste'],
            'competitors': ['cabinet dentaire', 'clinique dentaire', 'docteur dentiste']
        },
        'default': {
            'high_volume': ['service', 'prestation', 'professionnel', 'entreprise', 'devis'],
            'long_tail': ['service pas cher', 'meilleur professionnel', 'devis gratuit', 'avis clients', 'proche de chez moi'],
            'competitors': ['entreprise leader', 'professionnel qualifié', 'service premium']
        }
    }
    
    def __init__(self, api_key: Optional[str] = None, api_provider: str = 'semrush'):
        self.api_key = api_key
        self.api_provider = api_provider
    
    def get_keywords_for_business(self, metier: str) -> Dict:
        """Récupère les mots-clés pour un métier donné."""
        metier_lower = metier.lower()
        
        # Chercher dans la base prédéfinie
        for key in self.PREDEFINED_KEYWORDS:
            if key in metier_lower or metier_lower in key:
                return self.PREDEFINED_KEYWORDS[key]
        
        # Si pas trouvé, générer des mots-clés basés sur le métier
        return {
            'high_volume': [metier, f'{metier} professionnel', f'entreprise {metier}', f'{metier} qualifié', f'service {metier}'],
            'long_tail': [f'{metier} pas cher', f'meilleur {metier}', f'{metier} près de moi', f'devis {metier}', f'{metier} avis'],
            'competitors': [f'prestataire {metier}', f'expert {metier}', f'spécialiste {metier}']
        }
    


# ==============================================================================
# MODULE 4: ANALYSE CONCURRENTIELLE
# ==============================================================================

class CompetitorAnalyzer:
    """Analyse les concurrents sur les résultats de recherche."""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_top_competitors(self, keyword: str, num_results: int = 5) -> List[Dict]:
        """Récupère les top concurrents pour un mot-clé."""
        try:
            # Utilise une recherche DuckDuckGo lite (pas d'API key requise)
            url = "https://lite.duckduckgo.com/lite/"
            params = {'q': keyword, 'kl': 'fr-fr'}
            
            response = requests.get(url, params=params, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            competitors = []
            results = soup.select('.result-link')[:num_results]
            
            for i, result in enumerate(results):
                link = result.get('href', '')
                title = result.get_text(strip=True)
                
                if link and 'duckduckgo' not in link:
                    competitors.append({
                        'rank': i + 1,
                        'url': link,
                        'title': title,
                        'domain': urlparse(link).netloc
                    })
            
            return competitors
            
        except Exception as e:
            print(f"  ⚠️  Erreur recherche concurrents: {e}")
            return []
    
    def analyze_competitor_page(self, url: str) -> Dict:
        """Analyse une page concurrente."""
        fetcher = ContentFetcher()
        data = fetcher.fetch_page(url)
        
        if data.get('error'):
            return {'error': data['error']}
        
        return {
            'url': url,
            'title': data.get('title', ''),
            'title_length': len(data.get('title', '') or ''),
            'meta_description': data.get('meta_description', ''),
            'meta_length': len(data.get('meta_description', '') or ''),
            'word_count': data.get('technical', {}).get('word_count', 0),
            'h1_count': len(data.get('headings', {}).get('h1', [])),
            'has_schema': data.get('technical', {}).get('has_canonical', False),
            'image_count': len(data.get('images', [])),
            'internal_links': len(data.get('links', {}).get('internal', []))
        }
    


# ==============================================================================
# ANALYSE PRINCIPALE AVEC TOUS LES MODULES
# ==============================================================================

def analyser_page_complete(url: str, metier: str, page_name: str, 
                          pagespeed_key: Optional[str] = None) -> Dict:
    """Analyse complète d'une page avec tous les modules."""
    
    print(f"\n{'='*60}")
    print(f"📄 ANALYSE DE: {page_name}")
    print(f"🌐 URL: {url}")
    print(f"{'='*60}")
    
    results = {
        'page_name': page_name,
        'url': url,
        'content': None,
        'technical': None,
        'mobile': None,
        'security': None,
        'schemas': None,
        'speed': None,
        'llm_analysis': None
    }
    
    # 1. Récupération du contenu
    print("  📥 Récupération du contenu...")
    fetcher = ContentFetcher()
    content = fetcher.fetch_page(url)
    results['content'] = content
    
    if content.get('error'):
        print(f"  ❌ Erreur: {content['error']}")
        return results
    
    print(f"  ✅ Contenu récupéré ({content.get('load_time', '?')}s)")
    
    # 2. Analyse technique
    print("  🔧 Analyse technique...")
    tech_analyzer = TechnicalAnalyzer()
    
    # Vitesse
    print("    ⚡ Analyse de vitesse...")
    results['speed'] = tech_analyzer.analyze_page_speed(url, pagespeed_key)
    
    # Mobile
    print("    📱 Vérification mobile...")
    results['mobile'] = tech_analyzer.check_mobile_friendly(content['html'])
    
    # Sécurité
    print("    🔒 Analyse sécurité...")
    results['security'] = tech_analyzer.analyze_security(url)
    
    # Schémas
    print("    🏷️  Détection schémas...")
    results['schemas'] = tech_analyzer.analyze_schemas(content['html'])
    
    print("  ✅ Analyse technique terminée")
    
    # 3. Analyse LLM avec contenu réel
    print("  🤖 Analyse IA en cours...")
    
    # Préparer le contexte pour le LLM
    context = f"""
CONTEXTE RÉEL DE LA PAGE:
- Titre: {content.get('title', 'Non trouvé')}
- Meta description: {content.get('meta_description', 'Non trouvé')}
- Nombre de mots: {content['technical'].get('word_count', 0)}
- H1: {content['headings'].get('h1', ['Aucun'])}
- H2: {content['headings'].get('h2', ['Aucun'])}
- Images sans alt: {sum(1 for img in content['images'] if not img['has_alt'])}/{len(content['images'])}
- Liens internes: {len(content['links']['internal'])}
- Liens externes: {len(content['links']['external'])}
- Viewport meta: {results['mobile'].get('has_viewport_meta', False)}
- Canonical: {content['technical'].get('has_canonical', False)}
- HTTPS: {content['technical'].get('https', False)}
- Schémas structurés: {results['schemas'].get('schema_count', 0)}
- Score vitesse: {results['speed'].get('performance_score', 'N/A')}/100
- Mobile-friendly: {results['mobile'].get('is_mobile_friendly', False)}

EXTRAIT DU CONTENU (500 premiers mots):
{content.get('content_text', '')[:1500]}
"""
    
    prompt = ChatPromptTemplate.from_template("""Tu es un expert SEO Senior avec 15 ans d'expérience.
Tu audit des sites web pour des clients professionnels.

SITE: {url}
PAGE: {page_name}
MÉTIER: {metier}

Voici les données RÉELLES de la page:
{context}

Fournis un audit SEO complet basé sur ces données réelles:

## 📊 AUDIT TECHNIQUE
Analyse chaque élément technique avec des notes:
- Title tag: (présence, longueur 50-60 car., pertinence avec mot-clé)
- Meta description: (présence, longueur 150-160 car., CTA inclus?)
- Structure H1-H3: (hiérarchie correcte, présence H1 unique)
- Images: ({sum(1 for img in content.get('images', []) if not img['has_alt'])} images sans alt sur {len(content.get('images', []))})
- Liens: ({len(content.get('links', {}).get('internal', []))} internes, {len(content.get('links', {}).get('external', []))} externes)
- Performance: ({results['speed'].get('performance_score', 'N/A')}/100)
- Mobile: ({'OK' if results['mobile'].get('is_mobile_friendly') else 'À améliorer'})
- Schémas: ({results['schemas'].get('schema_count', 0)} détectés)

## 🎯 OPTIMISATION MOTS-CLÉS POUR {metier.upper()}
- Mot-clé principal suggéré
- Mots-clés secondaires
- Comment améliorer l'optimisation actuelle

## 📝 RECOMMANDATIONS ON-PAGE
(Donne des exemples CONCRETS d'amélioration)
- Title optimisé (exemple)
- Meta description optimisée (exemple)
- Suggestions de contenu

## 🔧 ACTIONS PRIORITAIRES
1. Urgent (cette semaine)
2. Important (ce mois)
3. Optionnel

Sois TRÈS précis et actionnable.""")
    
    chain = prompt | llm
    llm_result = chain.invoke({
        "url": url,
        "page_name": page_name,
        "metier": metier,
        "context": context,
        "content": content
    })
    
    results['llm_analysis'] = llm_result.content
    print("  ✅ Analyse IA terminée")
    
    return results


def analyser_concurrence(metier: str, keywords: List[str], my_data: Dict = None) -> Dict:
    """Analyse concurrentielle pour les mots-clés ciblés."""
    
    print(f"\n{'='*60}")
    print(f"🔍 ANALYSE CONCURRENTIELLE")
    print(f"{'='*60}")
    
    analyzer = CompetitorAnalyzer()
    keyword_db = KeywordDatabase()
    
    # Récupérer les mots-clés du métier
    business_keywords = keyword_db.get_keywords_for_business(metier)
    
    all_competitors = {}
    comparisons = {}
    
    # Analyser les 3 premiers mots-clés principaux
    for keyword in business_keywords['high_volume'][:3]:
        print(f"\n  🔎 Recherche: '{keyword}'")
        
        competitors = analyzer.get_top_competitors(keyword, num_results=5)
        all_competitors[keyword] = []
        
        print(f"  📊 {len(competitors)} concurrents trouvés")
        
        # Analyser chaque concurrent
        for comp in competitors[:3]:  # Limiter à 3 pour la vitesse
            print(f"    📄 Analyse: {comp['domain']}...")
            comp_data = analyzer.analyze_competitor_page(comp['url'])
            
            if 'error' not in comp_data:
                comp['analysis'] = comp_data
                all_competitors[keyword].append(comp)
            else:
                print(f"    ⚠️  Erreur: {comp_data['error']}")
        
        time.sleep(1)  # Pause pour être poli
    
    return {
        'business_keywords': business_keywords,
        'competitors_by_keyword': all_competitors
    }


def generer_rapport_final(url: str, metier: str, 
                          page_results: Dict, 
                          competitor_data: Dict = None) -> str:
    """Génère le rapport final consolidé."""
    
    print(f"\n{'='*60}")
    print(f"📊 GÉNÉRATION DU RAPPORT FINAL")
    print(f"{'='*60}")
    
    # Préparer les données pour le LLM
    pages_summary = ""
    for page_name, result in page_results.items():
        if result.get('content') and not result['content'].get('error'):
            pages_summary += f"""
### {page_name}
- Titre: {result['content'].get('title', 'N/A')}
- Mots: {result['content']['technical'].get('word_count', 0)}
- Performance: {result['speed'].get('performance_score', 'N/A')}/100
- Mobile-friendly: {result['mobile'].get('is_mobile_friendly', False)}
- Schémas: {result['schemas'].get('schema_count', 0)}
"""
    
    competitor_summary = ""
    if competitor_data and competitor_data.get('competitors_by_keyword'):
        for keyword, comps in competitor_data['competitors_by_keyword'].items():
            competitor_summary += f"\n**{keyword}**: {len(comps)} concurrents analysés"
            for comp in comps[:2]:
                if comp.get('analysis'):
                    competitor_summary += f"\n  - {comp['domain']}: {comp['analysis'].get('word_count', 0)} mots"
    
    prompt = ChatPromptTemplate.from_template("""Tu es un consultant SEO Senior. Génère un rapport executive pour:

SITE: {url}
MÉTIER: {metier}

## DONNÉES PAR PAGE:
{pages_summary}

## DONNÉES CONCURRENTIELLES:
{competitor_summary}

Génère un rapport avec:

## 📈 SCORE SEO GLOBAL (sur 100)
Donne un score basé sur les données réelles.

## 🎯 RÉSUMÉ EXECUTIF (5 lignes max)
Points forts et faibles principaux.

## 🔴 PROBLÈMES CRITIQUES
Liste les problèmes urgents à corriger.

## ✅ POINTS FORTS
Ce qui est bien fait.

## 📊 POSITIONNEMENT vs CONCURRENTS
Analyse comparative rapide.

## 📋 ROADMAP 30/60/90 JOURS
Actions concrètes par phase.

## 💡 RECOMMANDATIONS PRIORITAIRES
Top 5 des actions à faire immédiatement.

Sois concis, actionnable et basé sur les données.""")
    
    chain = prompt | llm
    result = chain.invoke({
        "url": url,
        "metier": metier,
        "pages_summary": pages_summary,
        "competitor_summary": competitor_summary
    })
    
    return result.content


# ==============================================================================
# INTERFACE PRINCIPALE
# ==============================================================================

def main():
    print("=" * 60)
    print("🔍 SEO OPTIMIZER AGENT - VERSION AVANCÉE")
    print("   avec analyse réelle et concurrentielle")
    print("=" * 60)
    
    # Configuration optionnelle
    pagespeed_key = os.environ.get('PAGESPEED_API_KEY')
    if not pagespeed_key:
        print("\n💡 Conseil: Configurez PAGESPEED_API_KEY pour des analyses détaillées")
    
    # Entrée utilisateur
    url = input("\n🌐 URL du site à analyser: ").strip()
    if not url.startswith('http'):
        url = 'https://' + url
    
    metier = input("💼 Métier/Spécialité: ").strip()
    
    print("\n" + "=" * 60)
    print("OPTIONS D'ANALYSE")
    print("=" * 60)
    print("1. Analyse complète (pages + concurrents)")
    print("2. Analyse rapide (page d'accueil)")
    print("3. Analyse technique uniquement")
    print("4. Analyse concurrentielle uniquement")
    
    choix = input("\nChoix (1/2/3/4): ").strip()
    
    page_results = {}
    competitor_data = None
    
    if choix == "1":
        # Analyse complète
        pages = [
            ("Accueil", ""),
            ("À propos", "/about"),
            ("Services", "/services"),
            ("Contact", "/contact")
        ]
        
        for page_name, path in pages:
            full_url = url.rstrip('/') + path
            try:
                result = analyser_page_complete(full_url, metier, page_name, pagespeed_key)
                page_results[page_name] = result
            except Exception as e:
                print(f"  ❌ Erreur: {e}")
                page_results[page_name] = {'error': str(e)}
        
        # Analyse concurrentielle
        competitor_data = analyser_concurrence(metier, [])
        
        # Rapport final
        rapport = generer_rapport_final(url, metier, page_results, competitor_data)
        
        print("\n" + "=" * 60)
        print("📈 RAPPORT SEO GLOBAL")
        print("=" * 60)
        print(rapport)
        
    elif choix == "2":
        # Analyse rapide
        result = analyser_page_complete(url, metier, "Page d'accueil", pagespeed_key)
        
        print("\n" + "=" * 60)
        print("📄 ANALYSE DE LA PAGE D'ACCUEIL")
        print("=" * 60)
        print(result.get('llm_analysis', ''))
        
    elif choix == "3":
        # Analyse technique uniquement
        print("\n📊 ANALYSE TECHNIQUE")
        print("=" * 60)
        
        fetcher = ContentFetcher()
        content = fetcher.fetch_page(url)
        
        if content.get('error'):
            print(f"❌ Erreur: {content['error']}")
        else:
            tech = TechnicalAnalyzer()
            
            print("\n⚡ Performance:")
            speed = tech.analyze_page_speed(url, pagespeed_key)
            for k, v in speed.items():
                print(f"  - {k}: {v}")
            
            print("\n📱 Mobile-friendliness:")
            mobile = tech.check_mobile_friendly(content['html'])
            for k, v in mobile.items():
                print(f"  - {k}: {v}")
            
            print("\n🔒 Sécurité:")
            security = tech.analyze_security(url)
            for k, v in security.items():
                print(f"  - {k}: {v}")
            
            print("\n🏷️ Schémas structurés:")
            schemas = tech.analyze_schemas(content['html'])
            for k, v in schemas.items():
                print(f"  - {k}: {v}")
    
    elif choix == "4":
        # Analyse concurrentielle uniquement
        competitor_data = analyser_concurrence(metier, [])
        
        print("\n" + "=" * 60)
        print("🔍 RÉSULTATS CONCURRENTIELS")
        print("=" * 60)
        
        if competitor_data.get('business_keywords'):
            print("\n📌 Mots-clés suggérés:")
            kw = competitor_data['business_keywords']
            print(f"  Principaux: {', '.join(kw['high_volume'][:5])}")
            print(f"  Longue traîne: {', '.join(kw['long_tail'][:3])}")
        
        for keyword, comps in competitor_data.get('competitors_by_keyword', {}).items():
            print(f"\n📊 Concurrents pour '{keyword}':")
            for comp in comps:
                print(f"  {comp['rank']}. {comp['domain']}")
    
    print("\n" + "=" * 60)
    print("✅ ANALYSE TERMINÉE")
    print("=" * 60)


if __name__ == "__main__":
    main()
