"""Build the Tableau workbook (.twb) from the gold CSV tables.

Reads the five gold CSVs produced by ``src/gold.py`` and emits a Tableau
2026.3-compatible ``.twb`` with one worksheet per business question and one
dashboard that arranges them.  Paths and file names come from
``config.settings``; only the gold schema (column roles) described in
``docs/dashboard_spec.md`` is declared here.

Run from the repository root::

    PYTHONPATH="$HOME/aelibs:src" /usr/bin/python3 tools/build_workbook.py

The workbook is written to the repository root as ``assignment-5791377.twb``.
"""
from __future__ import annotations

import csv
import os
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

from config.settings import (
    G1_MONTH_BRANCH,
    G2_LATE_BRANCH,
    G2_LATE_MONTH,
    G3_CATEGORY_TYPE,
    G4_FINES,
    GOLD_DIR as _GOLD_DIR,
)

# GOLD_DIR can be overridden by the GOLD_DIR environment variable; the
# default comes from config.settings. The generator reads the CSV headers
# from this directory and writes its location into the Tableau connection.
GOLD_DIR = Path(os.environ.get("GOLD_DIR", str(_GOLD_DIR)))

OUT_FILE = Path(__file__).resolve().parent.parent / "assignment-5791377.twb"

# Columns that are continuous amounts/rates rather than integer counts.
REAL_COLS = {"late_rate", "total_fine_gbp"}
# Free-text identifiers that are dimensions.
DIM_COLS = {"month", "branch_id", "branch_name", "category", "item_type"}

FINGERPRINT = (
    "_.fcp.WorkbookFingerprinting.true...author-id='372e0580e51a2ace4febf7cb856a41232c6f7efe3e2e78c0f264ac29803bb5ca' "
    "_.fcp.WorkbookFingerprinting.true...creator-author-id='372e0580e51a2ace4febf7cb856a41232c6f7efe3e2e78c0f264ac29803bb5ca' "
    "_.fcp.WorkbookFingerprinting.true...creator-license-type='free' "
    "_.fcp.WorkbookFingerprinting.true...creator-machine-id='b740ff30278d1b11ba1af35565f9fffe4187b2a9f7ec81c9777e76ed5db87a5d' "
    "_.fcp.WorkbookFingerprinting.true...license-type='free' "
    "_.fcp.WorkbookFingerprinting.true...machine-id='b740ff30278d1b11ba1af35565f9fffe4187b2a9f7ec81c9777e76ed5db87a5d'"
)


def _col_type(col: str) -> str:
    if col in REAL_COLS:
        return "real"
    if col in DIM_COLS:
        return "string"
    return "integer"


def _caption(col: str) -> str:
    return col.replace("_", " ").title()


def _rid() -> str:
    return uuid.uuid4().hex[:26]


def _uid() -> str:
    return "{" + str(uuid.uuid4()).upper() + "}"


def _instance(kind: str, col: str) -> str:
    if kind == "dim":
        return f"none:{col}:nk"
    return f"sum:{col}:qk"


# ------------------------------------------------------------------ views
# Each view maps one gold table to a worksheet.  Shelf entries are
# ``("dim", column)`` or ``("measure", column)``.
VIEWS = [
    {
        "sheet": "1. Loans by month and branch",
        "file": G1_MONTH_BRANCH,
        "rows": [("measure", "loans")],
        "cols": [("dim", "month")],
        "color": ("dim", "branch_name"),
        "text": None,
        "mark": "Line",
    },
    {
        "sheet": "2. Late returns by branch",
        "file": G2_LATE_BRANCH,
        "rows": [("dim", "branch_name")],
        "cols": [("measure", "late_rate")],
        "color": None,
        "text": ("measure", "late_returns"),
        "mark": "Bar",
    },
    {
        "sheet": "3. Late rate by month",
        "file": G2_LATE_MONTH,
        "rows": [("measure", "late_rate")],
        "cols": [("dim", "month")],
        "color": None,
        "text": None,
        "mark": "Line",
    },
    {
        "sheet": "4. Loans by category and type",
        "file": G3_CATEGORY_TYPE,
        "rows": [("measure", "loans")],
        "cols": [("dim", "category")],
        "color": ("dim", "item_type"),
        "text": None,
        "mark": "Bar",
    },
    {
        "sheet": "5. Fines by branch and category",
        "file": G4_FINES,
        "rows": [("dim", "branch_name")],
        "cols": [("measure", "total_fine_gbp")],
        "color": ("dim", "category"),
        "text": None,
        "mark": "Bar",
    },
]


