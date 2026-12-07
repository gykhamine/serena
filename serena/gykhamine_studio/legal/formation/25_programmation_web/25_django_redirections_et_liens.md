# 25 — Django : redirections, liens `{% url %}` et motif Post/Redirect/Get

## Pourquoi rediriger ?
Une **redirection** dit au navigateur : « la page que tu cherches est ailleurs, va là-bas ». Le serveur répond avec un code **3xx** et un en-tête `Location`; le navigateur envoie alors une **nouvelle requête** vers cette adresse.
```
Navigateur ── POST /contact/ ──► Django   (le formulaire est valide)
Navigateur ◄── 302 Location: /contact/ ── Django
Navigateur ── GET /contact/ ──► Django    (page affichée, message de succès)
```
Cas d'usage : après un formulaire réussi, après une connexion/déconnexion, quand une page change d'adresse, pour envoyer un visiteur non connecté vers la page de connexion.

## Les codes de redirection
| Code | Nom | Sens | Dans Django |
|---|---|---|---|
| **302** | Found | redirection **temporaire** | valeur **par défaut** de `redirect()` et `HttpResponseRedirect` |
| **301** | Moved Permanently | changement **définitif** d'adresse (SEO : les moteurs de recherche transfèrent la réputation) | `redirect(..., permanent=True)`, `HttpResponsePermanentRedirect` |
| 303 | See Other | « va voir ailleurs avec un GET » (après un POST) | souvent équivalent au 302 en pratique |
| 307 / 308 | Temporary / Permanent Redirect | idem 302 / 301 mais **en gardant la méthode** (POST reste POST) | cas rares (API) |

Règle simple : **302** après un formulaire ; **301** quand une URL a changé pour toujours (ancien site, ancien slug).

## `redirect()` : le raccourci à connaître
```python
from django.shortcuts import redirect, get_object_or_404

def vue(request, pk):
    produit = get_object_or_404(Produit, pk=pk)

    return redirect("boutique:liste")                       # 1. par NOM d'URL (le plus courant)
    return redirect("boutique:detail", pk=produit.pk)       # 2. nom + arguments d'URL
    return redirect(produit)                                # 3. un objet → son get_absolute_url()
    return redirect("/merci/")                              # 4. un chemin (à éviter : en dur)
    return redirect("https://example.com/")                 # 5. une adresse complète (site externe)
    return redirect("boutique:liste", permanent=True)       # 301
```
`get_absolute_url()` (à écrire dans le modèle) :
```python
from django.urls import reverse

class Produit(models.Model):
    …
    def get_absolute_url(self):
        return reverse("boutique:detail", kwargs={"pk": self.pk})
```
`redirect()` accepte aussi une **fonction de vue**, mais le nom d'URL est plus lisible et plus stable.

### Ajouter des paramètres (`?page=2`) à la redirection
`redirect()` ne gère pas la query string. On la construit :
```python
from django.urls import reverse
from urllib.parse import urlencode

url = reverse("boutique:liste") + "?" + urlencode({"page": 2, "q": "café"})
return redirect(url)
```

### `reverse` et `reverse_lazy`
```python
from django.urls import reverse, reverse_lazy

reverse("boutique:detail", args=[3])               # "/produits/3/"
reverse("boutique:detail", kwargs={"pk": 3})       # idem
reverse_lazy("boutique:liste")                     # évalué plus tard : pour les attributs de CLASSE
```
Dans un attribut de classe (`success_url = …`, `login_url = …`), il faut `reverse_lazy`, car les URL ne sont pas encore chargées à l'import.

## Le motif PRG : Post / Redirect / Get
**Problème** : si une vue répond directement à un `POST` par une page HTML, l'actualisation (F5) **renvoie le formulaire** : doublon de commande, message envoyé deux fois, etc.
**Solution** : après un `POST` réussi, on **redirige** vers une page `GET`.
```python
def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            enregistrer(form.cleaned_data)
            messages.success(request, "Message envoyé, merci !")
            return redirect("blog:contact")            # ← PRG
    else:
        form = ContactForm()
    return render(request, "blog/contact.html", {"form": form})
```
- **Formulaire invalide** : on **ne redirige pas** ; on réaffiche le formulaire avec ses erreurs (`render`).
- **Formulaire valide** : on **redirige**.

## Redirections dans les vues par classes (CBV)
```python
from django.urls import reverse_lazy

class ProduitCreateView(LoginRequiredMixin, CreateView):
    model = Produit
    form_class = ProduitForm
    success_url = reverse_lazy("boutique:liste")           # URL fixe

class ProduitUpdateView(UpdateView):
    model = Produit
    form_class = ProduitForm
    def get_success_url(self):                              # URL calculée
        return reverse("boutique:detail", kwargs={"pk": self.object.pk})
```
Sans `success_url`, `CreateView`/`UpdateView` utilisent `get_absolute_url()` du modèle (sinon : `ImproperlyConfigured`). Pour rediriger de façon personnalisée depuis `form_valid` :
```python
def form_valid(self, form):
    form.instance.auteur = self.request.user
    super().form_valid(form)                                # sauvegarde l'objet
    messages.success(self.request, "Produit créé.")
    return redirect("boutique:detail", pk=self.object.pk)
```

