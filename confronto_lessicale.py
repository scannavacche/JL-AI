import json
import re
import subprocess
import unicodedata
import pymupdf

from bisect import bisect_right
from collections import Counter


def parole(testo):
    testo = unicodedata.normalize("NFKC", testo)
    return Counter(
        p for p in re.findall(
            r"[^\W\d_]+", testo.casefold()
        )
        if len(p) >= 3
    )


def estrai_str(nodo):

    if isinstance(nodo, list):
        for elemento in nodo:
            yield from estrai_str(elemento)

    elif isinstance(nodo, dict):
        tipo = nodo.get("t")

        if tipo in ("Math", "RawBlock", "RawInline"):
            return

        if tipo == "Str":
            yield nodo["c"]
        else:
            yield from estrai_str(nodo.get("c"))


# PIPELINE MARKDOWN

ast = json.loads(subprocess.check_output(
    [
        "pandoc",
        "-f", "markdown+tex_math_single_backslash",
        "-t", "json",
        "md/FCN_Ch02-Norme-v0.5a.md"
    ]
))

md = []
titoli = []

for blocco in ast["blocks"]:

    if blocco["t"] == "Header":
        md.append(Counter())
        titoli.append(" ".join(estrai_str(blocco)))

    if md:
        md[-1].update(
            parole(" ".join(estrai_str(blocco)))
        )


# PIPELINE PDF

doc = pymupdf.open(
    "pdf/FCN_Ch02-Norme-v0.5a.pdf"
)

ancore = []

for nome, dati in doc.resolve_names().items():
    if nome.startswith("section*."):
        p = dati["page"]
        punto = (
            pymupdf.Point(dati["to"])
            * doc[p].transformation_matrix
        )
        ancore.append((p, punto.y, nome))

ancore.sort()
chiavi = [(p, y) for p, y, nome in ancore]

pdf = [Counter() for _ in ancore]

escluse = 0

for p, pagina in enumerate(doc):

    for blocco in pagina.get_text("dict")["blocks"]:

        if blocco["type"] != 0:
            continue

        for linea in blocco["lines"]:

            y = linea["bbox"][1]

            testo = "".join(
                s["text"] for s in linea["spans"]
            )

            i = bisect_right(chiavi, (p, y)) - 1

            if i < 0:
                escluse += 1
                continue

            if (abs(y - 768.50) < 0.1
                    and testo.strip() == str(p + 1)):
                escluse += 1
                continue

            pdf[i].update(parole(testo))


# CONFRONTO

print("Sezioni MD:", len(md))
print("Sezioni PDF:", len(pdf))
print("Linee PDF escluse:", escluse)

assert len(md) == len(pdf)

tot_md = 0
tot_pdf = 0
tot_comuni = 0

print("\nCONFRONTO LESSICALE PER SEZIONE\n")

print(f"{'Sez':>3} {'MD':>5} {'PDF':>5} "
      f"{'Comuni':>6} {'R_MD':>7} {'R_PDF':>7}  Titolo")

for i, (a, b) in enumerate(zip(md, pdf)):

    na = sum(a.values())
    nb = sum(b.values())
    comuni = sum((a & b).values())

    r_md = comuni / na if na else 0
    r_pdf = comuni / nb if nb else 0

    tot_md += na
    tot_pdf += nb
    tot_comuni += comuni

    print(
        f"{i:3d} {na:5d} {nb:5d} "
        f"{comuni:6d} "
        f"{r_md:7.2%} {r_pdf:7.2%}  "
        f"{titoli[i][:45]}"
    )

print("\nBILANCIO COMPLESSIVO")

print("Parole MD:", tot_md)
print("Parole PDF:", tot_pdf)
print("Parole comuni:", tot_comuni)
print(f"Copertura MD: {tot_comuni / tot_md:.2%}")
print(f"Copertura PDF: {tot_comuni / tot_pdf:.2%}")


print("\nANALISI DEI RESIDUI LESSICALI")

residuo_md = Counter()
residuo_pdf = Counter()