def read_headers(file_name: str) -> list[str]:
    with open(GOLD_DIR / file_name, newline="", encoding="utf-8") as fh:
        return next(csv.reader(fh))


# ------------------------------------------------------------- datasource
def metadata_record(col: str, dt: str, ordinal: int, obj_id: str, stem: str) -> str:
    if dt == "string":
        return (
            f"          <metadata-record class='column'>\n"
            f"            <remote-name>{escape(col)}</remote-name>\n"
            f"            <remote-type>129</remote-type>\n"
            f"            <local-name>[{col}]</local-name>\n"
            f"            <parent-name>[{stem}.csv]</parent-name>\n"
            f"            <remote-alias>{escape(col)}</remote-alias>\n"
            f"            <ordinal>{ordinal}</ordinal>\n"
            f"            <local-type>string</local-type>\n"
            f"            <aggregation>Count</aggregation>\n"
            f"            <scale>1</scale>\n"
            f"            <width>1073741823</width>\n"
            f"            <contains-null>true</contains-null>\n"
            f"            <collation flag='0' name='LZH_RCN' />\n"
            f"            <object-id>[{obj_id}]</object-id>\n"
            f"          </metadata-record>\n"
        )
    if dt == "real":
        return (
            f"          <metadata-record class='column'>\n"
            f"            <remote-name>{escape(col)}</remote-name>\n"
            f"            <remote-type>5</remote-type>\n"
            f"            <local-name>[{col}]</local-name>\n"
            f"            <parent-name>[{stem}.csv]</parent-name>\n"
            f"            <remote-alias>{escape(col)}</remote-alias>\n"
            f"            <ordinal>{ordinal}</ordinal>\n"
            f"            <local-type>real</local-type>\n"
            f"            <aggregation>Sum</aggregation>\n"
            f"            <precision>15</precision>\n"
            f"            <contains-null>true</contains-null>\n"
            f"            <object-id>[{obj_id}]</object-id>\n"
            f"          </metadata-record>\n"
        )
    return (
        f"          <metadata-record class='column'>\n"
        f"            <remote-name>{escape(col)}</remote-name>\n"
        f"            <remote-type>20</remote-type>\n"
        f"            <local-name>[{col}]</local-name>\n"
        f"            <parent-name>[{stem}.csv]</parent-name>\n"
        f"            <remote-alias>{escape(col)}</remote-alias>\n"
        f"            <ordinal>{ordinal}</ordinal>\n"
        f"            <local-type>integer</local-type>\n"
        f"            <aggregation>Sum</aggregation>\n"
        f"            <contains-null>true</contains-null>\n"
        f"            <object-id>[{obj_id}]</object-id>\n"
        f"          </metadata-record>\n"
    )


