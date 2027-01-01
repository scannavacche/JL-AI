import sys
from pathlib import Path

import pymupdf

from pandoc_ast import leggi_ast
from confronto_titoli import testo_titolo


# Collaudo 18b — Ricostruzione dalla destinazione PDF

def recupera_titolo(pagina, x, y):

    candidati = []

    for blocco in pagina.get_text("dict")["blocks"]:

        for linea in blocco.get("lines", []):

            x0, y0, _, _ = linea["bbox"]

            if not -1 <= y0 - y <= 8:
                continue

            span = [
                s for s in linea["spans"]
                if s["text"].strip()
            ]

            if not span:
                continue

            if not all(
                s["font"] == "LMRoman10-Bold"
                and abs(s["size"] - 9.96) < 0.05
                for s in span
            ):
                continue

            testo = "".join(
                s["text"] for s in linea["spans"]
            ).strip()

            candidati.append((x0, y0, testo))

    iniziali = [
        c for c in candidati
        if abs(c[0] - x) <= 2
    ]

    if len(iniziali) != 1:
        return None

    _, base, _ = iniziali[0]

    frammenti = [
        c for c in sorted(candidati)
        if abs(c[1] - base) < 0.5
        and c[0] >= x - 2
    ]

    return " ".join(c[2] for c in frammenti)


def main():

    if len(sys.argv) != 3:
        sys.exit("Uso: python recupero_titoli_pdf.py file.md file.pdf")

    recuperati = []

    with pymupdf.open(sys.argv[2]) as doc:

        destinazioni = doc.resolve_names()

        associate = {
            v[3].get("nameddest")
            for v in doc.get_toc(simple=False)
        }

        nascoste = sorted(
            (
                n for n in destinazioni
                if n.startswith("section*.")
                and n not in associate
            ),
            key=lambda n: int(n.split(".")[-1])
        )

        for nome in nascoste:

            dati = destinazioni[nome]
            pagina = doc[dati["page"]]

            punto = (
                pymupdf.Point(dati["to"])
                * pagina.transformation_matrix
            )

            titolo = recupera_titolo(
                pagina, punto.x, punto.y
            )

            recuperati.append(
                (nome, dati["page"] + 1, titolo)
            )

    # Il Markdown interviene soltanto nella verifica.

    _, ast = leggi_ast(Path(sys.argv[1]))

    attesi = [
        (i, testo_titolo(b["c"][2]))
        for i, b in enumerate(ast["blocks"])
        if b["t"] == "Header" and b["c"][0] == 4
    ]

    print("Titoli attesi:", len(attesi))
    print("Destinazioni elaborate:", len(recuperati))

    if len(attesi) != len(recuperati):
        sys.exit("Numero di titoli non coincidente")

    coincidenti = 0

    print("\nVERIFICA TITOLI RECUPERATI\n")

    for md, pdf in zip(attesi, recuperati):

        indice, testo_md = md
        nome, pagina, testo_pdf = pdf

        uguali = testo_md == testo_pdf
        coincidenti += int(uguali)

        esito = "OK" if uguali else "DIFF"

        print(
            f"{esito:4s} B{indice:03d} "
            f"P{pagina:02d} {nome}: {testo_pdf}"
        )

        if not uguali:
            print("     Atteso:", testo_md)

    print(f"\nCoincidenti: {coincidenti}/{len(attesi)}")


if __name__ == "__main__":
    main()
