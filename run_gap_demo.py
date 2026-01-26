# ================================
# GAP end-to-end (FLOWING MINI: 3 wells)
# Excel: GAP_demo_inputs_fixed_3wells_FLOWING_ORIGINAL.xlsx
# Prosper files: ./prosper/<Well>.Out + <Well>.Tpd (+ .vlp optional, ali VLPIMPORT radi sa .Tpd)
# ================================

import os
import math
import pandas as pd
import traceback
from openserver import OpenServer

# ----------------
# PATHS
# ----------------
BASE_DIR = os.getcwd()
EXCEL_PATH = os.path.join(BASE_DIR, "GAP_demo_inputs_fixed_3wells_FLOWING_FIELD_SAFE.xlsx")
PROSPER_DIR = os.path.join(BASE_DIR, "prosper")

print("BASE_DIR    :", BASE_DIR)
print("EXCEL_PATH  :", EXCEL_PATH)
print("PROSPER_DIR :", PROSPER_DIR)

if os.path.isdir(PROSPER_DIR):
    print("Prosper files:", [f for f in os.listdir(PROSPER_DIR) if f.lower().endswith((".out", ".vlp", ".tpd"))])
else:
    print("⚠️ PROSPER_DIR folder ne postoji!")

# ----------------
# OPEN SERVER + START GAP
# ----------------
c = OpenServer()
c.connect()

c.DoCmd("GAP.START")
c.DoCmd("GAP.NEWFILE")

try:
    c.DoCmd("GAP.REFRESH")
except Exception as e:
    print(f"Upozorenje (REFRESH): {e}")

# Provera veze + reconnect
if hasattr(c, "server") and c.server is None:
    print("Veza sa OpenServer-om je prekinuta. Pokušavam da se ponovo povežem...")
    c.connect()
    print("Ponovno povezivanje uspešno.")

MODEL = "PROD"

# ----------------
# HELPERS
# ----------------
def read_sheet(path: str, sheet: str) -> pd.DataFrame:
    return pd.read_excel(path, sheet_name=sheet)

def safe_str(x):
    if x is None:
        return ""
    if isinstance(x, float) and math.isnan(x):
        return ""
    return str(x).strip()

def file_if_exists(folder: str, fname: str):
    p = os.path.join(folder, fname)
    return p if os.path.exists(p) else None

def try_reconnect():
    try:
        if hasattr(c, "server") and c.server is None:
            c.connect()
            print("🔌 Reconnect OK")
    except Exception as e:
        print("❌ Reconnect FAIL:", e)

def do(cmd: str, allow_fail: bool = False):
    try:
        return c.DoCmd(cmd)
    except ValueError as e:
        msg = str(e)
        print(f"⚠️ DoCmd fail: {cmd} -> {msg}")
        try_reconnect()
        if allow_fail:
            return None
        raise

def setv(var: str, val, allow_fail: bool = False):
    try:
        return c.DoSet(var, val)
    except ValueError as e:
        msg = str(e)
        print(f"⚠️ DoSet fail: {var}={val} -> {msg}")
        try_reconnect()
        if allow_fail:
            return None
        raise

def gap_refresh():
    # tvoja verzija često nema refresh; ne ruši ako ne radi
    for cmd in ["GAP.REFRESH", "GAP.REFRESH()", "GAP.REDRAW", "GAP.REDRAW()"]:
        try:
            c.DoCmd(cmd)
            print("✅ Refresh OK via:", cmd)
            return True
        except Exception:
            try_reconnect()
            continue
    print("⚠️ Refresh nije podržan u ovoj verziji (nastavljam bez refresh-a).")
    return False

def hascol(df, col):
    return col in df.columns

def getv(row, col, default=None):
    if col not in row.index:
        return default
    v = row.get(col)
    if v is None:
        return default
    if isinstance(v, float) and math.isnan(v):
        return default
    return v

M_TO_FT = 3.280839895
MM_TO_IN = 1.0 / 25.4
JPKGK_TO_BTULBF = 0.00023884589662749594  # J/kg/K -> BTU/lbm/F

def m_to_ft(x):
    if x is None: return None
    return float(x) * M_TO_FT

def mm_to_in(x):
    if x is None: return None
    return float(x) * MM_TO_IN

def cp_to_btu(x):
    if x is None: return None
    return float(x) * JPKGK_TO_BTULBF


# ----------------
# LOAD EXCEL
# ----------------
df_well = read_sheet(EXCEL_PATH, "Režim").dropna(how="all")
df_pipe = read_sheet(EXCEL_PATH, "Pipe").dropna(how="all")
df_sep  = read_sheet(EXCEL_PATH, "Separator").dropna(how="all")

