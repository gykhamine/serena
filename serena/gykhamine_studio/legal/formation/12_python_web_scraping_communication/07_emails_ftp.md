```text
========================================================================================
  BIBLE EMAILS & FTP — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [smtp] = envoi email | [imap] = lecture email | [pop3] = réception email
            [mime] = construction message | [ftp] = FTP/FTPS | [sftp] = SFTP (SSH)
            [att] = pièce jointe | [hdr] = en-têtes | [sec] = sécurité/TLS
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [smtp]  smtplib — envoi d'emails                                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Envoyer des emails via SMTP (Simple Mail Transfer Protocol).
  POURQUOI     : Notifications, alertes, rapports automatisés, confirmations.
  CONTEXTE     : stdlib Python — smtplib + email.mime pour construire les messages.

  ── CONNEXION AU SERVEUR SMTP ────────────────────────────────────────────────────
    import smtplib

    # SMTP simple (port 25 ou 587)
    smtp = smtplib.SMTP("smtp.example.com")             Connexion non chiffrée
    smtp = smtplib.SMTP("smtp.example.com", port=587)   Port explicite
    smtp = smtplib.SMTP("smtp.example.com", 587,
                        timeout=10)                     Avec timeout

    # SMTP avec STARTTLS (port 587 — upgrade vers TLS)
    smtp = smtplib.SMTP("smtp.gmail.com", 587)
    smtp.ehlo()                                         Identification auprès du serveur
    smtp.starttls()                                     Upgrade vers TLS
    smtp.ehlo()                                         Ré-identification après TLS
    smtp.login("user@gmail.com", "mot_de_passe")        Authentification

    # SMTP_SSL (port 465 — TLS dès le début)
    smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465)
    smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465,
                            timeout=10)                 Avec timeout
    smtp = smtplib.SMTP_SSL("smtp.gmail.com", 465,
                            context=ssl_context)        Avec contexte SSL personnalisé
    smtp.login("user@gmail.com", "mot_de_passe")

    # Context manager (recommandé — fermeture automatique)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login("user@gmail.com", "mot_de_passe")
        smtp.sendmail(expediteur, destinataires, message)

    with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login("user@gmail.com", "mot_de_passe")
        smtp.send_message(msg)

  ── MÉTHODES SMTP ─────────────────────────────────────────────────────────────────
    smtp.ehlo()                                    Identification ESMTP
    smtp.ehlo("mon-domaine.com")                   Avec nom de domaine
    smtp.helo()                                    Identification SMTP simple
    smtp.starttls()                                Upgrade vers TLS (après ehlo)
    smtp.starttls(context=ssl_context)             Avec contexte SSL
    smtp.login(user, password)                     Authentification
    smtp.auth("PLAIN", lambda c=None: ...)         Auth avec mécanisme custom
    smtp.sendmail(from_addr, to_addrs, msg)        Envoi brut (string)
    smtp.send_message(msg)                         Envoi d'un objet EmailMessage
    smtp.send_message(msg, from_addr=...,
                      to_addrs=[...])              Avec surcharge d'adresses
    smtp.noop()                                    Ping (maintient la connexion)
    smtp.rset()                                    Réinitialise la transaction
    smtp.quit()                                    Déconnexion propre
    smtp.close()                                   Fermeture immédiate
    smtp.set_debuglevel(1)                         Active les logs de débogage
    smtp.set_debuglevel(2)                         Logs verbeux
    smtp.esmtp_features                            Dict des extensions ESMTP supportées
    smtp.does_esmtp                                True si serveur supporte ESMTP
    smtp.sock                                      Socket sous-jacent
    smtp.timeout                                   Timeout courant

  ── ENVOI SIMPLE (texte brut) ────────────────────────────────────────────────────
    from email.mime.text import MIMEText

    msg = MIMEText("Corps du message en texte brut.", "plain", "utf-8")
    msg["Subject"] = "Objet du message"
    msg["From"]    = "expediteur@example.com"
    msg["To"]      = "destinataire@example.com"

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login("expediteur@gmail.com", "mot_de_passe_application")
        smtp.send_message(msg)

  ── ENVOI MULTIPLE ────────────────────────────────────────────────────────────────
    msg["To"] = "alice@example.com, bob@example.com"   En-tête lisible
    # sendmail accepte une liste d'adresses réelles (enveloppe SMTP)
    smtp.sendmail(
        "from@example.com",
        ["alice@example.com", "bob@example.com", "charlie@example.com"],
        msg.as_string()
    )

  ── SERVEURS SMTP COURANTS ────────────────────────────────────────────────────────
    Gmail       smtp.gmail.com      587 (STARTTLS) / 465 (SSL)
    Outlook     smtp-mail.outlook.com 587 (STARTTLS)
    Yahoo       smtp.mail.yahoo.com   587 (STARTTLS) / 465 (SSL)
    OVH         ssl0.ovh.net          587 (STARTTLS) / 465 (SSL)
    Infomaniak  mail.infomaniak.com   587 (STARTTLS) / 465 (SSL)
    Amazon SES  email-smtp.eu-west-1.amazonaws.com 587 / 465
    SendGrid    smtp.sendgrid.net     587 (STARTTLS) / 465 (SSL)
    Mailgun     smtp.mailgun.org      587 / 465
    Postfix     localhost / 127.0.0.1 25 (local)

  ── CONTEXTE SSL PERSONNALISÉ ─────────────────────────────────────────────────────
    import ssl

    context = ssl.create_default_context()         Contexte sécurisé par défaut
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = True                  Vérifie le hostname (recommandé)
    context.verify_mode = ssl.CERT_REQUIRED        Vérifie le certificat
    context.load_verify_locations("ca-bundle.crt") CA personnalisée

    # Désactiver la vérification (déconseillé, tests uniquement)
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    smtp = smtplib.SMTP_SSL("smtp.example.com", 465, context=context)

  ── SMTP LOCAL POUR TESTS ────────────────────────────────────────────────────────
    # Serveur SMTP de débogage (affiche les emails dans le terminal)
    # python -m smtpd -c DebuggingServer -n localhost:1025
    # ou (Python 3.12+) : python -m aiosmtpd -n -l localhost:1025

    smtp = smtplib.SMTP("localhost", 1025)
    smtp.sendmail(from_addr, [to_addr], msg.as_string())
    smtp.quit()

  EXEMPLES     :
    import smtplib
    from email.mime.text import MIMEText

    def envoyer_alerte(sujet, corps, destinataire,
                       expediteur="alerts@monapp.com",
                       smtp_host="smtp.gmail.com", smtp_port=465,
                       user="alerts@monapp.com", password="app_password"):
        msg = MIMEText(corps, "plain", "utf-8")
        msg["Subject"] = sujet
        msg["From"]    = expediteur
        msg["To"]      = destinataire
        with smtplib.SMTP_SSL(smtp_host, smtp_port) as smtp:
            smtp.login(user, password)
            smtp.send_message(msg)

    envoyer_alerte("Erreur critique", "Le serveur A est KO.", "admin@example.com")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mime]  email.mime — construction de messages complexes                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Construire des messages email avec HTML, pièces jointes, images inline.
  POURQUOI     : Newsletters, rapports formatés, emails avec logos, fichiers joints.
  CONTEXTE     : Modules stdlib : email.mime.*, email.message, email.utils.

  ── CLASSES MIME PRINCIPALES ─────────────────────────────────────────────────────
    from email.mime.text        import MIMEText
    from email.mime.multipart   import MIMEMultipart
    from email.mime.base        import MIMEBase
    from email.mime.image       import MIMEImage
    from email.mime.audio       import MIMEAudio
    from email.mime.application import MIMEApplication
    from email.mime.nonmultipart import MIMENonMultipart
    from email              import encoders
    from email.utils        import formataddr, parseaddr, formatdate, make_msgid
    from email.header       import Header, decode_header
    from email.message      import EmailMessage        # API moderne (Python 3.6+)

  ── EMAILMESSAGE (API MODERNE — RECOMMANDÉE) ────────────────────────────────────
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["Subject"] = "Rapport mensuel"
    msg["From"]    = "rapport@example.com"
    msg["To"]      = "alice@example.com"
    msg["Cc"]      = "bob@example.com"
    msg["Bcc"]     = "archive@example.com"
    msg["Reply-To"] = "noreply@example.com"

    # Corps texte
    msg.set_content("Version texte du message.")

    # Ajouter version HTML (alternative)
    msg.add_alternative("""
        <html><body>
          <h1>Rapport mensuel</h1>
          <p>Version <b>HTML</b> du message.</p>
        </body></html>
    """, subtype="html")

    # Ajouter une pièce jointe
    with open("rapport.pdf", "rb") as f:
        msg.add_attachment(f.read(),
            maintype="application",
            subtype="pdf",
            filename="rapport.pdf")

    # Ajouter une image
    with open("logo.png", "rb") as f:
        msg.add_attachment(f.read(),
            maintype="image",
            subtype="png",
            filename="logo.png")

  ── MIME MULTIPART (ancienne API, encore très utilisée) ──────────────────────────
    # Structure pour HTML + texte alternatif
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Objet"
    msg["From"]    = formataddr(("Expéditeur", "from@example.com"))
    msg["To"]      = "to@example.com"
    msg["Date"]    = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="example.com")

    partie_texte = MIMEText("Texte brut de secours.", "plain", "utf-8")
    partie_html  = MIMEText("<h1>Bonjour</h1>", "html", "utf-8")
    msg.attach(partie_texte)
    msg.attach(partie_html)
    # L'ordre compte : texte d'abord, HTML ensuite (le dernier est préféré)

    # Structure pour message avec pièces jointes
    msg = MIMEMultipart("mixed")
    msg.attach(MIMEText("Corps du message.", "plain", "utf-8"))

    # Structure complète : HTML + texte + pièce jointe
    msg_outer = MIMEMultipart("mixed")
    msg_alt   = MIMEMultipart("alternative")
    msg_alt.attach(MIMEText("Texte.", "plain", "utf-8"))
    msg_alt.attach(MIMEText("<b>HTML</b>", "html",  "utf-8"))
    msg_outer.attach(msg_alt)
    # Puis ajouter les pièces jointes à msg_outer

  ── EN-TÊTES UTILES ───────────────────────────────────────────────────────────────
    msg["Subject"]    = "Objet du message"
    msg["From"]       = "alice@example.com"
    msg["From"]       = formataddr(("Alice Martin", "alice@example.com"))
    msg["To"]         = "bob@example.com"
    msg["To"]         = formataddr(("Bob Dupont",  "bob@example.com"))
    msg["Cc"]         = "charlie@example.com"
    msg["Bcc"]        = "bcc@example.com"            N'apparaît pas dans le message
    msg["Reply-To"]   = "noreply@example.com"
    msg["Date"]       = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="example.com")
    msg["X-Mailer"]   = "MonApplication v1.0"
    msg["X-Priority"] = "1"                          Haute priorité
    msg["Importance"] = "high"                        Haute importance
    msg["List-Unsubscribe"] = "<mailto:unsub@example.com>"
    msg["MIME-Version"] = "1.0"

    # En-tête Subject encodé (caractères non-ASCII)
    from email.header import Header
    msg["Subject"] = Header("Objet avec accents : éàü", "utf-8")

    # Adresses formatées
    from email.utils import formataddr, parseaddr
    formataddr(("Alice Martin", "alice@example.com"))  → "Alice Martin <alice@example.com>"
    parseaddr("Alice Martin <alice@example.com>")      → ("Alice Martin", "alice@example.com")

  ── PIÈCES JOINTES ────────────────────────────────────────────────────────────────
    # Depuis un fichier (API ancienne)
    import os
    from email import encoders

    def joindre_fichier(msg, chemin, nom_affiche=None):
        """Attache un fichier quelconque au message MIME."""
        nom = nom_affiche or os.path.basename(chemin)
        with open(chemin, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", "attachment", filename=nom)
        msg.attach(part)

    # Types MIME spécifiques
    # PDF
    with open("doc.pdf", "rb") as f:
        part = MIMEApplication(f.read(), _subtype="pdf")
    part.add_header("Content-Disposition", "attachment", filename="doc.pdf")
    msg.attach(part)

    # Image en pièce jointe
    with open("photo.png", "rb") as f:
        part = MIMEImage(f.read(), _subtype="png")
    part.add_header("Content-Disposition", "attachment", filename="photo.png")
    msg.attach(part)

    # Image inline (référencée en HTML via cid:)
    with open("logo.png", "rb") as f:
        part = MIMEImage(f.read(), _subtype="png")
    part.add_header("Content-ID", "<logo>")
    part.add_header("Content-Disposition", "inline", filename="logo.png")
    msg_related = MIMEMultipart("related")
    msg_related.attach(partie_html)    # HTML contenant <img src="cid:logo">
    msg_related.attach(part)

    # Depuis bytes en mémoire
    pdf_bytes = generer_pdf()
    part = MIMEApplication(pdf_bytes, _subtype="pdf")
    part.add_header("Content-Disposition", "attachment",
                    filename="rapport.pdf")
    msg.attach(part)

  ── EMAIL HTML AVEC IMAGE INLINE (template complet) ──────────────────────────────
    def creer_email_html(sujet, html, texte_fallback,
                         expediteur, destinataires,
                         images_inline=None,
                         pièces_jointes=None):
        """
        images_inline  : dict {cid: chemin_fichier} ex: {"logo": "logo.png"}
        pièces_jointes : liste de chemins
        """
        msg_outer = MIMEMultipart("mixed")
        msg_outer["Subject"] = Header(sujet, "utf-8")
        msg_outer["From"]    = expediteur
        msg_outer["To"]      = ", ".join(destinataires)
        msg_outer["Date"]    = formatdate(localtime=True)
        msg_outer["Message-ID"] = make_msgid()

        msg_alt = MIMEMultipart("alternative")
        msg_alt.attach(MIMEText(texte_fallback, "plain", "utf-8"))

        if images_inline:
            msg_related = MIMEMultipart("related")
            msg_related.attach(MIMEText(html, "html", "utf-8"))
            for cid, chemin in images_inline.items():
                with open(chemin, "rb") as f:
                    img = MIMEImage(f.read())
                img.add_header("Content-ID", f"<{cid}>")
                img.add_header("Content-Disposition", "inline")
                msg_related.attach(img)
            msg_alt.attach(msg_related)
        else:
            msg_alt.attach(MIMEText(html, "html", "utf-8"))

        msg_outer.attach(msg_alt)

        if pièces_jointes:
            for chemin in pièces_jointes:
                joindre_fichier(msg_outer, chemin)

        return msg_outer

  EXEMPLES     :
    from email.message import EmailMessage
    import smtplib

    msg = EmailMessage()
    msg["Subject"] = "Rapport PDF automatique"
    msg["From"]    = "robot@monapp.com"
    msg["To"]      = "patron@example.com"
    msg.set_content("Veuillez trouver ci-joint le rapport du mois.")
    with open("rapport.pdf", "rb") as f:
        msg.add_attachment(f.read(), maintype="application",
                           subtype="pdf", filename="rapport.pdf")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login("robot@gmail.com", "app_password")
        smtp.send_message(msg)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [imap]  imaplib — lecture et gestion d'emails                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lire, chercher et gérer des emails sur un serveur IMAP.
  POURQUOI     : Traitement automatique des emails entrants, archivage, monitoring.
  CONTEXTE     : stdlib Python — imaplib + email pour décoder les messages.

  ── CONNEXION ─────────────────────────────────────────────────────────────────────
    import imaplib

    imap = imaplib.IMAP4("imap.example.com")           Port 143 (non chiffré)
    imap = imaplib.IMAP4("imap.example.com", port=143)
    imap = imaplib.IMAP4_SSL("imap.gmail.com")         Port 993 (SSL)
    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993,
                             ssl_context=context)       Avec contexte SSL
    imap.login("user@gmail.com", "mot_de_passe")        Authentification
    imap.logout()                                       Déconnexion

    # Context manager manuel (imaplib n'a pas de __enter__/__exit__)
    try:
        imap = imaplib.IMAP4_SSL("imap.gmail.com")
        imap.login("user@gmail.com", "password")
        # ... opérations ...
    finally:
        imap.logout()

  ── SERVEURS IMAP COURANTS ────────────────────────────────────────────────────────
    Gmail       imap.gmail.com      993 (SSL)
    Outlook     outlook.office365.com 993 (SSL)
    Yahoo       imap.mail.yahoo.com  993 (SSL)
    OVH         ssl0.ovh.net         993 (SSL)
    Infomaniak  mail.infomaniak.com  993 (SSL)

  ── SÉLECTION DU DOSSIER ─────────────────────────────────────────────────────────
    status, data = imap.select("INBOX")            Boîte de réception (lecture/écriture)
    status, data = imap.select("INBOX",
                               readonly=True)      Lecture seule
    status, data = imap.select("[Gmail]/Sent Mail") Envoyés Gmail
    status, data = imap.select("[Gmail]/Spam")      Spam Gmail
    status, data = imap.select("[Gmail]/Trash")     Corbeille Gmail
    status, data = imap.select("INBOX.Archives")    Sous-dossier
    status, data = imap.examine("INBOX")           Sélection lecture seule (alias)

    nb_messages = int(data[0])                     Nombre de messages dans le dossier

    # Lister les dossiers disponibles
    status, dossiers = imap.list()
    for d in dossiers:
        print(d.decode())

    # Créer / renommer / supprimer un dossier
    imap.create("MonDossier")
    imap.rename("MonDossier", "NouveauNom")
    imap.delete("MonDossier")
    imap.subscribe("MonDossier")                   S'abonner à un dossier
    imap.unsubscribe("MonDossier")

  ── RECHERCHE DE MESSAGES ─────────────────────────────────────────────────────────
    # Retourne une liste d'IDs (bytes) de messages correspondants
    status, ids = imap.search(None, "ALL")               Tous les messages
    status, ids = imap.search(None, "UNSEEN")            Non lus
    status, ids = imap.search(None, "SEEN")              Lus
    status, ids = imap.search(None, "FLAGGED")           Marqués (étoile)
    status, ids = imap.search(None, "DELETED")           Marqués supprimés
    status, ids = imap.search(None, "ANSWERED")          Répondus
    status, ids = imap.search(None, "DRAFT")             Brouillons
    status, ids = imap.search(None, "NEW")               Nouveaux (RECENT et UNSEEN)
    status, ids = imap.search(None, "RECENT")            Arrivés depuis dernier SELECT
    status, ids = imap.search(None, "NOT SEEN")          Non lus (alias)
    status, ids = imap.search(None, "SUBJECT sujet")     Par objet
    status, ids = imap.search(None, "FROM alice@x.com")  Par expéditeur
    status, ids = imap.search(None, "TO bob@x.com")      Par destinataire
    status, ids = imap.search(None, "CC user@x.com")     Par CC
    status, ids = imap.search(None, "BCC user@x.com")    Par BCC
    status, ids = imap.search(None, "TEXT bonjour")      Corps contient "bonjour"
    status, ids = imap.search(None, "BODY contenu")      Corps exact
    status, ids = imap.search(None, "HEADER X-Spam-Flag YES")  En-tête custom
    status, ids = imap.search(None, "SINCE 01-Mar-2024") Depuis une date
    status, ids = imap.search(None, "BEFORE 01-Apr-2024") Avant une date
    status, ids = imap.search(None, "ON 15-Mar-2024")    Le jour exact
    status, ids = imap.search(None, "SENTBEFORE 01-Apr-2024") Date d'envoi
    status, ids = imap.search(None, "SENTSINCE 01-Jan-2024")
    status, ids = imap.search(None, "LARGER 1000000")    Taille > 1 Mo
    status, ids = imap.search(None, "SMALLER 50000")     Taille < 50 Ko
    status, ids = imap.search(None, "UID 100:200")       Par plage d'UID

    # Combinaisons (AND implicite)
    status, ids = imap.search(None, "UNSEEN FROM alice@x.com")
    status, ids = imap.search(None, "SUBJECT rapport SINCE 01-Jan-2024")

    # Récupérer les IDs sous forme de liste
    id_list = ids[0].split()                           → [b"1", b"2", b"5"]

    # Recherche UID (IDs stables, ne changent pas à la reconnexion)
    status, uids = imap.uid("search", None, "UNSEEN")
    uid_list = uids[0].split()

  ── RÉCUPÉRATION DE MESSAGES ─────────────────────────────────────────────────────
    # Récupérer un message complet (RFC822)
    status, data = imap.fetch(b"1", "(RFC822)")
    raw_email = data[0][1]                             bytes du message complet

    # Récupérer seulement les en-têtes
    status, data = imap.fetch(b"1", "(BODY[HEADER])")
    raw_headers = data[0][1]

    # Récupérer seulement le corps
    status, data = imap.fetch(b"1", "(BODY[TEXT])")
    raw_body = data[0][1]

    # Récupérer plusieurs messages d'un coup
    status, data = imap.fetch("1:5", "(RFC822)")       Messages 1 à 5
    status, data = imap.fetch("1,3,5", "(RFC822)")     Messages 1, 3 et 5

    # Récupérer par UID
    status, data = imap.uid("fetch", uid, "(RFC822)")

    # Récupérer des attributs spécifiques
    status, data = imap.fetch(b"1", "(FLAGS ENVELOPE)")      Flags + enveloppe
    status, data = imap.fetch(b"1", "(BODY.PEEK[HEADER])")   En-têtes sans marquer comme lu
    status, data = imap.fetch(b"1", "(RFC822.SIZE)")          Taille du message

  ── DÉCODER UN MESSAGE ────────────────────────────────────────────────────────────
    import email
    from email.header import decode_header
    from email.utils import parseaddr

    def décoder_entête(valeur):
        """Décode un en-tête MIME encodé (ex: =?utf-8?b?...?=)."""
        parties = decode_header(valeur)
        résultat = []
        for partie, charset in parties:
            if isinstance(partie, bytes):
                résultat.append(partie.decode(charset or "utf-8", errors="replace"))
            else:
                résultat.append(partie)
        return " ".join(résultat)

    msg = email.message_from_bytes(raw_email)

    # En-têtes
    sujet    = décoder_entête(msg["Subject"] or "")
    de       = décoder_entête(msg["From"]    or "")
    à        = msg["To"]
    date     = msg["Date"]
    msg_id   = msg["Message-ID"]
    reply_to = msg["Reply-To"]
    nom_exp, adresse_exp = parseaddr(de)

    # Corps du message
    def extraire_corps(msg):
        """Extrait le texte et le HTML d'un message."""
        texte, html = "", ""
        if msg.is_multipart():
            for part in msg.walk():
                ct  = part.get_content_type()
                cd  = part.get_content_disposition()
                if cd == "attachment":
                    continue                        Ignorer les pièces jointes
                charset = part.get_content_charset() or "utf-8"
                if ct == "text/plain":
                    texte = part.get_payload(decode=True).decode(charset, errors="replace")
                elif ct == "text/html":
                    html  = part.get_payload(decode=True).decode(charset, errors="replace")
        else:
            charset = msg.get_content_charset() or "utf-8"
            payload = msg.get_payload(decode=True).decode(charset, errors="replace")
            if msg.get_content_type() == "text/html":
                html = payload
            else:
                texte = payload
        return texte, html

    # Pièces jointes
    def extraire_pièces_jointes(msg):
        """Retourne liste de (nom_fichier, bytes)."""
        pièces = []
        for part in msg.walk():
            if part.get_content_disposition() == "attachment":
                nom  = part.get_filename()
                if nom:
                    nom = décoder_entête(nom)
                données = part.get_payload(decode=True)
                pièces.append((nom, données))
        return pièces

  ── GESTION DES FLAGS ─────────────────────────────────────────────────────────────
    # Marquer comme lu
    imap.store(b"1", "+FLAGS", "\\Seen")
    imap.uid("store", uid, "+FLAGS", "\\Seen")

    # Marquer comme non lu
    imap.store(b"1", "-FLAGS", "\\Seen")

    # Marquer (étoile)
    imap.store(b"1", "+FLAGS", "\\Flagged")

    # Marquer comme supprimé (puis expunge)
    imap.store(b"1", "+FLAGS", "\\Deleted")
    imap.expunge()                                 Suppression définitive

    # Marquer plusieurs messages
    imap.store("1:5", "+FLAGS", "\\Seen")          Messages 1 à 5
    imap.store("1,3,5", "+FLAGS", "\\Seen")        Messages 1, 3, 5

    # Flags standards IMAP
    "\\Seen"       Message lu
    "\\Answered"   Message répondu
    "\\Flagged"    Message marqué (étoile)
    "\\Deleted"    Message marqué pour suppression
    "\\Draft"      Brouillon
    "\\Recent"     Récent (arrivé depuis dernier SELECT)

  ── DÉPLACEMENT ET COPIE ──────────────────────────────────────────────────────────
    # Copier vers un autre dossier
    imap.copy(b"1", "Archives")
    imap.uid("copy", uid, "Archives")

    # Déplacer (copier + supprimer)
    imap.copy(b"1", "Archives")
    imap.store(b"1", "+FLAGS", "\\Deleted")
    imap.expunge()

    # Ajouter un message dans un dossier
    import time
    imap.append("INBOX", None, imaplib.Time2Internaldate(time.time()),
                raw_email)

  EXEMPLES (lecture complète) :
    import imaplib, email
    from email.header import decode_header

    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    imap.login("user@gmail.com", "app_password")
    imap.select("INBOX")

    _, ids = imap.search(None, "UNSEEN")
    for num in ids[0].split():
        _, data = imap.fetch(num, "(RFC822)")
        msg = email.message_from_bytes(data[0][1])
        print("De    :", msg["From"])
        print("Objet :", décoder_entête(msg["Subject"] or ""))
        texte, _ = extraire_corps(msg)
        print("Corps :", texte[:200])
        imap.store(num, "+FLAGS", "\\Seen")

    imap.logout()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pop3]  poplib — réception POP3                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Télécharger les emails via POP3 (plus simple qu'IMAP, sans synchro).
  POURQUOI     : Lecture one-shot de boîte mail, sans gestion de dossiers.
  CONTEXTE     : stdlib Python — poplib. Préférer IMAP pour les usages modernes.

  ── CONNEXION ─────────────────────────────────────────────────────────────────────
    import poplib

    pop = poplib.POP3("pop.example.com")               Port 110
    pop = poplib.POP3_SSL("pop.gmail.com")             Port 995 (SSL)
    pop = poplib.POP3_SSL("pop.gmail.com", 995)
    pop.user("user@gmail.com")                         Nom d'utilisateur
    pop.pass_("mot_de_passe")                          Mot de passe
    pop.apop("user", "secret")                         Auth APOP (digest)
    pop.quit()                                         Déconnexion

  ── OPÉRATIONS ────────────────────────────────────────────────────────────────────
    pop.stat()                                    → (nb_msgs, taille_octets)
    pop.list()                                    → (response, [b"1 1234",...], octets)
    pop.list(which=1)                             → infos du message 1
    pop.retr(1)                                   → (response, [lignes_bytes], octets)
    pop.top(1, 10)                                → (response, [en-têtes + 10 lignes])
    pop.dele(1)                                   Marque le message 1 pour suppression
    pop.rset()                                    Annule les suppressions en attente
    pop.noop()                                    Ping
    pop.uidl()                                    → [(num, uid_unique), ...]
    pop.uidl(1)                                   UID du message 1
    pop.capa()                                    Capacités du serveur

  EXEMPLES     :
    pop = poplib.POP3_SSL("pop.gmail.com")
    pop.user("user@gmail.com")
    pop.pass_("app_password")
    nb, taille = pop.stat()
    for i in range(1, nb + 1):
        _, lignes, _ = pop.retr(i)
        raw = b"\n".join(lignes)
        msg = email.message_from_bytes(raw)
        print(msg["Subject"])
    pop.quit()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ftp]  ftplib — transfert de fichiers FTP et FTPS                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Transférer des fichiers via FTP (File Transfer Protocol).
  POURQUOI     : Déploiement, échange de fichiers, archivage automatisé.
  CONTEXTE     : stdlib Python — ftplib. FTP_TLS pour FTPS (TLS explicite ou implicite).

  ── CONNEXION FTP ─────────────────────────────────────────────────────────────────
    from ftplib import FTP, FTP_TLS

    ftp = FTP()                                        Crée sans connexion
    ftp = FTP("ftp.example.com")                       Connexion anonyme
    ftp = FTP("ftp.example.com", user="alice",
              passwd="secret")                         Connexion authentifiée
    ftp = FTP("ftp.example.com", user="alice",
              passwd="secret", timeout=30)             Avec timeout
    ftp.connect("ftp.example.com", port=21)           Connexion manuelle
    ftp.connect("ftp.example.com", 21, timeout=10)    Avec timeout
    ftp.login()                                        Connexion anonyme
    ftp.login("alice", "secret")                       Authentification
    ftp.login("alice", "secret", acct="compte")        Avec compte optionnel
    ftp.quit()                                         Déconnexion propre (QUIT)
    ftp.close()                                        Fermeture forcée

    # Context manager (Python 3.2+)
    with FTP("ftp.example.com") as ftp:
        ftp.login("alice", "secret")
        ftp.retrlines("LIST")

  ── CONNEXION FTPS (FTP sécurisé) ────────────────────────────────────────────────
    # FTPS explicite (port 21, STARTTLS via AUTH TLS)
    ftps = FTP_TLS("ftp.example.com")
    ftps.login("alice", "secret")
    ftps.prot_p()                                      Active le chiffrement des données
    ftps.prot_c()                                      Désactive le chiffrement des données
    ftps.auth()                                        Authentification TLS explicite

    # FTPS implicite (port 990, TLS dès le début)
    import ssl
    context = ssl.create_default_context()
    ftps = FTP_TLS(context=context)
    ftps.connect("ftp.example.com", 990)
    ftps.login("alice", "secret")
    ftps.prot_p()

    with FTP_TLS("ftp.example.com") as ftps:
        ftps.login("alice", "secret")
        ftps.prot_p()
        ftps.retrlines("LIST")

  ── NAVIGATION ────────────────────────────────────────────────────────────────────
    ftp.pwd()                                      Répertoire courant
    ftp.cwd("/dossier/sous-dossier")               Changer de répertoire
    ftp.cwd("..")                                  Remonter d'un niveau
    ftp.mkd("nouveau_dossier")                     Créer un répertoire
    ftp.rmd("dossier_vide")                        Supprimer un répertoire vide
    ftp.rename("ancien", "nouveau")                Renommer fichier/dossier

  ── LISTAGE ───────────────────────────────────────────────────────────────────────
    ftp.retrlines("LIST")                          Liste détaillée (affiche sur stdout)
    ftp.retrlines("LIST", callback=print)          Liste détaillée avec callback
    ftp.retrlines("NLST")                          Noms de fichiers seulement
    ftp.retrlines("NLST", callback=ma_liste.append)

    # Récupérer la liste dans une variable
    lignes = []
    ftp.retrlines("LIST", lignes.append)

    fichiers = []
    ftp.retrlines("NLST", fichiers.append)         → ["fichier1.txt", "fichier2.pdf"]

    # Listage structuré (Python 3.3+)
    ftp.mlsd()                                     → itérateur de (nom, faits)
    ftp.mlsd("/dossier")                           Liste d'un dossier spécifique
    ftp.mlsd(facts=["size", "modify", "type"])     Attributs spécifiques demandés
    for nom, faits in ftp.mlsd():
        print(nom, faits.get("size"), faits.get("type"))
    # faits possibles : "size", "modify", "create", "type", "unique",
    #                   "perm", "lang", "media-type", "charset"

    ftp.size("fichier.txt")                        Taille d'un fichier en octets
    ftp.sendcmd("MDTM fichier.txt")                Date de modification (string YYYYMMDDHHMMSS)

  ── TÉLÉCHARGEMENT (RETR) ────────────────────────────────────────────────────────
    # Fichier binaire
    with open("local.bin", "wb") as f:
        ftp.retrbinary("RETR distant.bin", f.write)

    # Avec taille de bloc
    with open("local.zip", "wb") as f:
        ftp.retrbinary("RETR distant.zip", f.write, blocksize=65536)

    # Fichier texte ligne par ligne
    lignes = []
    ftp.retrlines("RETR fichier.txt", lignes.append)
    texte = "\n".join(lignes)

    # Télécharger dans un BytesIO
    import io
    buf = io.BytesIO()
    ftp.retrbinary("RETR rapport.pdf", buf.write)
    buf.seek(0)
    données = buf.read()

    # Télécharger avec barre de progression
    import tqdm
    taille = ftp.size("gros_fichier.zip")
    barre = tqdm.tqdm(total=taille, unit="o", unit_scale=True)
    with open("gros_fichier.zip", "wb") as f:
        def callback(data):
            f.write(data)
            barre.update(len(data))
        ftp.retrbinary("RETR gros_fichier.zip", callback, blocksize=65536)
    barre.close()

  ── ENVOI (STOR) ──────────────────────────────────────────────────────────────────
    # Fichier binaire
    with open("local.pdf", "rb") as f:
        ftp.storbinary("STOR distant.pdf", f)

    # Avec taille de bloc
    with open("local.zip", "rb") as f:
        ftp.storbinary("STOR distant.zip", f, blocksize=65536)

    # Fichier texte ligne par ligne
    with open("local.txt", "r") as f:
        ftp.storlines("STOR distant.txt", f)

    # Depuis un BytesIO (bytes en mémoire)
    import io
    buf = io.BytesIO(données)
    ftp.storbinary("STOR rapport.pdf", buf)

    # Ajouter à la fin d'un fichier existant (APPE)
    with open("append.txt", "rb") as f:
        ftp.storbinary("APPE distant.log", f)

  ── SUPPRESSION ET COMMANDES BRUTES ──────────────────────────────────────────────
    ftp.delete("fichier.txt")                      Supprimer un fichier
    ftp.sendcmd("SITE CHMOD 755 script.sh")        Commande SITE (droits UNIX)
    ftp.sendcmd("NOOP")                            Ping
    ftp.sendcmd("SYST")                            Système du serveur
    ftp.sendcmd("FEAT")                            Fonctionnalités supportées
    ftp.voidcmd("NOOP")                            Comme sendcmd mais ignore la réponse
    ftp.transfercmd("RETR fichier")                Lance un transfert (socket brute)

  ── MODE ACTIF VS PASSIF ─────────────────────────────────────────────────────────
    ftp.set_pasv(True)                             Mode passif (défaut, recommandé)
    ftp.set_pasv(False)                            Mode actif

  ── ATTRIBUTS ET ÉTAT ─────────────────────────────────────────────────────────────
    ftp.host                                       Hôte FTP
    ftp.port                                       Port
    ftp.welcome                                    Message de bienvenue du serveur
    ftp.lastresp                                   Dernière réponse du serveur
    ftp.sock                                       Socket de contrôle
    ftp.set_debuglevel(0)                          Pas de debug (défaut)
    ftp.set_debuglevel(1)                          Debug léger
    ftp.set_debuglevel(2)                          Debug verbeux (affiche les commandes)

  EXEMPLES     :
    from ftplib import FTP_TLS

    def synchroniser_dossier(hôte, user, passwd, dossier_local, dossier_distant):
        """Uploade tous les fichiers d'un dossier local vers le serveur FTP."""
        import os
        with FTP_TLS(hôte) as ftp:
            ftp.login(user, passwd)
            ftp.prot_p()
            try:
                ftp.cwd(dossier_distant)
            except:
                ftp.mkd(dossier_distant)
                ftp.cwd(dossier_distant)
            for fichier in os.listdir(dossier_local):
                chemin = os.path.join(dossier_local, fichier)
                if os.path.isfile(chemin):
                    with open(chemin, "rb") as f:
                        ftp.storbinary(f"STOR {fichier}", f)
                    print(f"✓ {fichier}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sftp]  paramiko — SFTP (SSH File Transfer Protocol)                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Transférer des fichiers de façon sécurisée via SSH.
  POURQUOI     : SFTP est le standard moderne, chiffré, sur le port 22.
                 FTP est en clair — toujours préférer SFTP quand disponible.
  CONTEXTE     : pip install paramiko

  ── INSTALLATION ET IMPORT ────────────────────────────────────────────────────────
    # pip install paramiko
    import paramiko

  ── CONNEXION SSH + SFTP ─────────────────────────────────────────────────────────
    # Connexion par mot de passe
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())    Accepte les nouvelles clés
    ssh.set_missing_host_key_policy(paramiko.RejectPolicy())     Rejette les inconnues (sûr)
    ssh.set_missing_host_key_policy(paramiko.WarningPolicy())    Avertit
    ssh.connect("sftp.example.com", port=22,
                username="alice", password="secret")
    sftp = ssh.open_sftp()
    sftp.close()
    ssh.close()

    # Connexion par clé SSH
    ssh.connect("sftp.example.com",
                username="alice",
                key_filename="/home/alice/.ssh/id_rsa")
    ssh.connect("sftp.example.com",
                username="alice",
                key_filename="/home/alice/.ssh/id_rsa",
                passphrase="passphrase_clé")

    # Charger une clé depuis un objet
    clé = paramiko.RSAKey.from_private_key_file("/home/alice/.ssh/id_rsa")
    ssh.connect("sftp.example.com", username="alice", pkey=clé)
    clé = paramiko.Ed25519Key.from_private_key_file("id_ed25519")
    clé = paramiko.ECDSAKey.from_private_key_file("id_ecdsa")

    # Context manager SSH
    with paramiko.SSHClient() as ssh:
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect("sftp.example.com", username="alice", password="secret")
        with ssh.open_sftp() as sftp:
            sftp.get("distant.txt", "local.txt")

    # SFTP direct sans SSHClient (Transport)
    transport = paramiko.Transport(("sftp.example.com", 22))
    transport.connect(username="alice", password="secret")
    sftp = paramiko.SFTPClient.from_transport(transport)
    sftp.close()
    transport.close()

  ── FICHIERS CONNUS (known_hosts) ─────────────────────────────────────────────────
    ssh.load_system_host_keys()                    Charge ~/.ssh/known_hosts
    ssh.load_host_keys("/home/alice/.ssh/known_hosts")  Fichier spécifique
    ssh.get_host_keys()                            Retourne le HostKeys

  ── NAVIGATION SFTP ───────────────────────────────────────────────────────────────
    sftp.getcwd()                                  Répertoire courant (peut être None)
    sftp.chdir("/home/alice")                      Changer de répertoire
    sftp.chdir(None)                               Réinitialise au répertoire par défaut
    sftp.listdir("/home/alice")                    → ["file1", "dir1", ...]
    sftp.listdir()                                 Répertoire courant
    sftp.listdir_attr("/home/alice")               → [SFTPAttributes, ...]
    sftp.mkdir("/home/alice/nouveau")              Créer un répertoire
    sftp.mkdir("/home/alice/nouveau", mode=0o755)  Avec permissions
    sftp.rmdir("/home/alice/vide")                 Supprimer répertoire vide
    sftp.rename("ancien", "nouveau")               Renommer / déplacer
    sftp.posix_rename("ancien", "nouveau")         Renommage atomique POSIX
    sftp.remove("fichier.txt")                     Supprimer un fichier
    sftp.unlink("fichier.txt")                     Alias de remove
    sftp.symlink("cible", "lien")                  Créer un lien symbolique
    sftp.readlink("lien")                          Lire la cible du lien

  ── ATTRIBUTS DE FICHIERS ─────────────────────────────────────────────────────────
    attr = sftp.stat("fichier.txt")                Attributs (comme os.stat)
    attr = sftp.lstat("lien")                      Attributs sans suivre les liens
    attr.st_size                                   Taille en octets
    attr.st_mtime                                  Date de modification (timestamp)
    attr.st_atime                                  Date d'accès
    attr.st_mode                                   Permissions (mode octal)
    attr.st_uid                                    UID propriétaire
    attr.st_gid                                    GID propriétaire
    sftp.chmod("fichier.sh", 0o755)               Changer les permissions
    sftp.chown("fichier.txt", uid=1000, gid=1000)  Changer propriétaire
    sftp.utime("fichier.txt", (atime, mtime))      Modifier les timestamps

  ── TÉLÉCHARGEMENT (GET) ─────────────────────────────────────────────────────────
    sftp.get("distant.txt", "local.txt")           Télécharger un fichier
    sftp.get("/data/rapport.pdf", "/tmp/rapport.pdf")

    # Avec callback de progression
    def progression(transféré, total):
        print(f"{transféré}/{total} octets ({100*transféré//total}%)")

    sftp.get("gros_fichier.zip", "local.zip", callback=progression)

    # Lire sans télécharger (objet fichier distant)
    with sftp.open("données.csv", "r") as f:
        contenu = f.read()
        lignes  = f.readlines()

    with sftp.open("image.png", "rb") as f:
        données = f.read()

  ── ENVOI (PUT) ───────────────────────────────────────────────────────────────────
    sftp.put("local.txt", "distant.txt")           Envoyer un fichier
    sftp.put("/tmp/rapport.pdf", "/data/rapport.pdf")

    # Avec callback de progression
    sftp.put("gros.zip", "/uploads/gros.zip", callback=progression)

    # confirm=False : ne vérifie pas la taille après envoi (plus rapide)
    sftp.put("fichier.bin", "distant.bin", confirm=False)

    # Écrire sans fichier local (depuis bytes/mémoire)
    with sftp.open("/data/sortie.txt", "w") as f:
        f.write("Contenu généré en mémoire\n")

    with sftp.open("/data/sortie.bin", "wb") as f:
        f.write(données_bytes)

  ── OPÉRATIONS RÉCURSIVES ─────────────────────────────────────────────────────────
    import os, stat

    def upload_dossier(sftp, local, distant):
        """Upload récursif d'un dossier local vers SFTP."""
        try:
            sftp.mkdir(distant)
        except IOError:
            pass                                   Dossier existe déjà
        for item in os.listdir(local):
            chemin_local   = os.path.join(local, item)
            chemin_distant = distant + "/" + item
            if os.path.isfile(chemin_local):
                sftp.put(chemin_local, chemin_distant)
            elif os.path.isdir(chemin_local):
                upload_dossier(sftp, chemin_local, chemin_distant)

    def download_dossier(sftp, distant, local):
        """Download récursif d'un dossier distant vers local."""
        os.makedirs(local, exist_ok=True)
        for attr in sftp.listdir_attr(distant):
            chemin_distant = distant + "/" + attr.filename
            chemin_local   = os.path.join(local, attr.filename)
            if stat.S_ISDIR(attr.st_mode):
                download_dossier(sftp, chemin_distant, chemin_local)
            else:
                sftp.get(chemin_distant, chemin_local)

  EXEMPLES     :
    import paramiko

    with paramiko.SSHClient() as ssh:
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect("sftp.example.com", username="deploy",
                    key_filename="/home/ci/.ssh/id_rsa")
        with ssh.open_sftp() as sftp:
            # Déployer les fichiers
            upload_dossier(sftp, "./dist", "/var/www/html")
            print("Déploiement terminé.")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  Bibliothèques tierces et patterns avancés                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Alternatives modernes et recettes complètes pour la production.
  POURQUOI     : smtplib + imaplib sont bas niveau — des libs simplifient le code.

  ── YAGMAIL (Gmail simplifié) ────────────────────────────────────────────────────
    # pip install yagmail
    import yagmail

    yag = yagmail.SMTP("user@gmail.com", "app_password")
    yag = yagmail.SMTP("user@gmail.com")               Mot de passe depuis keyring
    yag.send("dest@example.com", "Objet", "Corps")     Envoi simple
    yag.send("dest@example.com", "Objet",
             ["Corps HTML <b>formaté</b>",
              "/chemin/fichier.pdf"])                  HTML + pièce jointe
    yag.send(to=["a@x.com", "b@x.com"],
             subject="Objet",
             contents=["Corps", "./rapport.pdf"])
    yag.close()

  ── PYTHON-DECOUPLE + DOTENV (variables d'environnement) ─────────────────────────
    # Bonnes pratiques : ne jamais hardcoder les credentials
    # pip install python-dotenv
    from dotenv import load_dotenv
    import os

    load_dotenv()                                  Charge .env
    SMTP_HOST  = os.getenv("SMTP_HOST",  "smtp.gmail.com")
    SMTP_PORT  = int(os.getenv("SMTP_PORT", "465"))
    SMTP_USER  = os.getenv("SMTP_USER")
    SMTP_PASS  = os.getenv("SMTP_PASS")            Mot de passe d'application
    IMAP_HOST  = os.getenv("IMAP_HOST",  "imap.gmail.com")
    FTP_HOST   = os.getenv("FTP_HOST")
    FTP_USER   = os.getenv("FTP_USER")
    FTP_PASS   = os.getenv("FTP_PASS")

  ── ENVOI AVEC RETRY ──────────────────────────────────────────────────────────────
    import time, smtplib

    def envoyer_avec_retry(msg, max_tentatives=3, délai=5):
        for tentative in range(max_tentatives):
            try:
                with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT) as smtp:
                    smtp.login(SMTP_USER, SMTP_PASS)
                    smtp.send_message(msg)
                return True
            except smtplib.SMTPException as e:
                print(f"Tentative {tentative+1}/{max_tentatives} : {e}")
                if tentative < max_tentatives - 1:
                    time.sleep(délai)
        return False

  ── IMAP IDLE (surveillance en temps réel) ────────────────────────────────────────
    # pip install imapclient  (plus simple qu'imaplib pour IDLE)
    from imapclient import IMAPClient

    with IMAPClient("imap.gmail.com", ssl=True) as client:
        client.login("user@gmail.com", "app_password")
        client.select_folder("INBOX")

        # Récupérer les non-lus
        msgs = client.search("UNSEEN")
        for uid, data in client.fetch(msgs, ["RFC822"]).items():
            msg = email.message_from_bytes(data[b"RFC822"])
            print(msg["Subject"])

        # IDLE : attente de nouveaux messages
        client.idle()
        responses = client.idle_check(timeout=30)   Attend 30 sec max
        client.idle_done()
        if responses:
            print("Nouveau(x) message(s) !")

  ── FTP AVEC REPRISE (REST) ──────────────────────────────────────────────────────
    def télécharger_avec_reprise(ftp, fichier_distant, fichier_local):
        """Reprend un téléchargement interrompu."""
        import os
        taille_locale = os.path.getsize(fichier_local) if os.path.exists(fichier_local) else 0
        if taille_locale > 0:
            ftp.sendcmd(f"REST {taille_locale}")       Reprendre à l'offset
        with open(fichier_local, "ab") as f:
            ftp.retrbinary(f"RETR {fichier_distant}", f.write, rest=taille_locale)

  ── SFTP POOL DE CONNEXIONS ───────────────────────────────────────────────────────
    # Pour des uploads massifs, réutiliser la connexion SSH
    import threading

    _local = threading.local()

    def get_sftp(hôte, user, clé):
        if not hasattr(_local, "sftp") or _local.sftp is None:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(hôte, username=user, key_filename=clé)
            _local.ssh  = ssh
            _local.sftp = ssh.open_sftp()
        return _local.sftp

  ── IMPORTS COMPLETS ─────────────────────────────────────────────────────────────
    # SMTP / MIME
    import smtplib
    from email.message  import EmailMessage
    from email.mime.text        import MIMEText
    from email.mime.multipart   import MIMEMultipart
    from email.mime.base        import MIMEBase
    from email.mime.image       import MIMEImage
    from email.mime.application import MIMEApplication
    from email          import encoders
    from email.utils    import formataddr, parseaddr, formatdate, make_msgid
    from email.header   import Header, decode_header
    import ssl

    # IMAP
    import imaplib
    import email

    # POP3
    import poplib

    # FTP
    from ftplib import FTP, FTP_TLS

    # SFTP
    import paramiko                                # pip install paramiko

    # Optionnel
    import yagmail                                 # pip install yagmail
    from imapclient import IMAPClient             # pip install imapclient
    from dotenv import load_dotenv                # pip install python-dotenv

========================================================================================
  FIN DU DOCUMENT
========================================================================================
  Modules couverts : smtplib, email.mime.*, email.message (EmailMessage), imaplib,
                     poplib, ftplib (FTP + FTP_TLS), paramiko (SSH/SFTP),
                     yagmail, imapclient
  Sections : SMTP (connexion STARTTLS/SSL, sendmail, send_message, serveurs courants,
             contexte SSL, serveur de test local), MIME (EmailMessage moderne,
             MIMEMultipart, en-têtes, pièces jointes binaires/images, inline, template
             HTML complet), IMAP (connexion, sélection dossier, recherche avec tous
             les critères, récupération, décodage headers/corps/pièces jointes, flags,
             déplacement/copie), POP3, FTP (connexion, navigation, listage mlsd,
             RETR/STOR avec blocksize et progression, FTPS explicite/implicite),
             SFTP/paramiko (SSHClient, clés RSA/Ed25519, open_sftp, get/put/callback,
             upload/download récursif, opérations fichiers), patterns avancés
             (yagmail, retry, IMAP IDLE, FTP REST reprise, pool SFTP).
  Mars 2026
========================================================================================
```