def build_datasource(file_name: str) -> tuple[str, dict]:
    """Return (datasource XML, metadata with fed/connection/columns)."""
    headers = read_headers(file_name)
    stem = file_name[:-4]
    fed = f"federated.{_rid()}"
    ntc = f"textscan.{_rid()}"
    obj_id = f"{stem}.csv_{uuid.uuid4().hex}"

    cols: list[tuple[str, str]] = [(c, _col_type(c)) for c in headers]

    relation_cols = "\n".join(
        f"            <column datatype='{dt}' name='{escape(c)}' ordinal='{i}' />"
        for i, (c, dt) in enumerate(cols)
    )

    capability = (
        "          <metadata-record class='capability'>\n"
        "            <remote-name />\n"
        "            <remote-type>0</remote-type>\n"
        f"            <parent-name>[{stem}.csv]</parent-name>\n"
        "            <remote-alias />\n"
        "            <aggregation>Count</aggregation>\n"
        "            <contains-null>true</contains-null>\n"
        "            <attributes>\n"
        "              <attribute datatype='string' name='character-set'>&quot;UTF-8&quot;</attribute>\n"
        "              <attribute datatype='string' name='collation'>&quot;en_GB&quot;</attribute>\n"
        "              <attribute datatype='string' name='currency'>&quot;£&quot;</attribute>\n"
        "              <attribute datatype='string' name='field-delimiter'>&quot;,&quot;</attribute>\n"
        "              <attribute datatype='string' name='header-row'>&quot;true&quot;</attribute>\n"
        "              <attribute datatype='string' name='locale'>&quot;en_GB&quot;</attribute>\n"
        "              <attribute datatype='string' name='single-char'>&quot;&quot;</attribute>\n"
        "            </attributes>\n"
        "          </metadata-record>\n"
    )

    records = capability + "".join(
        metadata_record(c, dt, i, obj_id, stem) for i, (c, dt) in enumerate(cols)
    )

    top_cols = [
        f"      <column caption='{escape(stem)}.csv' datatype='table' "
        f"name='[__tableau_internal_object_id__].[{obj_id}]' role='measure' type='quantitative' />"
    ]
    for c, dt in cols:
        role = "dimension" if dt == "string" else "measure"
        vtype = "nominal" if dt == "string" else "quantitative"
        top_cols.append(
            f"      <column caption='{escape(_caption(c))}' datatype='{dt}' "
            f"name='[{escape(c)}]' role='{role}' type='{vtype}' />"
        )

    object_graph = (
        "      <object-graph>\n"
        "        <objects>\n"
        f"          <object caption='{escape(stem)}.csv' id='{obj_id}'>\n"
        "            <properties context=''>\n"
        f"              <relation connection='{ntc}' name='{escape(stem)}.csv' "
        f"table='[{stem}#csv]' type='table'>\n"
        "                <columns character-set='UTF-8' header='yes' locale='en_GB' separator=','>\n"
        + "\n".join(
            f"                  <column datatype='{dt}' name='{escape(c)}' ordinal='{i}' />"
            for i, (c, dt) in enumerate(cols)
        )
        + "\n"
        "                </columns>\n"
        "              </relation>\n"
        "            </properties>\n"
        "          </object>\n"
        "        </objects>\n"
        "      </object-graph>\n"
    )

    xml = (
        f"    <datasource caption='{escape(stem)}' inline='true' name='{fed}' version='18.1'>\n"
        "      <connection class='federated'>\n"
        "        <named-connections>\n"
        f"          <named-connection caption='{escape(stem)}' name='{ntc}'>\n"
        f"            <connection class='textscan' directory='{escape(str(GOLD_DIR))}' "
        f"filename='{escape(file_name)}' password='' server='' />\n"
        "          </named-connection>\n"
        "        </named-connections>\n"
        f"        <relation connection='{ntc}' name='{escape(stem)}.csv' "
        f"table='[{stem}#csv]' type='table'>\n"
        "          <columns character-set='UTF-8' header='yes' locale='en_GB' separator=','>\n"
        f"{relation_cols}\n"
        "          </columns>\n"
        "        </relation>\n"
        "        <metadata-records>\n"
        f"{records}"
        "        </metadata-records>\n"
        "      </connection>\n"
        "      <aliases enabled='yes' />\n"
        + "\n".join(top_cols)
        + "\n"
        "      <layout dim-ordering='alphabetic' measure-ordering='alphabetic' show-structure='true' />\n"
        "      <date-options start-of-week='monday' />\n"
        f"{object_graph}"
        "    </datasource>\n"
    )

    meta = {"fed": fed, "ntc": ntc, "cols": cols, "file": file_name}
    return xml, meta