for col in ["Br. Bušotine", "ME"]:
    if col not in df_well.columns:
        raise ValueError(f"❌ Sheet 'Režim' fali kolona: {col}")

well_names = [safe_str(w) for w in df_well["Br. Bušotine"].dropna().tolist()]
well_names = [w for w in well_names if w != ""]
well_names = list(dict.fromkeys(well_names))
print("Wells detected:", well_names)

if len(well_names) == 0:
    raise ValueError("❌ Nema bušotina u 'Režim' (kolona 'Br. Bušotine').")

# ----------------
# CREATE WELLS + JOINTS
# ----------------
for i, w in enumerate(well_names):
    if i == 0:
        do(f'GAP.NEWITEM("WELL","{w}","RIGHT")')
    else:
        ref = well_names[i - 1]
        do(f'GAP.NEWITEM("WELL","{w}","RIGHT", MOD[{MODEL}].WELL[{{{ref}}}])')

gap_refresh()

for w in well_names:
    do(f'GAP.NEWITEM("JOINT","{w}","ABOVE", MOD[{MODEL}].WELL[{{{w}}}])')
    do(f'GAP.LINKITEMS(MOD[{MODEL}].JOINT[{{{w}}}], MOD[{MODEL}].WELL[{{{w}}}])')

# ----------------
# PIPE + SEP TOPOLOGY + PIPE FILL (OLD GAP STYLE)
# ----------------
# SS joint name from Režim.link (ako postoji), inače SS-01
ss_name = "SS-01"
if "link" in df_well.columns:
    tmp = safe_str(df_well.iloc[0].get("link"))
    if tmp:
        ss_name = tmp

# create SS joint (ignore if exists)
do(f'GAP.NEWITEM("JOINT","{ss_name}","ABOVE", MOD[{MODEL}].JOINT[{{{well_names[0]}}}])', allow_fail=True)

# create separator (ignore if exists)
sep_name = safe_str(df_sep.iloc[0].get("Naziv")) if len(df_sep) else "SEP-01"
sep_pres = getv(df_sep.iloc[0], "Pritisak", 15.0) if len(df_sep) else 15.0
do(f'GAP.NEWITEM("SEP","{sep_name}","ABOVE", MOD[{MODEL}].JOINT[{{{ss_name}}}])', allow_fail=True)
setv(f'GAP.MOD[{MODEL}].SEP[{{{sep_name}}}].SolverPres[0]', float(sep_pres), allow_fail=True)

# column name for ID
col_id = "inside diameter" if hascol(df_pipe, "inside diameter") else ("inside_diameter" if hascol(df_pipe, "inside_diameter") else None)

required_min = ["name", "well", "length", "TVD"]
for col in required_min:
    if col not in df_pipe.columns:
        raise ValueError(f"❌ Sheet 'Pipe' fali kolona: {col}")
if col_id is None:
    raise ValueError("❌ Sheet 'Pipe' fali kolona 'inside_diameter' ili 'inside diameter'")

created_pipes = set()

