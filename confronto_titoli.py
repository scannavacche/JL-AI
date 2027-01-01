import sys
from pathlib import Path
from collections import Counter

import pymupdf

from pandoc_ast import leggi_ast


# Collaudo 18a — Estrazione del titolo dal payload

def testo_titolo(inlines):
    parti = []

    for nodo in inlines:
        tipo = nodo["t"]

        if tipo == "Str":
            parti.append(nodo["c"])

        elif tipo == "Space":
            parti.append(" ")

        elif tipo == "Math":
            parti.append(nodo["c"][1])

        else:
            raise ValueError(f"Inline non gestito: {tipo}")

    return "".join(parti)


def main():

    if len(sys.argv) != 3:
        sys.exit("Uso: python confronto_titoli.py file.md file.pdf")

    _, ast = leggi_ast(Path(sys.argv[1]))

    titoli = []

    for i, blocco in enumerate(ast["blocks"]):

        if blocco["t"] != "Header":
            continue

        livello, attributi, inlines = blocco["c"]

        titoli.append(
            (i, livello, testo_titolo(inlines))
        )

    with pymupdf.open(sys.argv[2]) as documento:
        segnalibri = documento.get_toc()

    freq_md = Counter(l for i, l, t in titoli)
    freq_pdf = Counter(l for l, t, p in segnalibri)

    print("\nDISTRIBUZIONE DEI LIVELLI\n")

    for l in sorted(freq_md.keys() | freq_pdf.keys()):
        print(f"H{l}  MD={freq_md[l]:3d}  PDF={freq_pdf[l]:3d}")

    confrontabili = [
        t for t in titoli if t[1] <= 3
    ]

    print("\nCONFRONTO TITOLI H1-H3\n")

    if len(confrontabili) != len(segnalibri):
        sys.exit("Numero di titoli non coincidente")

    coincidenti = 0

    for md, pdf in zip(confrontabili, segnalibri):

        i, lm, tm = md
        lp, tp, pagina = pdf

        uguali = lm == lp and tm == tp
        coincidenti += int(uguali)

        esito = "OK" if uguali else "DIFF"

        print(f"{esito:4s} B{i:03d} H{lm} P{pagina:02d} {tm}")

        if not uguali:
            print(f"     PDF: H{lp} {tp}")

    print(f"\nCoincidenti: {coincidenti}/{len(confrontabili)}")

    print("\nTITOLI MD DI LIVELLO SUPERIORE A 3\n")

    for i, l, t in titoli:
        if l > 3:
            print(f"B{i:03d} H{l} {t}")


if __name__ == "__main__":
    main()