# ------------------------------------------------------------ worksheet
def build_worksheet(view: dict, ds: dict) -> str:
    fed = ds["fed"]
    headers = {c: dt for c, dt in ds["cols"]}

    used: list[tuple[str, str]] = []
    for shelf in ("rows", "cols"):
        used.extend(view[shelf])
    for enc in (view["color"], view["text"]):
        if enc:
            used.append(enc)

    dep_cols = []
    dep_insts = []
    for kind, col in used:
        dt = headers[col]
        role = "dimension" if kind == "dim" else "measure"
        vtype = "nominal" if kind == "dim" else "quantitative"
        derivation = "None" if kind == "dim" else "Sum"
        dep_cols.append(
            f"            <column datatype='{dt}' name='[{escape(col)}]' "
            f"role='{role}' type='{vtype}' />"
        )
        dep_insts.append(
            f"            <column-instance column='[{escape(col)}]' derivation='{derivation}' "
            f"name='[{_instance(kind, col)}]' pivot='key' type='{vtype}' />"
        )

    def shelf_expr(entries: list[tuple[str, str]]) -> str:
        return ",".join(
            f"[{fed}].[{_instance(kind, col)}]" for kind, col in entries
        )

    encodings = []
    if view["color"]:
        kind, col = view["color"]
        encodings.append(
            f"              <color column='[{fed}].[{_instance(kind, col)}]' />"
        )
    if view["text"]:
        kind, col = view["text"]
        encodings.append(
            f"              <text column='[{fed}].[{_instance(kind, col)}]' />"
        )
    enc_block = ""
    if encodings:
        enc_block = (
            "            <encodings>\n" + "\n".join(encodings) + "\n"
            "            </encodings>\n"
        )

    rows_expr = shelf_expr(view["rows"])
    cols_expr = shelf_expr(view["cols"])

    return (
        f"    <worksheet name='{escape(view['sheet'])}'>\n"
        "      <table>\n"
        "        <view>\n"
        "          <datasources>\n"
        f"            <datasource caption='{escape(ds['file'][:-4])}' name='{fed}' />\n"
        "          </datasources>\n"
        f"          <datasource-dependencies datasource='{fed}'>\n"
        + "\n".join(dep_cols)
        + "\n"
        + "\n".join(dep_insts)
        + "\n"
        "          </datasource-dependencies>\n"
        "          <aggregation value='true' />\n"
        "        </view>\n"
        "        <style />\n"
        "        <panes>\n"
        "          <pane selection-relaxation-option='selection-relaxation-allow'>\n"
        "            <view>\n"
        "              <breakdown value='auto' />\n"
        "            </view>\n"
        f"            <mark class='{escape(view['mark'])}' />\n"
        f"{enc_block}"
        "          </pane>\n"
        "        </panes>\n"
        f"        <rows>{rows_expr}</rows>\n"
        f"        <cols>{cols_expr}</cols>\n"
        "      </table>\n"
        f"      <simple-id uuid='{_uid()}' />\n"
        "    </worksheet>\n"
    )


# ------------------------------------------------------------- dashboard
def build_dashboard(sheets: list[str]) -> str:
    # Two columns: left holds sheets 0,1; right holds sheets 2,3,4.
    left = sheets[:2]
    right = sheets[2:]
    zones = []
    zone_id = 10

    def view_zone(name: str, h: int, x: int, w: int, y: int) -> str:
        nonlocal zone_id
        zid = zone_id
        zone_id += 1
        return (
            f"              <zone h='{h}' id='{zid}' name='{escape(name)}' w='{w}' x='{x}' y='{y}'>\n"
            "                <zone-style>\n"
            "                  <format attr='border-color' value='#444444' />\n"
            "                  <format attr='border-style' value='none' />\n"
            "                  <format attr='border-width' value='0' />\n"
            "                  <format attr='margin' value='4' />\n"
            "                </zone-style>\n"
            "              </zone>\n"
        )

    left_zones = "".join(
        view_zone(n, 48000 if i == 0 else 48000, 800, 57900, 1000 + i * 49000)
        for i, n in enumerate(left)
    )
    right_zones = "".join(
        view_zone(n, 31600, 800, 57900, 1000 + i * 32500)
        for i, n in enumerate(right)
    )

    return (
        "    <dashboard enable-sort-zone-taborder='true' name='Dashboard 1'>\n"
        "      <style />\n"
        "      <size maxheight='1000' maxwidth='1600' minheight='1000' minwidth='1600' />\n"
        "      <zones>\n"
        "        <zone h='100000' id='4' type-v2='layout-basic' w='100000' x='0' y='0'>\n"
        "          <zone h='98000' id='7' param='horz' type-v2='layout-flow' w='98400' x='800' y='1000'>\n"
        "            <zone h='98000' id='5' type-v2='layout-basic' w='49149' x='800' y='1000'>\n"
        f"{left_zones}"
        "            </zone>\n"
        "            <zone h='98000' id='6' type-v2='layout-basic' w='49149' x='50000' y='1000'>\n"
        f"{right_zones}"
        "            </zone>\n"
        "          </zone>\n"
        "        </zone>\n"
        "      </zones>\n"
        f"      <simple-id uuid='{_uid()}' />\n"
        "    </dashboard>\n"
    )


