import sys
from pathlib import Path
from collections import Counter

import pymupdf


def censimento_pagina(pagina):
    dati = pagina.get_text("rawdict")

    frequenze = Counter()
    font = Counter()

    print(f"\nPAGINA {pagina.number + 1}")
    print(f"Dimensioni: {pagina.rect.width:.2f} x "
          f"{pagina.rect.height:.2f} pt")

    for blocco in dati["blocks"]:
        frequenze["Block"] += 1

        if blocco["type"] != 0:
            frequenze["Block non testuale"] += 1
            continue

        frequenze["Block testuale"] += 1

        print(f"\nBLOCK {blocco['number']}")
        print(f"  bbox = {blocco['bbox']}")

        for linea in blocco["lines"]:
            frequenze["Line"] += 1

            for span in linea["spans"]:
                frequenze["Span"] += 1

                caratteri = span["chars"]
                testo = "".join(c["c"] for c in caratteri)

                frequenze["Character"] += len(caratteri)

                chiave = (
                    span["font"],
                    round(span["size"], 2),
                    span["flags"]
                )

                font[chiave] += len(caratteri)

                print(
                    f"  {span['font']:25s} "
                    f"{span['size']:6.2f} "
                    f"{span['flags']:3d} "
                    f"{testo!r}"
                )

    print("\nCENSIMENTO STRUTTURALE")

    for tipo, numero in frequenze.items():
        print(f"{tipo:25s} {numero:8d}")

    print("\nCENSIMENTO TIPOGRAFICO")
    print(f"{'Font':30s} {'Size':>8s} "
          f"{'Flags':>8s} {'Chars':>8s}")

    for (nome, size, flags), numero in font.most_common():
        print(f"{nome:30s} {size:8.2f} "
              f"{flags:8d} {numero:8d}")


def main():
    if len(sys.argv) not in (2, 3):
        print("Uso: python censimento_pdf.py file.pdf [pagina]")
        sys.exit(1)

    percorso = Path(sys.argv[1])
    numero_pagina = int(sys.argv[2]) if len(sys.argv) == 3 else 1

    with pymupdf.open(percorso) as documento:
        print(f"Documento: {percorso.name}")
        print(f"Pagine: {len(documento)}")
        print(f"Metadati: {documento.metadata}")

        print("\nSEGNALIBRI")

        for livello, titolo, pagina in documento.get_toc():
            print(f"{'  ' * (livello - 1)}{titolo} -> {pagina}")

        if not 1 <= numero_pagina <= len(documento):
            sys.exit("Numero di pagina non valido")

        censimento_pagina(documento[numero_pagina - 1])


if __name__ == "__main__":
    main()