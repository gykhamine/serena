# 01 — Linux et l'écran : pixels, DRM/KMS et entrées

## Le pixel
Un **pixel** est une case de la grille de l'écran. Sa couleur est codée en mémoire, le plus souvent sur **4 octets** : bleu, vert, rouge, et un octet inutilisé ou de transparence (format **XRGB8888** / **ARGB8888**).

```
écran 1920 × 1080  →  2 073 600 pixels  →  × 4 octets = 8 294 400 octets (≈ 8 Mo par image)
```
Le tampon est un tableau ligne après ligne. La **longueur d'une ligne en octets** s'appelle le **pas** (*stride*, *pitch*) ; elle peut être supérieure à `largeur × 4` à cause de l'alignement matériel.
```
adresse du pixel (x, y) = début + y × stride + x × 4
```
```python
largeur, hauteur = 4, 3
stride = largeur * 4
tampon = bytearray(stride * hauteur)
def pixel(x, y, r, g, b):
    i = y * stride + x * 4
    tampon[i:i+4] = bytes((b, g, r, 255))      # ordre mémoire B, G, R, A (little-endian)
pixel(1, 1, 255, 0, 0)                          # un pixel rouge
print(tampon.hex(" ", 4))
```

## Le rafraîchissement
L'écran relit le tampon **en boucle** (60 Hz = 60 fois par seconde, 144 Hz…). Si l'on modifie le tampon pendant la lecture, on obtient une image **déchirée** (*tearing*). Solution : **double tampon**. On dessine dans un tampon **caché**, puis, à la **fin du balayage** (*vblank*), on **échange** : l'écran lit le nouveau. C'est le **page flip**.

## Le noyau : DRM et KMS
Historiquement, `/dev/fb0` (*framebuffer*) exposait un tampon unique. Aujourd'hui, le sous-système **DRM** (*Direct Rendering Manager*) gère les cartes graphiques ; sa partie **KMS** (*Kernel Mode Setting*) pilote l'affichage.

| Objet KMS | Rôle |
|---|---|
| **Framebuffer** | un tampon de pixels que l'on peut afficher |
| **Plane** (plan) | une couche affichable (principale, curseur, vidéo) |
| **CRTC** | le « générateur de balayage » : lit les plans, produit le signal |
| **Encoder / Connector** | la sortie physique (HDMI, DisplayPort, eDP du portable) |
| **Mode** | résolution + fréquence (ex. 1920×1080@60) |

Fichiers : `/dev/dri/card0` (contrôle de l'affichage), `/dev/dri/renderD128` (calcul GPU sans affichage), et `/sys/class/drm/` (description lisible).

```python
import glob
for modes in glob.glob("/sys/class/drm/card*-*/modes"):
    print(modes, "→", open(modes).read().split()[:3])       # ex. ['1920x1080', '1280x720', …]
for etat in glob.glob("/sys/class/drm/card*-*/status"):
    print(etat, open(etat).read().strip())                  # connected / disconnected
```
```c
// Lister les sorties avec libdrm (gcc t.c $(pkg-config --cflags --libs libdrm))
#include <xf86drm.h>
#include <xf86drmMode.h>
#include <fcntl.h>
#include <stdio.h>
int main(void) {
    int fd = open("/dev/dri/card0", O_RDWR);
    drmModeRes *r = drmModeGetResources(fd);
    for (int i = 0; i < r->count_connectors; i++) {
        drmModeConnector *c = drmModeGetConnector(fd, r->connectors[i]);
        if (c->connection == DRM_MODE_CONNECTED)
            printf("sortie %u : %dx%d\n", c->connector_id, c->modes[0].hdisplay, c->modes[0].vdisplay);
        drmModeFreeConnector(c);
    }
}
```
Ce sont des **appels système** (`ioctl` sur un fichier de périphérique, voir cours « noyau Linux », README 07 et 10).

## Un seul maître : le compositeur
Pour piloter l'écran, un processus doit devenir **DRM master**. Un seul à la fois. Sous GNOME, c'est **Mutter** (via `gnome-shell`). Les applications n'ont **pas** ce droit : elles passent par lui.

## Le GPU
Le **GPU** dessine bien plus vite que le CPU. On lui envoie des commandes (OpenGL, Vulkan) ; il écrit dans des tampons en **mémoire vidéo**. L'échange de tampons entre processus (appli → compositeur) se fait sans copie grâce à **dma-buf** (un descripteur de fichier qui désigne un tampon GPU) et **GBM** (allocation de tampons).

## Les entrées
Clavier, souris, écran tactile passent par `/dev/input/event*` (**evdev**). Chaque événement est une petite structure : type, code, valeur. **libinput** les interprète (accélération du pointeur, gestes, détection du tactile). Seul le compositeur les lit, puis les distribue à la bonne fenêtre.
```python
import struct, glob
FORMAT = "llHHi"                        # secondes, µs, type, code, valeur (64 bits)
TAILLE = struct.calcsize(FORMAT)
# (lire /dev/input/event* demande des droits : groupe « input » ou root)
for dev in sorted(glob.glob("/dev/input/event*"))[:3]:
    print(dev, open(f"/sys/class/input/{dev.split('/')[-1]}/device/name").read().strip())
```

## À retenir
Écran = tampon de pixels relu en boucle. Le noyau (DRM/KMS) relie un tampon à une sortie ; un seul processus, le compositeur, en a le contrôle. Tout le reste (fenêtres, widgets) est construit **au-dessus**, par les programmes.

## Exercices
1. Calcule la taille mémoire d'une image 3840×2160 en XRGB8888.
2. Affiche les résolutions de ton écran depuis `/sys/class/drm`.
3. Explique pourquoi on utilise deux tampons plutôt qu'un.
