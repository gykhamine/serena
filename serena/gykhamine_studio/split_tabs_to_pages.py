#!/usr/bin/env python3
import re
from pathlib import Path

TEMPLATES_DIR = Path("/home/claude/gscode/base_projects/agentgy/engine/templates/engine")
PAGES_DIR = TEMPLATES_DIR.parent / "engine_pages"

def extract_head(html_content):
    pattern = r'(<head>.*?</head>)'
    match = re.search(pattern, html_content, re.DOTALL)
    return match.group(1) if match else "<head></head>"

def extract_header(html_content):
    pattern = r'(<div class="header">.*?</div>)'
    match = re.search(pattern, html_content, re.DOTALL)
    return match.group(1) if match else ""

def extract_main_content(html_content):
    """Extrait le contenu entre <div class="layout"> et </div>."""
    pattern = r'<div class="layout">(.*?)\n</div>'
    match = re.search(pattern, html_content, re.DOTALL)
    return match.group(1) if match else ""

def extract_all_scripts(html_content):
    pattern = r'<script>(.*?)</script>'
    matches = re.findall(pattern, html_content, re.DOTALL)
    return "\n".join(matches) if matches else ""

def create_page_for_context(head, header, content, script, context_label, context_value):
    page = f"""<!DOCTYPE html>
{head}
<body>

{header}

<div id="toast"></div>

<div class="layout">
{content}
</div>

<script>
const CSRF = document.cookie.match(/csrftoken=([^;]+)/)?.[1] || "{{{{ csrf_token }}}}";
const CONTEXTE_ACTIF = "{context_value}";
const CONTEXTE_LABEL = "{context_label}";

{script}
</script>
</body>
</html>
"""
    return page

def process_template(template_path):
    with open(template_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    head = extract_head(html_content)
    header = extract_header(html_content)
    content = extract_main_content(html_content)
    script = extract_all_scripts(html_content)
    
    if not content.strip():
        print(f"  ⊘ Contenu introuvable dans {template_path.name}")
        return False
    
    contexts = []
    if template_path.name == "configuration_documents.html":
        contexts = [
            ("table", "📄 PDF de table"),
            ("ia", "🤖 Carte IA"),
            ("systeme", "🏢 Système"),
        ]
    
    if not contexts:
        return False
    
    output_dir = PAGES_DIR / template_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n{template_path.name} ({len(contexts)} pages)")
    for context_value, context_label in contexts:
        page_name = f"{context_value}.html"
        page_path = output_dir / page_name
        page_html = create_page_for_context(head, header, content, script, context_label, context_value)
        
        with open(page_path, 'w', encoding='utf-8') as f:
            f.write(page_html)
        kb = len(page_html) // 1024
        print(f"  ✓ {page_name} ({kb} KB)")
    
    return True

PAGES_DIR.mkdir(parents=True, exist_ok=True)
for tpl in ["configuration_documents.html"]:
    tp = TEMPLATES_DIR / tpl
    if tp.exists():
        process_template(tp)

print("\n✅ Prêt")
