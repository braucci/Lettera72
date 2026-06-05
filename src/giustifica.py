"""
giustifica.py — Solutore puro per la giustificazione di testo monospazio.

Autore: B. Raucci.

NESSUNA dipendenza da GTK/PyObjC: logica di dominio testabile in
isolamento ed eseguibile come filtro CLI. La sequenza dei token (parole)
e' conservata dalla trasformazione (invariante di continuita').
"""

from __future__ import annotations
import re
import sys

LARGHEZZA_DEFAULT = 72
LARGHEZZA_MIN = 20
LARGHEZZA_MAX = 120
_LARGHEZZA_UTILE_MIN = 8   # soglia di sicurezza per la larghezza al netto del prefisso

_SEP_PARAGRAFO = re.compile(r"\n[ \t]*\n\s*")


def _spezza_in_paragrafi(testo: str) -> list[str]:
    """Separa i paragrafi sulle righe vuote (una o piu')."""
    testo = testo.replace("\r\n", "\n").replace("\r", "\n")
    return _SEP_PARAGRAFO.split(testo.strip("\n"))


def _spezza_parole_lunghe(parole: list[str], larghezza: int) -> list[str]:
    """Frammenta i token piu' lunghi della colonna in pezzi di al piu' `larghezza`."""
    fuori: list[str] = []
    for w in parole:
        while len(w) > larghezza:
            fuori.append(w[:larghezza])
            w = w[larghezza:]
        fuori.append(w)
    return fuori


def _impacchetta_righe(parole: list[str], larghezza: int) -> list[list[str]]:
    """Fase 1: line breaking greedy. Ritorna una lista di righe (liste di parole)."""
    righe: list[list[str]] = []
    corrente: list[str] = []
    caratteri = 0
    for w in parole:
        if not corrente:
            corrente, caratteri = [w], len(w)
            continue
        if caratteri + len(corrente) + len(w) <= larghezza:
            corrente.append(w)
            caratteri += len(w)
        else:
            righe.append(corrente)
            corrente, caratteri = [w], len(w)
    if corrente:
        righe.append(corrente)
    return righe


def _giustifica_riga(parole: list[str], larghezza: int) -> str:
    """Fase 2: distribuzione uniforme degli spazi su una riga piena."""
    if len(parole) == 1:
        return parole[0]
    caratteri = sum(len(w) for w in parole)
    spazi_totali = larghezza - caratteri
    gap = len(parole) - 1
    base, resto = divmod(spazi_totali, gap)
    pezzi: list[str] = []
    for i, w in enumerate(parole[:-1]):
        pezzi.append(w)
        pezzi.append(" " * (base + (1 if i < resto else 0)))
    pezzi.append(parole[-1])
    return "".join(pezzi)


def giustifica(testo: str, larghezza: int = LARGHEZZA_DEFAULT, *,
               allinea: bool = True, spezza_lunghe: bool = False,
               prefisso: str = "") -> str:
    """
    Compone `testo` a `larghezza` colonne in carattere monospazio.

    - allinea=True  -> giustificazione piena (righe esatte a `larghezza`,
      tranne l'ultima di ogni paragrafo, lasciata a bandiera).
      allinea=False -> solo a capo, margine destro libero.
    - spezza_lunghe -> frammenta i token piu' lunghi della colonna.
    - prefisso       -> anteposto a ogni riga (es. "> " per le citazioni
      email): la giustificazione usa la larghezza ridotta `W - len(prefisso)`,
      cosi' la riga totale torna esattamente a `W`.

    Paragrafi separati da righe vuote; i ritorni a capo interni a un
    paragrafo sono riassorbiti (riflusso, stile RFC 3676 'format=flowed').
    """
    larghezza = max(LARGHEZZA_MIN, min(LARGHEZZA_MAX, int(larghezza)))
    utile = max(_LARGHEZZA_UTILE_MIN, larghezza - len(prefisso))

    blocchi: list[str] = []
    for paragrafo in _spezza_in_paragrafi(testo):
        parole = paragrafo.split()
        if not parole:
            continue
        if spezza_lunghe:
            parole = _spezza_parole_lunghe(parole, utile)
        righe = _impacchetta_righe(parole, utile)
        rese: list[str] = []
        for idx, riga in enumerate(righe):
            ultima = idx == len(righe) - 1
            corpo = _giustifica_riga(riga, utile) if (allinea and not ultima) else " ".join(riga)
            rese.append(prefisso + corpo)
        blocchi.append("\n".join(rese))

    separatore = ("\n" + prefisso.rstrip() + "\n") if prefisso else "\n\n"
    return separatore.join(blocchi)


