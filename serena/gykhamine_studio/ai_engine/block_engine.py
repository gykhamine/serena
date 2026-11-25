"""block_engine — moteur IA par bloc.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import re
from ..database import get_prompt

from .inference import _moteur_inference_appel
from ..i18n import tf


class BlockAIEngine:
    def __init__(self, config_getter, log_callback):
        self.get_config = config_getter
        self.log = log_callback

# Dans la classe BlockAIEngine, remplacez les méthodes _build_prompt et process_modification par :

    def _build_prompt(self, block_type, current_code, user_intent, context_deps="", mode="modify", custom_role=None):
        # Les rôles par type de bloc viennent désormais de la table ai_prompts
        # (éditables dans le Gestionnaire de Prompts), avec un repli en dur
        # uniquement si la base est inaccessible.
        fallback_roles = {
            "function": "Tu es un expert Python Senior spécialisé en optimisation et clean code.",
            "class": "Tu es un architecte logiciel Python expert en POO.",
            "django_model": "Tu es un expert Django ORM. Tu maîtrises les relations et validations.",
            "django_view": "Tu es un expert Django Views. Tu privilégies les Class-Based Views ou fonctions optimisées.",
            "django_form": "Tu es un expert Django Forms.",
            "django_settings": "Tu es un expert configuration Django sécurisée.",
            "django_url": "Tu es un expert Django URL routing.",
            "template": "Tu es un expert Django Templates (Jinja2).",
            "javascript": "Tu es un développeur JavaScript moderne (ES6+).",
            "c_block": "Tu es un expert C/C++ système.",
            "shell": "Tu es un expert Bash/Linux.",
            "css": "Tu es un expert CSS moderne.",
            "business_process": "Tu es un expert algorithmique de processus métier Django. Tu sais décomposer un problème complexe en tâches techniques précises et ordonnées.",
            "other": "Tu es un assistant de codage polyvalent."
        }
        # Utilisation du rôle personnalisé s'il est fourni, sinon lecture en base ("Bloc: <type>"), sinon repli en dur
        if custom_role:
            role = custom_role
        else:
            stored = get_prompt(f"Bloc: {block_type}") or get_prompt("Bloc: other")
            role = stored["content"] if stored else fallback_roles.get(block_type, fallback_roles["other"])
        
        if mode == "contextual_modify":
            format_instruction = "RÈGLE ABSOLUE : Réponds UNIQUEMENT par le code du bloc cible modifié. Pas de markdown, pas de texte."
        elif mode == "cpp_optimize":
            format_instruction = ("RÈGLE ABSOLUE : Réponds UNIQUEMENT avec le code C/C++ complet, "
                                   "entouré d'un bloc balisé ```cpp ... ``` (ou ```c ... ```). "
                                   "Aucun texte hors du bloc, aucun autre langage.")
        elif mode == "terminal_gen":
            format_instruction = "RÈGLE ABSOLUE : Réponds UNIQUEMENT par la commande shell exacte. Pas d'explication, pas de markdown."
        elif mode == "log_analysis":
            # Texte libre : l'Analyseur de logs affiche désormais tout ce que
            # l'IA répond, sans filtre JSON.
            format_instruction = ("Réponds en texte libre et complet : explique l'erreur probable, sa cause, "
                                   "et une solution concrète. Aucun format imposé, pas de JSON obligatoire.")
        elif mode == "business_process":
            # Texte libre : l'Élaborateur affiche désormais tout ce que l'IA
            # répond, sans filtre JSON — le rôle choisi peut demander un format
            # particulier, mais ce n'est plus imposé par le moteur.
            format_instruction = "Réponds en texte libre, en suivant les instructions de ton rôle. Aucun format n'est imposé par le système."
        elif mode == "explain":
            # Bouton "Expliquer" : l'IA ne génère et ne modifie AUCUN code, ne
            # cherche aucune source externe, ne recommande rien. Son seul but
            # est de traduire le code fourni en langage courant, pour que
            # l'utilisateur comprenne ce que fait le bloc avant de le modifier.
            format_instruction = (
                "RÈGLE ABSOLUE : Tu expliques UNIQUEMENT ce que fait le code fourni, en français "
                "clair et accessible, comme à quelqu'un qui doit comprendre ce bloc avant de le "
                "modifier. Tu ne proposes AUCUNE modification, correction, optimisation ni "
                "recommandation. Tu n'inventes rien, tu ne supposes rien et tu ne vas chercher "
                "aucune information en dehors du code fourni : tu décris fidèlement sa logique et "
                "son comportement réel, étape par étape si utile. Réponds en texte libre, sans "
                "bloc de code, sans JSON."
            )
        else:
            format_instruction = "RÈGLE ABSOLUE : Ne réponds QUE par le code modifié ou la réponse demandée. N'ajoute AUCUN texte explicatif superflu."
            
        prompt = f"""{role}
