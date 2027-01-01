import sys
from pathlib import Path

import pymupdf


def cartografia_pagina(pagina):
    dati = pagina.get_text("rawdict")

    for blocco in dati["blocks"]:
        if blocco["type"] != 0:
            continue

        rettangolo = pymupdf.Rect(blocco["bbox"])

        pagina.draw_rect(
            rettangolo,
            color=(1, 0, 0),
            width=0.5,
            overlay=True
        )

        pagina.insert_text(
            pymupdf.Point(
                rettangolo.x0 - 20,
                rettangolo.y0 + 8
            ),
            f"B{blocco['number']}",
            fontsize=7,
            color=(1, 0, 0),
            overlay=True
        )

# Collaudo 17a — Cartografia delle Line

def cartografia_linee(pagina):
    dati = pagina.get_text("rawdict")

    for blocco in dati["blocks"]:
        if blocco["type"] != 0:
            continue

        for i, linea in enumerate(blocco["lines"]):
            rettangolo = pymupdf.Rect(linea["bbox"])

            pagina.draw_rect(
                rettangolo,
                color=(0, 0, 1),
                width=0.5,
                overlay=True
            )

            pagina.insert_text(
                pymupdf.Point(
                    max(2, rettangolo.x0 - 35),
                    rettangolo.y0 + 7
                ),
                f"B{blocco['number']}.L{i}",
                fontsize=6,
                color=(0, 0, 1),
                overlay=True
            )

# Collaudo 17b — Cartografia degli Span di un Block

def cartografia_span(pagina, numero_blocco):
    dati = pagina.get_text("rawdict")

    for blocco in dati["blocks"]:
        if blocco["type"] != 0:
            continue

        if blocco["number"] != numero_blocco:
            continue

        for i, linea in enumerate(blocco["lines"]):
            for j, span in enumerate(linea["spans"]):

                rettangolo = pymupdf.Rect(span["bbox"])
                testo = "".join(c["c"] for c in span["chars"])
                ident = f"B{numero_blocco}.L{i}.S{j}"

                pagina.draw_rect(
                    rettangolo,
                    color=(0, 0.6, 0),
                    width=0.5,
                    overlay=True
                )

                print(
                    f"{ident:14s} "
                    f"{span['font']:15s} "
                    f"{span['size']:6.2f} "
                    f"{span['flags']:3d} "
                    f"{testo!r}"
                )

        return

    sys.exit("Blocco testuale non trovato")



def main():
    if len(sys.argv) not in (2, 3, 4, 5):
        sys.exit(
            "Uso: python cartografia_pdf.py "
            "file.pdf [pagina] [blocchi|linee|span] [blocco]"
        )

    percorso = Path(sys.argv[1])
    numero_pagina = int(sys.argv[2]) if len(sys.argv) >= 3 else 1
    livello = sys.argv[3] if len(sys.argv) >= 4 else "blocchi"

    if livello not in ("blocchi", "linee", "span"):
        sys.exit("Livello non valido")

    numero_blocco = None

    if livello == "span":
        if len(sys.argv) != 5:
            sys.exit("Specificare il numero del blocco")

        numero_blocco = int(sys.argv[4])

    elif len(sys.argv) == 5:
        sys.exit("La selezione del blocco richiede span")

    destinazione = Path("report")
    destinazione.mkdir(exist_ok=True)

    suffisso = livello

    if livello == "span":
        suffisso = f"span_B{numero_blocco:03d}"

    uscita = destinazione / (
        f"{percorso.stem}_pag{numero_pagina:03d}_{suffisso}.pdf"
    )

    with pymupdf.open(percorso) as documento:

        if not 1 <= numero_pagina <= len(documento):
            sys.exit("Numero di pagina non valido")

        with pymupdf.open() as estratto:

            estratto.insert_pdf(
                documento,
                from_page=numero_pagina - 1,
                to_page=numero_pagina - 1
            )

            pagina = estratto[0]

            if livello == "blocchi":
                cartografia_pagina(pagina)

            elif livello == "linee":
                cartografia_linee(pagina)

            else:
                cartografia_span(pagina, numero_blocco)

            estratto.save(uscita)

    print(f"Documento: {percorso.name}")
    print(f"Pagina fisica: {numero_pagina}")
    print(f"Cartografia: {uscita}")


if __name__ == "__main__":
    main()

