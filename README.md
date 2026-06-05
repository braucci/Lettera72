# Lettera72

> Compositore di testo monospazio **giustificato a colonna fissa**, per scrivere email in testo semplice tipograficamente pulite — l'opzione che ai vecchi client (The Bat!) c'era e che a Gmail manca.

![Platform](https://img.shields.io/badge/Arch%20Linux-GNOME-1793D1?logo=archlinux&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

Si incolla un testo a sinistra; a destra appare riformattato in carattere a
spaziatura fissa (stile macchina da scrivere) e **giustificato a 70–80 colonne**.
Si copia, si incolla nella mail: il risultato resta allineato perché ogni
carattere occupa la stessa larghezza.

---

## Funzioni

- **Giustificazione** a larghezza fissa regolabile (20–120 colonne, default 72).
- **Modalità citazione** `>`: per le risposte email; la giustificazione lavora
  sulla larghezza ridotta `W − len("> ")`, così la riga totale resta esatta a `W`.
- **Spezza parole lunghe**: frammenta i token più lunghi della colonna (utile
  per URL); spento di default.
- **Barra di stato**: colonne, righe, parole e segnalazione di righe in eccesso.
- **Apri / Salva** file di testo; **Copia** negli appunti.

## Architettura

```
Lettera72/
├── src/
│   ├── giustifica.py   # SOLUTORE: logica pura, nessuna dipendenza da GTK,
│   │                   # testabile in isolamento ed eseguibile come filtro CLI
│   └── lettera72.py    # POST-PROCESSORE: GUI GTK4/libadwaita, solo presentazione
├── packaging/
│   ├── PKGBUILD                                  # ricetta makepkg (file locali)
│   ├── io.github.braucci.lettera72.desktop       # voce di menu GNOME
│   ├── io.github.braucci.lettera72.svg           # icona scalabile
│   └── lettera72                                 # wrapper /usr/bin (entry point)
├── docs/
├── README.md
├── LICENSE
└── .gitignore
```

La separazione è deliberata e ricalca quella tra **solutore numerico** e
**post-processing**: `giustifica.py` non sa nulla di finestre, pulsanti o
appunti — calcola e basta, e si può validare su qualunque macchina (anche
senza ambiente grafico) eseguendo i suoi test. `lettera72.py` non contiene
algoritmi di formattazione: prende il flusso dal solutore e lo mostra. Si può
riscrivere l'interfaccia (Qt, TUI, web) senza toccare il motore, esattamente
come si cambia il viewer dei risultati senza ritoccare il codice CFD.

---

## Il modello matematico

Dato un paragrafo come sequenza ordinata di parole $w_1,\dots,w_n$ di
lunghezze $\ell_i$ (caratteri), e una larghezza obiettivo $W$ (colonne):

**Fase 1 — impacchettamento (greedy).** Una riga di $k$ parole con spazi
singoli occupa $\sum_i \ell_i + (k-1)$ colonne. Si aggiunge una parola
finché `caratteri + len(parola) + k ≤ W`.

**Fase 2 — giustificazione.** Per ogni riga *non finale* con $k \ge 2$ parole,
lo spazio totale da distribuire è $S = W - \sum_i \ell_i$ su $g = k-1$
intervalli:

```
base = S // g        resto = S % g
```

I primi `resto` intervalli ricevono `base+1` spazi, gli altri `base`. Poiché
`resto·(base+1) + (g−resto)·base = g·base + resto = S`, la riga risulta larga
**esattamente** $W$. L'ultima riga di ogni paragrafo (e ogni riga di una sola
parola) resta **a bandiera**: giustificarla genererebbe i tipici "fiumi" di
spazio bianco.

**Invariante di continuità.** La trasformazione è una pura ridistribuzione
degli spazi: la sequenza delle parole in ingresso coincide con quella in
uscita, come la portata massica si conserva attraverso un volume di controllo.
È l'asserzione principale dei test (`tokens(input) == tokens(output)`).

I ritorni a capo *interni* a un paragrafo sono trattati come spazi (riflusso,
stile RFC 3676 *format=flowed*); i paragrafi si separano con righe vuote.

---

## Requisiti

- Arch Linux con GNOME
- `python`, `python-gobject`, `gtk4`, `libadwaita`

```bash
sudo pacman -S --needed python python-gobject gtk4 libadwaita
```

---

## Esecuzione in sviluppo

Nessun ambiente virtuale necessario: PyGObject va usato di sistema.

```bash
git clone https://github.com/braucci/Lettera72.git   # oppure scarica lo ZIP
cd Lettera72
python3 src/lettera72.py
```

Per validare il solutore senza interfaccia grafica:

```bash
python3 src/giustifica.py --test          # test di coerenza
echo "testo da giustificare ..." | python3 src/giustifica.py 72   # filtro CLI
```

---

## Creazione del pacchetto auto-installante

Il `PKGBUILD` costruisce dai file locali del repository, senza scaricare nulla.

```bash
cd packaging
makepkg -f                # produce lettera72-1.0.0-1-any.pkg.tar.zst
sudo pacman -U lettera72-1.0.0-1-any.pkg.tar.zst
```

Dopo l'installazione, *Lettera72* compare nel menu attività di GNOME, con la
sua icona. Per rimuoverlo: `sudo pacman -R lettera72`.

---

## Note sulla distribuzione

- L'icona usa la cartella `hicolor/scalable`: se non compare subito nel menu,
  aggiorna la cache con `gtk4-update-icon-cache` o riavvia la shell di GNOME
  (`Alt+F2`, `r`, su X11; su Wayland fai logout/login).
- Per pubblicare su AUR servirebbe un `PKGBUILD` con `source=()` che punta a un
  tarball rilasciato su GitHub e relativi `sha256sums`: fuori dallo scopo di
  questa prima versione, che resta a build locale.

---

## Licenza

MIT — vedi [`LICENSE`](LICENSE).

Autore: **B. Raucci** — <https://github.com/braucci>