CONTEXTE SUPPLÉMENTAIRE : {context_deps if context_deps else "Aucune dépendance externe majeure."}
CODE ACTUEL / CONTEXTE :
{current_code}
DEMANDE : "{user_intent}"
OBJECTIF : {format_instruction}
"""
        return prompt

    def _clean_json_output(self, text: str) -> str:
        """
        Extrait STRICTEMENT le JSON entre les backticks.
        Si pas de backticks -> Réponse non admise.
        """
        if not text: return "{}"
        
        # Recherche du bloc ```json ... ``` ou ``` ... ```
        match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
        
        if match:
            content = match.group(1).strip()
            # Vérification basique que c'est bien du JSON
            if content.startswith('{') or content.startswith('['):
                return content
        
        # Si on arrive ici, c'est qu'il n'y a pas de backticks ou pas de JSON valide dedans
        return "FORMAT NON AUTORISÉ : L'IA doit renvoyer le JSON entre des balises ```json ... ```"

    def _clean_code_output(self, text, block_type):
        """
        Extrait STRICTEMENT le code entre les backticks.
        Si pas de backticks -> Réponse non admise.
        """
        if not text: return ""
        
        # Recherche du bloc ```lang ... ```
        match = re.search(r'```[a-zA-Z]*\s*([\s\S]*?)\s*```', text)
        
        if match:
            return match.group(1).strip()
        
        # Si on arrive ici, c'est qu'il n'y a pas de backticks
        return "FORMAT NON AUTORISÉ : L'IA doit renvoyer le code entre des balises ```... ```"

    def _dedupe_consecutive_lines(self, text: str) -> str:
        """Retire les lignes consécutives strictement identiques (répétition
        d'une même commande à l'intérieur d'un seul bloc ```)."""
        lines = text.split("\n")
        out = []
        for ln in lines:
            if out and ln.strip() and ln.strip() == out[-1].strip():
                continue
            out.append(ln)
        return "\n".join(out)

    def _dedupe_consecutive(self, items: list) -> list:
        """Retire les éléments consécutifs strictement identiques d'une liste
        (répétition d'un même bloc ``` entier plusieurs fois d'affilée)."""
        out = []
        for it in items:
            if out and it.strip() == out[-1].strip():
                continue
            out.append(it)
        return out

    def _extract_shell_commands(self, text: str) -> str:
        """
        Dédiée au mode `terminal_gen` (Générateur de commandes) : contrairement
        à _clean_code_output (volontairement limitée au PREMIER bloc, pour ne
        jamais fusionner du code incompatible lors de l'édition d'un bloc),
        ici on veut au contraire récupérer TOUTES les commandes que l'IA a pu
        proposer, même quand elles sont séparées par des paragraphes
        d'explication — un modèle local suit rarement à la lettre la consigne
        "pas d'explication".

        Stratégie :
          1. On récupère tous les blocs ``` (peu importe l'étiquette de
             langage, sauf si elle indique clairement un langage non-shell
             comme python/json/javascript — auquel cas on l'ignore).
          2. On les concatène dans l'ordre, une commande par ligne : c'est le
             format que _on_execute sait déjà découper en étapes (\\n, &&, ;).
          3. Si aucun bloc ``` n'est trouvé, on tente les commandes en ligne
             entourées de backticks simples (`cmd`). On reste volontairement
             prudent : pas de devinette sur du texte libre non délimité, pour
             ne jamais risquer d'exécuter un bout de phrase.
        """
        if not text:
            return ""

        non_shell_langs = {"python", "py", "json", "javascript", "js", "html",
                            "css", "yaml", "yml", "sql", "xml", "c", "cpp", "c++"}

        commands = []
        for m in re.finditer(r'```([a-zA-Z0-9+]*)\s*\n?([\s\S]*?)```', text):
            lang = m.group(1).strip().lower()
            if lang in non_shell_langs:
                continue
            block = m.group(2).strip()
            if block:
                # Dédup ligne par ligne À L'INTÉRIEUR du bloc : un modèle
                # local qui boucle répète parfois la MÊME commande, ligne
                # après ligne, sans ligne vide entre elles — ce que
                # _collapse_repetitions (limité aux paragraphes séparés par
                # une ligne vide) ne peut pas détecter. On ne retire que
                # les répétitions consécutives EXACTES, jamais des lignes
                # différentes.
                commands.append(self._dedupe_consecutive_lines(block))

        # Dédup au niveau BLOC : si l'IA répète le bloc ``` entier plusieurs
        # fois d'affilée (même commande proposée 15 fois comme "étape").
        commands = self._dedupe_consecutive(commands)

        if commands:
            return "\n".join(commands)

        # Repli : commandes en ligne entre backticks simples (`cmd`), en
        # évitant de reprendre un mot isolé sans espace (probablement un nom
        # de fichier/variable cité, pas une commande).
        inline = [c.strip() for c in re.findall(r'`([^`\n]+)`', text) if " " in c.strip() or "/" in c.strip()]
        if inline:
            return "\n".join(inline)

        return "FORMAT NON AUTORISÉ : L'IA n'a renvoyé aucune commande délimitée (``` ou `...`)."

    def _clean_cpp_output(self, text: str) -> str:
        """
        Extrait STRICTEMENT du code C/C++ pour le Compilateur : seuls les blocs
        balisés ```c, ```cpp, ```c++, ```cxx, ```cc, ```h, ```hpp ou ``` (sans
        langage précisé) sont acceptés. Un bloc explicitement étiqueté dans un
        autre langage (```python, ```bash, ```json, ```javascript, ...) est
        ignoré, pour que l'Optimiseur ne renvoie jamais autre chose que du
        C/C++ dans l'éditeur.
        """
        if not text:
            return ""

        cpp_tags = {"", "c", "cpp", "c++", "cxx", "cc", "h", "hpp"}
        for match in re.finditer(r'```([a-zA-Z0-9+]*)\s*\n?([\s\S]*?)```', text):
            lang = match.group(1).strip().lower()
            if lang in cpp_tags:
                code = match.group(2).strip()
                if code:
                    return code

        return "FORMAT NON AUTORISÉ : L'IA doit renvoyer du code C/C++ entre des balises ```c ... ``` ou ```cpp ... ```"

    def _collapse_repetitions(self, text: str) -> str:
        """
        Filet de sécurité anti-boucle, appliqué à TOUS les modes (pas un filtre
        de format) : certains modèles locaux, avec une température basse et
        sans pénalité de répétition, se mettent à répéter le même bloc de
        texte mot pour mot jusqu'à épuiser max_tokens. Sans ce filet, tout ce
        contenu dupliqué est affiché tel quel (une bulle géante, ou plusieurs
        blocs identiques bout à bout). On ne touche à AUCUN contenu différent :
        on retire uniquement les répétitions consécutives *exactes*.

        Deux passes, du plus large au plus fin :
          1. Paragraphes séparés par une ligne vide (cas le plus courant).
          2. Repli : motif de N lignes qui se répète au moins 3 fois de suite
             SANS ligne vide entre les répétitions (sinon invisible pour la
             passe 1) — ex: toute la réponse "explication + commande" reprise
             identique plusieurs fois d'affilée.
        """
        if not text:
            return text

        # --- Passe 1 : paragraphes (ligne vide entre eux) ---
        blocks = re.split(r'\n\s*\n', text.strip())
        if len(blocks) >= 3:
            collapsed = [blocks[0]]
            dropped = 0
            for b in blocks[1:]:
                if b.strip() and b.strip() == collapsed[-1].strip():
                    dropped += 1
                    continue
                collapsed.append(b)
            if dropped > 0:
                note = tf("ai_engine/block_engine.py:v:257:23", dropped)
                return "\n\n".join(collapsed).strip() + note

        # --- Passe 2 : motif périodique de lignes, sans ligne vide ---
        lines = text.strip().split("\n")
        n = len(lines)
        best_k, best_repeats, best_dropped_lines = 0, 0, 0
        max_period = min(25, n // 3)  # motifs de 1 à 25 lignes
        for k in range(1, max_period + 1):
            period = lines[:k]
            if not any(l.strip() for l in period):
                continue  # motif vide (que des lignes blanches), ignorer
            repeats = 1
            pos = k
            while pos + k <= n and lines[pos:pos + k] == period:
                repeats += 1
                pos += k
            if repeats >= 3:
                dropped_lines = (repeats - 1) * k
                if dropped_lines > best_dropped_lines:
                    best_k, best_repeats, best_dropped_lines = k, repeats, dropped_lines

        if best_repeats >= 3:
            k = best_k
            period = lines[:k]
            remainder = lines[best_repeats * k:]
            dropped = best_repeats - 1
            note = tf("ai_engine/block_engine.py:v:284:19", dropped)
            return "\n".join(period + remainder).strip() + note

        return text

    def _strip_code_fences(self, text: str) -> str:
        """
        Retire uniquement les balises de bloc markdown (```json, ```, etc.)
        en gardant tout le contenu à l'intérieur intact. Utilisé pour les
        modes texte libre (log_analysis / business_process) où le rôle
        choisi peut demander du JSON : on ne veut plus voir les balises
        ```json ... ``` dans la bulle de chat, seulement le dictionnaire.
        Si le texte contient d'autres passages hors bloc, ils sont conservés
        tels quels — on ne supprime que les lignes de balise elles-mêmes.
        """
        if not text:
            return text
        # Ligne d'ouverture ```json / ```python / ``` seule sur sa ligne
        text = re.sub(r'^\s*```[a-zA-Z]*\s*\n', '', text)
        text = re.sub(r'\n\s*```\s*$', '', text)
        # Au cas où des balises resteraient ailleurs (plusieurs blocs) :
        text = re.sub(r'```[a-zA-Z]*\n?', '', text)
        return text.strip()

    def process_modification(self, block_type, current_code, user_intent, context_deps="", mode="modify", custom_role=None):
        cfg = self.get_config()
        # Passage du custom_role au prompt builder
        prompt = self._build_prompt(block_type, current_code, user_intent, context_deps, mode=mode, custom_role=custom_role)
        
        sys_prompt = get_prompt("Système: génération de code")
        sys_content = sys_prompt["content"] if sys_prompt else "Tu es un moteur de génération de code strict. Tu ne parles pas, tu codes."
        payload = {
            "model": "qwen2.5-coder",
            "messages": [
                {"role": "system", "content": sys_content},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            # Anti-boucle côté modèle : sans pénalité, un modèle local à
            # température basse peut se mettre à répéter le même bloc de
            # texte jusqu'à max_tokens (surtout en texte libre, sans qu'un
            # ```json``` ne le force à s'arrêter). repeat_penalty est
            # spécifique à llama.cpp ; frequency/presence_penalty suivent le
            # format OpenAI, les deux sont envoyés pour couvrir les deux cas.
            "repeat_penalty": 1.15,
            "frequency_penalty": 0.3,
            "presence_penalty": 0.2,
            "top_p": 0.9,
            "max_tokens": 2048,
            "stream": False
        }
        if mode in ("explain", "log_analysis", "business_process"):
            payload.pop("max_tokens", None)  # explication/analyse : aucun plafond de réponse (le serveur va jusqu'au bout)
        try:
            self.log(tf("ai_engine/block_engine.py:r:335:21", mode))
            response = _moteur_inference_appel(cfg, payload)
            if response.status_code == 200:
                data = response.json()
                raw_content = data['choices'][0]['message']['content']
                # Filet anti-boucle universel : jamais un filtre de format,
                # juste une protection contre un modèle qui répète le même
                # bloc en boucle — appliqué à TOUS les modes.
                raw_content = self._collapse_repetitions(raw_content)
                # Utilisation du bon nettoyeur selon le mode :
                # - log_analysis / business_process : AUCUN filtre, tout le texte
                #   de l'IA est laissé passer tel quel (plus de format JSON imposé).
                # - cpp_optimize : uniquement du code C/C++ (voir _clean_cpp_output).
                # - autres modes (édition de bloc, terminal...) : extraction de
                #   code générique entre balises ```.
                if mode in ("log_analysis", "business_process", "explain"):
                    cleaned_code = self._strip_code_fences(raw_content.strip())
                elif mode == "cpp_optimize":
                    cleaned_code = self._clean_cpp_output(raw_content)
                elif mode == "terminal_gen":
                    # Plusieurs commandes séparées par des explications sont
                    # fréquentes ici : extraction dédiée (voir docstring),
                    # au lieu de _clean_code_output qui ne garde que le
                    # 1er bloc ``` et jetait silencieusement le reste.
                    cleaned_code = self._extract_shell_commands(raw_content)
                else:
                    cleaned_code = self._clean_code_output(raw_content, block_type)
                return cleaned_code
            else:
                self.log(tf("ai_engine/block_engine.py:r:364:25", response.status_code))
                return None
        except Exception as e:
            self.log(f"❌ Exception connexion IA: {e}")
            return None
