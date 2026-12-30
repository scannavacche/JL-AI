# Funzioni riutilizzabili per l’analisi strutturale Pandoc AST.
import subprocess
import json
from collections import Counter


# Collaudi 05–06 — lettura UTF-8 e parsing iniziale, una sola subprocess.
# Il reader accetta sia $...$ / $$...$$ sia \(...\) / \[...\].
# L'estensione single_backslash ha corretto il parsing misto degli appunti:
# 588 -> 546 blocchi, con formule prima frammentate o interpretate come TeX.
# check=True rende esplicito un eventuale fallimento di Pandoc.
def leggi_ast(path):
    testo = path.read_text(encoding="utf-8")

    result = subprocess.run(
    [
        "pandoc",
        "-f",
        "markdown+tex_math_dollars+tex_math_single_backslash",
        "-t",
        "json"
    ],
        input=testo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True
    )

    ast = json.loads(result.stdout)
    return testo, ast


# Collaudo 08 — visita ricorsiva di dizionari e liste JSON.
# Conta ogni dizionario con chiave t, inclusi discriminanti come InlineMath
# e AlignDefault: non soltanto blocchi e inlines propriamente detti.
def visita(nodo, frequenze):
    if isinstance(nodo, dict):

        if "t" in nodo:
            frequenze[nodo["t"]] += 1

        for valore in nodo.values():
            visita(valore, frequenze)

    elif isinstance(nodo, list):

        for elemento in nodo:
            visita(elemento, frequenze)


# Collaudo 09 — conta gli archi verso il più vicino antenato tipizzato.
# Le liste e i contenitori senza t non interrompono la relazione.
# Il padre è locale alla chiamata ricorsiva; i fratelli non si influenzano.
# Visita mantenuta separata dal censimento dei nodi per confronto didattico.
def visita_relazioni(nodo, relazioni, padre=None):

    if isinstance(nodo, dict):

        if "t" in nodo:
            tipo = nodo["t"]

            if padre is not None:
                relazioni[(padre, tipo)] += 1

            padre = tipo

        for valore in nodo.values():
            visita_relazioni(valore, relazioni, padre)

    elif isinstance(nodo, list):

        for elemento in nodo:
            visita_relazioni(elemento, relazioni, padre)


# Collaudo 10 — serializzazione inversa di un singolo blocco AST.
# Si costruisce un documento Pandoc minimo, con versione API compatibile.
# --wrap=none evita il ritorno a capo automatico del writer; strip rimuove
# gli spazi bianchi ai margini. Non ricostruisce la sottostringa sorgente.
# Una subprocess per blocco: riferimento semplice, non soluzione ottimizzata.
def blocco_markdown(blocco, versione_api):

    documento = {
        "pandoc-api-version": versione_api,
        "meta": {},
        "blocks": [blocco]
    }

    result = subprocess.run(
        [
            "pandoc",
            "-f", "json",
            "-t", "markdown",
            "--wrap=none"
        ],
        input=json.dumps(documento, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True
    )

    return result.stdout.strip()


# Collaudo 11 — ricostruzione della gerarchia dichiarata dai titoli.
# Pandoc restituisce Header in sequenza, non un albero esplicito di sezioni.
# Lo stack contiene gli antenati correnti: si estraggono i livelli >= al nuovo.
# La copia superficiale salva una fotografia indipendente dello stack;
# è sufficiente perché le coppie contenute sono tuple di interi e stringhe.
# Gli identificatori dipendono dal parser; non sono ID persistenti universali.
# Un titolo Dimostrazione H3 resta fratello dell'enunciato H3.
def costruisci_percorsi(blocks):

    stack = []
    percorsi = []

    for blocco in blocks:

        if blocco["t"] == "Header":

            livello, attributi, inlines = blocco["c"]

            identificatore = attributi[0]

            while stack and stack[-1][0] >= livello:
                stack.pop()

            stack.append(
                (livello, identificatore)
            )

        percorsi.append(stack.copy())

    return percorsi


# Collaudo 12a — partizione in intervalli consecutivi a percorso costante.
# Intervalli semiaperti [inizio, fine): compatibili con slicing Python.
# Il segmento finale va chiuso esplicitamente; input vuoto gestito a parte.
# Nessun vincolo dimensionale o semantico: i segmenti non sono ancora chunk.
def costruisci_segmenti(percorsi):

    segmenti = []

    if not percorsi:
        return segmenti

    inizio = 0

    for i in range(1, len(percorsi)):

        if percorsi[i] != percorsi[inizio]:

            segmenti.append(
                (inizio, i, percorsi[inizio])
            )

            inizio = i

    segmenti.append(
        (inizio, len(percorsi), percorsi[inizio])
    )

    return segmenti


# Collaudo 12b — dimensione propria + contributi dei discendenti.
# Ogni blocco contribuisce a tutti i prefissi non vuoti del suo percorso.
# Le tuple di coppie (livello, identificatore) sono chiavi hashable.
# Le lunghezze sono caratteri del Markdown ricostruito, non token.
def dimensioni_sottoalberi(percorsi, lunghezze):

    cumulative = Counter()

    for i, percorso in enumerate(percorsi):

        for profondita in range(1, len(percorso) + 1):

            prefisso = tuple(percorso[:profondita])

            cumulative[prefisso] += lunghezze[i]

    return cumulative


# Collaudo 13a — predicato sintattico, non interpretazione semantica.
# Riconosce soltanto Para con un unico inline Math di tipo DisplayMath.
# La chiamata nel main riguarda i blocchi di primo livello; non visita i figli.
def formula_isolata(blocco):

    if blocco["t"] != "Para":
        return False

    inlines = blocco["c"]

    if len(inlines) != 1:
        return False

    inline = inlines[0]

    return (
        inline["t"] == "Math"
        and inline["c"][0]["t"] == "DisplayMath"
    )


# Collaudo 13b — Classificazione dei blocchi adiacenti

def natura_blocco(blocco):
    tipo = blocco["t"]

    if tipo != "Para":
        return tipo

    if formula_isolata(blocco):
        return "Para_formula_isolata"

    frequenze = Counter()
    visita(blocco, frequenze)

    if frequenze["Math"] > 0:
        return "Para_con_matematica"

    return "Para_senza_matematica"

# Collaudo 14 — costruzione delle unità informative elementari.
# Una formula isolata viene aggregata all'unità precedente
# soltanto se appartiene alla stessa sezione.
# Gli intervalli semiaperti preservano la sequenza originale
# senza copiare né modificare i blocchi AST.

def costruisci_unita(blocks, percorsi):

    unita = []

    for i, blocco in enumerate(blocks):

        if (
            unita
            and formula_isolata(blocco)
            and percorsi[i] == percorsi[i - 1]
        ):

            inizio, fine, percorso = unita[-1]

            unita[-1] = (inizio, i + 1, percorso)

        else:

            unita.append(
                (i, i + 1, percorsi[i])
            )

    return unita

def unita_markdown(blocks, versione_api):

    documento = {
        "pandoc-api-version": versione_api,
        "meta": {},
        "blocks": blocks
    }

    risultato = subprocess.run(
        ["pandoc", "-f", "json", "-t", "markdown",
         "--wrap=none"],
        input=json.dumps(documento, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True
    )

    return risultato.stdout.strip()