for i, (a, b) in enumerate(zip(md, pdf)):

    dm = a - b
    dp = b - a

    residuo_md.update(dm)
    residuo_pdf.update(dp)

    if not dm and not dp:
        continue

    print(f"\nSEZIONE {i} - {titoli[i]}")

    print("Solo MD: ", dict(dm))
    print("Solo PDF:", dict(dp))


print("\nRESIDUI COMPLESSIVI MD\n")

for parola, n in residuo_md.most_common():
    print(f"{parola:25s} {n:4d}")

print("\nRESIDUI COMPLESSIVI PDF\n")

for parola, n in residuo_pdf.most_common():
    print(f"{parola:25s} {n:4d}")

print("\nBilancio residuo MD:", sum(residuo_md.values()))
print("Bilancio residuo PDF:", sum(residuo_pdf.values()))

# COLLAUDO 19e - Normalizzazione selettiva PDF

def lessico_pdf(escludi_math=False, desillaba=False):

    risultato = [Counter() for _ in ancore]

    flags = pymupdf.TEXTFLAGS_DICT

    if desillaba:
        flags |= pymupdf.TEXT_DEHYPHENATE

    fonts = Counter()
    linee = 0

    for p, pagina in enumerate(doc):

        for blocco in pagina.get_text(
            "dict", flags=flags
        )["blocks"]:

            if blocco["type"] != 0:
                continue

            for linea in blocco["lines"]:

                linee += 1
                y = linea["bbox"][1]

                i = bisect_right(chiavi, (p, y)) - 1

                if i < 0:
                    continue

                originale = "".join(
                    s["text"] for s in linea["spans"]
                )

                if (abs(y - 768.50) < 0.1
                        and originale.strip() == str(p + 1)):
                    continue

                frammenti = []

                for span in linea["spans"]:

                    font = span["font"]
                    fonts[font] += len(span["text"])

                    matematico = (
                        "latinmodernmath" in font.casefold()
                    )

                    if escludi_math and matematico:
                        frammenti.append(" ")
                    else:
                        frammenti.append(span["text"])

                risultato[i].update(
                    parole("".join(frammenti))
                )

    return risultato, fonts, linee


print("\nCOLLAUDO 19e - NORMALIZZAZIONE PDF\n")

print(f"{'Variante':22s} {'Linee':>6s} "
      f"{'MD':>5s} {'PDF':>5s} {'Comuni':>6s} "
      f"{'R_MD':>7s} {'R_PDF':>7s}")

for nome, m, d in [
    ("Originale", False, False),
    ("Separazione math", True, False),
    ("Desillabazione", False, True),
    ("Combinata", True, True)
]:

    risultato, fonts, linee = lessico_pdf(m, d)

    na = sum(sum(a.values()) for a in md)
    nb = sum(sum(b.values()) for b in risultato)

    comuni = sum(
        sum((a & b).values())
        for a, b in zip(md, risultato)
    )

    print(
        f"{nome:22s} {linee:6d} "
        f"{na:5d} {nb:5d} {comuni:6d} "
        f"{comuni / na:7.2%} "
        f"{comuni / nb:7.2%}"
    )

print("\nCENSIMENTO DEI FONT\n")

for font, n in fonts.most_common():
    print(f"{font:35s} {n:6d}")

pdf_math, _, _ = lessico_pdf(True, False)

mancanti = Counter()
eccedenti = Counter()

print("\nRESIDUI DOPO SEPARAZIONE MATEMATICA\n")

for i, (a, b) in enumerate(zip(md, pdf_math)):

    dm = a - b
    dp = b - a

    mancanti.update(dm)
    eccedenti.update(dp)

    if dm or dp:
        print(f"\nSEZIONE {i} - {titoli[i]}")
        print("Solo MD: ", dict(dm))
        print("Solo PDF:", dict(dp))

print("\nRESIDUO MD COMPLESSIVO")

for parola, n in mancanti.most_common():
    print(f"{parola:25s} {n:4d}")

print("\nTotale MD:", sum(mancanti.values()))
print("Totale PDF:", sum(eccedenti.values()))