### `RedirectView` : rediriger sans écrire de vue
```python
# config/urls.py
from django.views.generic import RedirectView

urlpatterns = [
    path("ancienne-boutique/", RedirectView.as_view(pattern_name="boutique:liste", permanent=True)),
    path("promo/", RedirectView.as_view(url="/produits/?promo=1", permanent=False)),
    path("ancien/<int:pk>/", RedirectView.as_view(pattern_name="boutique:detail", permanent=True)),
]
```
`query_string=True` conserve la query string d'origine.

## Redirections liées à la connexion
Réglages dans `settings.py` :
```python
LOGIN_URL = "connexion"                  # où envoyer un visiteur non connecté (nom d'URL ou chemin)
LOGIN_REDIRECT_URL = "boutique:liste"    # où aller après la connexion (si aucun « next »)
LOGOUT_REDIRECT_URL = "accueil"          # où aller après la déconnexion
```
`@login_required` et `LoginRequiredMixin` envoient vers `LOGIN_URL?next=/page/demandee/`. Le formulaire de connexion renvoie ensuite l'utilisateur vers cette page :
```django
<form method="post">
  {% csrf_token %}
  {{ form.as_p }}
  <input type="hidden" name="next" value="{{ next }}">
  <button type="submit">Se connecter</button>
</form>
```
(`LoginView` fournit la variable `next`.)

### ⚠ Sécurité : la redirection ouverte (*open redirect*)
Si votre code redirige vers une adresse **fournie par l'utilisateur** (`?next=https://site-pirate.com`), un pirate peut envoyer un lien légitime qui mène vers un site malveillant. **Toujours valider** :
```python
from django.utils.http import url_has_allowed_host_and_scheme

def apres_action(request):
    cible = request.POST.get("next") or request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(cible, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(cible)
    return redirect("accueil")                 # valeur de repli sûre
```
`LoginView` fait déjà ce contrôle pour `next` ; c'est votre propre code qui doit le faire ailleurs.

## Rediriger depuis un template ?
Un template **ne redirige pas** : seule la vue le peut. Dans le HTML, on propose des **liens** et des **formulaires** vers des URL calculées par `{% url %}` :
```django
<a href="{% url 'boutique:detail' pk=produit.pk %}">Voir</a>
<a href="{% url 'boutique:liste' %}?page=2">Page 2</a>
<form method="post" action="{% url 'boutique:supprimer' produit.pk %}">{% csrf_token %}<button>Supprimer</button></form>
<a href="{{ produit.get_absolute_url }}">Voir</a>
```
Le `<meta http-equiv="refresh" content="3; url=/merci/">` redirige côté navigateur après un délai ; à éviter (accessibilité), car la redirection serveur est plus propre.

## Tester une redirection
```python
from django.test import TestCase
from django.urls import reverse

class ContactTests(TestCase):
    def test_post_valide_redirige(self):
        r = self.client.post(reverse("blog:contact"), {"nom": "Awa", "email": "a@b.cd", "message": "Bonjour tout le monde"})
        self.assertRedirects(r, reverse("blog:contact"))        # vérifie code 302 et destination

    def test_page_protegee_redirige_vers_connexion(self):
        r = self.client.get(reverse("boutique:creer"))
        self.assertRedirects(r, f"{reverse('connexion')}?next={reverse('boutique:creer')}")
```

## Application `django.contrib.redirects` (anciennes URL gérées dans l'admin)
Activer `django.contrib.sites` et `django.contrib.redirects`, ajouter `SITE_ID = 1` et le middleware `django.contrib.redirects.middleware.RedirectFallbackMiddleware` : un administrateur peut alors créer des redirections *ancienne URL → nouvelle URL* **sans modifier le code**. Utile après la refonte d'un site.

## Erreurs fréquentes
| Erreur | Cause | Correction |
|---|---|---|
| `NoReverseMatch` | nom d'URL ou arguments incorrects, `app_name` oublié | `redirect("blog:detail", pk=3)` ; vérifier `urls.py` |
| Boucle infinie (`ERR_TOO_MANY_REDIRECTS`) | `LOGIN_URL` protégée par `login_required`, ou deux vues qui se renvoient l'une à l'autre | la page de connexion doit être publique |
| Le formulaire se renvoie avec F5 | pas de redirection après `POST` | motif PRG |
| `return redirect(...)` oublié → page vide ou erreur | une vue **doit** retourner une réponse | toujours `return` |
| `ImproperlyConfigured: No URL to redirect to` | `CreateView` sans `success_url` ni `get_absolute_url` | l'un des deux |
| Redirection vers un site externe imprévu | `next` non validé | `url_has_allowed_host_and_scheme` |
| 301 « collé » dans le navigateur pendant les tests | les 301 sont mis en cache | tester en navigation privée, utiliser 302 en développement |

## Exercices
1. Crée un formulaire de contact avec motif PRG et message de succès ; vérifie que F5 ne renvoie plus le formulaire.
2. Ajoute `get_absolute_url()` à `Produit` et utilise `return redirect(produit)` après la création.
3. Mets `@login_required` sur une vue, configure `LOGIN_URL`, vérifie le paramètre `?next=` et le retour automatique après connexion.
4. Crée une `RedirectView` permanente de `/ancienne-boutique/` vers la liste des produits.
5. Écris deux tests `assertRedirects` (formulaire valide ; page protégée).
6. Écris une vue qui accepte `?next=` en refusant les adresses externes.
