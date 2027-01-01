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


def main():
    if len(sys.argv) not in (2, 3):
        print("Uso: python cartografia_pdf.py file.pdf [pagina]")
        sys.exit(1)

    percorso = Path(sys.argv[1])
    numero_pagina = int(sys.argv[2]) if len(sys.argv) == 3 else 1

    destinazione = Path("report")
    destinazione.mkdir(exist_ok=True)

    uscita = destinazione / (
        f"{percorso.stem}_pag{numero_pagina:03d}_blocchi.pdf"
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

            cartografia_pagina(estratto[0])
            estratto.save(uscita)

    print(f"Documento: {percorso.name}")
    print(f"Pagina fisica: {numero_pagina}")
    print(f"Cartografia: {uscita}")


if __name__ == "__main__":
    main()