def build_windows(sheets: list[str]) -> str:
    blocks = []
    for name in sheets:
        blocks.append(
            f"    <window class='worksheet' name='{escape(name)}'>\n"
            "      <cards>\n"
            "        <edge name='left'>\n"
            "          <strip size='160'>\n"
            "            <card type='pages' />\n"
            "            <card type='filters' />\n"
            "            <card type='marks' />\n"
            "          </strip>\n"
            "        </edge>\n"
            "        <edge name='top'>\n"
            "          <strip size='2147483647'>\n"
            "            <card type='columns' />\n"
            "          </strip>\n"
            "          <strip size='2147483647'>\n"
            "            <card type='rows' />\n"
            "          </strip>\n"
            "          <strip size='31'>\n"
            "            <card type='title' />\n"
            "          </strip>\n"
            "        </edge>\n"
            "      </cards>\n"
            f"      <simple-id uuid='{_uid()}' />\n"
            "    </window>\n"
        )
    blocks.append(
        "    <window class='dashboard' maximized='true' name='Dashboard 1'>\n"
        "      <viewpoints />\n"
        "      <active id='-1' />\n"
        f"      <simple-id uuid='{_uid()}' />\n"
        "    </window>\n"
    )
    return "  <windows source-height='30'>\n" + "".join(blocks) + "  </windows>\n"


def main() -> None:
    ds_xml, ds_meta = [], []
    views_ds = []
    for view in VIEWS:
        xml, meta = build_datasource(view["file"])
        ds_xml.append(xml)
        views_ds.append((view, meta))

    ws_xml = "".join(build_worksheet(v, m) for v, m in views_ds)
    sheets = [v["sheet"] for v, _ in views_ds]
    dash_xml = build_dashboard(sheets)
    windows_xml = build_windows(sheets)

    twb = (
        "<?xml version='1.0' encoding='utf-8' ?>\n"
        "\n"
        "<!-- build 20263.26.1022.1645; generated by tools/build_workbook.py -->\n"
        f"<workbook {FINGERPRINT} original-version='18.1' "
        "source-build='2026.3.0 (20263.26.1022.1645)' source-platform='mac' "
        "version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>\n"
        "  <document-format-change-manifest>\n"
        "    <AccessibleZoneTabOrder />\n"
        "    <AnimationOnByDefault />\n"
        "    <AutoCreateAndUpdateDSDPhoneLayouts />\n"
        "    <MarkAnimation />\n"
        "    <ObjectModelEncapsulateLegacy />\n"
        "    <ObjectModelTableType />\n"
        "    <SchemaViewerObjectModel />\n"
        "    <SetMembershipControl />\n"
        "    <SheetIdentifierTracking />\n"
        "    <WindowsPersistSimpleIdentifiers />\n"
        "    <_.fcp.WorkbookFingerprinting.true...WorkbookFingerprinting />\n"
        "  </document-format-change-manifest>\n"
        "  <preferences>\n"
        "    <preference name='ui.encoding.shelf.height' value='24' />\n"
        "    <preference name='ui.shelf.height' value='26' />\n"
        "  </preferences>\n"
        "  <datasources>\n"
        + "".join(ds_xml)
        + "  </datasources>\n"
        "  <worksheets>\n"
        + ws_xml
        + "  </worksheets>\n"
        "  <dashboards>\n"
        + dash_xml
        + "  </dashboards>\n"
        + windows_xml
        + "  <thumbnails />\n"
        "</workbook>\n"
    )

    OUT_FILE.write_text(twb, encoding="utf-8")
    print(f"Wrote {OUT_FILE} ({len(twb)} bytes, {len(sheets)} worksheets)")


if __name__ == "__main__":
    main()