# --------------------------------------------------------------------------
# Test di coerenza (documentazione eseguibile):  python giustifica.py --test
# --------------------------------------------------------------------------
def _autotest() -> None:
    sorgente = ("La fusoliera e' una struttura semimonoscocca in cui il "
                "rivestimento collabora con correntini e ordinate alla "
                "resistenza dei carichi. Il flusso di taglio si chiude "
                "lungo il contorno della sezione.")

    # 1) Continuita': token conservati.
    uscita = giustifica(sorgente, 72)
    assert sorgente.split() == uscita.split(), "Token non conservati!"

    # 2) Righe giustificate (non ultime, >=2 parole) esatte a W; nessuna eccede.
    W = 72
    righe = uscita.split("\n")
    for r in righe:
        assert len(r) <= W or len(r.split()) == 1
    for r in righe[:-1]:
        if len(r.split()) > 1:
            assert len(r) == W

    # 3) Distribuzione nota: ["This","is","an"] a W=20 -> 6+6 spazi.
    assert _giustifica_riga(["This", "is", "an"], 20) == "This" + " "*6 + "is" + " "*6 + "an"

    # 4) Resto a sinistra: 7 spazi su 2 gap -> 4,3.
    assert _giustifica_riga(["ab", "cd", "ef"], 13) == "ab" + " "*4 + "cd" + " "*3 + "ef"

    # 5) allinea=False -> margine destro libero, nessuna riga supera W.
    rag = giustifica(sorgente, 50, allinea=False)
    assert all(len(r) <= 50 or len(r.split()) == 1 for r in rag.split("\n"))
    assert sorgente.split() == rag.split()

    # 6) spezza_lunghe: parola di 34 char a W=20 -> nessuna riga eccede 20.
    res = giustifica("supercalifragilisticexpialidocious", 20, spezza_lunghe=True)
    assert all(len(r) <= 20 for r in res.split("\n")), "Overflow non risolto"
    # senza spezza, la parola lunga resta intera (eccede).
    assert giustifica("supercalifragilisticexpialidocious", 20) == "supercalifragilisticexpialidocious"

    # 7) prefisso "> ": ogni riga inizia col prefisso, larghezza totale <= W,
    #    e i token (al netto del prefisso) sono conservati.
    q = giustifica(sorgente, 72, prefisso="> ")
    for r in q.split("\n"):
        assert r.startswith(">"), "Prefisso mancante"
        assert len(r) <= 72, f"Riga citata eccede W: {len(r)}"
    spogliato = "\n".join(r[2:] if r.startswith("> ") else "" for r in q.split("\n"))
    assert spogliato.split() == sorgente.split(), "Token persi nella citazione"

    # 8) Numero di paragrafi conservato.
    multi = "Primo paragrafo.\n\nSecondo paragrafo, piu' lungo, per andare a capo davvero su piu' righe e verificare la struttura del riflusso."
    assert giustifica(multi, 50).count("\n\n") == 1

    print("OK: tutti i test di coerenza superati.")


def _filtro_cli() -> int:
    larghezza = LARGHEZZA_DEFAULT
    if len(sys.argv) > 1 and sys.argv[1] != "--test":
        try:
            larghezza = int(sys.argv[1])
        except ValueError:
            pass
    sys.stdout.write(giustifica(sys.stdin.read(), larghezza))
    return 0


if __name__ == "__main__":
    if "--test" in sys.argv:
        _autotest()
    else:
        sys.exit(_filtro_cli())
