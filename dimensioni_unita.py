# COLLAUDO 15a — Analisi dimensionale delle
# unità informative elementari.

import sys

from pathlib import Path
from statistics import mean, median, quantiles

from pandoc_ast import (
    leggi_ast,
    costruisci_percorsi,
    costruisci_unita,
    unita_markdown
)


def statistiche(lunghezze):

    n = len(lunghezze)

    if n == 0:
        return

    p90 = (
        quantiles(
            lunghezze,
            n=10,
            method="inclusive"
        )[8]
        if n > 1
        else lunghezze[0]
    )

    print("Numero:", n)
    print("Minimo:", min(lunghezze))
    print(f"Media: {mean(lunghezze):.1f}")
    print(f"Mediana: {median(lunghezze):.1f}")
    print(f"P90: {p90:.1f}")
    print("Massimo:", max(lunghezze))
    print("Totale caratteri:", sum(lunghezze))


def main():

    if len(sys.argv) != 2:
        print("Uso: python dimensioni_unita.py documento.md")
        sys.exit(1)

    path = Path(sys.argv[1])

    testo, ast = leggi_ast(path)

    blocks = ast["blocks"]
    versione_api = ast["pandoc-api-version"]

    percorsi = costruisci_percorsi(blocks)
    unita = costruisci_unita(blocks, percorsi)

    lunghezze = []

    for a, b, percorso in unita:

        markdown = unita_markdown(
            blocks[a:b],
            versione_api
        )

        lunghezze.append(len(markdown))

    print("Documento:", path.name)
    print("Blocchi originali:", len(blocks))
    print("Unità informative:", len(unita))

    print("\nDIMENSIONI DI TUTTE LE UNITÀ")
    statistiche(lunghezze)

    print("\nDIMENSIONI DELLE UNITÀ SEMPLICI")
    statistiche([
        lunghezza
        for (a, b, percorso), lunghezza
        in zip(unita, lunghezze)
        if b - a == 1
    ])

    print("\nDIMENSIONI DELLE UNITÀ COMPOSTE")
    statistiche([
        lunghezza
        for (a, b, percorso), lunghezza
        in zip(unita, lunghezze)
        if b - a > 1
    ])


if __name__ == "__main__":
    main()