for _, pr in df_pipe.iterrows():
    w = safe_str(getv(pr, "well", ""))
    pname = safe_str(getv(pr, "name", ""))
    if not pname:
        continue

    # 1) create pipe object
    if pname not in created_pipes:
        do(f'GAP.NEWITEM("PIPE","{pname}","RIGHT", MOD[{MODEL}].JOINT[{{{well_names[0]}}}])')
        created_pipes.add(pname)

    # 2) link topology:
    # well joint -> pipe -> SS
    try:
        if w in well_names:
            do(f'GAP.LINKITEMS(MOD[{MODEL}].JOINT[{{{w}}}], MOD[{MODEL}].PIPE[{{{pname}}}])')
            do(f'GAP.LINKITEMS(MOD[{MODEL}].PIPE[{{{pname}}}], MOD[{MODEL}].JOINT[{{{ss_name}}}])')
        # SS -> pipe -> SEP (ako u Excelu imaš red gde je well = SS-01)
        elif w == ss_name:
            do(f'GAP.LINKITEMS(MOD[{MODEL}].JOINT[{{{ss_name}}}], MOD[{MODEL}].PIPE[{{{pname}}}])')
            do(f'GAP.LINKITEMS(MOD[{MODEL}].PIPE[{{{pname}}}], MOD[{MODEL}].SEP[{{{sep_name}}}])')
    except Exception as e:
        print(f"⚠️ LINK warn for pipe {pname}:", e)

    # 3) fill pipe data (OLD style)
    # ----------------
    # PIPE GEOMETRY + THERMAL (SI -> GAP units)
    # ----------------

    # vrednosti iz Excela (SI jedinice)
    # PIPE geometry + environment (Excel je već u FIELD jedinicama)
    # - Length, TVD: ft
    # - ID: inches
    # - TMPSUR: degF
    # - HTCSUR: BTU/h/ft2/F
    # - CPO/CPG/CPW: BTU/lb/F

    length = getv(pr, "length")            # ft
    tvd    = getv(pr, "TVD")               # ft
    id_in  = getv(pr, col_id)              # inches  (npr 4 ili 6)

    # osnovni opis segmenta
    setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Desc[0].TVD', 0, allow_fail=True)
    setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Desc[1].Type', "Pipe", allow_fail=True)

    if length is not None:
        setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Desc[1].Length', float(length), allow_fail=True)

    if tvd is not None:
        setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Desc[1].TVD', float(tvd), allow_fail=True)

    if id_in is not None:
        setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Desc[1].ID', float(id_in), allow_fail=True)

    # okruženje (isto FIELD)
    if hascol(df_pipe, "surrounding temperature"):
        v = getv(pr, "surrounding temperature")   # degF
        if v is not None:
            setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].TMPSUR', float(v), allow_fail=True)

    if hascol(df_pipe, "heat coefficient"):
        v = getv(pr, "heat coefficient")          # BTU/h/ft2/F
        if v is not None:
            setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].HTCSUR', float(v), allow_fail=True)

    # heat capacities (FIELD, očekuje ~0.1–100)
    if hascol(df_pipe, "oil heat capacity"):
        v = getv(pr, "oil heat capacity")         # BTU/lb/F
        if v is not None:
            setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].CPO', float(v), allow_fail=True)

    if hascol(df_pipe, "gas heat capacity"):
        v = getv(pr, "gas heat capacity")         # BTU/lb/F
        if v is not None:
            setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].CPG', float(v), allow_fail=True)

    if hascol(df_pipe, "water heat capacity"):
        v = getv(pr, "water heat capacity")       # BTU/lb/F
        if v is not None:
            setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].CPW', float(v), allow_fail=True)

    if hascol(df_pipe, "fluid"):
        setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].SubType', safe_str(getv(pr, "fluid")), allow_fail=True)





    # matching data (ako postoje kolone)
    def set_match(col, var):
        if hascol(df_pipe, col):
            v = getv(pr, col)
            if v is not None:
                setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Matching.DATA[0].{var}', v, allow_fail=True)

    set_match("upstream pressure", "InPres")
    set_match("upstream temperature", "InTemp")
    set_match("downstream pressure", "OutPres")
    set_match("water cut", "WCT")
    set_match("GOR", "GOR")
    set_match("oil gravity", "OilGravity")
    set_match("gas gravity", "GasGravity")
    set_match("w_sal", "WaterSalinity")
    set_match("H2S", "H2S")
    set_match("CO2", "CO2")
    set_match("N2", "N2")

    # Qliq – ako postoji
    if hascol(df_pipe, "liquid rate"):
        setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Matching.DATA[0].Qliq', float(getv(pr, "liquid rate")), allow_fail=True)
    elif hascol(df_pipe, "gl_rate"):
        setv(f'GAP.MOD[{MODEL}].PIPE[{{{pname}}}].Matching.DATA[0].Qliq', float(getv(pr, "gl_rate")), allow_fail=True)

print(f"✅ Pipes created & filled: {len(created_pipes)}")

gap_refresh()

# ----------------
# PIPE MATCHING (auto izbor najbolje korelacije) - stabilno
# ----------------
korelacije = ['BeggsandBrill', 'MukerjeeBrill', 'Hydro3P', 'PetroleumExperts5']

def _to_float(x):
    try:
        if x is None:
            return None
        if isinstance(x, str):
            x = x.strip()
            if x == "":
                return None
            # ako nekad dođe "0.123 psi" -> uzmi prvi token
            x = x.split()[0]
        return float(x)
    except:
        return None

def doget_safe(var, default=None):
    try:
        return c.DoGet(var)
    except Exception:
        return default

def cmd_try(cmds):
    """probaj listu komandi, vrati True ako jedna prođe"""
    for cmd in cmds:
        try:
            c.DoCmd(cmd)
            return True
        except Exception:
            continue
    return False

