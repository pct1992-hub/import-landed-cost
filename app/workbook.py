"""Write a small Excel file with working formulas, using only Python's standard library.

Author: Peter Thompson

A cell is None, text, a number, or a tuple: (value or "=formula", style) or ("=formula", style, result).
The saved result shows in previews. Excel recalculates every formula when the file opens.
"""

import io
import zipfile
from xml.sax.saxutils import escape

STYLES = {"text": 0, "title": 1, "header": 2, "money": 3, "money_kg": 4, "percent": 5, "number": 6, "input_money": 7, "input_percent": 8, "input_number": 9, "input_money_kg": 10, "total": 11, "wrap": 12}
FORMATS = '<numFmts count="3"><numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0"/><numFmt numFmtId="165" formatCode="&quot;$&quot;#,##0.00"/><numFmt numFmtId="166" formatCode="0.0%"/></numFmts>'
FONTS = ('<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="14"/><name val="Calibri"/></font>'
         '<font><b/><sz val="11"/><name val="Calibri"/></font><font><sz val="11"/><color rgb="FF1757AC"/><name val="Calibri"/></font></fonts>')
XFS = [(0, 0), (0, 1), (0, 2), (164, 0), (165, 0), (166, 0), (3, 0), (164, 3), (166, 3), (3, 3), (165, 3), (164, 2), (0, 0)]
NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def column(n):
    return chr(65 + n)


def cell(ref, c):
    value, style, result = (c + (None,))[:3] if isinstance(c, tuple) else (c, "text", None)
    s = f' s="{STYLES[style]}"' if STYLES[style] else ""
    if isinstance(value, str) and value.startswith("="):
        saved = "" if result is None else f"<v>{float(result)!r}</v>"
        return f'<c r="{ref}"{s}><f>{escape(value[1:])}</f>{saved}</c>'
    if isinstance(value, str):
        return f'<c r="{ref}"{s} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'
    return f'<c r="{ref}"{s}><v>{float(value)!r}</v></c>'


def sheet(rows, widths):
    cols = "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths, 1))
    body = "".join(f'<row r="{r}">' + "".join(cell(f"{column(i)}{r}", c) for i, c in enumerate(row) if c is not None) + "</row>" for r, row in enumerate(rows, 1) if row)
    return f"{HEAD}<worksheet {NS}><cols>{cols}</cols><sheetData>{body}</sheetData></worksheet>"


def build(sheets, author="Peter Thompson"):
    """sheets is a list of (name, rows, column widths). Returns the file as bytes."""
    xfs = "".join(f'<xf numFmtId="{n}" fontId="{f}" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1"'
                  + (' applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>' if i == STYLES["wrap"] else "/>") for i, (n, f) in enumerate(XFS))
    styles = (f'{HEAD}<styleSheet {NS}>{FORMATS}{FONTS}<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
              '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
              f'<cellXfs count="{len(XFS)}">{xfs}</cellXfs></styleSheet>')
    names = "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _, _) in enumerate(sheets, 1))
    book = f'{HEAD}<workbook {NS} xmlns:r="{REL}"><sheets>{names}</sheets><calcPr calcId="0" fullCalcOnLoad="1"/></workbook>'
    links = "".join(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
    package = "http://schemas.openxmlformats.org/package/2006"
    main = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    types = "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{main}.worksheet+xml"/>' for i in range(1, len(sheets) + 1))
    files = {
        "[Content_Types].xml": f'{HEAD}<Types xmlns="{package}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                               f'<Override PartName="/xl/workbook.xml" ContentType="{main}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{main}.styles+xml"/>'
                               f'<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>{types}</Types>',
        "_rels/.rels": f'{HEAD}<Relationships xmlns="{package}/relationships"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>'
                       f'<Relationship Id="rId2" Type="{package}/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
        "docProps/core.xml": f'{HEAD}<cp:coreProperties xmlns:cp="{package}/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:creator>{escape(author)}</dc:creator></cp:coreProperties>',
        "xl/workbook.xml": book,
        "xl/_rels/workbook.xml.rels": f'{HEAD}<Relationships xmlns="{package}/relationships">{links}<Relationship Id="rId{len(sheets) + 1}" Type="{REL}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": styles,
        **{f"xl/worksheets/sheet{i}.xml": sheet(rows, widths) for i, (_, rows, widths) in enumerate(sheets, 1)},
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
    return out.getvalue()
