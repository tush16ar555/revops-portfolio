"""Adds two native pivot tables to the workbook. Needs LibreOffice with python3-uno.
Usage: python3 add_pivots.py <workbook.xlsx>   (recalculate the workbook afterwards)
LibreOffice builds the pivots in a scratch copy; only the pivot parts are moved into the workbook."""
import sys, os, re, subprocess, tempfile, time, copy
import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.table import CellAddress, CellRangeAddress
from com.sun.star.sheet import TableFilterField
from com.sun.star.sheet.DataPilotFieldOrientation import ROW, COLUMN, DATA, PAGE
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

SRC = os.path.abspath(sys.argv[1]); tmp = tempfile.mkdtemp(); out = tmp + "/p.xlsx"
pv = lambda n, v: PropertyValue(Name=n, Value=v)
pipe = f"piv{os.getpid()}"
proc = subprocess.Popen(["soffice", "--headless", "--norestore", f"-env:UserInstallation=file://{tmp}/prof", f"--accept=pipe,name={pipe};urp;"])
ctx = uno.getComponentContext(); res = ctx.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", ctx)
for _ in range(60):
    try: rc = res.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext"); break
    except Exception: time.sleep(0.5)
desk = rc.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", rc)
doc = desk.loadComponentFromURL("file://" + SRC, "_blank", 0, (pv("Hidden", True),))
sh = doc.Sheets; calc, piv = sh.getByName("Calc"), sh.getByName("Pivot")
cur = calc.createCursor(); cur.gotoEndOfUsedArea(False); last = cur.RangeAddress.EndRow
ci = [sh.getByIndex(i).Name for i in range(sh.Count)].index("Calc"); pi = [sh.getByIndex(i).Name for i in range(sh.Count)].index("Pivot")
rng = CellRangeAddress(ci, 0, 0, 22, last)
cols = {calc.getCellByPosition(i, 0).String: i for i in range(23)}
def make(name, row, setup, pages):
    t = piv.DataPilotTables; d = t.createDataPilotDescriptor(); d.setSourceRange(rng); d.ShowFilterButton = False
    f = d.DataPilotFields
    for fld, val in pages:
        x = f.getByIndex(cols[fld]); x.Orientation = PAGE; x.SelectedPage = val
    for fld, o in setup:
        x = f.getByIndex(cols[fld]); x.Orientation = o
        if o == DATA: x.Function = uno.Enum("com.sun.star.sheet.GeneralFunction", "SUM")
    if sum(o == DATA for _, o in setup) > 1:
        for i in range(f.Count):
            if f.getByIndex(i).Name == "Data": f.getByIndex(i).Orientation = COLUMN
    t.insertNewByName(name, CellAddress(pi, 0, row), d)
make("PlanCostByScenario", 4, [("Scenario", ROW), ("Flat in window", DATA), ("Accelerator in window", DATA), ("Margin plan in window", DATA)], [])
make("BookingsByTeamQuarter", 24, [("Team", ROW), ("Quarter", COLUMN), ("Base bookings", DATA)], [])
doc.storeToURL("file://" + out, (pv("FilterName", "Calc MS Excel 2007 XML"),)); doc.close(True)
try: desk.terminate()
except Exception: pass
proc.wait(30)

a = load_workbook(SRC); b = load_workbook(out); ws, wp = a["Pivot"], b["Pivot"]
assert len(wp._pivots) == 2, len(wp._pivots)
for row in wp.iter_rows():
    for c in row:
        if c.value is not None:
            n = ws[c.coordinate]; n.value = c.value; n.font = Font(name="Arial", size=10)
            if isinstance(c.value, (int, float)): n.number_format = "#,##0"
tp = next(p for p in wp._pivots if p.name == "PlanCostByScenario")  # drop its total: a sum across scenarios means nothing
end = int(re.findall(r"\d+", tp.location.ref)[-1])
for c in ws[end]: c.value = None
tp.colGrandTotals = tp.rowGrandTotals = False; tp.location.ref = tp.location.ref[:-len(str(end))] + str(end - 1)
for p in wp._pivots: p.cache.refreshOnLoad = True; ws._pivots.append(p)
def t(r, v, **k): ws[r] = v; ws[r].font = Font(name="Arial", **k)
t("A1", "Pivot tables", size=14, bold=True); t("A2", "Built on the Calc tab. Google Sheets keeps them current; in Excel use Data > Refresh All after changing an input.", size=10, italic=True, color="555555")
t("A4", "Commission by scenario and plan, evaluation window only", size=11, bold=True, color="1F3A5F"); t("A24", "Bookings by team and quarter, all closed quarters", size=11, bold=True, color="1F3A5F")
ws.sheet_view.showGridLines = False; ws.column_dimensions["A"].width = 24
for c in "BCDEFGHIJ": ws.column_dimensions[c].width = 28 if c in "BCD" else 16
a.save(SRC); print("pivots", [p.location.ref for p in ws._pivots])
