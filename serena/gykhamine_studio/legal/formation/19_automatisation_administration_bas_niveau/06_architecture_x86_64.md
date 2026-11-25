```text
========================================================================================
  BIBLE x86-64 — RÉFÉRENCE EXHAUSTIVE DE L'ARCHITECTURE ET DES INSTRUCTIONS
  LÉGENDE : [reg] = registre | [ins] = instruction | [pfx] = préfixe | [enc] = encodage
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [reg]  Registres Généraux 64 bits  —  GPR (General Purpose Registers)            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : 16 registres entiers 64 bits. Chaque registre est accessible en 8, 16,
                 32 ou 64 bits via des noms différents. Écrire dans la partie 32 bits
                 (ex: EAX) met à zéro les 32 bits supérieurs du registre 64 bits.
  POURQUOI     : Stockage d'opérandes, adresses, valeurs intermédiaires, arguments, retours.
  CONTEXTE     : Omniprésents dans tout code x86-64.

  ── FAMILLE RAX ───────────────────────────────────────────────────────────────────
  REGISTRES :
    RAX   (64 bits)   Accumulateur. Retour de fonction (entier/pointeur). Syscall number.
    EAX   (32 bits)   Partie basse 32 bits de RAX. Zéro-étend vers RAX à l'écriture.
    AX    (16 bits)   Partie basse 16 bits de RAX. N'affecte pas les 48 bits supérieurs.
    AH    ( 8 bits)   Bits 8-15 de RAX. Héritage 8086. Attention: incompatible REX.
    AL    ( 8 bits)   Bits 0-7 de RAX. Octet le plus bas.

  ── FAMILLE RBX ───────────────────────────────────────────────────────────────────
    RBX   (64 bits)   Base. Registre préservé (callee-saved). Usage général.
    EBX   (32 bits)   Partie basse 32 bits de RBX.
    BX    (16 bits)   Partie basse 16 bits de RBX.
    BH    ( 8 bits)   Bits 8-15 de RBX.
    BL    ( 8 bits)   Bits 0-7 de RBX.

  ── FAMILLE RCX ───────────────────────────────────────────────────────────────────
    RCX   (64 bits)   Compteur. 4e argument (SysV ABI). Décalages variables (CL).
    ECX   (32 bits)   Partie basse 32 bits de RCX.
    CX    (16 bits)   Partie basse 16 bits de RCX.
    CH    ( 8 bits)   Bits 8-15 de RCX.
    CL    ( 8 bits)   Bits 0-7 de RCX. Obligatoire pour décalages >1.

  ── FAMILLE RDX ───────────────────────────────────────────────────────────────────
    RDX   (64 bits)   Données. 3e argument (SysV ABI). Extension de RAX (MUL/DIV).
    EDX   (32 bits)   Partie basse 32 bits de RDX.
    DX    (16 bits)   Partie basse 16 bits de RDX.
    DH    ( 8 bits)   Bits 8-15 de RDX.
    DL    ( 8 bits)   Bits 0-7 de RDX.

  ── FAMILLE RSI ───────────────────────────────────────────────────────────────────
    RSI   (64 bits)   Source Index. 2e argument (SysV ABI). Source des ops. chaînes.
    ESI   (32 bits)   Partie basse 32 bits de RSI.
    SI    (16 bits)   Partie basse 16 bits de RSI.
    SIL   ( 8 bits)   Bits 0-7 de RSI. Accessible uniquement avec préfixe REX.

  ── FAMILLE RDI ───────────────────────────────────────────────────────────────────
    RDI   (64 bits)   Destination Index. 1er argument (SysV ABI). Dest. ops. chaînes.
    EDI   (32 bits)   Partie basse 32 bits de RDI.
    DI    (16 bits)   Partie basse 16 bits de RDI.
    DIL   ( 8 bits)   Bits 0-7 de RDI. Accessible uniquement avec préfixe REX.

  ── FAMILLE RSP ───────────────────────────────────────────────────────────────────
    RSP   (64 bits)   Stack Pointer. Pointe vers le sommet de la pile. CRITIQUE.
    ESP   (32 bits)   Partie basse 32 bits de RSP. Éviter en 64 bits.
    SP    (16 bits)   Partie basse 16 bits de RSP.
    SPL   ( 8 bits)   Bits 0-7 de RSP. Accessible uniquement avec préfixe REX.

  ── FAMILLE RBP ───────────────────────────────────────────────────────────────────
    RBP   (64 bits)   Base Pointer. Frame pointer (convention). Callee-saved.
    EBP   (32 bits)   Partie basse 32 bits de RBP.
    BP    (16 bits)   Partie basse 16 bits de RBP.
    BPL   ( 8 bits)   Bits 0-7 de RBP. Accessible uniquement avec préfixe REX.

  ── FAMILLES R8 à R15 (nouveaux en x86-64) ─────────────────────────────────────
    R8    (64 bits)   5e argument (SysV ABI).     R8D / R8W / R8B  (32/16/8 bits)
    R9    (64 bits)   6e argument (SysV ABI).     R9D / R9W / R9B
    R10   (64 bits)   Usage général. Caller-saved. R10D / R10W / R10B
    R11   (64 bits)   Usage général. Caller-saved. R11D / R11W / R11B
    R12   (64 bits)   Usage général. Callee-saved. R12D / R12W / R12B
    R13   (64 bits)   Usage général. Callee-saved. R13D / R13W / R13B
    R14   (64 bits)   Usage général. Callee-saved. R14D / R14W / R14B
    R15   (64 bits)   Usage général. Callee-saved. R15D / R15W / R15B

  RÉSUMÉ CONVENTION SysV AMD64 ABI (Linux/macOS) :
    Arguments entiers  : RDI, RSI, RDX, RCX, R8, R9  (puis pile)
    Valeur de retour   : RAX (et RDX pour 128 bits)
    Callee-saved       : RBX, RBP, R12, R13, R14, R15
    Caller-saved       : RAX, RCX, RDX, RSI, RDI, R8, R9, R10, R11
    Alignment pile     : RSP doit être aligné sur 16 octets avant CALL

  RÉSUMÉ CONVENTION Windows x64 ABI :
    Arguments entiers  : RCX, RDX, R8, R9  (puis pile)
    Valeur de retour   : RAX
    Callee-saved       : RBX, RBP, RDI, RSI, R12, R13, R14, R15, XMM6-XMM15
    Shadow space       : 32 octets réservés sur la pile avant chaque CALL


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [reg]  Registres de Pointeur et Segment                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Registres spéciaux pour le flux d'exécution et la mémoire.
  POURQUOI     : Contrôle du PC, de la pile, des segments (héritage), des flags.
  CONTEXTE     : Gestion bas niveau, OS, débogage.

  ── INSTRUCTION POINTER ───────────────────────────────────────────────────────────
    RIP   (64 bits)   Instruction Pointer. Adresse de la prochaine instruction.
                      Non modifiable directement. Modifié par JMP/CALL/RET.
    EIP   (32 bits)   Inaccessible directement en mode 64 bits.
    RIP-relative      Adressage RIP+offset : [RIP + disp32] pour accès données globales.

  ── FLAGS REGISTER ────────────────────────────────────────────────────────────────
    RFLAGS (64 bits)  Registre de drapeaux. Bits hauts réservés.
    EFLAGS (32 bits)  Partie basse visible de RFLAGS.

    Drapeau  Bit  Nom                 Description
    ──────────────────────────────────────────────────────────────────────────────
    CF        0   Carry Flag          Report/emprunt sur unsigned. Utilisé par ADC,SBB.
    PF        2   Parity Flag         1 si le nb de bits à 1 dans AL est pair.
    AF        4   Auxiliary Carry     Report bit 3→4. Utilisé pour BCD (DAA,DAS).
    ZF        6   Zero Flag           1 si le résultat est zéro.
    SF        7   Sign Flag           Copie du bit de signe du résultat.
    TF        8   Trap Flag           Active le mode pas-à-pas (debug).
    IF        9   Interrupt Flag      1 = interruptions masquables activées.
    DF       10   Direction Flag      0 = avant (inc), 1 = arrière (dec) pour MOVS/CMPS.
    OF       11   Overflow Flag       1 si débordement signé.
    IOPL   12-13  I/O Privilege Level Niveau de privilège E/S (0-3).
    NT       14   Nested Task         Tâche imbriquée (héritage).
    RF       16   Resume Flag         Reprend après exception de débogage.
    VM       17   Virtual-8086        Mode Virtual 8086 (obsolète en 64 bits).
    AC       18   Alignment Check     Exception si accès non aligné + AM=1 dans CR0.
    VIF      19   Virtual IF          Copy virtuelle de IF.
    VIP      20   Virtual IP          Interruption en attente virtuelle.
    ID       21   CPUID Flag          Si modifiable : CPUID supporté.

  ── REGISTRES DE SEGMENT (héritage, limités en 64 bits) ──────────────────────────
    CS        Code Segment.  Base=0 en 64 bits. Détermine le mode 64b (L bit).
    DS        Data Segment.  Base=0 en mode 64 bits. Ignoré pour adressage.
    ES        Extra Segment. Base=0 en mode 64 bits.
    FS        Base non nulle possible (via MSR 0xC0000100). Thread-local storage Linux.
    GS        Base non nulle possible (via MSR 0xC0000101/0xC0000102). TLS Windows/noyau.
    SS        Stack Segment. Base=0 en mode 64 bits.

  ── REGISTRES DE CONTRÔLE ─────────────────────────────────────────────────────────
    CR0   Contrôle système. PE(0)=Protection Enable, WP(16), PG(31)=Paging.
    CR1   Réservé.
    CR2   Page Fault Linear Address. Adresse qui a causé le #PF.
    CR3   Adresse physique du répertoire de pages (PML4 en 64 bits).
    CR4   Extensions. PAE(5), PGE(7), OSFXSR(9), OSXMMEXCPT(10), PCIDE(17), SMEP(20).
    CR8   Task Priority Register (TPR). Contrôle des interruptions APIC (ring 0).
    EFER  Extended Feature Enable Register (MSR 0xC0000080). LME(8)=Long Mode Enable.

  ── REGISTRES DE DÉBOGAGE ─────────────────────────────────────────────────────────
    DR0..DR3  Adresses des points d'arrêt matériels (watchpoints/breakpoints).
    DR4..DR5  Alias de DR6/DR7 si CR4.DE=0.
    DR6       Status des points d'arrêt déclenchés (flags B0-B3, BD, BS, BT).
    DR7       Contrôle des points d'arrêt (activation, type, taille).


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [reg]  Registres Vectoriels et Flottants                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Registres pour calcul en virgule flottante (x87), SIMD 64 bits (MMX),
                 128 bits (SSE), 256 bits (AVX), 512 bits (AVX-512).
  POURQUOI     : Traitement audio, image, IA, chiffrement, calcul scientifique.
  CONTEXTE     : Code multimedia, HPC, bibliothèques numériques.

  ── x87 FPU (héritage, toujours présent) ─────────────────────────────────────────
    ST(0)..ST(7)  Pile de registres 80 bits (précision étendue: 1 signe, 15 exp, 64 mant).
    FPR0..FPR7   Noms physiques des registres (alias de ST quand vus hors pile).
    FPCW          FP Control Word : précision, mode arrondi, masques d'exceptions.
    FPSW          FP Status Word  : flags C0-C3, top-of-stack pointer, exception flags.
    FPTW          FP Tag Word     : état de chaque registre (valid/zero/special/empty).

  ── MMX (64 bits, héritage, alias de x87) ────────────────────────────────────────
    MM0..MM7      Registres 64 bits. Alias des mantisses FPR0-FPR7. Ne pas mélanger x87.

  ── XMM / SSE (128 bits) ─────────────────────────────────────────────────────────
    XMM0..XMM15  16 registres × 128 bits.
                  Contenu possible : 2×double, 4×float, 2×int64, 4×int32, 8×int16, 16×int8.
    XMM0..XMM7   Caller-saved (SysV AMD64). Arguments flottants 1-8.
    XMM8..XMM15  Caller-saved (SysV AMD64). Usage général.
    MXCSR         SSE Control/Status Register (32 bits) : arrondi, flush-to-zero, masks.
                  Bits : FZ(15), RC(14:13), PM/UM/OM/ZM/DM/IM(12:7), PE/UE/OE/ZE/DE/IE(5:0).

  ── YMM / AVX (256 bits, extension de XMM) ───────────────────────────────────────
    YMM0..YMM15  16 registres × 256 bits. Bits 255:128 = partie haute, 127:0 = XMM correspondant.
                  VEX-encoded. Écrire dans XMM via VEX zéro-étend vers YMM.

  ── ZMM / AVX-512 (512 bits) ─────────────────────────────────────────────────────
    ZMM0..ZMM31  32 registres × 512 bits. Bits 511:256 = extension de YMM.
                  EVEX-encoded. 32 registres vs 16 pour AVX.
    K0..K7        Registres de masquage ("opmask"). 64 bits chacun. K0 = pas de masque.
                  Utilisés pour les prédications élément-par-élément (masking/zeroing).

  RÉSUMÉ DES TAILLES DE REGISTRES VECTORIELS :
    MMX   :  64 bits =   8 octets = MM0-MM7      (8 registres)
    SSE   : 128 bits =  16 octets = XMM0-XMM15  (16 registres)
    AVX   : 256 bits =  32 octets = YMM0-YMM15  (16 registres)
    AVX512: 512 bits =  64 octets = ZMM0-ZMM31  (32 registres)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions de Transfert de Données                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Déplacement de données entre registres, mémoire et immédiat.
  POURQUOI     : Base de tout programme : charger, stocker, initialiser des valeurs.
  CONTEXTE     : Omniprésent. Souvent 30-60% des instructions dans du code réel.

  ── MOV — Déplacement de base ────────────────────────────────────────────────────
  FLAGS MODIFIÉS : Aucun.
  SYNTAXE : MOV dst, src     (dst ← src)
  FORMES :
    MOV reg64, reg64         Copie registre 64 bits vers registre
    MOV reg32, reg32         Copie registre 32 bits (zéro-étend vers 64 bits)
    MOV reg16, reg16         Copie registre 16 bits (ne modifie pas les 48 bits hauts)
    MOV reg8,  reg8          Copie registre  8 bits (ne modifie pas les 56 bits hauts)
    MOV reg64, imm64         Charge immédiat 64 bits (encodage long, 10 octets)
    MOV reg32, imm32         Charge immédiat 32 bits (zéro-étend, encodage court)
    MOV reg16, imm16         Charge immédiat 16 bits
    MOV reg8,  imm8          Charge immédiat  8 bits
    MOV reg,   [mem]         Charge depuis mémoire
    MOV [mem], reg           Stocke en mémoire
    MOV [mem], imm           Stocke immédiat en mémoire (max imm32 zéro-étendu)
    MOV reg,   sreg          Lit un registre de segment (CS,DS,ES,FS,GS,SS)
    MOV sreg,  reg           Écrit dans un registre de segment (pas CS)
    MOV CR0-CR8, reg64       Écriture registre de contrôle (ring 0)
    MOV reg64, CR0-CR8       Lecture registre de contrôle (ring 0)
    MOV DR0-DR7, reg64       Écriture registre de débogage
    MOV reg64, DR0-DR7       Lecture registre de débogage

  ADRESSAGE MÉMOIRE POSSIBLE :
    [base]                   [RBX]
    [base + disp8/32]        [RBX + 8]
    [index*scale]            [RSI*4]
    [base + index*scale]     [RBX + RSI*4]
    [base + index*scale + d] [RBX + RSI*4 + 16]
    [RIP + disp32]           Adressage relatif au PC (globales, littéraux)
    scale ∈ {1, 2, 4, 8}    Facteur d'échelle pour l'index

  ── MOVZX — Déplacement avec extension zéro ──────────────────────────────────────
  FLAGS MODIFIÉS : Aucun.
    MOVZX reg16, reg8        Étend 8 bits → 16 bits (zéro dans bits 15:8)
    MOVZX reg32, reg8        Étend 8 bits → 32 bits (zéro dans bits 31:8, et 63:32)
    MOVZX reg32, reg16       Étend 16 bits → 32 bits (zéro dans bits 31:16, et 63:32)
    MOVZX reg64, reg8        Étend 8 bits → 64 bits
    MOVZX reg64, reg16       Étend 16 bits → 64 bits
    MOVZX reg, [mem8]        Depuis mémoire 8 bits
    MOVZX reg, [mem16]       Depuis mémoire 16 bits

  ── MOVSX — Déplacement avec extension signe ─────────────────────────────────────
  FLAGS MODIFIÉS : Aucun.
    MOVSX reg16, reg8        Étend signé 8 bits → 16 bits
    MOVSX reg32, reg8        Étend signé 8 bits → 32 bits
    MOVSX reg32, reg16       Étend signé 16 bits → 32 bits
    MOVSX reg64, reg8        Étend signé 8 bits → 64 bits
    MOVSX reg64, reg16       Étend signé 16 bits → 64 bits
    MOVSXD reg64, reg32      Étend signé 32 bits → 64 bits (instruction distincte)
    MOVSX reg, [mem]         Depuis mémoire

  ── XCHG — Échange atomique ──────────────────────────────────────────────────────
  FLAGS MODIFIÉS : Aucun.  ATOMIQUE implicitement si opérande mémoire.
    XCHG reg, reg            Échange deux registres
    XCHG reg, [mem]          Échange registre et mémoire (LOCK implicite)
    XCHG [mem], reg          Échange mémoire et registre (LOCK implicite)
    XCHG EAX, EAX            NOP traditionnel (opcode 0x90)

  ── MOVBE — Déplacement avec inversion d'octets (big-endian) ─────────────────────
  FLAGS MODIFIÉS : Aucun.  Requiert CPUID.MOVBE.
    MOVBE reg16, [mem16]     Lit 16 bits + inverse les octets
    MOVBE reg32, [mem32]     Lit 32 bits + inverse les octets
    MOVBE reg64, [mem64]     Lit 64 bits + inverse les octets
    MOVBE [mem16], reg16     Inverse + écrit 16 bits
    MOVBE [mem32], reg32     Inverse + écrit 32 bits
    MOVBE [mem64], reg64     Inverse + écrit 64 bits

  ── BSWAP — Inversion des octets d'un registre ──────────────────────────────────
  FLAGS MODIFIÉS : Aucun.
    BSWAP reg32              Inverse les 4 octets de reg32 (big↔little endian)
    BSWAP reg64              Inverse les 8 octets de reg64

  ── CMOVcc — Déplacement conditionnel ────────────────────────────────────────────
  FLAGS MODIFIÉS : Aucun. (Lit les flags, ne les modifie pas)
  NOTE : Évite les sauts → meilleure prédiction de branchement.
    CMOVE  / CMOVZ   dst, src   Déplace si ZF=1  (égal / zéro)
    CMOVNE / CMOVNZ  dst, src   Déplace si ZF=0  (non-égal / non-zéro)
    CMOVB  / CMOVC   dst, src   Déplace si CF=1  (inférieur non-signé / carry)
    CMOVAE / CMOVNC  dst, src   Déplace si CF=0  (supérieur-égal non-signé)
    CMOVBE / CMOVNA  dst, src   Déplace si CF=1 ou ZF=1 (≤ non-signé)
    CMOVA  / CMOVNBE dst, src   Déplace si CF=0 et ZF=0 (> non-signé)
    CMOVL  / CMOVNGE dst, src   Déplace si SF≠OF (< signé)
    CMOVGE / CMOVNL  dst, src   Déplace si SF=OF (≥ signé)
    CMOVLE / CMOVNG  dst, src   Déplace si ZF=1 ou SF≠OF (≤ signé)
    CMOVG  / CMOVNLE dst, src   Déplace si ZF=0 et SF=OF (> signé)
    CMOVS            dst, src   Déplace si SF=1  (signe négatif)
    CMOVNS           dst, src   Déplace si SF=0  (signe positif)
    CMOVO            dst, src   Déplace si OF=1  (overflow)
    CMOVNO           dst, src   Déplace si OF=0  (pas d'overflow)
    CMOVP  / CMOVPE  dst, src   Déplace si PF=1  (parité paire)
    CMOVNP / CMOVPO  dst, src   Déplace si PF=0  (parité impaire)

  ── LEA — Calcul d'adresse effective ─────────────────────────────────────────────
  FLAGS MODIFIÉS : Aucun.  Très utilisé pour arithmétique sans flags.
    LEA reg16, [mem]         Calcule l'adresse effective, stocke 16 bits
    LEA reg32, [mem]         Calcule l'adresse effective, stocke 32 bits (zéro-étend)
    LEA reg64, [mem]         Calcule l'adresse effective, stocke 64 bits
  ASTUCES :
    LEA RAX, [RBX + RCX]    Équivalent ADD RAX = RBX + RCX sans flags
    LEA RAX, [RBX*4 + RCX]  Mul+Add en une instruction
    LEA RAX, [RBX*2]        Multiplication par 2 sans flags
    LEA RAX, [RBX + 16]     Addition d'un immédiat sans flags

  ── PUSH / POP — Pile ────────────────────────────────────────────────────────────
  FLAGS MODIFIÉS : Aucun. (POPF/POPFD/POPFQ modifient les flags)
    PUSH reg64               RSP -= 8 ; [RSP] ← reg64
    PUSH reg16               RSP -= 2 ; [RSP] ← reg16  (non recommandé en 64b)
    PUSH imm8                RSP -= 8 ; [RSP] ← signext(imm8)
    PUSH imm16               RSP -= 2 ; [RSP] ← imm16
    PUSH imm32               RSP -= 8 ; [RSP] ← signext(imm32)
    PUSH [mem]               RSP -= 8 ; [RSP] ← [mem]
    PUSH sreg                RSP -= 8 ; [RSP] ← sreg (FS, GS)
    POP  reg64               reg64 ← [RSP] ; RSP += 8
    POP  reg16               reg16 ← [RSP] ; RSP += 2
    POP  [mem]               [mem] ← [RSP] ; RSP += 8
    POP  sreg                sreg ← [RSP]  ; RSP += 8 (DS,ES,FS,GS,SS)
    PUSHA / POPA             Invalide en 64 bits (#UD)
    PUSHF                    RSP -= 2 ; [RSP] ← FLAGS (16 bits)
    PUSHFD                   RSP -= 4 ; [RSP] ← EFLAGS
    PUSHFQ                   RSP -= 8 ; [RSP] ← RFLAGS (défaut en 64 bits)
    POPF                     FLAGS ← [RSP] ; RSP += 2
    POPFD                    EFLAGS ← [RSP] ; RSP += 4
    POPFQ                    RFLAGS ← [RSP] ; RSP += 8

  ── LAHF / SAHF — Flags vers AH ──────────────────────────────────────────────────
    LAHF     AH ← SF:ZF:0:AF:0:PF:1:CF  (charge les flags dans AH)
    SAHF     SF:ZF:AF:PF:CF ← AH         (stocke AH dans les flags bas)

  ── LDS / LES / LFS / LGS / LSS — Chargement far pointer ────────────────────────
    LFS reg, [mem]           reg ← [mem+0] ; FS ← [mem+taille_reg]
    LGS reg, [mem]           reg ← [mem+0] ; GS ← [mem+taille_reg]
    LSS reg, [mem]           reg ← [mem+0] ; SS ← [mem+taille_reg]
    LDS / LES                Invalides en 64 bits (#UD)

  EXEMPLES :
    MOV  RAX, 0                    ; XOR RAX,RAX est plus court (3 octets vs 7)
    XOR  EAX, EAX                  ; Zéro RAX efficacement (zéro-extension)
    MOVZX EAX, BYTE PTR [RDI+RCX] ; Chargement octet non-signé
    MOVSXD RCX, DWORD PTR [RBP-4] ; Extension signe d'un int32 local
    LEA  RAX, [RDI + RSI*4 + 8]   ; Calcul adresse tableau
    CMOVG RAX, RBX                 ; RAX = RBX si RAX < RBX (max signé)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions Arithmétiques Entières                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Addition, soustraction, multiplication, division, négation, comparaison.
  POURQUOI     : Calculs fondamentaux, manipulation d'indices, offsets.
  CONTEXTE     : Boucles, calculs d'adresses, algorithmes.

  ── ADD — Addition ────────────────────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    ADD reg, reg             reg ← reg + reg
    ADD reg, imm             reg ← reg + imm (imm8/16/32, sign-étendu si 32→64)
    ADD reg, [mem]           reg ← reg + [mem]
    ADD [mem], reg           [mem] ← [mem] + reg
    ADD [mem], imm           [mem] ← [mem] + imm

  ── ADC — Addition avec Carry ────────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    ADC reg, reg             reg ← reg + reg + CF  (addition multi-précision)
    ADC reg, imm
    ADC reg, [mem]

  ── ADCX — Addition avec Carry (CF uniquement, préserve OF) ──────────────────────
  FLAGS MODIFIÉS : CF uniquement. Requiert CPUID.ADX.
    ADCX reg32, reg32        reg ← reg + reg + CF (big integer optimisé)
    ADCX reg64, reg64

  ── ADOX — Addition avec Overflow (OF uniquement, préserve CF) ───────────────────
  FLAGS MODIFIÉS : OF uniquement. Requiert CPUID.ADX.
    ADOX reg32, reg32        reg ← reg + reg + OF (parallèle à ADCX pour big int)
    ADOX reg64, reg64

  ── SUB — Soustraction ───────────────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    SUB reg, reg             reg ← reg - reg
    SUB reg, imm
    SUB reg, [mem]
    SUB [mem], reg
    SUB [mem], imm

  ── SBB — Soustraction avec Borrow ───────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    SBB reg, reg             reg ← reg - reg - CF
    SBB reg, imm
    SBB reg, [mem]

  ── IMUL — Multiplication signée ─────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF (SF,ZF,AF,PF indéfinis)
    IMUL reg8                AX ← AL × reg8         (forme 1 opérande)
    IMUL reg16               DX:AX ← AX × reg16     (forme 1 opérande)
    IMUL reg32               EDX:EAX ← EAX × reg32  (forme 1 opérande)
    IMUL reg64               RDX:RAX ← RAX × reg64  (forme 1 opérande)
    IMUL reg, reg            reg ← reg × reg         (forme 2 opérandes, troncature)
    IMUL reg, [mem]          reg ← reg × [mem]
    IMUL reg, reg, imm       reg ← reg × imm         (forme 3 opérandes)
    IMUL reg, [mem], imm     reg ← [mem] × imm

  ── MUL — Multiplication non-signée ──────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF (SF,ZF,AF,PF indéfinis)
    MUL reg8                 AX ← AL × reg8
    MUL reg16                DX:AX ← AX × reg16
    MUL reg32                EDX:EAX ← EAX × reg32
    MUL reg64                RDX:RAX ← RAX × reg64
    MUL [mem]                Idem avec opérande mémoire

  ── IDIV — Division signée ───────────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF (tous indéfinis)
  EXCEPTION : #DE si quotient hors plage ou division par zéro.
    IDIV reg8                AL ← AX / reg8 ; AH ← AX % reg8
    IDIV reg16               AX ← DX:AX / reg16 ; DX ← reste
    IDIV reg32               EAX ← EDX:EAX / reg32 ; EDX ← reste
    IDIV reg64               RAX ← RDX:RAX / reg64 ; RDX ← reste
    IDIV [mem]               Idem avec opérande mémoire

  ── DIV — Division non-signée ────────────────────────────────────────────────────
  FLAGS MODIFIÉS : tous indéfinis.  EXCEPTION : #DE si div par 0 ou overflow quotient.
    DIV reg8                 AL ← AX / reg8 ; AH ← AX % reg8
    DIV reg16                AX ← DX:AX / reg16 ; DX ← reste
    DIV reg32                EAX ← EDX:EAX / reg32 ; EDX ← reste
    DIV reg64                RAX ← RDX:RAX / reg64 ; RDX ← reste
    DIV [mem]

  ── CBW / CWDE / CDQE — Extension signe de l'accumulateur ───────────────────────
    CBW                      AX ← signext(AL)     — 8→16 bits
    CWDE                     EAX ← signext(AX)    — 16→32 bits
    CDQE                     RAX ← signext(EAX)   — 32→64 bits

  ── CWD / CDQ / CQO — Extension dans la paire haute ─────────────────────────────
    CWD                      DX:AX ← signext(AX)       — pour IDIV 16 bits
    CDQ                      EDX:EAX ← signext(EAX)    — pour IDIV 32 bits
    CQO                      RDX:RAX ← signext(RAX)    — pour IDIV 64 bits

  ── INC / DEC ─────────────────────────────────────────────────────────────────────
  FLAGS MODIFIÉS : OF, SF, ZF, AF, PF  (NE MODIFIE PAS CF — différence clé !)
    INC reg                  reg ← reg + 1
    INC [mem]                [mem] ← [mem] + 1
    DEC reg                  reg ← reg - 1
    DEC [mem]                [mem] ← [mem] - 1

  ── NEG — Négation (complément à deux) ───────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    NEG reg                  reg ← 0 - reg  (CF=0 seulement si reg=0)
    NEG [mem]                [mem] ← 0 - [mem]

  ── CMP — Comparaison (SUB sans stocker) ─────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    CMP reg, reg             Positionne les flags selon reg - reg (résultat jeté)
    CMP reg, imm
    CMP reg, [mem]
    CMP [mem], reg
    CMP [mem], imm

  ── CMPXCHG — Compare et échange (atomique avec LOCK) ────────────────────────────
  FLAGS MODIFIÉS : ZF (et autres selon le SUB implicite)
    CMPXCHG [mem], reg       Si [mem] = RAX → [mem] ← reg, ZF=1
                             Sinon → RAX ← [mem], ZF=0
    CMPXCHG reg, reg         Version registre uniquement (rare)
    CMPXCHG8B [mem64]        Compare EDX:EAX avec [mem64] ; échange ECX:EBX si égal
    CMPXCHG16B [mem128]      Compare RDX:RAX avec [mem128] ; échange RCX:RBX si égal (LOCK requis)

  ── XADD — Échange et addition ───────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF, SF, ZF, AF, PF
    XADD [mem], reg          temp←[mem]; [mem]←temp+reg; reg←temp  (atomique avec LOCK)
    XADD reg, reg            Version registre

  ── DAA / DAS / AAA / AAS / AAM / AAD — BCD (obsolètes en 64 bits) ───────────────
    DAA/DAS/AAA/AAS/AAM/AAD  Invalides en 64 bits (#UD). Présentes en 32 bits.

  EXEMPLES :
    XOR  EAX, EAX          ; RAX = 0 (3 octets, plus court que MOV RAX,0)
    INC  RCX               ; CX++
    IMUL RAX, RCX, 24      ; RAX = RCX * 24
    CQO                    ; Prépare RDX:RAX pour IDIV 64 bits
    IDIV RBX               ; RAX = quotient, RDX = reste
    CMP  RAX, RBX          ; Compare, puis JL/JG/etc.
    LOCK XADD [RDI], EAX   ; Échange atomique (compteur atomique)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions Logiques et Bit                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Opérations logiques, décalages, rotations, manipulation de bits.
  POURQUOI     : Masquage, flags, structures de bits, cryptographie, calculs rapides.
  CONTEXTE     : Parsers, codecs, algorithmes bas niveau.

  ── AND / OR / XOR / NOT ─────────────────────────────────────────────────────────
  FLAGS MODIFIÉS : SF, ZF, PF mis à jour. CF=OF=0. AF indéfini.
    AND reg, reg             ET logique bit-à-bit
    AND reg, imm
    AND reg, [mem]
    AND [mem], reg
    AND [mem], imm
    OR  reg, reg             OU logique bit-à-bit (mêmes formes)
    XOR reg, reg             XOR bit-à-bit. XOR reg,reg = zéro idiomatique.
    NOT reg                  Complément à un. NE MODIFIE PAS les flags.
    NOT [mem]

  ── TEST — ET logique sans stocker ───────────────────────────────────────────────
  FLAGS MODIFIÉS : SF, ZF, PF. CF=OF=0. AF indéfini.
    TEST reg, reg            Positionne flags selon reg AND reg (résultat jeté)
    TEST reg, imm
    TEST reg, [mem]
    TEST [mem], imm
  USAGES COURANTS :
    TEST RAX, RAX            Vérifie si RAX = 0 (plus court que CMP RAX,0)
    TEST AL, 1               Vérifie la parité (bit 0)
    TEST EAX, 0x80000000     Vérifie le bit de signe

  ── SHL / SHR — Décalages logiques ───────────────────────────────────────────────
  FLAGS MODIFIÉS : CF (dernier bit sorti), SF, ZF, PF. OF selon cas. AF indéfini.
    SHL reg, 1               Décalage gauche de 1  (= mul par 2, CF = bit sorti)
    SHL reg, imm8            Décalage gauche de N  (N ∈ 1..63 pour 64b)
    SHL reg, CL              Décalage gauche de CL (N = CL AND 63 pour 64b)
    SHL [mem], 1/imm8/CL
    SHR reg, 1               Décalage droite logique (zéro entrant, = div non-sig par 2)
    SHR reg, imm8
    SHR reg, CL
    SAL                      Identique à SHL (même opcode)

  ── SAR — Décalage arithmétique droite (préserve le signe) ───────────────────────
  FLAGS MODIFIÉS : CF, SF, ZF, PF. OF=0 si >1. AF indéfini.
    SAR reg, 1               Décalage droite arithmétique (signe répliqué, = div sig par 2)
    SAR reg, imm8
    SAR reg, CL

  ── ROL / ROR — Rotations ────────────────────────────────────────────────────────
  FLAGS MODIFIÉS : CF (bit rotaté sorti), OF (XOR des deux bits hauts si count=1).
    ROL reg, 1               Rotation gauche de 1
    ROL reg, imm8
    ROL reg, CL
    ROR reg, 1               Rotation droite de 1
    ROR reg, imm8
    ROR reg, CL

  ── RCL / RCR — Rotations avec Carry ────────────────────────────────────────────
  FLAGS MODIFIÉS : CF, OF
    RCL reg, 1               Rotation gauche via CF (CF devient LSB)
    RCL reg, imm8
    RCL reg, CL
    RCR reg, 1               Rotation droite via CF (CF devient MSB)
    RCR reg, imm8
    RCR reg, CL

  ── SHLD / SHRD — Décalages double précision ────────────────────────────────────
  FLAGS MODIFIÉS : CF, SF, ZF, PF, AF indéfini, OF si count=1.
    SHLD reg16/32/64, reg16/32/64, imm8    Décalage gauche double précision
    SHLD reg, reg, CL                      Décalage gauche double précision (CL bits)
    SHRD reg16/32/64, reg16/32/64, imm8    Décalage droite double précision
    SHRD reg, reg, CL

  ── SHLX / SHRX / SARX / RORX — Décalages BMI2 (sans flags) ─────────────────────
  FLAGS MODIFIÉS : Aucun. Requiert CPUID.BMI2.
    SHLX reg32, reg32, reg32   Décalage gauche logique, pas de modification de flags
    SHLX reg64, reg64, reg64
    SHRX reg, reg, reg         Décalage droite logique sans flags
    SARX reg, reg, reg         Décalage droite arithmétique sans flags
    RORX reg, reg, imm8        Rotation droite sans flags, seulement imm8

  ── BSF / BSR — Scan de bits ─────────────────────────────────────────────────────
  FLAGS MODIFIÉS : ZF=1 si source=0, ZF=0 sinon. Autres indéfinis.
    BSF reg, reg             Bit Scan Forward : dst ← index du bit à 1 le plus bas
    BSF reg, [mem]           Si source=0, ZF=1 et dst indéfini.
    BSR reg, reg             Bit Scan Reverse : dst ← index du bit à 1 le plus haut
    BSR reg, [mem]

  ── LZCNT / TZCNT — Comptage de zéros (BSF/BSR améliorés) ───────────────────────
  FLAGS MODIFIÉS : CF=1 si source=0 (LZCNT), ZF=1 si source=0 (TZCNT).
  Requiert CPUID.LZCNT / CPUID.BMI1.
    LZCNT reg, reg           Leading Zero Count : nb de zéros avant le 1er bit à 1
    LZCNT reg, [mem]         LZCNT(0) = taille_opérande (défini, contrairement à BSR)
    TZCNT reg, reg           Trailing Zero Count : nb de zéros après le dernier bit à 1
    TZCNT reg, [mem]         TZCNT(0) = taille_opérande (défini, contrairement à BSF)

  ── POPCNT — Population count ────────────────────────────────────────────────────
  FLAGS MODIFIÉS : ZF=1 si source=0. CF=OF=SF=AF=PF=0.  Requiert CPUID.POPCNT.
    POPCNT reg, reg          Compte le nombre de bits à 1
    POPCNT reg, [mem]

  ── BT / BTS / BTR / BTC — Test et manipulation de bit ───────────────────────────
  FLAGS MODIFIÉS : CF = valeur du bit testé. OF/SF/AF/PF indéfinis.
    BT  reg, reg             CF ← bit[reg2] de reg1  (Bit Test)
    BT  reg, imm8
    BT  [mem], reg
    BTS reg, reg             CF ← bit, puis bit ← 1  (Bit Test and Set)
    BTS reg, imm8
    BTS [mem], reg           Atomique possible avec LOCK
    BTR reg, reg             CF ← bit, puis bit ← 0  (Bit Test and Reset)
    BTR reg, imm8
    BTR [mem], reg
    BTC reg, reg             CF ← bit, puis bit ← ~bit (Bit Test and Complement)
    BTC reg, imm8
    BTC [mem], reg

  ── BEXTR / BLSI / BLSMSK / BLSR — Manipulation bits BMI1 ───────────────────────
  FLAGS MODIFIÉS : variables. Requiert CPUID.BMI1.
    BEXTR reg, reg, reg      Extrait un champ de bits. 3e opérande: [7:0]=start, [15:8]=len
    BLSI  reg, reg           Extrait le bit le plus bas à 1 : dst ← src AND (-src)
    BLSI  reg, [mem]
    BLSMSK reg, reg          Masque jusqu'au plus bas bit à 1 : dst ← src XOR (src-1)
    BLSR  reg, reg           Efface le plus bas bit à 1 : dst ← src AND (src-1)
    ANDN  reg, reg, reg      dst ← ~src1 AND src2  (NOT-AND, sans MOD des flags sauf ZF/SF)

  ── BZHI / MULX / PDEP / PEXT — BMI2 ────────────────────────────────────────────
  FLAGS MODIFIÉS : variables. Requiert CPUID.BMI2.
    BZHI  reg, reg, reg      Zéro les bits à partir du bit N: dst ← src, bits [63:N]=0
    MULX  reg, reg, reg      Multiplication non-signée sans flags : HI:LO ← src1 × RDX
    PDEP  reg, reg, reg      Parallel Bits Deposit : disperse les bits src selon masque
    PEXT  reg, reg, reg      Parallel Bits Extract : extrait les bits selon masque

  EXEMPLES :
    XOR  EAX, EAX            ; RAX = 0
    AND  RCX, 0x3F           ; Modulo 64 (masque 6 bits)
    TEST RAX, RAX            ; Vérifie zéro sans écraser CF
    SHL  RAX, 3              ; RAX *= 8 (décalage = mul par puissance de 2)
    BSF  RCX, RAX            ; RCX = index du bit à 1 le plus bas de RAX
    POPCNT RDX, RBX          ; Compte les bits à 1 dans RBX
    BTS  [RDI], ECX          ; Met à 1 le bit ECX du tableau RDI


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions de Contrôle de Flux                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Sauts, appels, retours, boucles, interruptions.
  POURQUOI     : Structure logique du programme, appels de fonctions, gestion d'exceptions.
  CONTEXTE     : if/else, boucles, appels de fonctions, syscalls, gestionnaires d'IRQ.

  ── JMP — Saut inconditionnel ────────────────────────────────────────────────────
    JMP rel8                 Saut relatif court (±127 octets)
    JMP rel32                Saut relatif 32 bits (±2 Go)
    JMP reg64                Saut indirect via registre (RIP ← reg)
    JMP [mem64]              Saut indirect via mémoire  (RIP ← [mem])
    JMP FAR [mem]            Saut lointain (change CS + RIP) — OS uniquement

  ── Jcc — Sauts conditionnels ────────────────────────────────────────────────────
  NOTE : Formes rel8 (±127) et rel32 (±2 Go) disponibles pour tous.
    JE  / JZ   rel           Saut si ZF=1  (égal / zéro)
    JNE / JNZ  rel           Saut si ZF=0  (non-égal)
    JB  / JC   rel           Saut si CF=1  (inférieur non-signé / carry)
    JAE / JNC  rel           Saut si CF=0  (supérieur-égal non-signé)
    JBE / JNA  rel           Saut si CF=1 ou ZF=1 (≤ non-signé)
    JA  / JNBE rel           Saut si CF=0 et ZF=0 (> non-signé)
    JL  / JNGE rel           Saut si SF≠OF (< signé)
    JGE / JNL  rel           Saut si SF=OF (≥ signé)
    JLE / JNG  rel           Saut si ZF=1 ou SF≠OF (≤ signé)
    JG  / JNLE rel           Saut si ZF=0 et SF=OF (> signé)
    JS             rel       Saut si SF=1 (négatif)
    JNS            rel       Saut si SF=0 (positif ou zéro)
    JO             rel       Saut si OF=1 (overflow)
    JNO            rel       Saut si OF=0
    JP  / JPE      rel       Saut si PF=1 (parité paire)
    JNP / JPO      rel       Saut si PF=0 (parité impaire)
    JCXZ           rel       Saut si CX=0  (héritage 16 bits)
    JECXZ          rel       Saut si ECX=0 (héritage 32 bits)
    JRCXZ          rel       Saut si RCX=0 (64 bits)

  ── CALL — Appel de fonction ─────────────────────────────────────────────────────
  EFFET : PUSH RIP (adresse retour) puis JMP vers la cible.
    CALL rel32               Appel relatif (±2 Go)
    CALL reg64               Appel indirect via registre
    CALL [mem64]             Appel indirect via mémoire (vtable, pointeur de fonction)
    CALL FAR [mem]           Appel lointain (change CS + RIP)

  ── RET — Retour de fonction ─────────────────────────────────────────────────────
  EFFET : POP RIP depuis la pile.
    RET                      Retour proche : RIP ← [RSP] ; RSP += 8
    RET imm16                Retour proche + dépile N octets supplémentaires (stdcall)
    RETF                     Retour lointain (POP RIP puis POP CS)
    RETF imm16               Retour lointain + dépile N octets

  ── LOOP / LOOPcc — Boucles ──────────────────────────────────────────────────────
  NOTE : Peu utilisées en 64 bits (slow), préférer DEC+JNZ.
    LOOP   rel8              RCX-- ; saut si RCX ≠ 0
    LOOPE  / LOOPZ   rel8    RCX-- ; saut si RCX ≠ 0 ET ZF=1
    LOOPNE / LOOPNZ  rel8    RCX-- ; saut si RCX ≠ 0 ET ZF=0

  ── SETcc — Mise à 1 conditionnelle d'un octet ───────────────────────────────────
  FLAGS MODIFIÉS : Aucun.  Lit les flags.
    SETE  / SETZ   reg8      reg8 ← 1 si ZF=1, sinon 0
    SETNE / SETNZ  reg8      reg8 ← 1 si ZF=0
    SETB  / SETC   reg8      reg8 ← 1 si CF=1
    SETAE / SETNC  reg8      reg8 ← 1 si CF=0
    SETBE / SETNA  reg8      reg8 ← 1 si CF=1 ou ZF=1
    SETA  / SETNBE reg8      reg8 ← 1 si CF=0 et ZF=0
    SETL  / SETNGE reg8      reg8 ← 1 si SF≠OF
    SETGE / SETNL  reg8      reg8 ← 1 si SF=OF
    SETLE / SETNG  reg8      reg8 ← 1 si ZF=1 ou SF≠OF
    SETG  / SETNLE reg8      reg8 ← 1 si ZF=0 et SF=OF
    SETS           reg8      reg8 ← 1 si SF=1
    SETNS          reg8      reg8 ← 1 si SF=0
    SETO           reg8      reg8 ← 1 si OF=1
    SETNO          reg8      reg8 ← 1 si OF=0
    SETP  / SETPE  reg8      reg8 ← 1 si PF=1
    SETNP / SETPO  reg8      reg8 ← 1 si PF=0
    SETcc [mem8]             Version mémoire (stocke dans 1 octet mémoire)

  ── INT / SYSCALL / SYSENTER ─────────────────────────────────────────────────────
    INT  imm8                Interruption logicielle numéro N (0-255)
    INT  3                   Breakpoint debug (opcode 0xCC, 1 octet)
    INT  0x80                Ancien syscall Linux 32 bits
    INTO                     Overflow interrupt (OF=1 → INT 4)
    IRET / IRETD / IRETQ     Retour d'interruption (POP RIP/CS/RFLAGS [/RSP/SS])
    SYSCALL                  Syscall rapide 64 bits (RCX←RIP, R11←RFLAGS, RIP←LSTAR MSR)
    SYSRET                   Retour de syscall 64 bits (RIP←RCX, RFLAGS←R11)
    SYSENTER                 Syscall rapide 32 bits (SYSENTER_EIP MSR)
    SYSEXIT                  Retour sysenter

  ── UD0 / UD1 / UD2 — Instructions indéfinies ───────────────────────────────────
    UD0                      Génère #UD (Invalid Opcode). Non-canonique. Piège OS.
    UD1                      Génère #UD. Non-canonique.
    UD2                      Génère #UD. Officiellement définie (opcode 0F 0B).

  ── HLT / PAUSE — Contrôle CPU ───────────────────────────────────────────────────
    HLT                      Arrêt CPU jusqu'à interruption (ring 0 uniquement)
    PAUSE                    Indication spin-wait loop (REP NOP). Améliore perf HT.
    NOP                      No Operation (opcode 0x90 = XCHG EAX,EAX)
    NOP [multi-octet]        NOPs de 2-9 octets via REP/préfixes (pour alignement)

  EXEMPLES :
    CMP  RAX, 0              ; Compare RAX avec 0
    JE   .label              ; Saut si RAX == 0
    CMP  RCX, 10             ; Compare compteur avec limite
    JL   .boucle             ; Saut si RCX < 10 (signé)
    CALL [R12 + 8]           ; Appel via vtable (+8 = 2e entrée)
    SETE AL                  ; AL = (ZF==1) ? 1 : 0  (bool en C)
    SYSCALL                  ; Appel système Linux 64 bits


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions sur Chaînes  —  MOVS / CMPS / SCAS / LODS / STOS            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Opérations sur blocs/chaînes mémoire, avec répétition automatique.
  POURQUOI     : Copie, comparaison, recherche, remplissage de blocs mémoire.
  CONTEXTE     : memcpy, memset, strcmp, memchr.
  DIRECTION    : Contrôlée par DF (Direction Flag). CLD=avant, STD=arrière.

  ── MOVS — Copie mémoire → mémoire ───────────────────────────────────────────────
  EFFET : [RDI] ← [RSI] ; avance RDI et RSI selon DF et taille.
    MOVSB                    Copie 1 octet  [RDI]←[RSI]; RSI±=1; RDI±=1
    MOVSW                    Copie 2 octets
    MOVSD                    Copie 4 octets
    MOVSQ                    Copie 8 octets
    REP MOVSB                Copie RCX octets (RCX← 0)
    REP MOVSQ                Copie RCX×8 octets

  ── CMPS — Comparaison mémoire ────────────────────────────────────────────────────
  EFFET : compare [RSI] avec [RDI] ; avance les deux pointeurs.
    CMPSB                    Compare 1 octet
    CMPSW                    Compare 2 octets
    CMPSD                    Compare 4 octets
    CMPSQ                    Compare 8 octets
    REPE  CMPSB              Répète tant que [RSI]=[RDI] et RCX>0
    REPNE CMPSB              Répète tant que [RSI]≠[RDI] et RCX>0

  ── SCAS — Recherche dans mémoire ────────────────────────────────────────────────
  EFFET : compare AL/AX/EAX/RAX avec [RDI] ; avance RDI.
    SCASB                    Compare AL avec [RDI]
    SCASW                    Compare AX avec [RDI]
    SCASD                    Compare EAX avec [RDI]
    SCASQ                    Compare RAX avec [RDI]
    REPNE SCASB              Cherche AL dans le buffer (strlen/memchr)
    REPE  SCASB              Répète tant qu'égal

  ── LODS — Charge depuis mémoire → accumulateur ──────────────────────────────────
  EFFET : AL/AX/EAX/RAX ← [RSI] ; RSI avance.
    LODSB                    AL  ← [RSI]; RSI ± 1
    LODSW                    AX  ← [RSI]; RSI ± 2
    LODSD                    EAX ← [RSI]; RSI ± 4
    LODSQ                    RAX ← [RSI]; RSI ± 8

  ── STOS — Stocke accumulateur → mémoire ─────────────────────────────────────────
  EFFET : [RDI] ← AL/AX/EAX/RAX ; RDI avance.
    STOSB                    [RDI] ← AL;  RDI ± 1
    STOSW                    [RDI] ← AX;  RDI ± 2
    STOSD                    [RDI] ← EAX; RDI ± 4
    STOSQ                    [RDI] ← RAX; RDI ± 8
    REP STOSB                Remplit RCX octets avec AL (memset)
    REP STOSQ                Remplit RCX×8 octets avec RAX

  ── Préfixes de répétition ────────────────────────────────────────────────────────
    REP                      Répète RCX fois (utilisation avec MOVS, STOS, LODS, INS, OUTS)
    REPE  / REPZ             Répète tant que ZF=1 et RCX>0 (avec CMPS, SCAS)
    REPNE / REPNZ            Répète tant que ZF=0 et RCX>0

  ── CLD / STD — Contrôle de direction ────────────────────────────────────────────
    CLD                      DF ← 0 : avance (incrémente RSI/RDI)
    STD                      DF ← 1 : recule  (décrémente RSI/RDI)

  EXEMPLES :
    CLD
    LEA  RSI, [src]
    LEA  RDI, [dst]
    MOV  RCX, 64
    REP  MOVSB              ; memcpy 64 octets
    XOR  EAX, EAX
    MOV  ECX, 256
    REP  STOSB              ; memset 256 octets à zéro


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions d'Entrée/Sortie                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès aux ports I/O (x86 legacy). Nécessite ring 0 ou IOPL suffisant.
  POURQUOI     : Communication avec périphériques via l'espace d'adressage I/O.
  CONTEXTE     : Pilotes, BIOS, noyaux. Peu utilisées en userspace moderne.

    IN  AL,  imm8            Lit 1 octet du port imm8
    IN  AX,  imm8            Lit 2 octets du port imm8
    IN  EAX, imm8            Lit 4 octets du port imm8
    IN  AL,  DX              Lit 1 octet du port DX
    IN  AX,  DX              Lit 2 octets du port DX
    IN  EAX, DX              Lit 4 octets du port DX
    OUT imm8, AL             Écrit 1 octet vers port imm8
    OUT imm8, AX             Écrit 2 octets vers port imm8
    OUT imm8, EAX            Écrit 4 octets vers port imm8
    OUT DX, AL               Écrit 1 octet vers port DX
    OUT DX, AX               Écrit 2 octets
    OUT DX, EAX              Écrit 4 octets
    INS  / INSB/INSW/INSD    Lit du port DX → [RDI] (avec REP possible)
    OUTS / OUTSB/OUTSW/OUTSD Écrit [RSI] → port DX  (avec REP possible)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions Système et Privilégiées                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Instructions ring 0. Gestion CPU, mémoire virtuelle, synchronisation.
  POURQUOI     : Noyaux OS, hyperviseurs, firmware.
  CONTEXTE     : Inaccessibles en userspace (lèvent #GP si appelées).

  ── Gestion des tables système ────────────────────────────────────────────────────
    LGDT [mem]               Charge le Global Descriptor Table Register
    SGDT [mem]               Stocke le GDTR
    LIDT [mem]               Charge le Interrupt Descriptor Table Register
    SIDT [mem]               Stocke l'IDTR
    LLDT reg/[mem]           Charge le Local Descriptor Table Register
    SLDT reg/[mem]           Stocke le LDTR
    LTR  reg/[mem]           Charge le Task Register
    STR  reg/[mem]           Stocke le Task Register

  ── Gestion de la pagination ─────────────────────────────────────────────────────
    INVLPG [mem]             Invalide une entrée TLB pour l'adresse donnée
    INVPCID reg, [mem]       Invalide entrées TLB par PCID (nécessite CR4.PCIDE)
    INVD                     Invalide le cache (sans writeback) — DANGEREUX
    WBINVD                   Writeback + invalide tous les caches

  ── MSR et registres spéciaux ────────────────────────────────────────────────────
    RDMSR                    Lit MSR[ECX] → EDX:EAX (ring 0)
    WRMSR                    Écrit EDX:EAX → MSR[ECX] (ring 0)
    RDPMC                    Lit Performance Monitoring Counter[ECX] → EDX:EAX
    RDTSC                    Lit le Time Stamp Counter → EDX:EAX
    RDTSCP                   Lit TSC + ID processeur → EDX:EAX, RCX=IA32_TSC_AUX
    CLFLUSH [mem]            Flush la ligne de cache contenant [mem]
    CLFLUSHOPT [mem]         Flush optimisé (ordonné vis-à-vis des stores dans la ligne)
    CLWB [mem]               Writeback la ligne de cache (ne l'invalide pas)

  ── Protection et niveaux ────────────────────────────────────────────────────────
    ARPL reg16, reg16        Adjust RPL of Segment Selector (héritage protégé)
    LAR  reg, reg/[mem]      Load Access Rights (vérifie les droits d'accès segment)
    LSL  reg, reg/[mem]      Load Segment Limit
    VERR reg/[mem]           Vérifie si segment lisible au CPL courant
    VERW reg/[mem]           Vérifie si segment accessible en écriture
    SWAPGS                   Échange GS.base avec IA32_KERNEL_GS_BASE MSR (ring 0↔3)
    CLI                      Désactive les interruptions masquables (IF←0) (ring 0)
    STI                      Active les interruptions masquables  (IF←1) (ring 0)
    CLAC                     Efface AC flag (ring 0, SMAP)
    STAC                     Positionne AC flag (ring 0, SMAP)

  ── Virtualisation (VMX / SVM) ───────────────────────────────────────────────────
    VMXON [mem]              Entre en mode VMX root (Intel VT-x)
    VMXOFF                   Sort du mode VMX root
    VMLAUNCH                 Lance une VM (VMCS courant)
    VMRESUME                 Reprend une VM suspendue
    VMPTRLD [mem]            Charge un pointeur VMCS
    VMPTRST [mem]            Stocke le pointeur VMCS courant
    VMREAD  reg, reg         Lit un champ VMCS
    VMWRITE reg, reg         Écrit dans un champ VMCS
    VMCALL                   Appel hypercall (depuis VM vers VMM)
    VMFUNC                   Appelle une fonction VMM depuis VM
    INVVPID reg, [mem]       Invalide les translations VPID
    INVEPT  reg, [mem]       Invalide les translations EPT

  ── Divers système ───────────────────────────────────────────────────────────────
    RSM                      Resume from System Management Mode
    XSETBV                   Écrit un XCR (Extended Control Register) via ECX
    XGETBV                   Lit un XCR → EDX:EAX
    MONITOR [RAX, RCX, RDX]  Arme le moniteur d'adresse pour MWAIT
    MWAIT [EAX, ECX]         Attend un event sur l'adresse surveillée (C-state)
    XSAVE  [mem]             Sauvegarde l'état FPU/SSE/AVX selon XCRO
    XRSTOR [mem]             Restaure l'état FPU/SSE/AVX
    FXSAVE  [mem]            Sauvegarde état FPU+SSE (512 octets)
    FXRSTOR [mem]            Restaure état FPU+SSE
    XSAVEOPT [mem]           XSAVE optimisé (skip inchangés)
    XSAVEC [mem]             XSAVE compact (avec masque de composants)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions x87 Virgule Flottante                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Calculs virgule flottante 80 bits sur la pile x87 ST(0)..ST(7).
  POURQUOI     : Précision maximale (80 bits), compatibilité héritage.
  CONTEXTE     : Obsolescent en 64 bits (SSE/AVX préférés), mais toujours présent.
  NOTATION     : ST(0) = sommet de pile. ST(i) = i-ième élément depuis le sommet.

  ── Chargement / Stockage ─────────────────────────────────────────────────────────
    FLD   [mem32]            Pousse float32 sur la pile ST(0)
    FLD   [mem64]            Pousse float64 (double) sur la pile
    FLD   [mem80]            Pousse float80 (extended) sur la pile
    FLD   ST(i)              Pousse une copie de ST(i) sur la pile
    FILD  [mem16/32/64]      Pousse un entier converti en float80
    FLDZ                     Pousse +0.0
    FLD1                     Pousse +1.0
    FLDPI                    Pousse π
    FLDL2E                   Pousse log2(e)
    FLDL2T                   Pousse log2(10)
    FLDLG2                   Pousse log10(2)
    FLDLN2                   Pousse ln(2)
    FST   [mem32/64]         Stocke ST(0) sans dépiler
    FST   ST(i)              Copie ST(0) vers ST(i)
    FSTP  [mem32/64/80]      Stocke ST(0) et dépile
    FSTP  ST(i)              Copie + dépile
    FIST  [mem16/32]         Stocke ST(0) en entier (tronqué selon mode arrondi)
    FISTP [mem16/32/64]      Stocke + dépile
    FISTTP [mem16/32/64]     Stocke en tronquant vers zéro (SSE3)

  ── Arithmétique ──────────────────────────────────────────────────────────────────
    FADD  ST(0), ST(i)       ST(0) += ST(i)
    FADD  [mem32/64]         ST(0) += [mem]
    FADDP ST(i), ST(0)       ST(i) += ST(0) puis dépile
    FIADD [mem16/32]         ST(0) += entier[mem]
    FSUB  ST(0), ST(i)       ST(0) -= ST(i)
    FSUB  [mem]              ST(0) -= [mem]
    FSUBP                    ST(i) -= ST(0) puis dépile
    FSUBR                    ST(0) = ST(i) - ST(0)  (soustraction inversée)
    FMUL  ST(0), ST(i)       ST(0) *= ST(i)
    FMUL  [mem]
    FMULP                    ST(i) *= ST(0) puis dépile
    FDIV  ST(0), ST(i)       ST(0) /= ST(i)
    FDIV  [mem]
    FDIVP                    ST(i) /= ST(0) puis dépile
    FDIVR                    ST(0) = ST(i) / ST(0)  (division inversée)
    FABS                     ST(0) ← |ST(0)|
    FCHS                     ST(0) ← -ST(0)
    FSQRT                    ST(0) ← √ST(0)
    FRNDINT                  ST(0) ← round(ST(0)) selon FPCW
    FSCALE                   ST(0) ← ST(0) × 2^trunc(ST(1))
    FPREM                    ST(0) ← ST(0) mod ST(1) (partiel)
    FPREM1                   ST(0) ← ST(0) mod ST(1) (IEEE 754)
    F2XM1                    ST(0) ← 2^ST(0) - 1  (ST(0) ∈ [-1;+1])
    FYL2X                    ST(1) ← ST(1) × log2(ST(0)) puis dépile
    FYL2XP1                  ST(1) ← ST(1) × log2(ST(0)+1) puis dépile
    FPATAN                   ST(1) ← atan2(ST(1), ST(0)) puis dépile
    FPTAN                    Calcule tan(ST(0)) → ST(0)=tan, empile +1.0
    FSINCOS                  ST(0) → sin(ST(0)); empile cos
    FSIN                     ST(0) ← sin(ST(0))
    FCOS                     ST(0) ← cos(ST(0))
    FXTRACT                  ST(0) → exposant+mantisse (deux éléments)

  ── Comparaisons ──────────────────────────────────────────────────────────────────
    FCOM   ST(i)/[mem]       Compare ST(0) avec ST(i), met C0/C2/C3
    FCOMP  ST(i)/[mem]       Compare + dépile
    FCOMPP                   Compare ST(0) avec ST(1), dépile deux fois
    FUCOM  ST(i)             Unordered compare (gère les NaN)
    FUCOMP ST(i)             Unordered compare + dépile
    FUCOMPP                  Unordered compare + dépile deux fois
    FCOMI  ST(0), ST(i)      Compare et met EFLAGS directement (pas C0/C3) (P6+)
    FCOMIP ST(0), ST(i)      Compare + dépile + met EFLAGS
    FUCOMI ST(0), ST(i)      Unordered + met EFLAGS
    FUCOMIP ST(0), ST(i)     Unordered + dépile + met EFLAGS
    FTST                     Compare ST(0) avec 0.0
    FXAM                     Examine ST(0) (classe NaN/inf/dénormal/etc.)

  ── Contrôle de la pile et état ───────────────────────────────────────────────────
    FXCH  ST(i)              Échange ST(0) et ST(i)
    FFREE ST(i)              Marque ST(i) comme vide
    FDECSTP                  Décrémente le pointeur de pile FPU
    FINCSTP                  Incrémente le pointeur de pile FPU
    FNCLEX / FCLEX           Efface les exceptions FPU
    FNSTENV [mem]            Sauvegarde l'environnement FPU (28 octets)
    FLDENV  [mem]            Restaure l'environnement FPU
    FNSAVE  [mem]            Sauvegarde état FPU complet (94/108 octets)
    FRSTOR  [mem]            Restaure état FPU complet
    FNSTSW  AX               Stocke FPSW dans AX
    FNSTSW  [mem16]          Stocke FPSW en mémoire
    FNSTCW  [mem16]          Stocke FPCW en mémoire
    FLDCW   [mem16]          Charge FPCW depuis mémoire
    FNINIT / FINIT           Initialise le FPU (équiv. FNCLEX+reset pile+FPCW=037Fh)
    WAIT  / FWAIT            Attend que le FPU termine (synchronisation CPU↔FPU)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions SSE / SSE2 / SSE3 / SSSE3 / SSE4  (128 bits XMM)            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : SIMD 128 bits sur registres XMM. Scalaire (un élément) ou packed.
  POURQUOI     : Vectorisation de boucles, DSP, images, sons, chiffrement.
  CONTEXTE     : Présents sur tout CPU x86-64 moderne. Base de l'ABI flottante.
  NOTATION     : xmmN = registre XMM. ps=packed single, pd=packed double,
                 ss=scalar single, sd=scalar double, epi=entier signé, epu=non-signé.

  ── MOV SSE ───────────────────────────────────────────────────────────────────────
    MOVAPS xmm, xmm/[mem]   Déplace 128 bits alignés (float32×4)  — ALIGN 16
    MOVUPS xmm, xmm/[mem]   Déplace 128 bits non-alignés
    MOVAPD xmm, xmm/[mem]   Déplace 128 bits alignés (float64×2)
    MOVUPD xmm, xmm/[mem]   Déplace 128 bits non-alignés
    MOVSS  xmm, xmm/[mem32] Déplace 32 bits (1 float)
    MOVSD  xmm, xmm/[mem64] Déplace 64 bits (1 double)
    MOVDQA xmm, xmm/[mem]   Déplace 128 bits entiers alignés
    MOVDQU xmm, xmm/[mem]   Déplace 128 bits entiers non-alignés
    MOVQ   xmm, reg64/[mem] Déplace 64 bits
    MOVD   xmm, reg32/[mem] Déplace 32 bits
    LDDQU  xmm, [mem]       Charge 128 bits non-alignés (SSE3, croise limites cache)
    MOVNTPS [mem], xmm      Store non-temporal (bypass cache) float32×4
    MOVNTPD [mem], xmm      Store non-temporal float64×2
    MOVNTDQ [mem], xmm      Store non-temporal entiers 128 bits
    MOVNTDQA xmm, [mem]     Load non-temporal (SSE4.1)

  ── Arithmétique packed float32 (SSE) ────────────────────────────────────────────
    ADDPS  xmm, xmm/[mem]   4 additions float32 en parallèle
    SUBPS  xmm, xmm/[mem]   4 soustractions
    MULPS  xmm, xmm/[mem]   4 multiplications
    DIVPS  xmm, xmm/[mem]   4 divisions
    SQRTPS xmm, xmm/[mem]   4 racines carrées
    RSQRTPS xmm, xmm/[mem]  4 approximations 1/√x (~12 bits précision)
    RCPPS   xmm, xmm/[mem]  4 approximations 1/x
    MAXPS  xmm, xmm/[mem]   4 max(a,b)
    MINPS  xmm, xmm/[mem]   4 min(a,b)
    ANDPS  xmm, xmm/[mem]   AND 128 bits (masquage float)
    ANDNPS xmm, xmm/[mem]   ANDNOT 128 bits
    ORPS   xmm, xmm/[mem]   OR  128 bits
    XORPS  xmm, xmm/[mem]   XOR 128 bits

  ── Arithmétique scalaire float32 (SSE) ──────────────────────────────────────────
    ADDSS  xmm, xmm/[mem]   1 addition float32 (bits 31:0, préserve le reste)
    SUBSS  xmm, xmm/[mem]
    MULSS  xmm, xmm/[mem]
    DIVSS  xmm, xmm/[mem]
    SQRTSS xmm, xmm/[mem]
    MAXSS  xmm, xmm/[mem]
    MINSS  xmm, xmm/[mem]

  ── Arithmétique packed/scalaire float64 (SSE2) ──────────────────────────────────
    ADDPD / ADDSD            2 additions double / 1 addition scalaire
    SUBPD / SUBSD            Soustraction
    MULPD / MULSD            Multiplication
    DIVPD / DIVSD            Division
    SQRTPD / SQRTSD          Racine carrée
    MAXPD / MAXSD / MINPD / MINSD
    ANDPD / ANDNPD / ORPD / XORPD

  ── Conversions SSE ───────────────────────────────────────────────────────────────
    CVTSS2SD xmm, xmm/[mem32]  float32 → float64
    CVTSD2SS xmm, xmm/[mem64]  float64 → float32
    CVTPS2PD xmm, xmm/[mem64]  2×float32 → 2×float64
    CVTPD2PS xmm, xmm/[mem]    2×float64 → 2×float32
    CVTSS2SI reg32, xmm/[mem]   float32 → int32 (arrondi selon MXCSR)
    CVTSS2SI reg64, xmm/[mem]   float32 → int64
    CVTSD2SI reg32/64, xmm/[mem] float64 → int32/64
    CVTSI2SS xmm, reg32/64      int32/64 → float32
    CVTSI2SD xmm, reg32/64      int32/64 → float64
    CVTTSS2SI reg, xmm/[mem]    float32 → int32/64 (troncature vers zéro)
    CVTTSD2SI reg, xmm/[mem]    float64 → int32/64 (troncature vers zéro)
    CVTPS2DQ xmm, xmm/[mem]     4×float32 → 4×int32
    CVTDQ2PS xmm, xmm/[mem]     4×int32 → 4×float32
    CVTTPD2DQ xmm, xmm/[mem]    2×float64 → 2×int32 (troncature)
    CVTDQ2PD xmm, xmm/[mem]     2×int32 → 2×float64

  ── Comparaisons SSE ──────────────────────────────────────────────────────────────
    CMPPS xmm, xmm/[mem], imm8  Comparaison vectorielle (imm8: 0=EQ,1=LT,2=LE,4=NEQ,5=NLT,6=NLE)
    CMPSS xmm, xmm/[mem], imm8  Comparaison scalaire float32
    CMPPD xmm, xmm/[mem], imm8  Comparaison vectorielle double
    CMPSD xmm, xmm/[mem], imm8  Comparaison scalaire double
    COMISS  xmm, xmm/[mem]      Compare float32 scalaire → ZF/PF/CF (EFLAGS)
    COMISD  xmm, xmm/[mem]      Compare float64 scalaire → EFLAGS
    UCOMISS xmm, xmm/[mem]      Unordered compare float32 → EFLAGS
    UCOMISD xmm, xmm/[mem]      Unordered compare float64 → EFLAGS

  ── Instructions entières SSE2 ───────────────────────────────────────────────────
    PADDB/W/D/Q xmm, xmm/[mem]  Addition entière packed (8/16/32/64 bits)
    PSUBB/W/D/Q xmm, xmm/[mem]  Soustraction entière packed
    PADDSB/SW   xmm, xmm/[mem]  Addition signée avec saturation
    PADDUSB/USW xmm, xmm/[mem]  Addition non-signée avec saturation
    PSUBSB/SW   xmm, xmm/[mem]  Soustraction signée avec saturation
    PSUBUSB/USW xmm, xmm/[mem]  Soustraction non-signée avec saturation
    PMULLW      xmm, xmm/[mem]  Mul 16 bits × 16 bits → 16 bits bas
    PMULHW      xmm, xmm/[mem]  Mul 16 bits signée → 16 bits hauts
    PMULHUW     xmm, xmm/[mem]  Mul 16 bits non-signée → 16 bits hauts
    PMULD/PMULLD xmm, xmm/[mem] Mul 32 bits → 32 bits (SSE4.1)
    PMULDQ      xmm, xmm/[mem]  2×int32 × 2×int32 → 2×int64
    PAND/PANDN/POR/PXOR xmm, xmm/[mem]  Logique entière 128 bits
    PCMPEQB/W/D/Q xmm, xmm/[mem] Comparaison égalité (masque 0xFF ou 0x00)
    PCMPGTB/W/D/Q xmm, xmm/[mem] Comparaison > signé
    PMINUB/SW/UW/SD/UD xmm, xmm  Min packed (diverses variantes)
    PMAXUB/SW/UW/SD/UD xmm, xmm  Max packed
    PSLLW/D/Q xmm, xmm/imm8     Décalage gauche logique packed
    PSRLW/D/Q xmm, xmm/imm8     Décalage droite logique packed
    PSRAW/D   xmm, xmm/imm8     Décalage droite arithmétique packed
    PSLLDQ    xmm, imm8          Décalage gauche octet (shift du registre entier)
    PSRLDQ    xmm, imm8          Décalage droite octet
    PUNPCKLBW/WD/DQ xmm, xmm    Entrelace octets/mots/dwords bas
    PUNPCKHBW/WD/DQ xmm, xmm    Entrelace octets/mots/dwords hauts
    PACKSS/US WB/DW xmm, xmm    Packing avec saturation
    PAVGB/W    xmm, xmm          Moyenne non-signée packed
    PSADBW     xmm, xmm          Somme des différences absolues (SAD)

  ── Shuffle et permutation ────────────────────────────────────────────────────────
    SHUFPS  xmm, xmm/[mem], imm8  Mélange float32 (imm8 = sélecteurs 2 bits × 4)
    SHUFPD  xmm, xmm/[mem], imm8  Mélange float64
    PSHUFD  xmm, xmm/[mem], imm8  Mélange int32×4
    PSHUFHW xmm, xmm/[mem], imm8  Mélange 4 mots hauts
    PSHUFLW xmm, xmm/[mem], imm8  Mélange 4 mots bas
    PSHUFB  xmm, xmm/[mem]        Mélange octet-par-octet via masque (SSSE3)
    UNPCKLPS/UNPCKHPS xmm, xmm    Entrelace float32 bas/hauts
    UNPCKLPD/UNPCKHPD xmm, xmm    Entrelace float64 bas/hauts
    MOVLHPS xmm, xmm              Déplace partie basse dans la haute
    MOVHLPS xmm, xmm              Déplace partie haute dans la basse
    INSERTPS xmm, xmm/[mem], imm8 Insère un float32 à une position (SSE4.1)
    EXTRACTPS reg/[mem], xmm, imm8 Extrait un float32 (SSE4.1)
    PINSRB/W/D/Q xmm, reg/[mem], imm8  Insère entier dans XMM (SSE4.1)
    PEXTRB/W/D/Q reg/[mem], xmm, imm8  Extrait entier depuis XMM (SSE4.1)
    BLENDPS/BLENDPD xmm,xmm,imm8  Blend conditionnel (SSE4.1)
    BLENDVPS/BLENDVPD xmm,xmm,xmm0 Blend conditionnel par masque variable (SSE4.1)
    PBLENDW  xmm, xmm, imm8       Blend mots 16 bits (SSE4.1)
    PBLENDVB xmm, xmm, xmm0       Blend octets (SSE4.1)

  ── Dot product et horizontal (SSE3/SSSE3/SSE4) ─────────────────────────────────
    HADDPS xmm, xmm/[mem]   Addition horizontale float32 (SSE3)
    HSUBPS xmm, xmm/[mem]   Soustraction horizontale float32
    HADDPD xmm, xmm/[mem]   Addition horizontale float64
    HSUBPD xmm, xmm/[mem]   Soustraction horizontale float64
    ADDSUBPS xmm, xmm/[mem] Alternance add/sub float32 (SSE3)
    ADDSUBPD xmm, xmm/[mem] Alternance add/sub float64
    PHADDW/D/SW xmm, xmm    Addition horizontale entière (SSSE3)
    PHSUBW/D/SW xmm, xmm    Soustraction horizontale entière
    PMADDUBSW xmm, xmm      Mul+accumule octets non-signés avec mots signés
    PMULHRSW  xmm, xmm      Mul arrondie mots signés
    PABSB/W/D xmm, xmm      Valeur absolue packed (SSSE3)
    PALIGNR   xmm, xmm, imm8 Concatène 2×128 bits et extrait 128 bits alignés
    DPPS  xmm, xmm/[mem], imm8  Dot product float32 (SSE4.1)
    DPPD  xmm, xmm/[mem], imm8  Dot product float64 (SSE4.1)
    MPSADBW xmm, xmm/[mem], imm8 Somme SAD multiples (SSE4.1)

  ── Instructions SSE4.2 ───────────────────────────────────────────────────────────
    PCMPESTRI xmm, xmm/[mem], imm8  Compare chaînes explicite, retourne index (RCX)
    PCMPESTRM xmm, xmm/[mem], imm8  Compare chaînes explicite, retourne masque (XMM0)
    PCMPISTRI xmm, xmm/[mem], imm8  Compare chaînes implicite, retourne index
    PCMPISTRM xmm, xmm/[mem], imm8  Compare chaînes implicite, retourne masque
    PCMPGTQ   xmm, xmm/[mem]        Comparaison > int64×2
    CRC32     reg, reg/[mem]         Calcul CRC-32C (Castagnoli)

  ── AES-NI (accélération AES matérielle) ─────────────────────────────────────────
    AESENC      xmm, xmm/[mem]      Tour AES (ShiftRows+SubBytes+MixCols+AddKey)
    AESENCLAST  xmm, xmm/[mem]      Dernier tour AES (sans MixColumns)
    AESDEC      xmm, xmm/[mem]      Tour AES inverse
    AESDECLAST  xmm, xmm/[mem]      Dernier tour inverse
    AESIMC      xmm, xmm/[mem]      InvMixColumns (pour préparer les sous-clés)
    AESKEYGENASSIST xmm, xmm, imm8  Génération d'un tour de clé

  ── PCLMULQDQ (multiplication carry-less) ────────────────────────────────────────
    PCLMULQDQ xmm, xmm/[mem], imm8  Mul carry-less 64×64→128 bits (GCM, CRC)

  ── Prefetch ─────────────────────────────────────────────────────────────────────
    PREFETCHT0  [mem]        Précharge en L1/L2/L3
    PREFETCHT1  [mem]        Précharge en L2/L3
    PREFETCHT2  [mem]        Précharge en L3
    PREFETCHNTA [mem]        Précharge non-temporel (minimal pollution cache)
    PREFETCHWT1 [mem]        Précharge en écriture L2 (Intel)
    PREFETCHW   [mem]        Précharge en écriture (AMD)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions AVX / AVX2  (256 bits YMM)                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Extensions AVX (256 bits) et AVX2 (entiers 256 bits). Encodage VEX.
  POURQUOI     : Doublement du débit SIMD vs SSE. 3 opérandes non-destructives.
  CONTEXTE     : Deep learning, traitement d'image, audio professionnel.
  NOTE         : VEX.128 = XMM (zéro-étend vers YMM bits 255:128). VEX.256 = YMM.
                 Les mnémoniques AVX commencent souvent par V (VADDPS, VMOVAPS, etc.)

  ── Déplacement YMM ───────────────────────────────────────────────────────────────
    VMOVAPS ymm, ymm/[mem]   Déplace 256 bits alignés
    VMOVUPS ymm, ymm/[mem]   Déplace 256 bits non-alignés
    VMOVDQA ymm, ymm/[mem]   Entiers alignés
    VMOVDQU ymm, ymm/[mem]   Entiers non-alignés
    VMOVNTPS [mem], ymm      Store non-temporal 256 bits

  ── Arithmétique AVX (forme 3 opérandes) ─────────────────────────────────────────
    VADDPS  ymm, ymm, ymm/[mem]   dst ← src1 + src2  (8×float32)
    VSUBPS  ymm, ymm, ymm/[mem]   dst ← src1 - src2
    VMULPS  ymm, ymm, ymm/[mem]   dst ← src1 × src2
    VDIVPS  ymm, ymm, ymm/[mem]   dst ← src1 / src2
    VSQRTPS ymm, ymm/[mem]        dst ← √src
    VMAXPS / VMINPS ymm, ymm, ymm
    VADDPD / VSUBPD / VMULPD / VDIVPD  (4×float64)
    VMULSS / VADDSS / VSUBSS / VDIVSS / VSQRTSS  (scalaire 3 opérandes)
    VMULSD / VADDSD / VSUBSD / VDIVSD / VSQRTSD

  ── FMA — Fused Multiply-Add (AVX2 / FMA3) ───────────────────────────────────────
  REQUIERT : CPUID.FMA.  Trois variantes : 132, 213, 231 (numérotation des opérandes)
    VFMADD132PS  ymm, ymm, ymm/[mem]  dst ← dst×src3 + src2  (packed single)
    VFMADD213PS  ymm, ymm, ymm/[mem]  dst ← src2×dst + src3
    VFMADD231PS  ymm, ymm, ymm/[mem]  dst ← src2×src3 + dst
    VFMSUB132PS  ...                  dst ← dst×src3 - src2
    VFNMADD132PS ...                  dst ← -(dst×src3) + src2
    VFNMSUB132PS ...                  dst ← -(dst×src3) - src2
    (Variantes PD, SS, SD disponibles. Total: 36 mnémoniques FMA3)
    VFMADDSUB132PS ymm, ymm, ymm      Alternance fusionné mul-add / mul-sub

  ── Entiers AVX2 ──────────────────────────────────────────────────────────────────
    VPADDQ/D/W/B  ymm, ymm, ymm/[mem]  Addition entière packed 256 bits
    VPSUBQ/D/W/B  ymm, ymm, ymm/[mem]  Soustraction
    VPMULLW/LD    ymm, ymm, ymm/[mem]  Multiplication entière
    VPAND/VPOR/VPXOR/VPANDN ymm, ymm, ymm  Logique
    VPCMPEQB/W/D/Q ymm, ymm, ymm       Comparaison égalité
    VPCMPGTB/W/D/Q ymm, ymm, ymm       Comparaison > signé
    VPSLLW/D/Q    ymm, ymm, xmm/imm8   Décalages packed
    VPSRLW/D/Q    ymm, ymm, xmm/imm8
    VPSRAW/D      ymm, ymm, xmm/imm8

  ── Gather / Scatter (AVX2) ──────────────────────────────────────────────────────
    VGATHERDPS xmm, [base+xmm*scale], xmm   Gather float32 avec indices 32 bits
    VGATHERQPS xmm, [base+xmm*scale], xmm   Gather float32 avec indices 64 bits
    VGATHERDPD ymm, [base+xmm*scale], ymm   Gather float64 avec indices 32 bits
    VGATHERQPD ymm, [base+ymm*scale], ymm   Gather float64 avec indices 64 bits
    VPGATHERDD xmm, [base+xmm*scale], xmm   Gather int32
    VPGATHERDQ ymm, [base+xmm*scale], ymm   Gather int64

  ── Permutations et shuffles AVX/AVX2 ────────────────────────────────────────────
    VPERMILPS ymm, ymm, ymm/imm8    Permute float32 intra-128b (contrôle par lane)
    VPERMILPD ymm, ymm, ymm/imm8    Permute float64 intra-128b
    VPERM2F128 ymm, ymm, ymm, imm8  Permute les deux lanes 128 bits
    VPERM2I128 ymm, ymm, ymm, imm8  Permute entiers deux lanes
    VPERMD    ymm, ymm, ymm         Permute int32 (indices arbitraires, AVX2)
    VPERMPS   ymm, ymm, ymm         Permute float32 (indices arbitraires)
    VPERMQ    ymm, ymm, imm8        Permute int64
    VPERMPD   ymm, ymm, imm8        Permute float64
    VPSHUFB   ymm, ymm, ymm/[mem]   Shuffle octets 256 bits (AVX2)
    VPUNPCKLQDQ ymm, ymm, ymm       Entrelace quadmots bas

  ── Broadcast ────────────────────────────────────────────────────────────────────
    VBROADCASTSS  ymm, [mem32]       Diffuse 1 float32 dans les 8 éléments
    VBROADCASTSD  ymm, [mem64]       Diffuse 1 float64 dans les 4 éléments
    VBROADCASTF128 ymm, [mem128]     Diffuse 128 bits dans les 2 lanes
    VPBROADCASTB/W/D/Q ymm, xmm/[mem] Diffuse entier (AVX2)

  ── Masking et extraction de lanes ───────────────────────────────────────────────
    VINSERTF128  ymm, ymm, xmm/[mem], imm8  Insère 128 bits dans une lane
    VEXTRACTF128 xmm/[mem], ymm, imm8       Extrait 128 bits d'une lane
    VINSERTI128  ymm, ymm, xmm/[mem], imm8  Insère lane entier
    VEXTRACTI128 xmm/[mem], ymm, imm8       Extrait lane entier
    VMASKMOVPS   ymm, ymm, [mem]            Load conditionnel par masque
    VMASKMOVPD   ymm, ymm, [mem]
    VPMASKMOVD   ymm, ymm, [mem]            Load/store entier conditionnel (AVX2)
    VPMASKMOVQ   ymm, ymm, [mem]
    VTESTPS      ymm, ymm/[mem]             Test bits de signe → ZF/CF
    VTESTPD      ymm, ymm/[mem]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions AVX-512  (512 bits ZMM + masques K)                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Extension SIMD 512 bits sur 32 registres ZMM. Encodage EVEX.
                 Masquage par registres K0-K7. Variantes multiples de sous-ensembles.
  POURQUOI     : HPC, IA, traitement de données massif (jusqu'à 16 float32 simultanés).
  CONTEXTE     : Intel Skylake-X, Ice Lake, AMD Zen 4+.
  SOUS-ENSEMBLES :
    AVX-512F     Foundation — Instructions de base (obligatoire avec AVX-512)
    AVX-512DQ    Doubleword/Quadword — Opérations 32/64 bits supplémentaires
    AVX-512BW    Byte/Word — Opérations 8/16 bits
    AVX-512VL    Vector Length — Instructions 128/256 bits avec EVEX
    AVX-512CD    Conflict Detection — Détection de conflits pour gather/scatter
    AVX-512IFMA  Integer Fused Multiply-Add 52 bits
    AVX-512VBMI  Vector Byte Manipulation
    AVX-512VBMI2 Byte/Word Compression/Expansion
    AVX-512VNNI  Vector Neural Network Instructions (int8/16 dot products)
    AVX-512BITALG Bit Algorithms (POPCNT packed)
    AVX-512VPOPCNTDQ  POPCNT packed 32/64 bits
    AVX-512VP2INTERSECT  Intersection de vecteurs
    AVX-512BF16  BFloat16 (Intel Cooper Lake)
    AVX-512FP16  Float16 (Intel Sapphire Rapids)

  ── Syntaxe EVEX et masquage ─────────────────────────────────────────────────────
    VADDPS zmm1 {k1}, zmm2, zmm3          Masquage merge (k1: seuls les bits 1 sont écrits)
    VADDPS zmm1 {k1}{z}, zmm2, zmm3       Masquage zeroing (bits 0 → 0)
    VADDPS zmm1 {k1}, zmm2, zmm3, {rn-sae} Contrôle arrondi par instruction
    VADDPS zmm1, zmm2, zmm3               Sans masque (k0 implicite)

  ── Contrôle arrondi et SAE ───────────────────────────────────────────────────────
    {rn-sae}   Round to Nearest + Suppress All Exceptions
    {rd-sae}   Round Down (floor)
    {ru-sae}   Round Up (ceil)
    {rz-sae}   Round toward Zero (trunc)
    {sae}      Suppress All Exceptions seulement (sans changer l'arrondi)

  ── Instructions AVX-512F de base ────────────────────────────────────────────────
    VMOVAPS zmm {k}, zmm/[mem]       Déplace 512 bits avec masque
    VADDPS  zmm {k}, zmm, zmm/[mem]  16 additions float32
    VADDPD  zmm {k}, zmm, zmm/[mem]  8 additions float64
    VMULPS/VDIVPS/VSQRTPS zmm {k}, ...
    VFMADD213PS zmm {k}, zmm, zmm    FMA avec masque
    VPTERNLOGD zmm {k}, zmm, zmm/[mem], imm8  Ternaire logique 3 opérandes
    VPTERNLOGQ zmm {k}, zmm, zmm/[mem], imm8
    VPCMPD   k, zmm, zmm/[mem], imm8  Comparaison → registre K (pas XMM)
    VPCMPUD  k, zmm, zmm/[mem], imm8  Comparaison non-signée → K
    VPCMPEQD k {k}, zmm, zmm/[mem]   Comparaison égalité → K
    VPMOVD2M k, zmm                   Extrait bits de signe → K
    VPMOVM2D zmm, k                   Diffuse K dans éléments (0/-1)
    KANDW/D/Q/B k, k, k               AND entre registres K
    KORW/D/Q/B  k, k, k               OR entre registres K
    KXORW/D/Q/B k, k, k
    KNOTW/D/Q/B k, k
    KMOVW/D/Q/B k, reg/[mem]          Déplace registre K
    KORTESTW/D/Q/B k, k               Test OR (→ ZF/CF)
    KTESTW/D/Q/B   k, k               Test AND (→ ZF/CF)
    VBROADCASTSS zmm {k}, xmm/[mem32] Diffuse 1 float32 dans 16 slots
    VBROADCASTSD zmm {k}, xmm/[mem64] Diffuse 1 float64 dans 8 slots
    VPBROADCASTD zmm {k}, xmm/[mem32] Diffuse int32
    VPBROADCASTQ zmm {k}, xmm/[mem64] Diffuse int64
    VSCATTERDPS [base+zmm*scale]{k}, zmm  Scatter float32
    VGATHERDPS  zmm{k}, [base+zmm*scale]  Gather float32 avec K (nouveau format AVX512)
    VPCONFLICTD zmm {k}, zmm/[mem]    Détecte conflits d'index gather/scatter
    VPLZCNTD    zmm {k}, zmm/[mem]    LZCNT packed 32 bits
    VPOPCNTD    zmm {k}, zmm/[mem]    POPCNT packed 32 bits (AVX512VPOPCNTDQ)
    VPCOMPRESSD zmm/[mem]{k}, zmm     Compression sélective d'éléments
    VPEXPANDD   zmm{k}, zmm/[mem]     Expansion sélective d'éléments
    VCOMPRESSPS zmm/[mem]{k}, zmm     Compression float32
    VEXPANDPS   zmm{k}, zmm/[mem]     Expansion float32
    VPERMQ   zmm{k}, zmm, zmm/imm8   Permute int64 (indices arbitraires)
    VPERMI2D zmm{k}, zmm, zmm/[mem]  Permute avec table de deux vecteurs


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions de Synchronisation et Mémoire                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Barrières mémoire, atomicité, cohérence cache.
  POURQUOI     : Programmation multi-thread correcte, éviter les races conditions.
  CONTEXTE     : Spinlocks, mutex, queues lock-free, communication entre cores.

  ── Préfixe LOCK ─────────────────────────────────────────────────────────────────
  NOTE : LOCK est un préfixe (0xF0) qui rend l'instruction suivante atomique.
         S'applique à : ADD, ADC, AND, BTC, BTR, BTS, CMPXCHG, CMPXCHG8B/16B,
                        DEC, INC, NEG, NOT, OR, SBB, SUB, XOR, XADD, XCHG.
    LOCK ADD  [mem], reg     Addition atomique
    LOCK XADD [mem], reg     Fetch-and-add atomique
    LOCK CMPXCHG [mem], reg  Compare-and-swap atomique
    LOCK INC  [mem]          Incrément atomique
    LOCK DEC  [mem]          Décrément atomique
    LOCK BTS  [mem], reg     Bit test-and-set atomique
    LOCK XCHG [mem], reg     Échange atomique (LOCK implicite sur XCHG+mémoire)

  ── Barrières mémoire ────────────────────────────────────────────────────────────
    MFENCE     Memory Fence : attend la completion de TOUS les loads et stores précédents
    SFENCE     Store Fence  : attend la completion de tous les stores précédents
    LFENCE     Load Fence   : attend la completion de tous les loads précédents
               Note : sur x86, TSO (Total Store Order) rend LFENCE/SFENCE rarement nécessaires
               MFENCE est surtout utile avec NT stores ou pour interagir avec IO.

  ── Opérations atomiques spéciales ───────────────────────────────────────────────
    XCHG  [mem], reg         Échange atomique (LOCK implicite)
    CMPXCHG [mem], reg       Compare-and-swap : si [mem]=RAX alors [mem]←reg
    CMPXCHG8B  [mem64]       CAS 64 bits  : EDX:EAX vs [mem64]
    CMPXCHG16B [mem128]      CAS 128 bits : RDX:RAX vs [mem128]  (LOCK requis)
    XADD  [mem], reg         Fetch-and-add : reg←[mem]; [mem]←[mem]+reg

  ── Hints de spéculation et sécurité ─────────────────────────────────────────────
    LFENCE                   Barrière de spéculation (Spectre mitigation)
    ENDBR64                  End Branch 64 (CET/IBT - Indirect Branch Tracking)
    ENDBR32                  End Branch 32 (CET)
    SERIALIZE                Instruction de sérialisation complète (Intel Alder Lake+)

  EXEMPLES :
    LOCK INC DWORD PTR [counter]      ; Compteur atomique
    LOCK CMPXCHG [ptr], RBX           ; CAS : échange si ptr == RAX
    LOCK XADD [total], EAX            ; Fetch-and-add : EAX = ancien [total]
    MFENCE                            ; Barrière totale (ex: avant flag publication)
    SFENCE                            ; Barrière stores (ex: avec NT stores)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [ins]  Instructions Miscellaneous                                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  ── CPUID — Interroge le processeur ──────────────────────────────────────────────
    CPUID    EAX=feuille, ECX=sous-feuille → EAX:EBX:ECX:EDX remplis
  FEUILLES PRINCIPALES :
    EAX=0   : Nb max feuilles basiques, "GenuineIntel" / "AuthenticAMD" en EBX:EDX:ECX
    EAX=1   : Modèle, family, stepping (EAX). Feature flags basiques (ECX,EDX).
              ECX[0]=SSE3, ECX[5]=VMX, ECX[19]=SSE4.1, ECX[20]=SSE4.2, ECX[28]=AVX
              EDX[25]=SSE, EDX[26]=SSE2, EDX[28]=HTT, EDX[23]=MMX
    EAX=7   : Feature flags étendus (ECX=0→EBX:ECX:EDX, ECX=1→EAX)
              EBX[3]=BMI1, EBX[5]=AVX2, EBX[8]=BMI2, EBX[16]=AVX512F
    EAX=0Dh : XSAVE state (feuilles pour les composants sauvegardables)
    EAX=80000001h : Features AMD étendus (ECX: LZCNT, SSE4a. EDX: NX, LM=long mode)
    EAX=80000007h : TSC invariant (EDX[8]=1 si TSC non affecté par P-states)
    EAX=80000008h : Taille adresse physique (EAX[7:0]) et virtuelle (EAX[15:8])

  ── XSAVE state components ────────────────────────────────────────────────────────
    XCR0 bits gèrent quels composants sont sauvés/restaurés par XSAVE/XRSTOR.
    Bit 0 : x87 FPU         Bit 1 : SSE (XMM)       Bit 2 : AVX (YMM haut)
    Bit 5 : Opmask (K)      Bit 6 : ZMM_Hi256        Bit 7 : Hi16_ZMM

  ── RDRAND / RDSEED — Nombre aléatoire matériel ───────────────────────────────────
    RDRAND reg16/32/64       Lit un nb aléatoire depuis PRNG (DRNG). CF=1 si succès.
    RDSEED reg16/32/64       Lit depuis l'entropie matérielle brute (seed). CF=1 si succès.

  ── MOVDIR / MOVDIR64B — Store direct (streaming) ────────────────────────────────
    MOVDIRI   [mem], reg32/64     Store direct immédiat (atomique 4 ou 8 octets)
    MOVDIR64B reg64, [mem]        Charge 64 octets non-temporels (straming stores)

  ── ENQCMD / ENQCMDS — Enqueue Command ───────────────────────────────────────────
    ENQCMD  reg64, [mem]     Envoie commande 64 octets à un accélérateur (user mode)
    ENQCMDS reg64, [mem]     Idem privilégié

  ── SHA — Accélération SHA matérielle ────────────────────────────────────────────
    SHA1RNDS4   xmm, xmm/[mem], imm8  4 tours SHA-1
    SHA1NEXTE   xmm, xmm/[mem]        Prochaine valeur E SHA-1
    SHA1MSG1    xmm, xmm/[mem]        Message schedule SHA-1 étape 1
    SHA1MSG2    xmm, xmm/[mem]        Message schedule SHA-1 étape 2
    SHA256RNDS2 xmm, xmm/[mem]        2 tours SHA-256 (XMM0 implicite)
    SHA256MSG1  xmm, xmm/[mem]        Message schedule SHA-256 étape 1
    SHA256MSG2  xmm, xmm/[mem]        Message schedule SHA-256 étape 2

  ── GFNI — Galois Field NI ────────────────────────────────────────────────────────
    GF2P8MULB   xmm, xmm/[mem]       Multiplication dans GF(2^8) packed octets
    GF2P8AFFINEINVQB xmm, xmm, imm8  Transformation affine inverse GF
    GF2P8AFFINEQB    xmm, xmm, imm8  Transformation affine GF

  ── Manipulation adresses ─────────────────────────────────────────────────────────
    TZCNT/LZCNT/POPCNT  (voir section logique)
    ADOX / ADCX         (voir section arithmétique)
    XLATB               AL ← [RBX + AL]  (table de translation, héritage)

  ── Divers ────────────────────────────────────────────────────────────────────────
    BOUND reg, [mem]     Vérifie si reg ∈ [mem, mem+2] — Invalide en 64 bits (#UD)
    ENTER imm16, imm8    Crée un frame de pile (PUSH RBP + SUB RSP + ...)
    LEAVE               Détruit un frame de pile (MOV RSP,RBP + POP RBP)
    AAD / AAM / AAA / AAS  Héritage BCD — Invalides en 64 bits


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pfx]  Préfixes d'Instructions                                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Octets précédant l'opcode, qui modifient l'instruction.
  POURQUOI     : Adapter la taille des opérandes, activer des encodages étendus.
  CONTEXTE     : Générés automatiquement par l'assembleur, mais essentiels à comprendre.

  ── Préfixes Legacy (1 octet chacun, dans l'ordre : group4, group3, group2, group1) ─
    LOCK   (0xF0)  Rend l'instruction atomique (mémoire uniquement)
    REPNE  (0xF2)  Repeat while Not Equal / préfixe SIMD (utilisé pour REPNE SCAS, etc.)
    REP    (0xF3)  Repeat / préfixe SIMD (REPE). Aussi encodage de ENDBR64.
    CS:    (0x2E)  Hint prédiction de branchement non-pris (branch not-taken hint)
    SS:    (0x36)  Override segment SS (ignoré en 64b sauf pour la sémantique)
    DS:    (0x3E)  Hint prédiction branchement pris (branch taken hint)
    ES:    (0x26)  Override segment ES (ignoré en 64 bits)
    FS:    (0x64)  Override segment FS (NON ignoré — TLS Linux)
    GS:    (0x65)  Override segment GS (NON ignoré — TLS Windows/noyau)
    OSZ    (0x66)  Operand Size override : passe 32→16 bits (ou active encodages SSE2)
    ASZ    (0x67)  Address Size override : adressage 32 bits en mode 64 bits

  ── Préfixes REX (0x40–0x4F, 1 octet) ────────────────────────────────────────────
  NÉCESSAIRE pour : accéder aux registres R8-R15, SPL/BPL/SIL/DIL, ou opérandes 64b.
  FORMAT : 0100 W R X B
    REX.W (bit 3) = 1  : Opérandes 64 bits (REX.W=0 et OSZ absent = 32 bits par défaut)
    REX.R (bit 2) = 1  : Extension du champ reg du ModRM (reg → R8-R15)
    REX.X (bit 1) = 1  : Extension du champ index du SIB (index → R8-R15)
    REX.B (bit 0) = 1  : Extension du champ rm/base/opcode-reg (→ R8-R15)
    REX   (0x40)       : Présence seule permet d'accéder à SPL,BPL,SIL,DIL
  EXEMPLES :
    48 = 0100 1000 = REX.W        (opération 64 bits, reg/rm classiques)
    4C = 0100 1100 = REX.W + REX.R (opération 64b, champ reg = R8-R15)
    41 = 0100 0001 = REX.B         (champ rm/base = R8-R15)

  ── Préfixe VEX (2 ou 3 octets) ──────────────────────────────────────────────────
  UTILISÉ PAR : Instructions AVX, BMI, etc.
  VEX 2 octets (0xC5 + byte2) :
    byte2 : R̄ vvvv L pp
    R̄    : complément de REX.R
    vvvv : 2e opérande source (encodé inversé)
    L    : 0=128b (XMM), 1=256b (YMM)
    pp   : 00=none, 01=66, 10=F3, 11=F2 (legacy prefix simulé)
  VEX 3 octets (0xC4 + byte2 + byte3) :
    byte2 : R̄ X̄ B̄ mmmmm  (extension REX + table d'opcodes : 1=0F, 2=0F38, 3=0F3A)
    byte3 : W vvvv L pp

  ── Préfixe EVEX (4 octets) ──────────────────────────────────────────────────────
  UTILISÉ PAR : AVX-512.
  0x62 + P1 + P2 + P3
    P1 : R̄ X̄ B̄ R' 00 mm  (extension registres + table)
    P2 : W v̄vvv 1 pp
    P3 : z L' L b̄ V' aaa
    z   : zeroing masking (1 = zéro pour éléments non masqués)
    L'L : taille vecteur (00=128b, 01=256b, 10=512b)
    b   : broadcast ou contrôle arrondi par instruction (SAE)
    V'  : extension vvvv bit 4 (pour registres R16-R31)
    aaa : registre opmask (K0-K7, K0 = pas de masque)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [enc]  Encodage des Instructions — Format Binaire                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Structure binaire d'une instruction x86-64.
  POURQUOI     : Comprendre le code machine, désassembler, écrire un encodeur/décodeur.
  CONTEXTE     : Compilateurs, émulateurs, débogueurs, shellcode.

  STRUCTURE D'UNE INSTRUCTION (ordre en mémoire) :
  ┌──────────┬──────────┬──────────┬────────────────┬───────────┬────────────┐
  │ Préfixes │  Opcode  │  ModRM   │      SIB       │  Disp     │  Imm       │
  │ (0-4 oct)│ (1-3 oct)│ (0-1 oct)│   (0-1 oct)    │ (0,1,2,4) │ (0,1,2,4,8)│
  └──────────┴──────────┴──────────┴────────────────┴───────────┴────────────┘

  ── ModRM (1 octet) ───────────────────────────────────────────────────────────────
  FORMAT : mod(2 bits) reg/opcode(3 bits) r/m(3 bits)
    mod = 11 : opérande registre (r/m = numéro de registre)
    mod = 00 : adresse sans déplacement (sauf r/m=101 → disp32 pur)
    mod = 01 : adresse + déplacement 8 bits (signé)
    mod = 10 : adresse + déplacement 32 bits (signé)
    r/m = 100 : SIB octet présent (pour toute valeur de mod)
    r/m = 101 et mod=00 : [RIP + disp32]  (RIP-relative en 64 bits)

  NUMÉROS DE REGISTRES DANS ModRM/SIB :
    0=RAX/XMM0  1=RCX/XMM1  2=RDX/XMM2  3=RBX/XMM3
    4=RSP/XMM4  5=RBP/XMM5  6=RSI/XMM6  7=RDI/XMM7
    (REX.R/X/B étend à R8-R15 en ajoutant 8)

  ── SIB (1 octet, Scale-Index-Base) ──────────────────────────────────────────────
  FORMAT : scale(2 bits) index(3 bits) base(3 bits)
    scale : 00=×1, 01=×2, 10=×4, 11=×8
    index = 100 (RSP) : pas d'index (adresse = base seule ou base+disp)
    base  = 101 et mod=00 : pas de base (adresse = [index*scale + disp32])
  CALCUL : Adresse = base + index×scale + disp

  ── Préfixe REX en détail ────────────────────────────────────────────────────────
  FORMAT : 0100 W R X B
    W : 0=taille par défaut (32b), 1=64 bits
    R : extension bit 3 du champ reg de ModRM
    X : extension bit 3 du champ index du SIB
    B : extension bit 3 du champ r/m de ModRM, base du SIB, ou opcode reg

  ── Opcodes notables (1 octet) ────────────────────────────────────────────────────
    0x00–0x05   ADD
    0x08–0x0D   OR
    0x10–0x15   ADC
    0x18–0x1D   SBB
    0x20–0x25   AND
    0x28–0x2D   SUB
    0x30–0x35   XOR
    0x38–0x3D   CMP
    0x40–0x4F   REX préfixes
    0x50–0x57   PUSH reg (encodage court : opcode | reg)
    0x58–0x5F   POP reg  (encodage court)
    0x63        MOVSXD
    0x68        PUSH imm32
    0x69        IMUL reg, r/m, imm32
    0x6A        PUSH imm8 (sign-étendu à 64 bits)
    0x6B        IMUL reg, r/m, imm8
    0x70–0x7F   Jcc rel8 (court)
    0x80–0x83   ADD/OR/ADC/SBB/AND/SUB/XOR/CMP reg/mem, imm (groupe 1)
    0x84–0x85   TEST
    0x86–0x87   XCHG
    0x88–0x8B   MOV
    0x8D        LEA
    0x90        NOP (XCHG EAX,EAX)
    0x98        CBW/CWDE/CDQE
    0x99        CWD/CDQ/CQO
    0x9C        PUSHFQ
    0x9D        POPFQ
    0xA4–0xA5   MOVS
    0xA8–0xA9   TEST AL/RAX, imm
    0xAA–0xAB   STOS
    0xAC–0xAD   LODS
    0xAE–0xAF   SCAS
    0xB0–0xB7   MOV reg8, imm8 (encodage court)
    0xB8–0xBF   MOV reg, imm   (encodage court, 32b ou 64b selon REX.W)
    0xC0–0xC1   Décalages/rotations groupe 2 avec imm8
    0xC2        RET imm16
    0xC3        RET
    0xC6–0xC7   MOV mem, imm
    0xCC        INT 3 (breakpoint, 1 octet)
    0xCD        INT imm8
    0xD0–0xD3   Décalages/rotations groupe 2 ×1 ou CL
    0xE0–0xE2   LOOPNE/LOOPE/LOOP
    0xE3        JRCXZ rel8
    0xE8        CALL rel32
    0xE9        JMP rel32
    0xEB        JMP rel8
    0xF0        LOCK
    0xF2        REPNE
    0xF3        REP
    0xF4        HLT
    0xF5        CMC (Complement Carry Flag)
    0xF6–0xF7   TEST/NOT/NEG/MUL/IMUL/DIV/IDIV (groupe 3)
    0xF8        CLC (Clear Carry)
    0xF9        STC (Set Carry)
    0xFA        CLI
    0xFB        STI
    0xFC        CLD
    0xFD        STD
    0xFF        INC/DEC/CALL/JMP/PUSH mem (groupe 5)

  ── Opcodes 2 octets (0x0F prefix) ───────────────────────────────────────────────
    0x0F 0x0B   UD2
    0x0F 0x1F   NOP multi-octets (avec ModRM, utilisé pour alignment)
    0x0F 0x20   MOV reg, CRn
    0x0F 0x21   MOV reg, DRn
    0x0F 0x31   RDTSC
    0x0F 0x40–0x4F  CMOVcc
    0x0F 0x80–0x8F  Jcc rel32
    0x0F 0x90–0x9F  SETcc
    0x0F 0xA0   PUSH FS
    0x0F 0xA1   POP FS
    0x0F 0xA2   CPUID
    0x0F 0xA3   BT r/m, reg
    0x0F 0xA4–A5   SHLD
    0x0F 0xAB   BTS r/m, reg
    0x0F 0xAC–AD   SHRD
    0x0F 0xAE   FXSAVE/FXRSTOR/LDMXCSR/STMXCSR/LFENCE/MFENCE/SFENCE
    0x0F 0xAF   IMUL reg, r/m
    0x0F 0xB0–B1   CMPXCHG
    0x0F 0xB3   BTR
    0x0F 0xB6   MOVZX r, r/m8
    0x0F 0xB7   MOVZX r, r/m16
    0x0F 0xBA   BT/BTS/BTR/BTC r/m, imm8 (groupe 8)
    0x0F 0xBB   BTC r/m, reg
    0x0F 0xBC   BSF
    0x0F 0xBD   BSR
    0x0F 0xBE   MOVSX r, r/m8
    0x0F 0xBF   MOVSX r, r/m16
    0x0F 0xC0–C1   XADD
    0x0F 0xC7   CMPXCHG8B/16B (ModRM /1 et /6)
    0x0F 0xC8–CF   BSWAP reg

  EXEMPLES D'ENCODAGE :
    48 89 C1          → MOV RCX, RAX          (REX.W + opcode MOV r/m,r)
    48 8B 44 24 08    → MOV RAX, [RSP+8]      (REX.W + MOV r,r/m + ModRM + disp8)
    48 8D 04 8E       → LEA RAX, [RSI+RCX*4]  (REX.W + LEA + SIB: scale=2,idx=RCX,base=RSI)
    0F 84 xx xx xx xx → JE rel32               (2-octet opcode Jcc)
    C3                → RET                    (1 octet)
    48 B8 + 8 octets  → MOV RAX, imm64        (REX.W + encodage long, 10 octets total)


========================================================================================
  RÉCAPITULATIF — EXCEPTIONS x86-64
========================================================================================

  VECTEUR  MNÉMONIQUE  NOM                           CAUSE PRINCIPALE
  ──────────────────────────────────────────────────────────────────────────────────
    #DE  0   Division Error         DIV/IDIV : quotient hors plage ou division par 0
    #DB  1   Debug Exception        TF=1, breakpoint DR, instruction single-step
    #NMI 2   Non-Maskable Interrupt Erreur matérielle non masquable
    #BP  3   Breakpoint             INT 3 (opcode 0xCC)
    #OF  4   Overflow               INTO avec OF=1
    #BR  5   BOUND Range Exceeded   BOUND hors plage (invalide en 64b)
    #UD  6   Invalid Opcode         Instruction non reconnue, LOCK invalide
    #NM  7   Device Not Available   FPU/SSE utilisé sans FXSAVE (CR0.TS=1)
    #DF  8   Double Fault           Exception pendant le traitement d'une exception
    #TS  10  Invalid TSS            Erreur lors d'un changement de tâche
    #NP  11  Segment Not Present    Accès à un segment avec P=0
    #SS  12  Stack Fault            Pile invalide ou non présente
    #GP  13  General Protection     Violation de protection générale (accès ring 0 depuis user)
    #PF  14  Page Fault             Accès à une page non mappée ou sans permission
    #MF  16  Math Fault             Exception FPU x87 non masquée
    #AC  17  Alignment Check        Accès non aligné + CR0.AM=1 + CPL=3
    #MC  18  Machine Check          Erreur matérielle CPU (ECC, bus, etc.)
    #XM  19  SIMD FP Exception      Exception SSE/AVX non masquée dans MXCSR
    #VE  20  Virtualization         Violation dans un guest VMX
    #CP  21  Control Protection     Violation CET (shadow stack ou IBT)


========================================================================================
  RÉCAPITULATIF — REGISTRES MODÈLES SPÉCIFIQUES (MSR) IMPORTANTS
========================================================================================

  ADRESSE    NOM                  DESCRIPTION
  ──────────────────────────────────────────────────────────────────────────────────
  0xC0000080 IA32_EFER            LME(8)=Long Mode Enable, LMA(10)=Active, NXE(11)=NX bit
  0xC0000081 IA32_STAR            Sélecteurs de segment pour SYSCALL/SYSRET
  0xC0000082 IA32_LSTAR           RIP cible pour SYSCALL 64 bits
  0xC0000083 IA32_CSTAR           RIP cible pour SYSCALL 32 bits en mode compat.
  0xC0000084 IA32_FMASK           RFLAGS masqués lors du SYSCALL
  0xC0000100 IA32_FS_BASE         Base du segment FS (TLS Linux)
  0xC0000101 IA32_GS_BASE         Base du segment GS
  0xC0000102 IA32_KERNEL_GS_BASE  Base GS noyau (échangée par SWAPGS)
  0x10       IA32_TSC             Time Stamp Counter (accessible aussi via RDTSC)
  0x1B       IA32_APIC_BASE       Adresse de base de l'APIC local
  0x3A       IA32_FEATURE_CONTROL VMX Lock bit, VMX en SMX, VMX hors SMX
  0x174      IA32_SYSENTER_CS     Sélecteur CS pour SYSENTER
  0x175      IA32_SYSENTER_ESP    RSP pour SYSENTER
  0x176      IA32_SYSENTER_EIP    RIP pour SYSENTER
  0x277      IA32_PAT             Page Attribute Table (types de mémoire par page)
  0x48B      IA32_VMX_PROCBASED_CTLS2 Contrôles VMX secondaires
  0x8B       IA32_BIOS_SIGN_ID    ID mise à jour microcode
  0x48       IA32_SPEC_CTRL       Mitigation Spectre (IBRS, STIBP, SSBD)


========================================================================================
  RÉCAPITULATIF — NUMÉROS SYSCALL LINUX x86-64 (sélection)
========================================================================================

  NOTE : RAX = numéro syscall. Appel via SYSCALL. Retour dans RAX.
         Arguments : RDI, RSI, RDX, R10, R8, R9.

  RAX    NOM              RDI              RSI             RDX
  ──────────────────────────────────────────────────────────────────────────────────
    0    read             fd               buf*            count
    1    write            fd               buf*            count
    2    open             pathname*        flags           mode
    3    close            fd               —               —
    4    stat             pathname*        stat*           —
    5    fstat            fd               stat*           —
    9    mmap             addr             length          prot     (R10=flags,R8=fd,R9=off)
   10    mprotect         addr             length          prot
   11    munmap           addr             length          —
   12    brk              brk              —               —
   39    getpid           —                —               —
   57    fork             —                —               —
   59    execve           filename*        argv**          envp**
   60    exit             status           —               —
   62    kill             pid              sig             —
   63    uname            buf*             —               —
   102   getuid           —                —               —
   231   exit_group       status           —               —


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [arc]  Architecture x86-64 — Fonctionnement, Émulation et Reproduction            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Explication complète du fonctionnement interne de l'architecture
                 x86-64 et guide pratique pour l'émuler ou la reproduire.
  POURQUOI     : Comprendre un CPU permet d'écrire de meilleurs compilateurs, émulateurs,
                 hyperviseurs, débogueurs, sandboxes, et OS.
  CONTEXTE     : Concepteurs de systèmes, chercheurs en sécurité, auteurs d'émulateurs.

  ── 1. Modes de Fonctionnement ───────────────────────────────────────────────────
  DESCRIPTION  : Le CPU x86-64 supporte plusieurs modes d'exécution.

  MODES :
    Long Mode (64 bits)        Mode natif x86-64. Adresses 64 bits virtuelles.
                               Segmentation neutralisée (bases à 0).
                               Activé en mettant IA32_EFER.LME=1 + CR0.PG=1 + CR4.PAE=1.
    Compatibility Mode (32b)   Sous-mode de Long Mode. Code 32 bits dans un OS 64 bits.
                               Segment CS avec L=0. ABI 32 bits intacte.
    Legacy Protected (32 bits) Mode protégé 32 bits classique. Segmentation active.
    Virtual-8086               Sous-mode du mode protégé. Code 8086 dans une VM.
    Real Mode                  Mode au démarrage. 16 bits, 1 Mo adressable, pas de protection.
    System Management Mode     Mode firmware (SMI). Espace mémoire séparé (SMRAM).

  ── 2. Pipeline et Micro-architecture ───────────────────────────────────────────
  DESCRIPTION  : Les CPUs modernes ne sont pas des machines séquentielles simples.

  ÉTAPES D'UN PIPELINE MODERNE (exemple Intel Sunny Cove) :
    Fetch         Lit des blocs d'instructions depuis le cache I (L1-I).
                  Branch Predictor prédit la prochaine adresse à charger.
    Decode        Traduit les instructions x86 complexes (CISC) en micro-ops (µops).
                  Chaque instruction x86 → 1-4 µops typiquement.
                  Un "LSD" (Loop Stream Detector) peut court-circuiter le décodage.
    Allocate/Rename Renomme les registres architecturaux → registres physiques (RAT).
                    Élimine les fausses dépendances WAR/WAW (Write-After-Read/Write).
                    Prépare l'entrée dans le ROB (ReOrder Buffer).
    Issue (dispatch) Les µops attendent leurs opérandes dans des "reservation stations".
                    Elles sont envoyées aux unités d'exécution dès que les opérandes sont prêts.
                    Exécution Out-Of-Order (OOO) : les µops s'exécutent dans n'importe quel ordre.
    Execute       Unités d'exécution spécialisées :
                    - ALU : additions, logique (multiple par cycle)
                    - AGU : calcul d'adresses effectives
                    - FPU/SIMD : calcul vectoriel
                    - Branch Unit : évaluation des sauts
                    - Load/Store Unit : accès mémoire
    Commit (Retire) Le ROB réordonne les µops et les valide dans l'ordre du programme.
                    Les résultats deviennent "architecturaux" (visibles) seulement ici.
                    C'est ici que les exceptions sont prises.
                    Garantit une sémantique séquentielle visible.

  CONCEPTS CLÉS :
    Superscalar       Plusieurs µops lancées par cycle (4-6 en général).
    Out-Of-Order      Exécution dans l'ordre des dépendances, pas du programme.
    Branch Prediction Prédiction des sauts (cibles et directions). 95-99% précision moderne.
                      BTB (Branch Target Buffer), BHT, TAGE, indirect predictor.
    Speculative Exec  Les instructions après un branchement sont exécutées avant que la
                      condition soit connue. Si mauvaise prédiction : flush du pipeline.
                      Source des vulnérabilités Spectre.
    Register Renaming Les 16 registres architecturaux sont mappés sur ~180 registres physiques.
                      Permet exécution OOO sans faux hazards.
    ROB               ReOrder Buffer : file circulaire maintenant l'ordre programme.
    Store Buffer      Stores en attente de commit. Loads peuvent "forward" depuis là.
    Memory Ordering   TSO (Total Store Order) sur x86. Les loads ne dépassent pas les stores.
    Hyper-Threading   Intel : deux threads logiques partagent un core physique (partage ROB).

  ── 3. Mémoire Virtuelle et Pagination ──────────────────────────────────────────
  DESCRIPTION  : Traduction adresse virtuelle → adresse physique.

  STRUCTURE DES ADRESSES VIRTUELLES 64 BITS :
    Bits [63:48]  Doivent être des copies du bit 47 (canonical form)
                  Adresses non-canonical → #GP
    Bits [47:39]  Index PML4 (9 bits, 512 entrées)
    Bits [38:30]  Index PDPT/PDP (9 bits)
    Bits [29:21]  Index PD (9 bits)
    Bits [20:12]  Index PT (9 bits)
    Bits [11:0]   Offset dans la page (12 bits = 4096 octets)

  NIVEAUX DE PAGINATION (4 niveaux = PA-48) :
    CR3            Adresse physique de la table PML4 (alignée 4096)
    PML4[i]        Page Map Level 4 Entry : pointe vers PDPT
    PDPT[i]        Page Directory Pointer Table : pointe vers PD (ou huge page 1G)
    PD[i]          Page Directory : pointe vers PT (ou huge page 2M)
    PT[i]          Page Table : pointe vers une page 4K
    La TLB (Translation Lookaside Buffer) cache les traductions récentes.

  EXTENSIONS :
    PAE            Physical Address Extension : pages 4K/2M, PA jusqu'à 52 bits
    LA57 / 5-level Paging : niveau PML5 supplémentaire → 57 bits d'adresse virtuelle
    Huge Pages     2 MiB (PD entry avec PS=1) ou 1 GiB (PDPT entry avec PS=1)
    NX bit         Bit 63 des entrées de page : interdit l'exécution (EFER.NXE=1)

  BITS D'UNE ENTRÉE DE PAGE (PT Entry) :
    Bit 0  P     Present          (doit être 1 pour être mappé)
    Bit 1  R/W   Read/Write       (0=lecture seule)
    Bit 2  U/S   User/Supervisor  (0=kernel seulement)
    Bit 3  PWT   Write-Through cache
    Bit 4  PCD   Cache Disable
    Bit 5  A     Accessed         (mis à 1 par le CPU lors de l'accès)
    Bit 6  D     Dirty            (mis à 1 lors d'une écriture, PT level only)
    Bit 7  PS    Page Size        (1 = huge page au niveau PD/PDPT)
    Bit 8  G     Global           (ne pas invalider TLB lors du changement de CR3)
    Bits[51:12]  Adresse physique (bits hauts selon PA max)
    Bit 63 NX    No-Execute       (si EFER.NXE=1)

  ── 4. Interruptions et Exceptions ──────────────────────────────────────────────
  DESCRIPTION  : Mécanisme de gestion des événements asynchrones et synchrones.

  TYPES :
    Exceptions    Synchrones. Générées par une instruction (fault, trap, abort).
    Interruptions Asynchrones. IRQ matérielles (APIC) ou INT logicielle.
    Faults        RIP pointe vers l'instruction fautive (peut être rejouée).
    Traps         RIP pointe après l'instruction (INT 3, INTO).
    Aborts        État CPU potentiellement corrompu (#DF, #MC).

  MÉCANISME IDT :
    1. Hardware sauvegarde automatiquement sur la pile : SS, RSP, RFLAGS, CS, RIP
       + code d'erreur pour certaines exceptions (#GP, #PF, etc.)
    2. Charge le sélecteur CS + RIP depuis l'entrée IDT correspondante
    3. Bascule vers la pile du noyau (via TSS RSPn si changement de ring)
    4. Exécute le handler
    5. IRETQ restaure RIP, CS, RFLAGS, RSP, SS

  IDT ENTRY (Gate Descriptor 128 bits) :
    Bits 15:0    Offset[15:0]    (partie basse de l'adresse du handler)
    Bits 31:16   Segment Selector CS
    Bits 39:32   IST (Interrupt Stack Table index, 0=ne pas changer de pile)
    Bits 43:40   Type (1110=interrupt gate, 1111=trap gate)
    Bit  44      0
    Bits 46:45   DPL (ring maximum autorisé pour INT)
    Bit  47      P (présent)
    Bits 63:48   Offset[31:16]
    Bits 95:64   Offset[63:32]
    Bits 127:96  Réservé

  APIC (Advanced Programmable Interrupt Controller) :
    Local APIC   Un par core. Reçoit les IRQ locales (timer, IPI, NMI).
    I/O APIC     Un ou plusieurs par système. Route les IRQ périphériques vers les CPUs.
    LAPIC Timer  Programmable pour générer des interruptions périodiques (one-shot ou periodic).
    IPI          Inter-Processor Interrupt : un core envoie une interruption à un autre.

  ── 5. Sécurité et Niveaux de Privilège ──────────────────────────────────────────
  DESCRIPTION  : Mécanisme de protection ring 0-3.

  RINGS :
    Ring 0   Kernel. Accès à tout. CR0-CR8, MSR, I/O ports, HLT, LGDT...
    Ring 1-2 Rarement utilisés. Disponibles mais ignored par Linux/Windows.
    Ring 3   Userspace. Pas d'accès aux ressources privilégiées.

  MÉCANISME DE TRANSITION :
    User→Kernel  SYSCALL (rapide), INT (lent), exceptions (#PF, etc.)
    Kernel→User  SYSRET (rapide), IRETQ, far RET

  SMAP / SMEP (protections noyau) :
    SMEP    Supervisor Mode Execution Prevention : le noyau ne peut pas exécuter de
            code dans des pages user (CR4.SMEP=1)
    SMAP    Supervisor Mode Access Prevention : le noyau ne peut pas accéder aux
            données user sans STAC/CLAC (CR4.SMAP=1)

  CET (Control-Flow Enforcement Technology) :
    IBT     Indirect Branch Tracking : les cibles indirectes doivent commencer par ENDBR64
    Shadow Stack : pile parallèle en lecture seule, contient les adresses de retour.
            RET vérifie la cohérence avec la shadow stack.

  ── 6. Émuler l'Architecture x86-64 ─────────────────────────────────────────────
  DESCRIPTION  : Guide pratique pour construire un émulateur x86-64.
  POURQUOI     : Sandboxing, analyse de malwares, outils de fuzzing, portabilité.

  COMPOSANTS MINIMUM D'UN ÉMULATEUR :

  A) État du CPU (CPU State)
    Stocker exactement :
    - 16 registres GPR 64 bits : RAX, RBX, RCX, RDX, RSI, RDI, RSP, RBP, R8-R15
    - RIP (instruction pointer courant)
    - RFLAGS (CF, PF, AF, ZF, SF, TF, IF, DF, OF + bits hauts)
    - Registres de segments : CS, DS, ES, FS, GS, SS (valeur + base cachée)
    - 16 registres XMM 128 bits (ou 32 ZMM 512 bits pour AVX-512 complet)
    - MXCSR (contrôle SSE)
    - 8 registres ST(0)-ST(7) × 80 bits + FPCW + FPSW + FPTW

  B) Mémoire
    Approches possibles :
    - Tableau plat     : uint8_t mem[SIZE] — Simple, pas de pagination, adapté sandbox.
    - Sparse map       : unordered_map<uint64_t, uint8_t[PAGE_SIZE]> — Économique.
    - Fichier mmapé    : mmap() d'un fichier sur l'hôte — Persistance, partage.
    - Vraie pagination : Implémenter les tables de pages CR3 → plus réaliste, plus lourd.
    Attention à l'alignement : certaines instructions SSE requièrent 16/32/64 octets.

  C) Fetch-Decode-Execute Loop
    Boucle principale :
    while (running) {
        bytes = mem[RIP]          // Fetch
        insn  = decode(bytes)     // Decode (longueur variable 1-15 octets)
        RIP  += insn.length       // Avance RIP AVANT execute (sauf exceptions)
        execute(insn)             // Execute
    }

  D) Décodeur d'Instructions
    Parties à parser dans l'ordre :
    1. Préfixes legacy (0x66, 0x67, 0xF0, 0xF2, 0xF3, 0x26-0x3E, 0x64, 0x65)
    2. Préfixe REX (0x40-0x4F) — un seul, le dernier si plusieurs
    3. Préfixe VEX 2 octets (0xC5) ou 3 octets (0xC4)
    4. Préfixe EVEX 4 octets (0x62)
    5. Opcode : 1 octet, ou 2 (0F xx), ou 3 (0F 38 xx / 0F 3A xx)
    6. ModRM si nécessaire (selon l'opcode)
    7. SIB si ModRM.rm=100 et ModRM.mod≠11
    8. Déplacement : 0, 1, 2 ou 4 octets (selon ModRM.mod et cas spéciaux)
    9. Immédiat : 0, 1, 2, 4 ou 8 octets (selon l'instruction)
    Longueur max totale : 15 octets (violation → #GP si plus long).
    Librairies open-source : Zydis, XED (Intel), Capstone, diStorm, BeaEngine.

  E) Calcul de l'Adresse Effective (pour les accès mémoire)
    addr = base + index × scale + disp
    base   : valeur du registre base (ou 0 si absent)
    index  : valeur du registre index (RSP comme index = aucun index)
    scale  : 1, 2, 4 ou 8 (champ SIB.ss)
    disp   : déplacement signé (0, 8 ou 32 bits, étendu à 64 bits)
    Si ModRM.mod=00 et rm=101 → [RIP + disp32]
    Appliquer l'override de segment FS ou GS si préfixe présent.

  F) Mise à jour des Flags
    Pour chaque instruction arithmétique, calculer :
    CF   : report sur le bit de taille de l'opérande (non-signé)
           Pour ADD : CF = (résultat_étendu >= 2^N)
           Pour SUB/CMP : CF = (src > dst) en non-signé
    OF   : overflow signé. Pour ADD: OF = signe(a)=signe(b) et signe(résultat)≠signe(a)
    SF   : bit de signe du résultat (bit N-1)
    ZF   : résultat == 0
    PF   : parité de l'octet bas du résultat (nombre de bits à 1 pair → PF=1)
    AF   : carry du bit 3 vers le bit 4 (pour BCD, moins critique)

  G) Gestion des Exceptions
    Implémenter au minimum :
    #UD  (Invalid Opcode)    : instruction non reconnue
    #GP  (General Protection): accès mémoire non canonique, mauvais alignement SIMD
    #PF  (Page Fault)        : si la pagination est émulée
    #DE  (Division Error)    : DIV/IDIV avec diviseur 0 ou overflow quotient
    Mécanisme : enregistrer des callbacks pour chaque vecteur. En mode ring 0 émulé,
    pousser l'error code + RIP + CS + RFLAGS sur la pile puis sauter au handler.

  H) Périphériques et I/O
    Pour un émulateur minimal (userspace uniquement) : non nécessaire.
    Pour un émulateur système complet :
    - Mapper les ports I/O (IN/OUT) vers des handlers de périphériques virtuels
    - MMIO : détecter les accès mémoire hors RAM et router vers handlers
    - PIC/APIC virtuel pour les interruptions
    - Periph. standards : PIT (timer), UART (serial), CRTC (vidéo), clavier PS/2

  APPROCHES D'ÉMULATION :
    Interpreter  : Fetch/Decode/Execute en boucle. Simple, précis, lent (~10-100 MIPS).
    JIT (DBT)    : Traduit les blocs x86 en code natif (ARM, RISC-V, etc.) à la volée.
                   Très rapide (~1-3x overhead). Ex: QEMU TCG, Rosetta 2, FEX-Emu.
    Lift to IR   : Traduit x86 → IR (LLVM-IR, VEX/LibVEX, RVIL). Puis compile ou analyse.
                   Utilisé par angr, rev.ng, McSema, Remill.
    Hyperviseur  : Utilise VT-x (Intel) ou SVM (AMD) pour exécuter x86-64 nativement
                   avec interception sélective. KVM, Hyper-V, VMware. Presque natif.

  PROJETS DE RÉFÉRENCE À ÉTUDIER :
    QEMU        : Émulateur complet avec JIT TCG. Code source très commenté.
    Bochs       : Émulateur interprétatif x86. Précision maximale, debug facilité.
    Intel XED   : Encodeur/décodeur officiel Intel. Très complet.
    Zydis       : Décodeur x86/x86-64 open-source ultra-rapide (C, header-only).
    Capstone    : Framework multi-architecture de désassemblage.
    Unicorn     : Moteur d'émulation CPU basé sur QEMU (API haut niveau).
    x86emu      : Petit émulateur x86 embarqué dans le projet Xorg.
    FEX-Emu     : Traducteur x86-64 → ARM64 pour Linux. JIT de qualité.
    Angr / LibVEX : Analyse binaire avec lift vers VEX IR.

  ── 7. Reproduire l'Architecture (conception matérielle) ─────────────────────────
  DESCRIPTION  : Implémenter un CPU x86-64 en matériel ou en HDL.
  POURQUOI     : FPGA prototyping, recherche, éducation, open hardware.
  CONTEXTE     : Nécessite de maîtriser Verilog/VHDL, micro-architecture, CAD EDA.

  ÉTAPES POUR UN CORE x86-64 MINIMAL :

  A) Définir le sous-ensemble d'instructions
    Commencer par : MOV, PUSH/POP, ADD/SUB/AND/OR/XOR, CMP, JMP/Jcc, CALL/RET.
    Étendre progressivement : MUL/DIV, chaînes, x87, SSE.

  B) Structure RTL (Register Transfer Level)
    Bloc Fetch        Lire depuis la mémoire (ou cache I), gérer l'alignement.
    Bloc Decode       Parser les préfixes, opcode, ModRM, SIB, disp, imm.
                      Produire une structure "instruction décodée" (type, opérandes, taille).
    Bloc Register File 16 entrées × 64 bits + 16 XMM × 128 bits.
                       2-3 ports de lecture, 1-2 ports d'écriture.
    ALU               Addition (carry-propagate ou carry-lookahead), logique, décalages.
    AGU               Additionneur 64 bits pour adresses effectives + calcul SIB.
    Writeback         Sélection du résultat, écriture dans le register file et les flags.

  C) Pipeline simple en ordre (pour commencer)
    Fetch → Decode → Execute → Writeback
    Gestion des hazards de données : stalls ou forwarding.
    Gestion des hazards de contrôle : flush pipeline sur branchement pris.

  D) Cache et mémoire
    Cache L1-I et L1-D (typiquement 32 Ko, 8-way associatif, 64 octets/ligne).
    Contrôleur cache : états MESI pour cohérence multi-core.
    TLB pour la traduction d'adresses si MMU implémentée.

  E) Outils et ressources
    Simulateur       : Gem5 (micro-architecture x86 complète, Python/C++)
    HDL              : Verilog, SystemVerilog, Chisel (Scala), nMigen (Python)
    FPGA             : Xilinx/AMD Vivado, Intel Quartus. SoC boards: ZCU102, DE10-Nano.
    Projets existants: Boom (RISC-V OOO), CVA6 (RISC-V in-order) comme inspiration.
    Spec Intel       : "Intel® 64 and IA-32 Architectures Software Developer Manuals"
                       (Volumes 1, 2A, 2B, 2C, 2D, 3A, 3B, 3C, 3D) — RÉFÉRENCE ABSOLUE.
    Spec AMD         : "AMD64 Architecture Programmer's Manual" Vol. 1-5.

  F) Points critiques x86-64 vs RISC
    Longueur variable   Les instructions ont 1 à 15 octets. Le décodeur est complex.
    ModRM/SIB           Deux octets d'adressage supplémentaires très expressifs.
    Implicit operands   MUL utilise RAX implicitement. DIV aussi. PUSH/POP modifient RSP.
    Partial writes      Écrire dans EAX zéro-étend RAX. Écrire dans AX ne touche pas les 48b hauts.
    CISC semantics      Certaines instructions (CMPS, MOVS+REP) ont des effets multiples.
    Legacy prefixes     Modifier le comportement via des préfixes complexifie le décodeur.
    Self-modifying code Le code peut modifier sa propre zone mémoire → cohérence I-cache.
    Sérialisation       CPUID, IRET, certains MOV CRn sont des barrières de pipeline complets.

  ── 8. Références et Documentation ──────────────────────────────────────────────
  RESSOURCES INDISPENSABLES :
    Intel SDM   : https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html
                  Volumes 1-4. LA référence absolue. Tout y est.
    AMD APM     : https://www.amd.com/en/support/tech-docs/amd64-architecture-programmers-manual
                  Volumes 1-5. Perspective AMD, souvent plus clair sur certains points.
    OSDev Wiki  : https://wiki.osdev.org — Excellente ressource pratique (pagination, GDT, IDT, APIC)
    Agner Fog   : https://agner.org/optimize/ — Tableaux de latence/débit, microarchitecture.
    Uops.info   : https://uops.info — Décomposition en µops par instruction et par µarch.
    Felixcloutier: https://www.felixcloutier.com/x86/ — Référence HTML des instructions.
    NASM manual : https://nasm.us/doc/ — Syntaxe Intel (recommandée).
    AT&T syntax : Syntaxe GAS/GCC (ordre inversé : src,dst).

========================================================================================
```
