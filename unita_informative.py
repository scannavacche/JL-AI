# COLLAUDO 14a — Costruzione delle unità informative elementari.
# Verifica degli invarianti strutturali della partizione.

import sys

from pathlib import Path
from collections import Counter
from copy import deepcopy

from pandoc_ast import (
    leggi_ast,
    costruisci_percorsi,
    costruisci_unita,
    formula_isolata,
    natura_blocco
)


def verifica_unita(blocks, percorsi, unita):

    # Ogni intervallo deve essere non vuoto e interno
    # alla sequenza originale dei blocchi.

    assert all(
        0 <= a < b <= len(blocks)
        for a, b, percorso in unita
    ), "Intervalli non validi"

    # La concatenazione degli indici deve riprodurre
    # esattamente la sequenza originale.
    # Verifica simultaneamente conservazione,
    # unicità e ordinamento.

    indici = [
        i
        for a, b, percorso in unita
        for i in range(a, b)
    ]

    assert indici == list(range(len(blocks))), \
        "Partizione non valida"

    # Tutti i blocchi di una unità devono appartenere
    # alla stessa sezione dichiarata dall'unità.

    assert all(
        percorsi[i] == percorso
        for a, b, percorso in unita
        for i in range(a, b)
    ), "Attraversamento di sezione"

    # Ogni blocco aggregato dopo il primo deve
    # essere una formula isolata.

    assert all(
        formula_isolata(blocks[i])
        for a, b, percorso in unita
        for i in range(a + 1, b)
    ), "Aggregazione non conforme"

    # Nessuna formula aggregabile deve essere
    # rimasta all'inizio di una nuova unità.

    assert all(
        not (
            a > 0
            and formula_isolata(blocks[a])
            and percorsi[a] == percorsi[a - 1]
        )
        for a, b, percorso in unita
    ), "Aggregazione incompleta"


def main():

    if len(sys.argv) != 2:
        print("Uso: python unita_informative.py documento.md")
        sys.exit(1)

    path = Path(sys.argv[1])

    testo, ast = leggi_ast(path)

    blocks = ast["blocks"]

    # Collaudo 14d — copia indipendente dell'AST originale.
    ast_originale = deepcopy(ast)

    percorsi = costruisci_percorsi(blocks)

    unita = costruisci_unita(blocks, percorsi)

    verifica_unita(blocks, percorsi, unita)

    # Integrità dell'intero documento AST.
    assert ast == ast_originale, "AST originale modificato"

    # Ricostruzione della sequenza dei blocchi dalle unità.
    ricostruiti = [
        blocco
        for a, b, percorso in unita
        for blocco in blocks[a:b]
    ]

    assert ricostruiti == ast_originale["blocks"], \
        "Ricostruzione dei blocchi non conforme"

    print("Integrità AST e ricostruzione: OK")    
    print("Documento:", path.name)
    print("Blocchi originali:", len(blocks))
    print("Unità informative:", len(unita))
    print("Aggregazioni:", len(blocks) - len(unita))

    print("\nDISTRIBUZIONE DELLE UNITÀ PER NUMERO DI BLOCCHI")

    frequenze = Counter(
        b - a
        for a, b, percorso in unita
    )

    for dimensione, numero in sorted(frequenze.items()):
        print(f"{dimensione:4d} blocchi {numero:6d} unità")

    print("\nPRIME 10 UNITÀ COMPOSTE")

    composte = [
        (a, b, percorso)
        for a, b, percorso in unita
        if b - a > 1
    ]

    for a, b, percorso in composte[:10]:

        titolo = percorso[-1][1] if percorso else "(radice)"

        print(f"\n[{a},{b}) - {titolo}")

        for i in range(a, b):
            print(f"  {i:4d} {natura_blocco(blocks[i])}")

    print("\nTutti gli invarianti verificati.")


if __name__ == "__main__":
    main()