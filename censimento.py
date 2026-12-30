# CENSIMENTO STRUTTURALE DI DOCUMENTI MARKDOWN — prototipo sperimentale
# Collaudi 05–13d: parsing Pandoc, analisi AST, gerarchia e adiacenza.
# Ambiente di riferimento: Python 3.12.3, Pandoc 3.1.3, API [1,23,1].
# Solo libreria standard Python; Pandoc è un eseguibile esterno.
# Non è ancora un chunker: nessuna modifica al documento, nessun embedding.
# I campioni diagnostici sono specifici del capitolo FCN sulle norme.
import json
import sys
from pathlib import Path
from collections import Counter
from statistics import mean, median, quantiles

from pandoc_ast import (
    leggi_ast,
    visita,
    visita_relazioni,
    blocco_markdown,
    costruisci_percorsi,
    costruisci_segmenti,
    dimensioni_sottoalberi,
    formula_isolata,
    natura_blocco,
)


# PROGRAMMA PRINCIPALE — esecuzione sequenziale dei collaudi.
# Il guard finale evita l’esecuzione automatica durante un import.
def main():
    if len(sys.argv) != 2:
        print("Uso: python3 censimento.py documento.md")
        sys.exit(1)


    path = Path(sys.argv[1])
    testo, ast = leggi_ast(path)
    blocks = ast["blocks"]

    print("Documento:", path.name)
    print("Versione API:", ast["pandoc-api-version"])
    print("Caratteri sorgente:", len(testo))
    print("Numero di blocchi:", len(blocks))


    # Collaudo 05 — censimento superficiale: solo ast["blocks"].
    print("\nDISTRIBUZIONE DEI BLOCCHI\n")

    frequenze = Counter(block["t"] for block in blocks)

    for tipo, numero in frequenze.most_common():
        percentuale = 100 * numero / len(blocks)
        print(f"{tipo:20s} {numero:5d} {percentuale:6.2f}%")


    # Titoli: rappresentazione diagnostica di Str, Space e Math.
    # Gli altri tipi inline sono segnalati tra parentesi quadre, non ricostruiti.
    print("\nGERARCHIA DEI TITOLI\n")

    for i, block in enumerate(blocks):
        if block["t"] == "Header":
            livello, attributi, inlines = block["c"]
            titolo = "".join(
                inline["c"] if inline["t"] == "Str"
                else " " if inline["t"] == "Space"
                else "$" + inline["c"][1] + "$"
                    if inline["t"] == "Math"
                else "[" + inline["t"] + "]"
                for inline in inlines
            )
            indent = "    " * (livello - 1)

            print(f"{i:4d} {indent}H{livello} {titolo}")


    # Collaudo 06 — campioni mirati per verificare il riconoscimento di Math.
    # La ricerca testuale nel dump è diagnostica, non un classificatore generale.
    print("\nISPEZIONE TITOLI MATEMATICI\n")

    for i, block in enumerate(blocks):
        if block["t"] != "Header":
            continue

        dump = json.dumps(
            block,
            indent=2,
            ensure_ascii=False
        )

        if (
            "Confronti" in dump
            or "formula" in dump
        ):
            print(f"\nBLOCCO {i}")
            print(dump)


    # Collaudo 07 — distinguere contenuto didattico da commenti editoriali
    # e comandi tipografici. Qui si ispezionano, senza eliminare alcun blocco.
    # Non tutti i RawBlock di documenti futuri saranno necessariamente scartabili.
    print("\nISPEZIONE RAWBLOCK RESIDUI\n")

    for i, block in enumerate(blocks):
        if block["t"] == "RawBlock":
            print(f"\nBLOCCO {i}")

            print(json.dumps(
                block,
                indent=2,
                ensure_ascii=False
            ))


    # Collaudo 08 — confronto fra popolazione superficiale e ricorsiva.
    print("\nCENSIMENTO RICORSIVO DELL'ASTice\n")

    frequenze_ricorsive = Counter()

    visita(ast["blocks"], frequenze_ricorsive)

    for tipo, numero in frequenze_ricorsive.most_common():
        print(f"{tipo:20s} {numero:7d}")

    print("\nTotale nodi tipizzati:",
          sum(frequenze_ricorsive.values()))


    # Collaudo 09 — invariante osservato: archi = nodi tipizzati - radici.
    # Nel documento di riferimento: 11968 - 546 = 11422.
    print("\nCENSIMENTO DELLE RELAZIONI\n")

    relazioni = Counter()

    visita_relazioni(ast["blocks"], relazioni)

    for (padre, figlio), numero in relazioni.most_common():
        print(f"{padre:16s} -> {figlio:16s} {numero:6d}")

    print("\nTotale relazioni:", sum(relazioni.values()))


    # Collaudo 10 — misura di tutti i blocchi; 546 ulteriori processi Pandoc
    # nel caso di riferimento. L'indice originale resta nella tupla dopo il sort.
    print("\nDIMENSIONE DEI BLOCCHI\n")

    dimensioni = []

    for i, blocco in enumerate(blocks):

        md = blocco_markdown(
            blocco,
            ast["pandoc-api-version"]
        )

        dimensioni.append(
            (i, blocco["t"], len(md))
        )

    dimensioni.sort(
        key=lambda x: x[2],
        reverse=True
    )

    print("I 20 blocchi più grandi:\n")

    for i, tipo, lunghezza in dimensioni[:20]:
        print(f"{i:4d} {tipo:16s} {lunghezza:6d}")


    # Raggruppamento delle lunghezze già disponibili, senza nuove subprocess.
    # setdefault crea la lista solo se la chiave manca; P90 è il nono decile
    # interpolato con metodo inclusive. Per un solo dato si usa quel dato.
    print("\nSTATISTICHE DIMENSIONALI PER TIPO\n")

    gruppi = {}

    for i, tipo, lunghezza in dimensioni:
        gruppi.setdefault(tipo, []).append(lunghezza)

    print(
        f"{'Tipo':16s} {'N':>5s} {'Min':>6s} "
        f"{'Media':>8s} {'Mediana':>8s} "
        f"{'P90':>8s} {'Max':>6s}"
    )

    for tipo, valori in sorted(gruppi.items()):

        p90 = (
            quantiles(valori, n=10, method="inclusive")[8]
            if len(valori) > 1
            else valori[0]
        )

        print(
            f"{tipo:16s} {len(valori):5d} "
            f"{min(valori):6d} "
            f"{mean(valori):8.1f} "
            f"{median(valori):8.1f} "
            f"{p90:8.1f} "
            f"{max(valori):6d}"
        )


    # Collaudo 11 — un percorso per blocco, anche per quelli editoriali.
    # Gli indici del campione sottostante sono specifici del documento di prova:
    # gli indici fuori intervallo vengono ignorati sui documenti più corti.
    print("\nPERCORSI GERARCHICI DEI BLOCCHI\n")

    percorsi = costruisci_percorsi(blocks)

    for i in [0, 1, 15, 19, 20, 25, 26, 28, 29, 427]:
        if i >= len(percorsi):
            continue
        percorso = " / ".join(
            identificatore
            for livello, identificatore in percorsi[i]
        )

        print(f"{i:4d} {blocks[i]['t']:12s} {percorso}")

    print("\nTotale percorsi:", len(percorsi))


    # Collaudo 12a — aggregazione per percorso costante, senza perdita di blocchi.
    # Il dizionario lunghezze ripristina l'accesso per indice dopo l'ordinamento.
    # La somma non include necessariamente i separatori tra blocchi.
    # Riscontro sul documento: 54 segmenti, 546 blocchi complessivi.
    print("\nSEGMENTAZIONE STRUTTURALE\n")

    segmenti = costruisci_segmenti(percorsi)

    lunghezze = {
        i: lunghezza
        for i, tipo, lunghezza in dimensioni
    }

    for a, b, percorso in segmenti:

        caratteri = sum(
            lunghezze[i]
            for i in range(a, b)
        )

        titolo = percorso[-1][1] if percorso else "(radice)"

        print(
            f"[{a:3d},{b:3d}) "
            f"{b-a:4d} blocchi "
            f"{caratteri:6d} car. "
            f"{titolo}"
        )

    print("\nTotale segmenti:", len(segmenti))

    print(
        "Totale blocchi nei segmenti:",
        sum(b-a for a, b, percorso in segmenti)
    )


    # Collaudo 12b — confronto fra dimensione propria e cumulativa.
    # Per una foglia coincidono; per la radice unica il totale è 61149 caratteri.
    # Il documento di riferimento ha 60350 caratteri sorgente: misure differenti.
    print("\nDIMENSIONI CUMULATIVE DELLE SEZIONI\n")

    cumulative = dimensioni_sottoalberi(
        percorsi,
        lunghezze
    )

    for a, b, percorso in segmenti:

        if not percorso:
            continue

        propria = sum(
            lunghezze[i]
            for i in range(a, b)
        )

        totale = cumulative[tuple(percorso)]

        livello, titolo = percorso[-1]

        indent = "    " * (livello - 1)

        print(
            f"{propria:6d} "
            f"{totale:6d} "
            f"{indent}H{livello} {titolo}"
        )

    # Collaudo 13a — adiacenza sequenziale delle formule isolate.
    # Riscontro: 183 isolate su 269 DisplayMath complessivi; tutte precedute
    # da Para, seguite da 161 Para, 11 Header, 11 BlockQuote.
    # Il tipo del vicino non prova un legame semantico; non si aggrega ancora.
    print("\nFORMULE ISOLATE DI PRIMO LIVELLO\n")

    isolate = [
        i
        for i, blocco in enumerate(blocks)
        if formula_isolata(blocco)
    ]

    print("Totale formule isolate:", len(isolate))

    precedenti = Counter(
        blocks[i-1]["t"]
        for i in isolate
        if i > 0
    )

    successivi = Counter(
        blocks[i+1]["t"]
        for i in isolate
        if i+1 < len(blocks)
    )

    print("\nTipo del blocco precedente:")

    for tipo, numero in precedenti.most_common():
        print(f"{tipo:16s} {numero:5d}")

    print("\nTipo del blocco successivo:")

    for tipo, numero in successivi.most_common():
        print(f"{tipo:16s} {numero:5d}")

    print("\nPrime 10 formule isolate:")

    for i in isolate[:10]:
        print(f"{i:4d} {blocks[i]['c'][0]['c'][1]}")

    # ============================================================
    # COLLAUDO 13b - Natura dei blocchi adiacenti
    # ============================================================

    print("\nNATURA DEI BLOCCHI ADIACENTI ALLE FORMULE")

    natura_precedenti = Counter()
    natura_successivi = Counter()

    for i in isolate:

        if i > 0:
            relazione = (
                "stessa sezione"
                if percorsi[i - 1] == percorsi[i]
                else "altra sezione"
            )

            natura_precedenti[
                (natura_blocco(blocks[i - 1]), relazione)
            ] += 1

        if i + 1 < len(blocks):
            relazione = (
                "stessa sezione"
                if percorsi[i + 1] == percorsi[i]
                else "altra sezione"
            )

            natura_successivi[
                (natura_blocco(blocks[i + 1]), relazione)
            ] += 1

    print("\nBlocchi precedenti:")

    for (natura, relazione), numero in natura_precedenti.most_common():
        print(f"{natura:28s} {relazione:16s} {numero:5d}")

    print("\nBlocchi successivi:")

    for (natura, relazione), numero in natura_successivi.most_common():
        print(f"{natura:28s} {relazione:16s} {numero:5d}")

    print("\nTotale precedenti:", sum(natura_precedenti.values()))
    print("Totale successivi:", sum(natura_successivi.values()))

    # ============================================================
    # COLLAUDO 13c - Formule isolate consecutive
    # ============================================================

    print("\nFORMULE ISOLATE CONSECUTIVE")

    for i in isolate:

        if i > 0 and formula_isolata(blocks[i - 1]):

            print(f"\nFormule consecutive: {i - 1}, {i}")

            for j in range(max(0, i - 2),
                           min(len(blocks), i + 2)):

                print(f"\nBLOCCO {j} - {natura_blocco(blocks[j])}")
                print(blocco_markdown(
                    blocks[j],
                    ast["pandoc-api-version"]
                ))

    # ============================================================
    # COLLAUDO 13d - Formule precedute da blocchi non Para
    # ============================================================

    print("\nFORMULE PRECEDUTE DA BLOCCHI NON PARA")

    for i in isolate:

        if i == 0:
            continue

        if blocks[i - 1]["t"] == "Para":
            continue

        print(f"\nFormula isolata: {i}")

        for j in range(i - 1, min(len(blocks), i + 2)):

            print(f"\nBLOCCO {j} - {natura_blocco(blocks[j])}")
            print(blocco_markdown(
                blocks[j],
                ast["pandoc-api-version"]
            ))



if __name__ == "__main__":
    main()