def domatch_pipe(pipe_name: str):
    rez = []
    ok_corr = []
    first_err = None

    for kor in korelacije:
        try:
            # 1) set correlation
            c.DoSet(f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].PIPECORR', kor)

            # 2) run match (fallback na 2 sintakse)
            ok = cmd_try([
                f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].DOMATCH ()',
                f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].DOMATCH()',
            ])
            if not ok:
                raise ValueError("DOMATCH command not recognised")

            # 3) read error metric (AVALS[][2] kao u starom kodu)
            aval = doget_safe(f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].Matching.AVALS[{{{kor}}}][2]', None)
            aval_f = _to_float(aval)
            if aval_f is None:
                continue

            rez.append(aval_f)
            ok_corr.append(kor)

        except Exception as e:
            if first_err is None:
                first_err = str(e)
            continue

    if not rez:
        print(f"⚠️ DOMATCH nije uspeo ni za jednu korelaciju za pipe: {pipe_name}. First err: {first_err}")
        return None

    best_idx = rez.index(min(rez))
    best_kor = ok_corr[best_idx]

    # postavi najbolju i uradi final match
    c.DoSet(f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].PIPECORR', best_kor)
    cmd_try([
        f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].DOMATCH ()',
        f'GAP.MOD[{{{MODEL}}}].PIPE[{{{pipe_name}}}].DOMATCH()',
    ])

    print(f"✅ PIPE {pipe_name}: best corr = {best_kor} (err={rez[best_idx]})")
    return best_kor

# pozovi za sve pipe-ove koje si kreirao
for pname in list(created_pipes):
    domatch_pipe(pname)


# ----------------
# WELL DATA + TRANSFER PROSPER (OUT + VLPIMPORT via TPD)
# FLOWING: ME=OilProducerNoLift
# ----------------
for _, r in df_well.iterrows():
    w = safe_str(r.get("Br. Bušotine"))
    if w == "" or w not in well_names:
        continue

    ME = safe_str(r.get("ME"))
    if ME:
        try:
            setv(f'GAP.MOD[{MODEL}].WELL[{{{w}}}].TypeWell', ME)
        except Exception as e:
            print("⚠️ TypeWell warn:", w, e)

    # IPR from .Out
    try:
        out_path = file_if_exists(PROSPER_DIR, f"{w}.Out")
        if out_path:
            setv(f'GAP.MOD[{MODEL}].WELL[{{{w}}}].File', out_path)
            do(f'GAP.TRANSFERPROSPERIPR(MOD[{MODEL}].WELL[{{{w}}}])')
            print("✅ IPR OK:", w)
        else:
            print("⚠️ No OUT:", w)
    except Exception as e:
        print("❌ IPR FAIL:", w, e)
        traceback.print_exc()
        try_reconnect()
        continue

    # VLPIMPORT from .Tpd (tvoja verzija odbija .vlp kao "unrecognised type")
    try:
        tpd_path = file_if_exists(PROSPER_DIR, f"{w}.Tpd") or file_if_exists(PROSPER_DIR, f"{w}.tpd")
        if tpd_path:
            do(f'GAP.VLPIMPORT(MOD[{MODEL}].WELL[{{{w}}}], "{tpd_path}")')
            print("✅ VLPIMPORT (.Tpd) OK:", w)
        else:
            print("⚠️ No Tpd:", w)
    except Exception as e:
        print("❌ VLPIMPORT FAIL:", w, e)
        traceback.print_exc()
        try_reconnect()

gap_refresh()

# ----------------
# SOLVER (kao u starom kodu + više varijanti start komande)
# ----------------
# Podešavanje Solvera (tvoj stari kod)
try:
    setv(f'GAP.MOD[{MODEL}].SolverOptimiseMode', 'OptOff', allow_fail=True)
except Exception as e:
    print("⚠️ SolverOptimiseMode warn:", e)

# pokretanje solvera: probamo više komandi jer tvoja verzija ne prihvata GAP.SOLVE / MOD.SOLVE()
solved = False
solver_cmds = [
    "GAP.SOLVENETWORK()",
    "GAP.SOLVENETWORK(0)",
    f"GAP.SOLVENETWORK(0, MOD[{{{MODEL}}}], 0)",
    f"GAP.SOLVENETWORK(0, GAP.MOD[{{{MODEL}}}], 0)",
    "GAP.CALCULATE",
    "GAP.RUN",
]

for cmd in solver_cmds:
    try:
        do(cmd)
        print("✅ SOLVER OK via:", cmd)
        solved = True
        break
    except Exception as e:
        print("⚠️ Solver try failed:", cmd, "|", e)
        try_reconnect()
        # ----------------
# SOLVER QUALITY CHECK
# ----------------
if solved:
    try:
        mbal = c.DoGet(f'GAP.MOD[{{{MODEL}}}].Solver.MassBalanceDiff')
        dp   = c.DoGet(f'GAP.MOD[{{{MODEL}}}].Solver.MaxPressureDropDiff')

        print("📊 Solver quality:")
        print("  • Mass balance diff :", mbal)
        print("  • Max dP diff       :", dp)

    except Exception as e:
        print("⚠️ Solver quality vars not available in this GAP version:", e)


if not solved:
    print("❌ Solver nije startovan ni sa jednom varijantom (treba nam tačno ime komande za tvoju verziju).")

print("✅ DONE. Treba da vidiš 3 wells -> SS -> SEP + popunjene pipe parametre.")
