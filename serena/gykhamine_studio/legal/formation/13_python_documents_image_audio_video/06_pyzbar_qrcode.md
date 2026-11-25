```text
========================================================================================
  BIBLE PYZBAR & QRCODE (LECTURE) — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [pz] = pyzbar | [dec] = decoded object | [cv] = opencv | [pil] = Pillow
            [qr] = qrcode reader | [cam] = caméra temps réel
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pz]  Installation et import  —  pyzbar                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Décoder des codes-barres et QR codes depuis des images.
  POURQUOI     : Lire EAN, QR, Code128, DataMatrix, PDF417 et bien d'autres.
  INSTALL      : pip install pyzbar
                 Linux  : sudo apt install libzbar0
                 macOS  : brew install zbar
                 Windows: inclus dans le wheel pyzbar (libzbar-64.dll)

  ── IMPORTS ──────────────────────────────────────────────────────────────────────
    from pyzbar.pyzbar import decode, ZBarSymbol
    from pyzbar.pyzbar import decode as decode_barcode
    from pyzbar import pyzbar

  ── FORMATS DÉCODABLES ───────────────────────────────────────────────────────────
    ZBarSymbol.QRCODE                            QR Code
    ZBarSymbol.EAN13                             EAN-13
    ZBarSymbol.EAN8                              EAN-8
    ZBarSymbol.UPCA                              UPC-A
    ZBarSymbol.UPCE                              UPC-E
    ZBarSymbol.CODE128                           Code 128
    ZBarSymbol.CODE39                            Code 39
    ZBarSymbol.CODE93                            Code 93
    ZBarSymbol.CODABAR                           Codabar
    ZBarSymbol.DATABAR                           GS1 DataBar
    ZBarSymbol.DATABAR_EXP                       GS1 DataBar Expanded
    ZBarSymbol.I25                               Interleaved 2 of 5
    ZBarSymbol.PDF417                            PDF417
    ZBarSymbol.SQCODE                            SQ Code
    ZBarSymbol.NONE                              Inconnu


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pz]  Décoder une image  —  decode()                                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonction principale de pyzbar pour décoder des codes depuis une image.
  POURQUOI     : Extraire les données d'un code-barres ou QR code en une ligne.
  CONTEXTE     : Fichier image, frame vidéo, capture webcam.

  ── SIGNATURE ────────────────────────────────────────────────────────────────────
    decode(image, symbols=None)
    # image   : PIL.Image, numpy.ndarray (OpenCV), ou objet avec pixels
    # symbols : liste de ZBarSymbol à chercher (None = tous)
    # Retourne : liste de Decoded namedtuples

  ── DEPUIS PIL / PILLOW ───────────────────────────────────────────────────────────
    from PIL import Image
    from pyzbar.pyzbar import decode

    img = Image.open("code.png")
    resultats = decode(img)

    img = Image.open("code.jpg").convert("RGB")   Forcer RGB si RGBA
    resultats = decode(img)

  ── DEPUIS OPENCV (numpy array) ──────────────────────────────────────────────────
    import cv2
    from pyzbar.pyzbar import decode

    img = cv2.imread("code.png")
    resultats = decode(img)                       Accepte BGR directement

    # Depuis une frame webcam
    cap = cv2.VideoCapture(0)
    ret, frame = cap.read()
    resultats = decode(frame)

  ── DEPUIS BYTES EN MÉMOIRE ──────────────────────────────────────────────────────
    from PIL import Image
    import io
    buf = io.BytesIO(image_bytes)
    img = Image.open(buf)
    resultats = decode(img)

  ── FILTRER PAR TYPE DE CODE ─────────────────────────────────────────────────────
    from pyzbar.pyzbar import decode, ZBarSymbol

    # Seulement les QR codes
    resultats = decode(img, symbols=[ZBarSymbol.QRCODE])

    # Seulement EAN13 et EAN8
    resultats = decode(img, symbols=[ZBarSymbol.EAN13, ZBarSymbol.EAN8])

    # Seulement Code128
    resultats = decode(img, symbols=[ZBarSymbol.CODE128])

  EXEMPLES     :
    from PIL import Image
    from pyzbar.pyzbar import decode

    img = Image.open("codes.png")
    for code in decode(img):
        print(f"Type    : {code.type}")
        print(f"Données : {code.data.decode('utf-8')}")
        print(f"Rect    : {code.rect}")
        print()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [dec]  Objet Decoded  —  attributs du résultat                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Structure retournée par decode() pour chaque code trouvé.
  POURQUOI     : Accéder aux données, type, position et orientation du code.

  ── NAMEDTUPLE Decoded ────────────────────────────────────────────────────────────
    code = decode(img)[0]                        Premier code trouvé

    code.data                                    Données brutes (bytes)
    code.data.decode("utf-8")                    Données en string UTF-8
    code.data.decode("utf-8", errors="replace")  Avec gestion d'erreur
    code.type                                    Type : "QRCODE", "EAN13", "CODE128"…
    code.rect                                    Rectangle englobant (Rect namedtuple)
    code.rect.left                               X du coin gauche
    code.rect.top                                Y du coin supérieur
    code.rect.width                              Largeur en pixels
    code.rect.height                             Hauteur en pixels
    code.polygon                                 Liste de Point namedtuples (coins exacts)
    code.polygon[0].x                            X du premier coin
    code.polygon[0].y                            Y du premier coin
    code.orientation                             Orientation (ZBarOrientation)
    code.quality                                 Score de qualité de décodage (int)

  ── ORIENTATIONS ─────────────────────────────────────────────────────────────────
    from pyzbar.pyzbar import ZBarOrientation
    ZBarOrientation.UNKNOWN                      Orientation inconnue
    ZBarOrientation.UP                           Normal (haut)
    ZBarOrientation.RIGHT                        Tourné 90° droite
    ZBarOrientation.DOWN                         À l'envers (180°)
    ZBarOrientation.LEFT                         Tourné 90° gauche

  ── DÉCODER LES DONNÉES ──────────────────────────────────────────────────────────
    # Texte simple
    texte = code.data.decode("utf-8")

    # Si l'encodage est inconnu
    try:
        texte = code.data.decode("utf-8")
    except UnicodeDecodeError:
        texte = code.data.decode("latin-1")

    # Données binaires brutes
    raw = code.data                              # bytes

  EXEMPLES     :
    from PIL import Image
    from pyzbar.pyzbar import decode

    img = Image.open("multi_codes.png")
    codes = decode(img)

    print(f"{len(codes)} code(s) trouvé(s)")
    for i, code in enumerate(codes):
        print(f"\n[{i}] {code.type}")
        print(f"  Données  : {code.data.decode('utf-8')}")
        print(f"  Position : x={code.rect.left}, y={code.rect.top}, "
              f"w={code.rect.width}, h={code.rect.height}")
        print(f"  Qualité  : {code.quality}")
        print(f"  Polygon  : {[(p.x, p.y) for p in code.polygon]}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cv]  Lecture en temps réel  —  webcam + OpenCV                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Décoder des codes-barres et QR codes en temps réel depuis une caméra.
  POURQUOI     : Scanner à la volée, applications de caisse, contrôle d'accès.
  CONTEXTE     : OpenCV + pyzbar, traitement frame par frame.

  ── SCANNER WEBCAM BASIQUE ───────────────────────────────────────────────────────
    import cv2
    from pyzbar.pyzbar import decode

    cap = cv2.VideoCapture(0)                    Webcam par défaut

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        codes = decode(frame)
        for code in codes:
            print(f"{code.type}: {code.data.decode('utf-8')}")

        cv2.imshow("Scanner", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

  ── SCANNER AVEC VISUALISATION ───────────────────────────────────────────────────
    import cv2
    from pyzbar.pyzbar import decode

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        codes = decode(frame)
        for code in codes:
            # Dessiner le polygone autour du code
            pts = [(p.x, p.y) for p in code.polygon]
            if len(pts) == 4:
                import numpy as np
                pts_arr = np.array(pts, dtype=np.int32)
                cv2.polylines(frame, [pts_arr], True, (0, 255, 0), 3)

            # Dessiner le rectangle englobant
            r = code.rect
            cv2.rectangle(frame,
                (r.left, r.top),
                (r.left + r.width, r.top + r.height),
                (0, 255, 0), 2)

            # Afficher le texte
            texte = code.data.decode("utf-8", errors="replace")
            cv2.putText(frame,
                f"{code.type}: {texte[:30]}",
                (r.left, r.top - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (0, 255, 0), 2, cv2.LINE_AA)

        cv2.imshow("Scanner QR/Barcode", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

  ── SCANNER AVEC DÉDUPLICATION (évite les doublons) ─────────────────────────────
    import cv2
    from pyzbar.pyzbar import decode

    cap = cv2.VideoCapture(0)
    deja_vus = set()

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        for code in decode(frame):
            contenu = code.data.decode("utf-8", errors="replace")
            cle = (code.type, contenu)
            if cle not in deja_vus:
                deja_vus.add(cle)
                print(f"✅ [{code.type}] {contenu}")

        cv2.imshow("Scanner", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"\n{len(deja_vus)} code(s) unique(s) scannés")

  ── SCANNER DEPUIS UN FICHIER VIDÉO ─────────────────────────────────────────────
    import cv2
    from pyzbar.pyzbar import decode

    cap = cv2.VideoCapture("video.mp4")
    resultats = []

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        for code in decode(frame):
            contenu = code.data.decode("utf-8", errors="replace")
            pos_ms  = cap.get(cv2.CAP_PROP_POS_MSEC)
            resultats.append({
                "type":    code.type,
                "data":    contenu,
                "temps_s": pos_ms / 1000,
            })

    cap.release()
    # Dédupliquer
    uniques = {r["data"]: r for r in resultats}.values()
    for r in uniques:
        print(f"t={r['temps_s']:.1f}s [{r['type']}] {r['data']}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pz]  Améliorer la détection  —  prétraitement d'image                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Prétraiter l'image pour améliorer le taux de détection.
  POURQUOI     : Images floues, peu contrastées, en biais ou avec du bruit.
  CONTEXTE     : Photos de smartphone, scans de mauvaise qualité.

  ── TECHNIQUES DE PRÉTRAITEMENT ─────────────────────────────────────────────────
    import cv2, numpy as np
    from pyzbar.pyzbar import decode
    from PIL import Image

    def pretraiter_et_decoder(img_cv):
        """Tente plusieurs prétraitements pour maximiser la détection."""
        tentatives = []

        # 1. Image originale
        tentatives.append(img_cv)

        # 2. Niveaux de gris
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        tentatives.append(gray)

        # 3. Amélioration du contraste (CLAHE)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        tentatives.append(clahe.apply(gray))

        # 4. Flou + seuillage Otsu
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, thresh = cv2.threshold(blur, 0, 255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        tentatives.append(thresh)

        # 5. Seuillage adaptatif
        adapt = cv2.adaptiveThreshold(gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2)
        tentatives.append(adapt)

        # 6. Zoom x2
        h, w = img_cv.shape[:2]
        grand = cv2.resize(img_cv, (w*2, h*2),
            interpolation=cv2.INTER_CUBIC)
        tentatives.append(grand)

        # Tenter chaque prétraitement
        for img in tentatives:
            if len(img.shape) == 2:
                pil = Image.fromarray(img)
            else:
                pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            codes = decode(pil)
            if codes:
                return codes

        return []

  ── ROTATION POUR CODES EN BIAIS ─────────────────────────────────────────────────
    def decoder_avec_rotations(img_cv):
        """Essaie 4 rotations pour les codes mal orientés."""
        from PIL import Image
        import cv2
        from pyzbar.pyzbar import decode

        for angle in [0, 90, 180, 270]:
            img_rot = img_cv if angle == 0 else \
                cv2.rotate(img_cv, {
                    90:  cv2.ROTATE_90_CLOCKWISE,
                    180: cv2.ROTATE_180,
                    270: cv2.ROTATE_90_COUNTERCLOCKWISE
                }[angle])
            pil = Image.fromarray(cv2.cvtColor(img_rot, cv2.COLOR_BGR2RGB))
            codes = decode(pil)
            if codes:
                return codes, angle
        return [], None


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pil]  Lecture depuis PIL  —  patterns courants                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Décoder des codes depuis des images Pillow.
  POURQUOI     : Pipeline sans OpenCV, traitement de fichiers en lot.

  ── DEPUIS UN FICHIER ────────────────────────────────────────────────────────────
    from PIL import Image
    from pyzbar.pyzbar import decode

    def lire_codes(chemin_image):
        img = Image.open(chemin_image)
        # Convertir en RGB si nécessaire (RGBA, P, L…)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        return [(c.type, c.data.decode("utf-8", errors="replace"))
                for c in decode(img)]

    # Usage
    codes = lire_codes("etiquette.png")
    for type_, data in codes:
        print(f"[{type_}] {data}")

  ── TRAITEMENT EN LOT ────────────────────────────────────────────────────────────
    from pathlib import Path
    from PIL import Image
    from pyzbar.pyzbar import decode
    import json

    def scanner_dossier(dossier, extensions=("*.png","*.jpg","*.jpeg")):
        resultats = {}
        for ext in extensions:
            for fichier in Path(dossier).glob(ext):
                img = Image.open(fichier)
                codes = decode(img)
                if codes:
                    resultats[fichier.name] = [
                        {"type": c.type,
                         "data": c.data.decode("utf-8", errors="replace"),
                         "qualite": c.quality}
                        for c in codes
                    ]
        return resultats

    resultats = scanner_dossier("./images")
    print(json.dumps(resultats, indent=2, ensure_ascii=False))

  ── RECADRER AUTOUR DU CODE ──────────────────────────────────────────────────────
    def extraire_region_code(img_pil):
        """Extrait et retourne les sous-images de chaque code trouvé."""
        codes = decode(img_pil)
        regions = []
        for code in codes:
            r = code.rect
            padding = 10
            region = img_pil.crop((
                max(0, r.left - padding),
                max(0, r.top  - padding),
                min(img_pil.width,  r.left + r.width  + padding),
                min(img_pil.height, r.top  + r.height + padding),
            ))
            regions.append((code, region))
        return regions


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [qr]  Lire des QR codes avec qrcode  —  qrtools / opencv-contrib                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Alternatives à pyzbar pour lire des QR codes.
  POURQUOI     : Certains environnements n'ont pas libzbar disponible.

  ── OPENCV QRCodeDetector ────────────────────────────────────────────────────────
    import cv2

    detecteur = cv2.QRCodeDetector()

    # Depuis un fichier
    img = cv2.imread("qr.png")
    data, pts, qr_code = detecteur.detectAndDecode(img)
    if data:
        print(f"QR décodé : {data}")
        print(f"Coins     : {pts}")     # array 4 points

    # Détecter sans décoder
    found, pts = detecteur.detect(img)

    # Décoder seulement (si déjà détecté)
    data, _ = detecteur.decode(img, pts)

    # Détecter et décoder plusieurs QR (OpenCV 4.x)
    detecteur_multi = cv2.QRCodeDetectorAruco()
    data_list, pts_list, _ = detecteur_multi.detectAndDecodeMulti(img)
    for d in data_list:
        if d:
            print(f"QR : {d}")

  ── WECHAT QRCODE DETECTOR (plus robuste) ────────────────────────────────────────
    # pip install opencv-contrib-python
    import cv2

    try:
        wechat = cv2.wechat_qrcode_WeChatQRCode()
        img = cv2.imread("qr.png")
        textes, pts = wechat.detectAndDecode(img)
        for t in textes:
            print(f"QR : {t}")
    except AttributeError:
        print("WeChatQRCode non disponible (opencv-contrib requis)")

  ── QREADER (bibliothèque moderne) ───────────────────────────────────────────────
    # pip install qreader
    from qreader import QReader
    import cv2

    reader = QReader()
    img = cv2.cvtColor(cv2.imread("qr.png"), cv2.COLOR_BGR2RGB)
    textes = reader.detect_and_decode(image=img)
    for t in textes:
        if t:
            print(f"QR : {t}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pz]  Recettes avancées  —  patterns complets                                    │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── SCANNER API (FastAPI) ────────────────────────────────────────────────────────
    from fastapi import FastAPI, UploadFile, File
    from pyzbar.pyzbar import decode
    from PIL import Image
    import io

    app = FastAPI()

    @app.post("/scan")
    async def scanner_code(fichier: UploadFile = File(...)):
        contenu = await fichier.read()
        img = Image.open(io.BytesIO(contenu))
        codes = decode(img)
        if not codes:
            return {"success": False, "codes": []}
        return {
            "success": True,
            "codes": [
                {"type": c.type,
                 "data": c.data.decode("utf-8", errors="replace"),
                 "rect": {"x": c.rect.left, "y": c.rect.top,
                          "w": c.rect.width, "h": c.rect.height},
                 "qualite": c.quality}
                for c in codes
            ]
        }

  ── SCANNER + ANNOTER UNE IMAGE ──────────────────────────────────────────────────
    import cv2, numpy as np
    from pyzbar.pyzbar import decode
    from PIL import Image

    def annoter_codes(chemin_in, chemin_out):
        img = cv2.imread(chemin_in)
        codes = decode(img)

        couleurs = {
            "QRCODE":  (0, 200, 0),
            "EAN13":   (255, 100, 0),
            "EAN8":    (255, 150, 0),
            "CODE128": (0, 100, 255),
            "CODE39":  (200, 0, 200),
        }

        for code in codes:
            couleur = couleurs.get(code.type, (128, 128, 128))
            texte   = code.data.decode("utf-8", errors="replace")
            r       = code.rect

            # Dessiner le rectangle
            cv2.rectangle(img,
                (r.left, r.top),
                (r.left + r.width, r.top + r.height),
                couleur, 2)

            # Fond pour le texte
            label = f"{code.type}: {texte[:25]}"
            (tw, th), _ = cv2.getTextSize(label,
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
            cv2.rectangle(img,
                (r.left, r.top - th - 10),
                (r.left + tw + 4, r.top),
                couleur, -1)
            cv2.putText(img, label,
                (r.left + 2, r.top - 4),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (255, 255, 255), 1, cv2.LINE_AA)

        cv2.imwrite(chemin_out, img)
        print(f"{len(codes)} code(s) annotés → {chemin_out}")
        return [(c.type, c.data.decode("utf-8","replace")) for c in codes]

    codes = annoter_codes("entree.png", "annote.png")

  ── PIPELINE COMPLET : SCAN + GÉNÉRATION QR ──────────────────────────────────────
    from pyzbar.pyzbar import decode
    from PIL import Image
    import qrcode, io

    def transformer_qr(img_source, transformation_fn):
        """Lit un QR, transforme son contenu, génère un nouveau QR."""
        codes = decode(Image.open(img_source))
        if not codes:
            raise ValueError("Aucun QR code trouvé")

        contenu = codes[0].data.decode("utf-8")
        nouveau_contenu = transformation_fn(contenu)

        qr = qrcode.QRCode(box_size=10, border=4)
        qr.add_data(nouveau_contenu)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white")

    # Exemple : ajouter un paramètre UTM à une URL
    img = transformer_qr("qr_original.png",
        lambda url: url + "?utm_source=print&utm_medium=qr")
    img.save("qr_utm.png")

  ── VÉRIFIER UN QR CODE GÉNÉRÉ ────────────────────────────────────────────────────
    import qrcode, io
    from PIL import Image
    from pyzbar.pyzbar import decode

    def generer_et_verifier(contenu):
        # Générer
        qr = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10, border=4)
        qr.add_data(contenu)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")

        # Vérifier en relisant
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        codes = decode(Image.open(buf))

        if not codes:
            raise ValueError("QR généré illisible !")
        lu = codes[0].data.decode("utf-8")
        assert lu == contenu, f"Mismatch : '{lu}' != '{contenu}'"
        print(f"✅ QR vérifié : {contenu[:50]}")
        return img

    generer_et_verifier("https://example.com/produit/ABC-123")


========================================================================================
  RÉCAPITULATIF PYZBAR & LECTURE QR
========================================================================================

  TÂCHE                              MÉTHODE
  ─────────────────────────────────────────────────────────────────────────────────
  Décoder depuis PIL                 decode(Image.open("f.png"))
  Décoder depuis OpenCV              decode(cv2.imread("f.png"))
  Filtrer par type                   decode(img, symbols=[ZBarSymbol.QRCODE])
  Lire les données                   code.data.decode("utf-8")
  Type du code                       code.type  → "QRCODE", "EAN13"…
  Position (rectangle)               code.rect  → .left, .top, .width, .height
  Coins précis                       code.polygon → liste de Point(.x, .y)
  Qualité du scan                    code.quality  (int, plus élevé = meilleur)
  Orientation                        code.orientation
  Webcam temps réel                  cv2.VideoCapture(0) + decode(frame) en boucle
  Multi-codes                        decode() retourne tous les codes de l'image
  Améliorer détection                CLAHE + threshold Otsu + zoom x2
  QR avec OpenCV (sans libzbar)      cv2.QRCodeDetector().detectAndDecode(img)
  QR multiple OpenCV                 cv2.QRCodeDetectorAruco().detectAndDecodeMulti()
  Vérifier un QR généré              générer → BytesIO → decode() → assert

  ── COMPARATIF PYZBAR vs cv2.QRCodeDetector ──────────────────────────────────────
  CRITÈRE                    PYZBAR              cv2.QRCodeDetector
  ─────────────────────────────────────────────────────────────────────────────────
  Formats supportés          Nombreux (15+)      QR code uniquement
  Dépendance système         libzbar (externe)   Inclus dans OpenCV
  Facilité d'install         Moyenne             Simple (pip install opencv-python)
  Robustesse                 Très bonne          Bonne (WeChatQR = excellente)
  Codes multiples            ✅ Natif            ✅ DetectorAruco
  Codes 1D (EAN, Code128…)   ✅ Oui              ❌ Non
  Position / polygon         ✅ Précis            ✅ Oui
  Qualité de décodage        ✅ code.quality      ❌ Non disponible
  Utilisation recommandée    Codes 1D + QR       QR uniquement, sans libzbar

  ── DÉPENDANCES ──────────────────────────────────────────────────────────────────
  pyzbar          pip install pyzbar
  libzbar         Linux: apt install libzbar0 | macOS: brew install zbar
  Pillow          pip install Pillow  (pour Image.open)
  OpenCV          pip install opencv-python  (pour VideoCapture + prétraitement)
  qrcode          pip install qrcode[pil]  (pour générer et vérifier)

========================================================================================
```
