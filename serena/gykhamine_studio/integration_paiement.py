#!/usr/bin/env python3
"""Intégration minimale du paiement USSD dans les pages existantes.
Ajoute les endpoints, les URLs, et les indicateurs visuels."""
import re
from pathlib import Path

BASE = Path("base_projects/agentgy")

# 1. Patch urls.py principal
urls_file = BASE / "gyplatform/urls.py"
if urls_file.exists():
    with open(urls_file, 'r', encoding="utf-8") as f:
        urls_content = f.read()
    
    if 'paiement' not in urls_content:
        # Ajouter l'import et les URLs
        import_line = "from engine.urls_paiement import urlpatterns as paiement_urls\n"
        if 'from engine' not in urls_content:
            urls_content = import_line + urls_content
        
        # Ajouter au urlpatterns
        if 'urlpatterns = [' in urls_content:
            urls_content = urls_content.replace(
                'urlpatterns = [',
                'urlpatterns = [' + '\n    *paiement_urls,'
            )
        
        with open(urls_file, 'w', encoding="utf-8") as f:
            f.write(urls_content)
        print(f"✓ Patché {urls_file}")

# 2. Ajouter le bouton paiement dans client.html
client_file = BASE / "engine/templates/engine/client.html"
if client_file.exists():
    with open(client_file, 'r', encoding="utf-8") as f:
        content = f.read()
    
    if 'client-paiement' not in content:
        # Insérer après la fermeture de marque
        paiement_button = '''
    <!-- Paiement & Services -->
    <div id="client-paiement" style="padding:12px;background:var(--accent);border-radius:6px;margin:0 12px 12px;cursor:pointer" onclick="window.location='/paiement_client/'">
      <div style="font-weight:600;color:white">💳 Vérifier mon accès</div>
      <div style="font-size:12px;color:rgba(255,255,255,0.8)">Services payants disponibles</div>
    </div>'''
        
        content = content.replace(
            '    </div>\n\n    <div id="liste-formulaires">',
            '    </div>' + paiement_button + '\n\n    <div id="liste-formulaires">'
        )
        
        with open(client_file, 'w', encoding="utf-8") as f:
            f.write(content)
        print(f"✓ Patché {client_file}")

# 3. Ajouter onglet paiement dans configuration_documents.html
config_file = BASE / "engine/templates/engine/configuration_documents.html"
if config_file.exists():
    with open(config_file, 'r', encoding="utf-8") as f:
        content = f.read()
    
    if 'onglet-paiement' not in content:
        # Chercher le dernier onglet et l'ajouter après
        pattern = r'(<button[^>]*class="onglet"[^>]*>.*?</button>)'
        matches = list(re.finditer(pattern, content))
        
        if matches:
            last_button = matches[-1]
            new_button = '<button onclick="activerOngletConfig(\'paiement\')" class="onglet">💳 Paiement</button>'
            insert_pos = last_button.end()
            content = content[:insert_pos] + '\n    ' + new_button + content[insert_pos:]
            
            # Ajouter le contenu de l'onglet
            paiement_content = '''
    <div id="onglet-paiement" class="onglet-contenu" style="display:none">
      <h3>Configuration Paiement Mobile</h3>
      <iframe src="/paiement_config/" style="width:100%;height:600px;border:1px solid var(--border);border-radius:4px"></iframe>
    </div>'''
            
            # Chercher la fin des onglets-contenus
            if '</div><!-- fin onglets' in content:
                content = content.replace(
                    '</div><!-- fin onglets',
                    paiement_content + '\n    </div><!-- fin onglets'
                )
            
            with open(config_file, 'w', encoding="utf-8") as f:
                f.write(content)
            print(f"✓ Patché {config_file}")

# 4. Injecter le contrôle de paiement dans index.html
index_file = BASE / "engine/templates/engine/index.html"
if index_file.exists():
    with open(index_file, 'r', encoding="utf-8") as f:
        index_content = f.read()
    
    if 'verifierAccesService' not in index_content:
        # Ajouter une fonction JS pour vérifier les services payants
        payment_js = '''
<script>
async function verifierAccesService(serviceKey) {
  const services = await fetch('/api/paiement/services').then(r => r.json());
  if (serviceKey in services) {
    alert('💳 Service payant: ' + services[serviceKey] + '\\n\\nVeuillez vous identifier dans le portail client.');
    return false;
  }
  return true;
}
</script>'''
        
        index_content = index_content.replace('</body>', payment_js + '\n</body>')
        
        with open(index_file, 'w', encoding="utf-8") as f:
            f.write(index_content)
        print(f"✓ Patché {index_file}")

print("\n✅ Intégration paiement complétée")
print("Étapes restantes:")
print("  1. Redémarrer Django: python manage.py runserver")
print("  2. Accéder à /paiement_config/ pour configurer USSD")
print("  3. Accéder au portail client pour tester le paiement")
