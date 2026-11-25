```text
========================================================================================
  BIBLE socket & websockets — RÉFÉRENCE EXHAUSTIVE DES FONCTIONS
  LÉGENDE : [s] = socket | [ws] = websockets | [srv] = serveur | [cli] = client
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  IMPORTS ET PRÉSENTATION
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : socket est le module bas niveau de la bibliothèque standard Python.
                 Il expose directement l'API BSD sockets (TCP, UDP, Unix...).
                 websockets est une bibliothèque tierce (pip install websockets)
                 qui implémente le protocole WebSocket (RFC 6455) en async/await.
  POURQUOI     : socket → contrôle total, protocoles personnalisés, faible latence.
                 websockets → communication bidirectionnelle full-duplex sur HTTP.
  CONTEXTE     : socket → serveurs TCP/UDP, outils réseau, clients légers.
                 websockets → chat temps réel, flux de données, jeux en ligne.

  IMPORTS :
    import socket                                Module socket (bibliothèque standard)
    import socketserver                          Serveurs génériques (stdlib)
    import ssl                                   Enveloppe TLS sur socket
    import asyncio                               Boucle d'événements async
    import websockets                            pip install websockets
    from websockets.server import serve          Serveur WebSocket
    from websockets.client import connect        Client WebSocket
    from websockets.exceptions import ...        Exceptions WebSocket

  DIFFÉRENCES CLÉS socket vs websockets :
    socket                                       → Synchrone (bloquant par défaut)
    websockets                                   → Asynchrone (asyncio)
    socket TCP                                   → Flux d'octets bruts
    websockets                                   → Messages texte ou binaires cadrés
    socket.recv(4096)                            → bytes (découpage arbitraire)
    await ws.recv()                              → str ou bytes (message complet)
    Protocole socket                             → Défini par l'utilisateur
    Protocole websockets                         → RFC 6455 (handshake HTTP, frames)
    socket TLS                                   → ssl.wrap_socket() ou ssl.SSLContext
    websockets WSS                               → ssl=ssl_context dans serve/connect

  STACK RÉSEAU :
    # WebSocket est construit AU-DESSUS de TCP
    Application  →  WebSocket (websockets)  →  TCP (socket)  →  IP  →  Ethernet
    # socket expose TCP/UDP directement
    Application  →  TCP/UDP (socket)  →  IP  →  Ethernet

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Création et configuration
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Création d'un objet socket avec famille d'adresses et type.
  POURQUOI     : Choisir entre IPv4/IPv6, TCP/UDP, Unix domain sockets.
  CONTEXTE     : Point d'entrée obligatoire de toute communication réseau bas niveau.

  FAMILLES D'ADRESSES (address_family) :
    socket.AF_INET                               IPv4 (le plus courant)
    socket.AF_INET6                              IPv6
    socket.AF_UNIX                               Unix Domain Socket (même machine)
    socket.AF_BLUETOOTH                          Bluetooth (Linux)
    socket.AF_PACKET                             Paquets bruts niveau liaison (Linux)

  TYPES DE SOCKET (socket_type) :
    socket.SOCK_STREAM                           TCP — flux fiable, ordonné
    socket.SOCK_DGRAM                            UDP — datagrammes, sans connexion
    socket.SOCK_RAW                              Paquets bruts (root requis)
    socket.SOCK_SEQPACKET                        Séquences avec frontières (SCTP)

  CRÉATION :
    socket.socket()                              TCP/IPv4 par défaut
    socket.socket(AF, type)                      Exemple ci-dessous
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)    TCP IPv4
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)     UDP IPv4
    s = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)   TCP IPv6
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)    Unix socket

  GESTIONNAIRE DE CONTEXTE (recommandé) :
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect(("example.com", 80))
        s.sendall(b"GET / HTTP/1.0\r\n\r\n")
    # Socket fermé automatiquement

  OPTIONS DE SOCKET :
    s.setsockopt(level, optname, value)          Définir une option
    s.getsockopt(level, optname)                 Lire une option
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)   Réutiliser l'adresse
    s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)   Keep-alive TCP
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   Désactiver Nagle
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)  Buffer envoi
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 65536)  Buffer réception

  TIMEOUTS :
    s.settimeout(None)                           Mode bloquant (défaut)
    s.settimeout(0)                              Mode non-bloquant (lève BlockingIOError)
    s.settimeout(5.0)                            Timeout 5 secondes (lève socket.timeout)
    s.setblocking(False)                         Équivalent à settimeout(0)
    s.setblocking(True)                          Équivalent à settimeout(None)
    s.gettimeout()                               → float ou None

  EXEMPLES     :
    # Socket TCP réutilisable
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.settimeout(10.0)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Côté serveur TCP
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Séquence bind → listen → accept pour accepter des connexions.
  POURQUOI     : Créer un serveur qui attend et traite les connexions entrantes.
  CONTEXTE     : Serveurs HTTP custom, serveurs de jeux, protocoles propriétaires.

  SÉQUENCE SERVEUR :
    s.bind((host, port))                         Associer l'adresse locale
    s.bind(("", 8080))                           Toutes les interfaces, port 8080
    s.bind(("127.0.0.1", 8080))                  Localhost uniquement
    s.bind(("0.0.0.0", 8080))                    Toutes interfaces IPv4
    s.bind(("::", 8080))                         Toutes interfaces IPv6
    s.listen()                                   Activer écoute (backlog par défaut)
    s.listen(5)                                  File d'attente max 5 connexions
    conn, addr = s.accept()                      Bloquer jusqu'à connexion entrante
    # conn = nouveau socket pour ce client
    # addr = (ip, port) du client

  GESTION DES CLIENTS :
    data = conn.recv(1024)                       Lire jusqu'à 1024 octets
    conn.sendall(b"Hello")                       Envoyer tous les octets
    conn.close()                                 Fermer connexion client

  SERVEUR MULTI-CLIENTS (threads) :
    import threading
    def handle_client(conn, addr):
        with conn:
            while True:
                data = conn.recv(1024)
                if not data:
                    break
                conn.sendall(data)              # Echo serveur

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("", 8080))
        s.listen()
        while True:
            conn, addr = s.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr))
            t.daemon = True
            t.start()

  INFORMATIONS D'ADRESSE :
    s.getsockname()                              → ("0.0.0.0", 8080) adresse locale
    conn.getpeername()                           → ("192.168.1.5", 54321) client
    conn.fileno()                                → descripteur de fichier (int)

  EXEMPLES     :
    # Port déjà utilisé → errno 98 (EADDRINUSE) → SO_REUSEADDR
    # accept() non-bloquant avec select
    import select
    readable, _, _ = select.select([s], [], [], 1.0)  # timeout 1s
    if readable:
        conn, addr = s.accept()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Côté client TCP
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Connexion à un serveur distant via connect().
  POURQUOI     : Envoyer des requêtes, communiquer avec un service réseau.
  CONTEXTE     : Clients HTTP custom, connexions à des APIs bas niveau, tests réseau.

  SÉQUENCE CLIENT :
    s.connect((host, port))                      Connexion bloquante
    s.connect(("example.com", 80))               Par nom de domaine
    s.connect(("93.184.216.34", 80))             Par IP
    s.connect_ex((host, port))                   → 0 si succès, errno sinon (non-bloquant)
    s.connect_ex(("127.0.0.1", 8080))            → 0 si succès
    s.connect_ex(("127.0.0.1", 9999))            → 111 (ECONNREFUSED) si refus

  ENVOI DE DONNÉES :
    s.send(data)                                 → nb_octets envoyés (peut être < len)
    s.sendall(data)                              Envoie tout (boucle en interne) — préférer
    s.sendto(data, (host, port))                 UDP — envoie à une adresse
    s.sendmsg([data])                            Envoi vectorisé (Linux)

  RÉCEPTION DE DONNÉES :
    data = s.recv(bufsize)                       → bytes, max bufsize octets
    data = s.recv(4096)                          Bloc typique
    data, addr = s.recvfrom(bufsize)             UDP — retourne aussi l'adresse source
    # Si recv() retourne b"" → connexion fermée par l'autre côté
    # recv() peut retourner moins que bufsize même si plus de données disponibles

  RECEVOIR EXACTEMENT N OCTETS :
    def recv_exactly(s, n):
        buf = b""
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("Connexion fermée prématurément")
            buf += chunk
        return buf

  FERMETURE :
    s.shutdown(socket.SHUT_WR)                   Fermer côté envoi (FIN)
    s.shutdown(socket.SHUT_RD)                   Fermer côté réception
    s.shutdown(socket.SHUT_RDWR)                 Fermer les deux côtés
    s.close()                                    Libérer le descripteur

  EXEMPLES     :
    # Client HTTP minimal
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect(("example.com", 80))
        s.sendall(b"GET / HTTP/1.0\r\nHost: example.com\r\n\r\n")
        resp = b""
        while chunk := s.recv(4096):
            resp += chunk
        print(resp.decode())

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  UDP — Datagrammes
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : UDP sans connexion : plus rapide, mais sans garantie de livraison.
  POURQUOI     : Streaming vidéo, DNS, jeux temps réel, broadcasts.
  CONTEXTE     : Protocoles tolérant la perte de paquets, latence critique.

  SERVEUR UDP :
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("", 9999))
    while True:
        data, addr = s.recvfrom(1024)            # addr = (ip, port) expéditeur
        print(f"Reçu de {addr}: {data}")
        s.sendto(b"ACK", addr)                   # Répondre

  CLIENT UDP :
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.sendto(b"Hello", ("127.0.0.1", 9999))
    data, addr = s.recvfrom(1024)
    s.close()

  BROADCAST UDP :
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.sendto(b"Broadcast", ("255.255.255.255", 9999))

  MULTICAST UDP :
    # Rejoindre un groupe multicast
    import struct
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
        struct.pack("4sL", socket.inet_aton("224.0.0.1"), socket.INADDR_ANY))
    s.bind(("", 5007))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Multiplexage — select, poll, epoll
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Surveiller plusieurs sockets sans threads.
  POURQUOI     : Serveurs single-thread haute performance.
  CONTEXTE     : Serveurs avec de nombreux clients simultanés.

  SELECT (portable, mais limité à ~1024 fd) :
    import select
    readable, writable, errors = select.select(
        [s1, s2],          # Surveiller pour lecture
        [s1],              # Surveiller pour écriture
        [s1, s2],          # Surveiller pour erreurs
        timeout            # None = bloquant, 0 = non-bloquant, float = timeout
    )
    for sock in readable:
        if sock is server_socket:
            conn, addr = sock.accept()
        else:
            data = sock.recv(1024)

  SELECTORS (API haut niveau, recommandée) :
    import selectors
    sel = selectors.DefaultSelector()            # epoll sur Linux, kqueue sur macOS
    sel.register(sock, selectors.EVENT_READ, data=callback)
    sel.register(sock, selectors.EVENT_WRITE, data=callback)
    sel.register(sock, selectors.EVENT_READ | selectors.EVENT_WRITE, data=...)
    events = sel.select(timeout=1.0)             # → liste de (key, events)
    for key, mask in events:
        callback = key.data
        callback(key.fileobj, mask)
    sel.unregister(sock)
    sel.close()

  EPOLL (Linux uniquement, très haute performance) :
    ep = select.epoll()
    ep.register(s.fileno(), select.EPOLLIN)
    events = ep.poll(timeout=1.0)               # → [(fd, event), ...]
    ep.unregister(s.fileno())
    ep.close()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  TLS/SSL — Chiffrement
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Envelopper un socket dans TLS pour chiffrement et authentification.
  POURQUOI     : Communications sécurisées (HTTPS, SMTPS, toute communication sensible).
  CONTEXTE     : Tout service exposé sur Internet ou transportant des données sensibles.

  CONTEXTE SSL :
    import ssl
    ctx = ssl.create_default_context()                          Client — vérifie serveur
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)  Serveur
    ctx.load_cert_chain("cert.pem", "key.pem")                 Certificat serveur
    ctx.load_verify_locations("ca.pem")                        CA personnalisée
    ctx.check_hostname = False                                  Désactiver (déconseillé)
    ctx.verify_mode = ssl.CERT_NONE                             Sans vérif. (déconseillé)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2               Forcer TLS 1.2+

  CLIENT TLS :
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with ctx.wrap_socket(s, server_hostname="example.com") as tls:
            tls.connect(("example.com", 443))
            tls.sendall(b"GET / HTTP/1.0\r\nHost: example.com\r\n\r\n")
            print(tls.read(4096))
    tls.getpeercert()                                          Certificat du serveur
    tls.version()                                              → "TLSv1.3"
    tls.cipher()                                               → ("TLS_AES_256_GCM...", ...)

  SERVEUR TLS :
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("cert.pem", "key.pem")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 8443))
        s.listen()
        with ctx.wrap_socket(s, server_side=True) as tls_srv:
            conn, addr = tls_srv.accept()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Utilitaires DNS et adresses
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Résolution DNS, conversion d'adresses IP, informations réseau.
  POURQUOI     : Convertir noms de domaines, valider des IPs, obtenir l'IP locale.
  CONTEXTE     : Diagnostics réseau, validation d'entrées, construction de serveurs.

  RÉSOLUTION DNS :
    socket.gethostbyname(host)                   → "93.184.216.34"
    socket.gethostbyname("example.com")          → IP (une seule)
    socket.gethostbyname_ex(host)                → (name, aliases, [ips])
    socket.getaddrinfo(host, port)               → liste complète (IPv4 + IPv6)
    socket.getaddrinfo("example.com", 80)        → [(AF, type, proto, '', (ip, port)), ...]
    socket.getaddrinfo("example.com", 80,        # Forcer IPv4
        socket.AF_INET, socket.SOCK_STREAM)
    socket.gethostbyaddr(ip)                     → (hostname, aliases, [ips]) — DNS inversé
    socket.gethostbyaddr("8.8.8.8")              → ("dns.google", [...], ["8.8.8.8"])
    socket.gethostname()                         → nom de la machine locale
    socket.getfqdn()                             → nom de domaine complet

  CONVERSION D'ADRESSES :
    socket.inet_aton("192.168.1.1")              → b'\xc0\xa8\x01\x01' (4 octets)
    socket.inet_ntoa(b'\xc0\xa8\x01\x01')        → "192.168.1.1"
    socket.inet_pton(AF_INET6, "::1")            → bytes IPv6
    socket.inet_ntop(AF_INET6, bytes)            → "::1"

  PORTS ET SERVICES :
    socket.getservbyname("http")                 → 80
    socket.getservbyname("https")                → 443
    socket.getservbyname("ftp", "tcp")           → 21
    socket.getservbyport(80)                     → "http"
    socket.getservbyport(443, "tcp")             → "https"

  INFORMATIONS RÉSEAU :
    socket.if_nameindex()                        → [(1, "lo"), (2, "eth0"), ...]
    socket.if_nametoindex("eth0")                → 2
    socket.if_indextoname(2)                     → "eth0"

  EXEMPLES     :
    # Connexion robuste (IPv4 et IPv6)
    infos = socket.getaddrinfo("example.com", 443,
        type=socket.SOCK_STREAM)
    af, stype, proto, _, addr = infos[0]
    s = socket.socket(af, stype, proto)
    s.connect(addr)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Unix Domain Sockets
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Communication inter-processus via le système de fichiers.
  POURQUOI     : Plus rapide que TCP loopback, pas de surcharge réseau.
  CONTEXTE     : Communication entre services sur la même machine (Docker, DBs...).

  SERVEUR UNIX :
    import os
    SOCKET_PATH = "/tmp/my_service.sock"
    if os.path.exists(SOCKET_PATH):
        os.remove(SOCKET_PATH)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.bind(SOCKET_PATH)
        os.chmod(SOCKET_PATH, 0o600)             # Permissions
        s.listen()
        conn, _ = s.accept()
        with conn:
            data = conn.recv(1024)
            conn.sendall(data)

  CLIENT UNIX :
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.connect("/tmp/my_service.sock")
        s.sendall(b"Hello via Unix socket")
        print(s.recv(1024))

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [socket]  Exceptions
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Hiérarchie des exceptions du module socket.
  POURQUOI     : Gérer proprement les erreurs réseau.
  CONTEXTE     : Robustesse des serveurs et clients.

  HIÉRARCHIE :
    OSError                                      Base de toutes les erreurs socket
    └── socket.error                             Alias de OSError
        ├── socket.herror                        Erreur de résolution DNS (h_errno)
        ├── socket.gaierror                      Erreur getaddrinfo (EAI_*)
        └── socket.timeout                       Timeout expiré (settimeout)
        └── ConnectionError                      Base erreurs de connexion
            ├── ConnectionRefusedError           Connexion refusée (ECONNREFUSED)
            ├── ConnectionResetError             Connexion réinitialisée (ECONNRESET)
            ├── ConnectionAbortedError           Connexion abandonnée
            └── BrokenPipeError                  Écriture sur socket fermé (EPIPE)

  CODES ERRNO COURANTS :
    errno.ECONNREFUSED (111)                     Port fermé / service non démarré
    errno.ETIMEDOUT (110)                        Timeout de connexion
    errno.ECONNRESET (104)                       Client déconnecté brutalement
    errno.EADDRINUSE (98)                        Port déjà utilisé → SO_REUSEADDR
    errno.EPIPE (32)                             Écriture sur connexion fermée
    errno.ENETUNREACH (101)                      Réseau inaccessible
    errno.EHOSTUNREACH (113)                     Hôte inaccessible

  GESTION DES ERREURS :
    try:
        s.connect((host, port))
    except socket.timeout:
        print("Timeout de connexion")
    except ConnectionRefusedError:
        print("Connexion refusée")
    except socket.gaierror as e:
        print(f"Erreur DNS : {e}")
    except OSError as e:
        print(f"Erreur OS : {e.errno} — {e.strerror}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Architecture et protocole
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : WebSocket est un protocole full-duplex sur une connexion TCP unique.
  POURQUOI     : Évite le polling HTTP ; le serveur peut pousser des données au client.
  CONTEXTE     : Chat, notifications, tableaux de bord temps réel, jeux en ligne.

  HANDSHAKE HTTP → WebSocket :
    # 1. Client envoie un GET HTTP avec Upgrade: websocket
    GET /chat HTTP/1.1
    Host: server.example.com
    Upgrade: websocket
    Connection: Upgrade
    Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
    Sec-WebSocket-Version: 13

    # 2. Serveur répond 101 Switching Protocols
    HTTP/1.1 101 Switching Protocols
    Upgrade: websocket
    Connection: Upgrade
    Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=

    # 3. La connexion TCP reste ouverte : protocole WebSocket actif

  TYPES DE MESSAGES :
    str                                          Message texte (opcode 0x1)
    bytes                                        Message binaire (opcode 0x2)
    # Ping/Pong gérés automatiquement par websockets
    # Close frame géré automatiquement

  VERSIONS DE LA BIBLIOTHÈQUE :
    # websockets ≥ 10 → API legacy (serve/connect)
    # websockets ≥ 13 → API moderne (Server/ClientConnection)
    import websockets
    print(websockets.__version__)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Serveur — API moderne (≥ 13)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Créer un serveur WebSocket qui accepte plusieurs clients.
  POURQUOI     : Envoyer et recevoir des messages de façon bidirectionnelle.
  CONTEXTE     : Serveur de chat, broker de messages, API temps réel.

  SERVEUR MINIMAL :
    import asyncio
    import websockets

    async def handler(websocket):
        async for message in websocket:
            print(f"Reçu : {message}")
            await websocket.send(f"Echo : {message}")

    async def main():
        async with websockets.serve(handler, "localhost", 8765):
            await asyncio.get_event_loop().run_forever()

    asyncio.run(main())

  PARAMÈTRES DE websockets.serve() :
    websockets.serve(handler, host, port)        Serveur de base
    websockets.serve(handler, "", 8765)          Toutes les interfaces
    websockets.serve(handler, "localhost", 8765,
        ssl=ssl_context)                         WSS (WebSocket Secure)
    websockets.serve(handler, "localhost", 8765,
        ping_interval=20)                        Ping toutes les 20s (défaut : 20)
    websockets.serve(handler, "localhost", 8765,
        ping_timeout=10)                         Timeout pong (défaut : 20)
    websockets.serve(handler, "localhost", 8765,
        close_timeout=10)                        Timeout fermeture (défaut : 10)
    websockets.serve(handler, "localhost", 8765,
        max_size=2**20)                          Taille max message : 1 MiB
    websockets.serve(handler, "localhost", 8765,
        max_queue=32)                            File d'attente messages (défaut : 32)
    websockets.serve(handler, "localhost", 8765,
        compression="deflate")                  Compression per-message (défaut)
    websockets.serve(handler, "localhost", 8765,
        compression=None)                        Pas de compression

  MÉTHODES DE L'OBJET WEBSOCKET (côté serveur) :
    await websocket.send(message)                Envoyer str ou bytes
    await websocket.send([msg1, msg2])           Envoyer plusieurs fragments
    message = await websocket.recv()             Recevoir un message (str ou bytes)
    async for message in websocket:              Boucle sur tous les messages
    await websocket.close()                      Fermer proprement
    await websocket.close(code=1001, reason="Bye")  Avec code et raison
    await websocket.ping()                       Envoyer un ping (reçoit pong)
    await websocket.wait_closed()                Attendre la fermeture

  INFORMATIONS DE CONNEXION :
    websocket.id                                 UUID de la connexion
    websocket.remote_address                     → ("127.0.0.1", 54321)
    websocket.local_address                      → ("0.0.0.0", 8765)
    websocket.path                               → "/chat" (chemin URL)
    websocket.request.headers                    Headers HTTP du handshake
    websocket.response.headers                   Headers de la réponse
    websocket.state                              OPEN, CLOSING, CLOSED
    websocket.open                               → bool
    websocket.closed                             → bool
    websocket.close_code                         Code de fermeture (int)
    websocket.close_reason                       Raison de fermeture (str)

  BROADCAST (envoyer à tous les clients) :
    connected = set()

    async def handler(websocket):
        connected.add(websocket)
        try:
            async for message in websocket:
                websockets.broadcast(connected, message)
        finally:
            connected.discard(websocket)

    websockets.broadcast(connections, message)   Envoyer à un ensemble de connexions

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Client — API moderne (≥ 13)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Se connecter à un serveur WebSocket et échanger des messages.
  POURQUOI     : Consommer un flux de données en temps réel.
  CONTEXTE     : Clients de trading, dashboards, bots.

  CLIENT MINIMAL :
    import asyncio
    import websockets

    async def main():
        async with websockets.connect("ws://localhost:8765") as websocket:
            await websocket.send("Bonjour serveur")
            response = await websocket.recv()
            print(f"Réponse : {response}")

    asyncio.run(main())

  PARAMÈTRES DE websockets.connect() :
    websockets.connect("ws://host:port/path")    URI WebSocket
    websockets.connect("wss://host:port/path")   URI WebSocket sécurisé
    websockets.connect(uri, ssl=ctx)             SSL personnalisé
    websockets.connect(uri,
        additional_headers={"Authorization": "Bearer token"})  Headers custom
    websockets.connect(uri,
        open_timeout=10)                         Timeout d'ouverture (défaut : 10s)
    websockets.connect(uri,
        ping_interval=20)                        Ping périodique
    websockets.connect(uri,
        ping_timeout=20)                         Timeout pong
    websockets.connect(uri,
        close_timeout=10)                        Timeout fermeture
    websockets.connect(uri,
        max_size=2**20)                          Taille max des messages reçus
    websockets.connect(uri,
        compression=None)                        Désactiver compression

  MÉTHODES (identiques côté client) :
    await ws.send(message)                       Envoyer str ou bytes
    message = await ws.recv()                    Recevoir le prochain message
    async for message in ws:                     Recevoir en boucle jusqu'à fermeture
    await ws.close()                             Fermer la connexion
    await ws.ping()                              Tester la latence
    ws.id                                        UUID de la connexion
    ws.remote_address                            → ("93.184.216.34", 443)

  RECONNEXION AUTOMATIQUE :
    from websockets.exceptions import ConnectionClosed

    async def main():
        while True:
            try:
                async with websockets.connect("ws://localhost:8765") as ws:
                    async for message in ws:
                        process(message)
            except (ConnectionClosed, OSError) as e:
                print(f"Déconnecté : {e}, reconnexion dans 5s...")
                await asyncio.sleep(5)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Gestion des sous-protocoles et headers
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Négociation de sous-protocoles, authentification via headers.
  POURQUOI     : Sécuriser les connexions, router vers différents handlers.
  CONTEXTE     : APIs WebSocket avec authentification, version de protocole.

  SOUS-PROTOCOLES :
    # Client demande un sous-protocole
    ws = await websockets.connect(uri,
        subprotocols=["chat.v1", "chat.v2"])

    # Serveur sélectionne un sous-protocole
    async def handler(websocket):
        # websocket.subprotocol contient le sous-protocole accepté
        print(websocket.subprotocol)

    server = await websockets.serve(handler, ...,
        subprotocols=["chat.v1", "chat.v2"])

  AUTHENTIFICATION PAR HEADERS :
    # Côté client
    ws = await websockets.connect(uri,
        additional_headers={"Authorization": "Bearer mon_token"})

    # Côté serveur — vérifier dans le handler
    async def handler(websocket):
        token = websocket.request.headers.get("Authorization", "")
        if not valider_token(token):
            await websocket.close(1008, "Non autorisé")
            return
        # ... traitement normal

  HEADERS DE RÉPONSE CUSTOM :
    async def process_request(connection, request):
        if request.path == "/health":
            return connection.respond(http.HTTPStatus.OK, b"OK\n")
        # Retourner None pour continuer le handshake normal

    async with websockets.serve(handler, "localhost", 8765,
        process_request=process_request):
        ...

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Exceptions
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exceptions spécifiques au protocole WebSocket.
  POURQUOI     : Distinguer fermeture normale, erreur réseau, violation de protocole.
  CONTEXTE     : Gestion robuste des déconnexions et erreurs.

  HIÉRARCHIE :
    websockets.exceptions.WebSocketException           Base
    ├── ConnectionClosed                               Connexion fermée (normale ou non)
    │   ├── ConnectionClosedOK                         Fermeture propre (code 1000, 1001)
    │   └── ConnectionClosedError                      Fermeture anormale
    ├── InvalidURI                                     URI malformée
    ├── InvalidHandshake                               Handshake HTTP invalide
    │   ├── SecurityError                              Violation de sécurité
    │   ├── InvalidMessage                             Message invalide
    │   ├── InvalidHeader                              Header HTTP invalide
    │   ├── InvalidStatusCode                          Code HTTP inattendu
    │   └── NegotiationError                          Négociation échouée
    └── ProtocolError                                 Violation du protocole WS
        └── PayloadTooBig                              Message trop grand

  CODES DE FERMETURE RFC 6455 :
    1000  NORMAL_CLOSURE                              Fermeture normale
    1001  GOING_AWAY                                  Serveur s'arrête / navigation
    1002  PROTOCOL_ERROR                              Violation de protocole
    1003  UNSUPPORTED_DATA                            Type de données non supporté
    1005  NO_STATUS_RCVD                              Pas de code (interne)
    1006  ABNORMAL_CLOSURE                            Fermeture anormale (interne)
    1007  INVALID_FRAME_PAYLOAD_DATA                  Texte UTF-8 invalide
    1008  POLICY_VIOLATION                            Violation de règle
    1009  MESSAGE_TOO_BIG                             Message trop grand
    1010  MANDATORY_EXT                               Extension requise absente
    1011  INTERNAL_ERROR                              Erreur interne serveur
    1012  SERVICE_RESTART                             Redémarrage du service
    1013  TRY_AGAIN_LATER                             Surcharge temporaire
    1015  TLS_HANDSHAKE                               Échec TLS (interne)

  GESTION DES EXCEPTIONS :
    from websockets.exceptions import ConnectionClosed, ConnectionClosedOK

    async def handler(websocket):
        try:
            async for message in websocket:
                await websocket.send(f"Echo: {message}")
        except ConnectionClosedOK:
            pass                                     # Fermeture normale
        except ConnectionClosed as e:
            print(f"Fermeture inattendue : code={e.code}, raison={e.reason}")

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Serveur avec état partagé (chat)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Exemple complet de serveur de chat avec gestion des connexions.
  POURQUOI     : Montrer les patterns de gestion d'état dans un serveur WebSocket.
  CONTEXTE     : Base pour tout serveur WebSocket multi-clients.

  SERVEUR CHAT COMPLET :
    import asyncio
    import websockets
    from websockets.exceptions import ConnectionClosed

    clients: dict[websockets.WebSocketServerProtocol, str] = {}

    async def notify_join(name):
        if clients:
            msg = f"*** {name} a rejoint le chat ***"
            websockets.broadcast(set(clients), msg)

    async def handler(websocket):
        # Attendre le pseudo
        name = await websocket.recv()
        clients[websocket] = name
        await notify_join(name)
        try:
            async for message in websocket:
                full_msg = f"{name}: {message}"
                others = {ws for ws in clients if ws != websocket}
                websockets.broadcast(others, full_msg)
        except ConnectionClosed:
            pass
        finally:
            del clients[websocket]
            if clients:
                websockets.broadcast(set(clients),
                    f"*** {name} a quitté le chat ***")

    async def main():
        async with websockets.serve(handler, "localhost", 8765):
            print("Serveur chat démarré sur ws://localhost:8765")
            await asyncio.get_event_loop().run_forever()

    asyncio.run(main())

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  WebSocket Sécurisé (WSS / TLS)
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Chiffrer les connexions WebSocket avec TLS.
  POURQUOI     : Sécuriser les données en transit, requis en production.
  CONTEXTE     : Tout serveur WebSocket exposé sur Internet.

  SERVEUR WSS :
    import ssl
    import asyncio
    import websockets

    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain("cert.pem", "key.pem")
    ssl_context.minimum_version = ssl.TLSVersion.TLSv1_2

    async def handler(websocket):
        name = await websocket.recv()
        await websocket.send(f"Bonjour {name} sur WSS!")

    async def main():
        async with websockets.serve(handler, "0.0.0.0", 8765, ssl=ssl_context):
            await asyncio.get_event_loop().run_forever()

    asyncio.run(main())
    # Accès : wss://monserveur.com:8765

  CLIENT WSS :
    import ssl
    import asyncio
    import websockets

    ssl_ctx = ssl.create_default_context()           # Vérification CA système
    # ssl_ctx = ssl.create_default_context()
    # ssl_ctx.load_verify_locations("ca.pem")        # CA personnalisée
    # ssl_ctx.check_hostname = False                 # Désactiver (tests uniquement)
    # ssl_ctx.verify_mode = ssl.CERT_NONE            # Jamais en production

    async def main():
        async with websockets.connect("wss://example.com/ws",
                ssl=ssl_ctx) as ws:
            await ws.send("Bonjour")
            print(await ws.recv())

    asyncio.run(main())

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [websockets]  Intégration asyncio avancée
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Combiner WebSocket avec d'autres tâches asyncio.
  POURQUOI     : Le serveur WebSocket doit coexister avec d'autres coroutines.
  CONTEXTE     : Serveurs qui lisent une base de données, diffusent des events, etc.

  SERVEUR + TÂCHE PARALLÈLE :
    async def server_task():
        async with websockets.serve(handler, "localhost", 8765):
            await asyncio.Future()                   # Bloquer indéfiniment

    async def periodic_task():
        while True:
            await asyncio.sleep(5)
            print("Tick...")

    async def main():
        await asyncio.gather(server_task(), periodic_task())

    asyncio.run(main())

  TIMEOUT SUR RECV :
    try:
        message = await asyncio.wait_for(websocket.recv(), timeout=30.0)
    except asyncio.TimeoutError:
        await websocket.close(1001, "Timeout d'inactivité")

  ANNULATION PROPRE :
    async def handler(websocket):
        task = asyncio.current_task()
        try:
            async for message in websocket:
                await process(message)
        except asyncio.CancelledError:
            await websocket.close()
            raise

  ARRÊT GRACIEUX DU SERVEUR :
    server = await websockets.serve(handler, "localhost", 8765)
    # ... à l'arrêt :
    server.close()
    await server.wait_closed()

========================================================================================
  COMPARATIF socket vs websockets vs asyncio streams
========================================================================================

  CRITÈRE             socket (bas niveau)     websockets              asyncio streams
  ─────────────────────────────────────────────────────────────────────────────────────
  Protocole           TCP/UDP brut            WebSocket (RFC 6455)    TCP (haut niveau)
  Style               Synchrone               Async (asyncio)         Async (asyncio)
  Messages            Flux d'octets bruts     Texte / binaire cadrés  Flux d'octets
  Frontières msg      Non (recv peut couper)  Oui (message complet)   Non
  Ping/Pong           Manuel                  Automatique             Non
  TLS                 ssl.wrap_socket         ssl= paramètre          ssl= paramètre
  Broadcast           Manuel                  websockets.broadcast()  Manuel
  Headers HTTP        Non                     Oui (handshake)         Non
  Navigateur web      Non                     Oui (JS WebSocket API)  Non
  Performances        Très haute              Haute                   Haute
  Complexité          Haute                   Faible                  Moyenne
  Dépendances         Stdlib                  pip install websockets   Stdlib

  ── QUAND UTILISER QUOI ────────────────────────────────────────────────────────────
  socket       → Protocoles custom, haute performance, contrôle total, UDP.
  websockets   → Communication bidirectionelle avec navigateur ou clients modernes.
  asyncio      → Proxy TCP, tunnels, protocoles simples sans overhead WebSocket.

  ── PIÈGES COURANTS ───────────────────────────────────────────────────────────────
  socket.recv(4096)     → Peut retourner moins que 4096 octets, toujours boucler
  recv() → b""          → Connexion fermée par le pair, ne pas ignorer
  SO_REUSEADDR          → Toujours activer sur les serveurs TCP (évite EADDRINUSE)
  send() vs sendall()   → Préférer sendall() : send() peut envoyer partiellement
  websockets async for  → Stop à la fermeture propre, pas d'exception levée
  await ws.recv()       → Lève ConnectionClosed si la connexion se ferme
  broadcast()           → Ne pas await, c'est une fonction synchrone
  websockets.serve()    → Nécessite async with ou await server.start()
  socket non-bloquant   → connect_ex() retourne errno, pas exception
  TLS hostname check    → Ne jamais désactiver en production

========================================================================================
```
