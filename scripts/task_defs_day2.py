"""Day 2 task definitions: 22 more Python tasks (t011-t032) and 18 SQL tasks
(t033-t050). Imported by build_tasks.py.

Python task: dict(id, title, fn, spec, ref, v1, v2)  (inputs = positional args)
SQL task:    dict(id, title, sql=True, spec, ref, v1, v2)  (inputs = setup scripts)
"""

PY = []
SQL = []


def py(**kw):
    PY.append(kw)


def sqlt(**kw):
    kw["sql"] = True
    kw["fn"] = "build_query"
    SQL.append(kw)


# ---------------------------------------------------------------- Python ----
py(id="t011", title="Make URL slugs", fn="slugify",
   spec=("`slugify(text)` lowercases the text, replaces every run of characters "
         "that are not letters or digits (a-z, 0-9) with a single `-`, and removes "
         "`-` from both ends. Return `\"\"` if nothing is left."),
   ref='''
import re
def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
''',
   v1=[["Hello World"], ["  Python 3.13 -- Rocks!  "], ["---"]],
   v2=[[""], ["A_B C"], ["Already-a-slug"], ["MiXeD CaSe 123"], ["!!!hi!!!"],
       ["a   b"], ["x--y"], ["2024/12/25"]])

py(id="t012", title="Strip HTML tags", fn="remove_html",
   spec=("`remove_html(s)` removes every HTML tag (anything from `<` to the next "
         "`>`), converts HTML entities such as `&amp;` and `&lt;` to normal "
         "characters (use `html.unescape`), then trims and collapses all runs of "
         "whitespace into one space."),
   ref='''
import re, html
def remove_html(s):
    s = re.sub(r"<[^>]*>", "", s)
    s = html.unescape(s)
    return " ".join(s.split())
''',
   v1=[["<b>Hi</b> there"], ["a &amp; b"], ["plain"]],
   v2=[[""], ["<p>One</p>\n<p>Two</p>"], ["x &lt; y"], ["<a href='u'>link</a>  text"],
       ["<br/>"], ["  spaced   out  "], ["&quot;q&quot;"], ["<div><span>nested</span></div>"]])

py(id="t013", title="Read one CSV line", fn="parse_csv_line",
   spec=("`parse_csv_line(line)` splits one CSV line into a list of strings. Fields "
         "are separated by commas. A field may be wrapped in double quotes, and then "
         "it can contain commas, and `\"\"` inside it means one quote character. "
         "Do not strip spaces. An empty line gives `[\"\"]`."),
   ref='''
def parse_csv_line(line):
    out, cur, i, inq = [], "", 0, False
    while i < len(line):
        c = line[i]
        if inq:
            if c == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    cur += '"'
                    i += 1
                else:
                    inq = False
            else:
                cur += c
        elif c == '"':
            inq = True
        elif c == ",":
            out.append(cur)
            cur = ""
        else:
            cur += c
        i += 1
    out.append(cur)
    return out
''',
   v1=[["a,b,c"], ['"x,y",z'], [""]],
   v2=[['a,,c'], ['"say ""hi""",b'], [',,'], ['"a,b,c"'], [' a , b '], ['"",x'],
       ['one'], ['"multi word",2,"3,4"']])

py(id="t014", title="Tidy a table of records", fn="tidy_rows",
   spec=("`tidy_rows(rows)` takes a list of dicts. For every dict: strip spaces and "
         "lowercase every KEY; for every string VALUE strip spaces, and turn an "
         "empty result into `None`. Other values stay unchanged. Return new dicts "
         "in the same order."),
   ref='''
def tidy_rows(rows):
    out = []
    for r in rows:
        d = {}
        for k, v in r.items():
            if isinstance(v, str):
                v = v.strip() or None
            d[k.strip().lower()] = v
        out.append(d)
    return out
''',
   v1=[[[{" Name ": " Bob "}]], [[{"AGE": 5}]], [[{"a": "  "}]]],
   v2=[[[]], [[{" X ": "y", "Z": 0}]], [[{"k": ""}, {"K": "v "}]], [[{"A": None}]],
       [[{"  Mixed Key ": " ok "}]], [[{"n": 1.5, "s": "\t"}]], [[{}]],
       [[{"a": " b c "}]]])

py(id="t015", title="Convert lengths to metres", fn="to_metres",
   spec=("`to_metres(s)` parses text like `5 km`, `300m`, `2.5 mi`, `10 ft`, "
         "`150 cm` (a number, optional spaces, then a unit; units are case "
         "insensitive). The number may be decimal or negative. Return the length in metres as a float. 1 km = 1000 m, "
         "1 mi = 1609.344 m, 1 ft = 0.3048 m, 1 cm = 0.01 m. Return `None` for an "
         "unknown unit, a missing number or a missing unit."),
   ref='''
import re
def to_metres(s):
    m = re.fullmatch(r"\\s*(-?\\d+(?:\\.\\d+)?)\\s*([a-zA-Z]+)\\s*", s)
    if not m:
        return None
    f = {"km": 1000.0, "m": 1.0, "mi": 1609.344, "ft": 0.3048, "cm": 0.01}.get(m.group(2).lower())
    if f is None:
        return None
    return float(m.group(1)) * f
''',
   v1=[["5 km"], ["300m"], ["12 parsecs"]],
   v2=[["2.5 mi"], ["10 FT"], ["150 cm"], ["km"], ["5"], [""], ["  7  Km "], ["0 m"],
       ["-3 m"], ["1.5.2 km"]])

py(id="t016", title="Parse durations into seconds", fn="parse_duration",
   spec=("`parse_duration(s)` parses text made of parts such as `1h 30m`, `45s`, "
         "`2h`, `90m 5s`. Each part is a whole number followed by `h`, `m` or `s`, "
         "separated by spaces. Return the total number of seconds as an int. Return "
         "`None` for empty or spaces-only text, an unknown unit, or anything that is "
         "not in that form."),
   ref='''
import re
def parse_duration(s):
    parts = s.split()
    if not parts:
        return None
    total = 0
    for p in parts:
        m = re.fullmatch(r"(\\d+)([hms])", p)
        if not m:
            return None
        total += int(m.group(1)) * {"h": 3600, "m": 60, "s": 1}[m.group(2)]
    return total
''',
   v1=[["1h 30m"], ["45s"], ["soon"]],
   v2=[["2h"], ["90m 5s"], [""], ["   "], ["1d"], ["10"], ["1h30m"], ["0s"],
       ["1h 1h"], ["5 m"], ["1.5h"]])

py(id="t017", title="Blank out statistical outliers", fn="blank_outliers",
   spec=("`blank_outliers(values)` takes a list of numbers. If it has fewer than 4 "
         "numbers, return it unchanged. Otherwise compute q1, q3 = "
         "`statistics.quantiles(values, n=4, method='inclusive')[0]` and `[2]`, "
         "and iqr = q3 - q1. Replace with `None` every value below q1 - 1.5*iqr or "
         "above q3 + 1.5*iqr. Keep the order and the other values."),
   ref='''
import statistics
def blank_outliers(values):
    if len(values) < 4:
        return list(values)
    q = statistics.quantiles(values, n=4, method="inclusive")
    q1, q3 = q[0], q[2]
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return [None if (v < lo or v > hi) else v for v in values]
''',
   v1=[[[1, 2, 3, 100]], [[5, 5, 5, 5]], [[1, 2]]],
   v2=[[[]], [[10, 12, 11, 13, 12, -50]], [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]],
       [[100, 1, 2, 3, 4, 5]], [[0, 0, 0, 1000, 0]], [[2.5, 2.6, 2.4, 2.5, 9.9]],
       [[7]], [[1, 1, 1, 1, 50, -50]]])

py(id="t018", title="Drop incomplete rows", fn="drop_incomplete",
   spec=("`drop_incomplete(rows, required)` takes a list of dicts and a list of "
         "required key names. Keep only the dicts where every required key exists "
         "and its value is not `None` and not an empty or spaces-only string. The "
         "number 0 and `False` count as present. Keep the order."),
   ref='''
def drop_incomplete(rows, required):
    out = []
    for r in rows:
        ok = True
        for k in required:
            v = r.get(k)
            if v is None or (isinstance(v, str) and not v.strip()):
                ok = False
                break
        if ok:
            out.append(r)
    return out
''',
   v1=[[[{"a": 1}, {"a": None}], ["a"]], [[{"a": 1, "b": 2}], ["a", "b"]], [[{"a": ""}], ["a"]]],
   v2=[[[], ["a"]], [[{"a": 0}], ["a"]], [[{"a": False}], ["a"]], [[{"a": "  "}], ["a"]],
       [[{"b": 1}], ["a"]], [[{"a": 1}, {"a": 2}], []], [[{"a": 1, "b": None}], ["a"]],
       [[{"a": "x", "b": "y"}, {"a": "x", "b": ""}], ["a", "b"]]])

py(id="t019", title="Standardize country names", fn="standard_country",
   spec=("`standard_country(s)` maps a country spelling to a 2-letter code. First "
         "lowercase the text, remove every dot, and strip spaces at both ends. Then "
         "use exactly this table (spaces INSIDE the text are kept as they are): "
         "`usa`, `us`, `united states`, `america` -> `US`; `uk`, `united kingdom`, "
         "`britain`, `gb` -> `GB`; `india`, `in`, `bharat` -> `IN`. Anything else "
         "-> `None`."),
   ref='''
def standard_country(s):
    t = s.lower().replace(".", "").strip()
    table = {"usa": "US", "us": "US", "united states": "US", "america": "US",
             "uk": "GB", "united kingdom": "GB", "britain": "GB", "gb": "GB",
             "india": "IN", "in": "IN", "bharat": "IN"}
    return table.get(t)
''',
   v1=[["U.S.A."], ["india"], ["Narnia"]],
   v2=[["  United Kingdom "], ["BHARAT"], ["u.k."], ["America"], [""], ["IN"],
       ["united  states"], ["Great Britain"], ["GB"], ["United States"]])

py(id="t020", title="Clean exam scores", fn="clean_scores",
   spec=("`clean_scores(values)` takes a list of raw scores (strings or numbers). "
         "A score is valid if, after stripping spaces at both ends, removing one "
         "trailing `%` and any spaces just before it, it is a whole number from 0 "
         "to 100. A string must contain digits only "
         "(`\"5.0\"` and `\"1e2\"` are invalid). Return a list of ints for valid "
         "scores and `None` for invalid ones (including `None` input, booleans, decimals like "
         "`85.5`, negatives and values above 100). Whole-number floats such as "
         "`85.0` are valid."),
   ref='''
def clean_scores(values):
    out = []
    for v in values:
        n = None
        if isinstance(v, bool) or v is None:
            n = None
        elif isinstance(v, (int, float)):
            n = int(v) if float(v) == int(v) else None
        elif isinstance(v, str):
            t = v.strip()
            if t.endswith("%"):
                t = t[:-1].strip()
            if t.isdigit():
                n = int(t)
        out.append(n if n is not None and 0 <= n <= 100 else None)
    return out
''',
   v1=[[["85", "90%", "abc"]], [[100, 0]], [[None]]],
   v2=[[[]], [["101", -5, 85.5]], [[85.0, "  70 % "]], [["%"]], [[True, False]],
       [["1e2", "5.0"]], [["007"]], [[""]], [[100.0, 100.5]]])

py(id="t021", title="Validate Indian PIN codes", fn="clean_pincode",
   spec=("`clean_pincode(z)` removes all spaces from the text. A valid PIN code is "
         "exactly 6 digits and the first digit is not 0. Return the cleaned 6-digit "
         "string, otherwise `None`."),
   ref='''
def clean_pincode(z):
    t = z.replace(" ", "")
    if len(t) == 6 and t.isdigit() and t[0] != "0":
        return t
    return None
''',
   v1=[["560001"], ["560 001"], ["12345"]],
   v2=[["012345"], [" 110 011 "], ["5600011"], [""], ["56000a"], ["999999"],
       ["100000"], ["1 2 3 4 5 6"]])

py(id="t022", title="Forward-fill gaps", fn="forward_fill",
   spec=("`forward_fill(values)` replaces every `None` with the most recent earlier "
         "value that is not `None`. Leading `None` values stay `None`. Do not "
         "modify the input."),
   ref='''
def forward_fill(values):
    out, last = [], None
    for v in values:
        if v is not None:
            last = v
        out.append(last if v is None else v)
    return out
''',
   v1=[[[1, None, 3]], [[None, 2]], [[5]]],
   v2=[[[]], [[None, None]], [[1, None, None, 4, None]], [[0, None]],
       [["a", None, "b"]], [[False, None]], [[None, 1, None]], [[3, 3, None, 3]]])

py(id="t023", title="Round half up", fn="round_half_up",
   spec=("`round_half_up(values, digits)` rounds each number to `digits` decimal "
         "places, where exactly-half cases go UP (away from zero), like a school "
         "teacher rounds: 2.5 -> 3, -2.5 -> -3, 0.125 with 2 digits -> 0.13. Use "
         "the decimal text of each number (`Decimal(str(x))`) so there are no float "
         "surprises. Return floats."),
   ref='''
from decimal import Decimal, ROUND_HALF_UP
def round_half_up(values, digits):
    q = Decimal(1).scaleb(-digits)
    return [float(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)) for x in values]
''',
   v1=[[[2.5, 3.5], 0], [[0.125], 2], [[1.0], 1]],
   v2=[[[], 2], [[-2.5, -0.5], 0], [[1.005], 2], [[2.675], 2], [[1234.5678], 1],
       [[0.5, 1.5, 2.5], 0], [[9.995], 2], [[-1.25], 1]])

py(id="t024", title="Total per group", fn="group_sum",
   spec=("`group_sum(rows)` takes dicts with keys `k` (a text label) and `v` (a "
         "number or `None`). Group by the label after stripping spaces and "
         "lowercasing it. Return a dict mapping each label to the sum of its `v` "
         "values, skipping `None`. A label whose values are all `None` still "
         "appears, with total 0."),
   ref='''
def group_sum(rows):
    out = {}
    for r in rows:
        k = r["k"].strip().lower()
        out.setdefault(k, 0)
        if r["v"] is not None:
            out[k] += r["v"]
    return out
''',
   v1=[[[{"k": "a", "v": 1}, {"k": "A ", "v": 2}]], [[{"k": "x", "v": None}]], [[]]],
   v2=[[[{"k": "b", "v": 1.5}, {"k": "b", "v": 2}]], [[{"k": " Q ", "v": 0}]],
       [[{"k": "a", "v": -1}, {"k": "c", "v": 4}, {"k": "A", "v": 1}]],
       [[{"k": "z", "v": None}, {"k": "z", "v": 3}]], [[{"k": "", "v": 5}]],
       [[{"k": "m", "v": 1}, {"k": "n", "v": 2}, {"k": "M", "v": 3}, {"k": "N", "v": None}]]])

py(id="t025", title="Parse key=value settings", fn="parse_settings",
   spec=("`parse_settings(s)` parses text like `a=1; b=two; c=`. Parts are "
         "separated by `;`. Each part with an `=` gives a key (before the first "
         "`=`, stripped and lowercased) and a value (after it, stripped, kept as "
         "text). Parts without `=` or with an empty key are skipped. If a key "
         "repeats, the later value wins."),
   ref='''
def parse_settings(s):
    out = {}
    for part in s.split(";"):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip().lower()
        if k:
            out[k] = v.strip()
    return out
''',
   v1=[["a=1; b=two"], ["x=y; x=z"], [""]],
   v2=[["c="], [" K = V "], ["novalue; a=1"], ["=5; b=6"], ["a=b=c"], [";;;"],
       ["A=1;a=2"], ["url=http://x.com?a=1"]])

py(id="t026", title="Mask email addresses", fn="mask_email",
   spec=("`mask_email(e)` hides an email address: keep the first character of the "
         "part before `@`, replace the other characters of that part with `*`, and "
         "keep `@` and the domain. Strip spaces first. Return `None` if there is not "
         "exactly one `@`, or the part before or after it is empty."),
   ref='''
def mask_email(e):
    e = e.strip()
    if e.count("@") != 1:
        return None
    local, domain = e.split("@")
    if not local or not domain:
        return None
    return local[0] + "*" * (len(local) - 1) + "@" + domain
''',
   v1=[["john.doe@x.com"], ["a@b.com"], ["nope"]],
   v2=[["  bob@site.org "], ["@x.com"], ["x@"], ["a@@b.com"], [""], ["ab@c.d"],
       ["two@at@x.com"], ["longlocalpart@mail.example.com"]])

py(id="t027", title="Validate ages", fn="clean_ages",
   spec=("`clean_ages(values)` returns a list the same length. A valid age is a "
         "whole number from 0 to 120. Accept ints, floats with no decimal part "
         "(34.0), and strings with only digits (spaces around are fine). Everything "
         "else (None, bool, decimals, negatives, text, values above 120) becomes "
         "`None`. Valid ages are returned as ints."),
   ref='''
def clean_ages(values):
    out = []
    for v in values:
        n = None
        if isinstance(v, bool) or v is None:
            pass
        elif isinstance(v, int):
            n = v
        elif isinstance(v, float):
            n = int(v) if v == int(v) else None
        elif isinstance(v, str) and v.strip().isdigit():
            n = int(v.strip())
        out.append(n if n is not None and 0 <= n <= 120 else None)
    return out
''',
   v1=[[[34, "27", None]], [[200]], [["abc"]]],
   v2=[[[]], [[34.0, 34.5]], [[" 8 "]], [[-1, "-1"]], [[120, 121]], [[True]],
       [["12.0"]], [[0, "0"]], [[""]]])

py(id="t028", title="Sort version numbers", fn="sort_versions",
   spec=("`sort_versions(vs)` takes strings like `1.10.2`. A valid version is "
         "numbers separated by dots (at least one number, digits only in each "
         "part). Drop invalid ones. Sort the valid ones from oldest to newest, "
         "comparing part by part as NUMBERS (`1.2` < `1.10`). When two versions "
         "are numerically equal (like `1.0` and `1.0.0`), keep their original "
         "relative order."),
   ref='''
def sort_versions(vs):
    ok = []
    for v in vs:
        parts = v.split(".")
        if all(p.isdigit() for p in parts):
            ok.append((tuple(int(p) for p in parts), v))
    def key(t):
        nums = list(t[0])
        while len(nums) > 1 and nums[-1] == 0:
            nums.pop()
        return nums
    return [v for _, v in sorted(ok, key=key)]
''',
   v1=[[["1.10", "1.2"]], [["2.0", "1.9.9"]], [["x.1"]]],
   v2=[[[]], [["1.0", "1.0.0", "0.9"]], [["1.0.0", "1.0"]], [["1..2", "1.2", ""]],
       [["10.0.1", "9.9.9", "10.0"]], [["1.2.3a"]], [["3", "2", "1"]], [["0.0.1", "0.0.0"]]])

py(id="t029", title="Parse percentages", fn="parse_percent",
   spec=("`parse_percent(s)` returns a fraction as a float. Text ending in `%` "
         "(like `45%` or ` 12.5 % `) is that number divided by 100. Text without "
         "`%` must be a number from 0 to 1 and is returned as is (`0.5` -> `0.5`). "
         "Return `None` for anything else, including a % value outside 0 to 100."),
   ref='''
def parse_percent(s):
    t = s.strip()
    try:
        if t.endswith("%"):
            v = float(t[:-1].strip())
            return v / 100 if 0 <= v <= 100 else None
        v = float(t)
        return v if 0 <= v <= 1 else None
    except ValueError:
        return None
''',
   v1=[["45%"], ["0.5"], ["abc"]],
   v2=[[" 12.5 % "], ["100%"], ["101%"], ["-5%"], ["1"], ["1.5"], [""], ["%"],
       ["0"], ["0%"], ["5 5%"]])

py(id="t030", title="Normalize column headers", fn="normalize_header",
   spec=("`normalize_header(s)` lowercases the text and replaces every run of "
         "characters that are not letters or digits with one `_`, then removes `_` "
         "from both ends. If the result is empty return `\"col\"`. If it starts with "
         "a digit, add the prefix `c_`."),
   ref='''
import re
def normalize_header(s):
    t = re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
    if not t:
        return "col"
    if t[0].isdigit():
        t = "c_" + t
    return t
''',
   v1=[["First Name!"], ["2nd place"], ["###"]],
   v2=[[""], ["  Total (USD) "], ["a__b"], ["ID"], ["9"], ["x-y-z"], ["_start"],
       ["Price $"]])

py(id="t031", title="Fill gaps by straight-line estimate", fn="interpolate_missing",
   spec=("`interpolate_missing(values)` takes numbers with some `None` gaps. Each "
         "`None` that has a known number before AND after it is replaced by the "
         "straight-line (linear) estimate between those two neighbours, as a "
         "float. `None` values at the start or end stay `None`. Known numbers stay "
         "unchanged."),
   ref='''
def interpolate_missing(values):
    out = list(values)
    n = len(out)
    i = 0
    while i < n:
        if out[i] is None:
            j = i
            while j < n and values[j] is None:
                j += 1
            if i > 0 and j < n:
                a, b = values[i - 1], values[j]
                span = j - (i - 1)
                for k in range(i, j):
                    out[k] = a + (b - a) * (k - (i - 1)) / span
            i = j
        else:
            i += 1
    return out
''',
   v1=[[[1, None, 3]], [[None, 5]], [[2, 4]]],
   v2=[[[]], [[0, None, None, 9]], [[None, 1, None, None, 4, None]], [[10, None, 0]],
       [[None, None]], [[1.5, None, 2.5]], [[5, None, 5]], [[0, None, 1, None, 0]]])

py(id="t032", title="Convert 12-hour clock to 24-hour", fn="to_24h",
   spec=("`to_24h(s)` converts times like `2:30 PM`, `12:00 AM`, `9:05am` or "
         "`14:05` to `HH:MM` in 24-hour style. `12:xx AM` is `00:xx` and "
         "`12:xx PM` is `12:xx`. Spaces around are allowed, AM/PM is case "
         "insensitive. Plain 24-hour input (no AM/PM) must have hours 0-23. Return "
         "`None` for invalid times (hour 13+ with AM/PM, minutes above 59, junk)."),
   ref='''
import re
def to_24h(s):
    m = re.fullmatch(r"\\s*(\\d{1,2}):(\\d{2})\\s*([aApP][mM])?\\s*", s)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2)), m.group(3)
    if mi > 59:
        return None
    if ap:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ap.lower() == "pm" else 0)
    elif h > 23:
        return None
    return f"{h:02d}:{mi:02d}"
''',
   v1=[["2:30 PM"], ["12:00 AM"], ["25:00"]],
   v2=[["9:05am"], ["14:05"], ["12:15 pm"], ["13:00 PM"], ["0:00"], ["11:59 pm"],
       ["7:60"], [""], ["noon"], ["  6:00 AM "], ["0:30 am"]])


# ------------------------------------------------------------------- SQL ----
def db(tables):
    """tables: {name: (column_ddl, rows)} -> setup SQL script text."""
    lines = []
    for name, (ddl, rows) in tables.items():
        lines.append(f"CREATE TABLE {name} ({ddl});")
        for r in rows:
            vals = ", ".join("NULL" if v is None else (repr(v) if isinstance(v, str) else str(v)) for v in r)
            lines.append(f"INSERT INTO {name} VALUES ({vals});")
    return "\n".join(lines)


CUST = "id INTEGER PRIMARY KEY, name TEXT, email TEXT, city TEXT, signup_date TEXT"
ORD = "id INTEGER PRIMARY KEY, customer_id INTEGER, amount REAL, status TEXT, order_date TEXT"


def shop(customers, orders):
    return db({"customers": (CUST, customers), "orders": (ORD, orders)})


C1 = [(1, "Asha", "asha@x.com", "Pune", "2023-01-10"), (2, "Ben", "ben@x.com", "Delhi", "2023-02-01"),
      (3, "Cy", "cy@x.com", None, "2023-03-15")]
O1 = [(1, 1, 100.0, "completed", "2023-04-01"), (2, 1, 50.0, "cancelled", "2023-04-05"),
      (3, 2, 70.0, "completed", "2024-01-02")]

sqlt(id="t033", title="Find duplicate emails",
     spec=("Table `customers(id, name, email, city, signup_date)`. Write a SELECT "
           "returning `email, n`: every email that appears more than once, "
           "compared after trimming spaces and lowercasing, with `n` = how many "
           "times. Show the cleaned (trimmed, lowercase) email. Ignore rows where the "
           "email is NULL. Order by email."),
     ref='''
def build_query():
    return """SELECT lower(trim(email)) AS email, COUNT(*) AS n FROM customers
              WHERE email IS NOT NULL GROUP BY lower(trim(email))
              HAVING COUNT(*) > 1 ORDER BY email"""
''',
     v1=[shop([(1, "A", "a@x.com", None, "2023-01-01"), (2, "B", " A@X.com", None, "2023-01-02"),
               (3, "C", "c@x.com", None, "2023-01-03")], [])],
     v2=[shop([], []),
         shop([(1, "A", "q@x.com", None, "d"), (2, "B", "Q@x.com", None, "d"), (3, "C", "q@X.com ", None, "d"),
               (4, "D", "r@x.com", None, "d"), (5, "E", "R@x.com", None, "d")], []),
         shop([(1, "A", None, None, "d"), (2, "B", None, None, "d")], []),
         shop([(1, "A", "u@x.com", None, "d"), (2, "B", "v@x.com", None, "d")], []),
         shop([(1, "A", "z@x.com", None, "d"), (2, "B", "z@x.com", None, "d"), (3, "C", "m@x.com", None, "d"),
               (4, "D", " M@x.com", None, "d")], [])])

sqlt(id="t034", title="Customers who never ordered",
     spec=("Tables `customers(id, name, ...)` and `orders(id, customer_id, amount, "
           "status, order_date)`. Return `name` of every customer that has no row in "
           "`orders` at all (any status). Order by name."),
     ref='''
def build_query():
    return """SELECT c.name FROM customers c
              WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)
              ORDER BY c.name"""
''',
     v1=[shop(C1, O1)],
     v2=[shop([], []), shop(C1, []), shop(C1, [(1, 1, 5.0, "cancelled", "d"), (2, 2, 5.0, "x", "d"), (3, 3, 1.0, "completed", "d")]),
         shop([(1, "Zed", None, None, "d"), (2, "Amy", None, None, "d")], [(1, 99, 5.0, "completed", "d")]),
         shop(C1, [(1, 3, 9.0, "completed", "d")])])

sqlt(id="t035", title="Completed revenue per customer",
     spec=("Tables `customers` and `orders`. Return `name, total` for EVERY customer, "
           "where `total` is the sum of `amount` of their orders with status "
           "`completed` (0 if none). Order by total descending, then name."),
     ref='''
def build_query():
    return """SELECT c.name, COALESCE(SUM(CASE WHEN o.status = 'completed' THEN o.amount END), 0) AS total
              FROM customers c LEFT JOIN orders o ON o.customer_id = c.id
              GROUP BY c.id, c.name ORDER BY total DESC, c.name"""
''',
     v1=[shop(C1, O1)],
     v2=[shop([], []), shop(C1, []), shop(C1, [(1, 1, 5.0, "cancelled", "d"), (2, 2, 7.5, "completed", "d"), (3, 3, 7.5, "completed", "d")]),
         shop(C1, [(1, 1, 1.0, "completed", "d"), (2, 1, 2.0, "completed", "d"), (3, 2, 3.0, "pending", "d")]),
         shop([(1, "B", None, None, "d"), (2, "A", None, None, "d")], [])])

sqlt(id="t036", title="Customers with missing phone",
     spec=("Table `contacts(id, name, phone)`. Return `id` of rows where `phone` is "
           "NULL, empty, or only spaces. Order by id."),
     ref='''
def build_query():
    return "SELECT id FROM contacts WHERE phone IS NULL OR trim(phone) = '' ORDER BY id"
''',
     v1=[db({"contacts": ("id INTEGER, name TEXT, phone TEXT", [(1, "a", "123"), (2, "b", None), (3, "c", "")])})],
     v2=[db({"contacts": ("id INTEGER, name TEXT, phone TEXT", [])}),
         db({"contacts": ("id INTEGER, name TEXT, phone TEXT", [(1, "a", "  "), (2, "b", "0"), (3, "c", " 9 ")])}),
         db({"contacts": ("id INTEGER, name TEXT, phone TEXT", [(5, "a", "1"), (4, "b", "2")])}),
         db({"contacts": ("id INTEGER, name TEXT, phone TEXT", [(9, "a", None), (2, "b", None), (7, "c", "\t")])})])

sqlt(id="t037", title="Latest order per customer",
     spec=("Tables `customers` and `orders`. Return `customer_id, order_id` for each "
           "customer's most recent order (largest `order_date`; if two orders share "
           "the date, the one with the larger order id). Customers without orders "
           "are not listed. Order by customer_id."),
     ref='''
def build_query():
    return """SELECT customer_id, id AS order_id FROM (
                SELECT o.*, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC, id DESC) AS rn
                FROM orders o) WHERE rn = 1 ORDER BY customer_id"""
''',
     v1=[shop(C1, [(1, 1, 1.0, "completed", "2023-01-01"), (2, 1, 1.0, "completed", "2023-05-01"), (3, 2, 1.0, "completed", "2023-02-01")])],
     v2=[shop([], []),
         shop(C1, [(1, 1, 1.0, "x", "2023-05-01"), (2, 1, 1.0, "x", "2023-05-01")]),
         shop(C1, [(5, 1, 1.0, "x", "2022-01-01"), (4, 1, 1.0, "x", "2023-01-01"), (3, 3, 1.0, "x", "2021-01-01")]),
         shop(C1, [(1, 2, 1.0, "x", "2023-01-01")]),
         shop(C1, [(1, 1, 1.0, "x", "2023-01-01"), (2, 2, 1.0, "x", "2024-01-01"), (3, 2, 1.0, "x", "2023-12-31"), (4, 3, 1.0, "x", "2020-01-01")])])

sqlt(id="t038", title="Monthly revenue",
     spec=("Table `orders`. For orders whose status is NOT `cancelled`, return "
           "`month, revenue`: the month as `YYYY-MM` (from `order_date`, which is "
           "`YYYY-MM-DD`) and the sum of `amount`. Only months that have such "
           "orders appear. Order by month."),
     ref='''
def build_query():
    return """SELECT substr(order_date, 1, 7) AS month, SUM(amount) AS revenue FROM orders
              WHERE status <> 'cancelled' GROUP BY substr(order_date, 1, 7) ORDER BY month"""
''',
     v1=[shop([], [(1, 1, 10.0, "completed", "2023-01-05"), (2, 1, 5.0, "cancelled", "2023-01-06"), (3, 1, 7.0, "completed", "2023-02-01")])],
     v2=[shop([], []), shop([], [(1, 1, 5.0, "cancelled", "2023-01-06")]),
         shop([], [(1, 1, 1.0, "pending", "2022-12-31"), (2, 1, 2.0, "completed", "2023-01-01"), (3, 2, 3.0, "pending", "2023-01-31")]),
         shop([], [(1, 1, 4.0, "completed", "2023-03-01"), (2, 1, 6.0, "completed", "2024-03-01")]),
         shop([], [(1, 1, 2.5, "completed", "2023-05-10"), (2, 2, 2.5, "refunded", "2023-05-11")])])

sqlt(id="t039", title="Second highest salary",
     spec=("Table `staff(id, name, salary)`. Return ONE row with ONE column: the "
           "second highest DISTINCT salary, or NULL if there is no second highest "
           "salary. The query must always return exactly one row."),
     ref='''
def build_query():
    return """SELECT (SELECT DISTINCT salary FROM staff ORDER BY salary DESC LIMIT 1 OFFSET 1)"""
''',
     v1=[db({"staff": ("id INTEGER, name TEXT, salary INTEGER", [(1, "a", 100), (2, "b", 300), (3, "c", 200)])})],
     v2=[db({"staff": ("id INTEGER, name TEXT, salary INTEGER", [])}),
         db({"staff": ("id INTEGER, name TEXT, salary INTEGER", [(1, "a", 100)])}),
         db({"staff": ("id INTEGER, name TEXT, salary INTEGER", [(1, "a", 100), (2, "b", 100)])}),
         db({"staff": ("id INTEGER, name TEXT, salary INTEGER", [(1, "a", 300), (2, "b", 300), (3, "c", 200)])}),
         db({"staff": ("id INTEGER, name TEXT, salary INTEGER", [(1, "a", 5), (2, "b", 9), (3, "c", 7), (4, "d", 9)])})])

sqlt(id="t040", title="Orders above the customer's own average",
     spec=("Table `orders`. Return `id` of every order whose `amount` is strictly "
           "greater than the average `amount` of ALL orders of the same customer "
           "(any status). Order by id."),
     ref='''
def build_query():
    return """SELECT o.id FROM orders o
              WHERE o.amount > (SELECT AVG(amount) FROM orders x WHERE x.customer_id = o.customer_id)
              ORDER BY o.id"""
''',
     v1=[shop([], [(1, 1, 10.0, "x", "d"), (2, 1, 30.0, "x", "d"), (3, 2, 5.0, "x", "d")])],
     v2=[shop([], []), shop([], [(1, 1, 5.0, "x", "d")]),
         shop([], [(1, 1, 5.0, "x", "d"), (2, 1, 5.0, "x", "d")]),
         shop([], [(1, 1, 1.0, "x", "d"), (2, 1, 2.0, "x", "d"), (3, 1, 9.0, "x", "d"), (4, 2, 100.0, "x", "d"), (5, 2, 1.0, "x", "d")]),
         shop([], [(1, 1, 10.0, "x", "d"), (2, 2, 20.0, "x", "d"), (3, 2, 40.0, "x", "d"), (4, 1, 0.0, "x", "d")])])

sqlt(id="t041", title="Clean up emails",
     spec=("Table `customers`. Return `id, email` for every customer with the email "
           "trimmed of spaces and in lowercase. NULL emails stay NULL. Order by id."),
     ref='''
def build_query():
    return "SELECT id, lower(trim(email)) AS email FROM customers ORDER BY id"
''',
     v1=[shop([(1, "A", " Bob@X.com ", None, "d"), (2, "B", "c@x.com", None, "d")], [])],
     v2=[shop([], []), shop([(2, "A", None, None, "d"), (1, "B", "  ", None, "d")], []),
         shop([(1, "A", "ALL@CAPS.COM", None, "d")], []),
         shop([(3, "A", "m@x.com", None, "d"), (1, "B", " Z@x.com", None, "d"), (2, "C", "y@X.COM ", None, "d")], [])])

sqlt(id="t042", title="Orphan orders",
     spec=("Tables `customers` and `orders`. Return `id` of orders whose "
           "`customer_id` is NULL or does not exist in `customers`. Order by id."),
     ref='''
def build_query():
    return """SELECT o.id FROM orders o LEFT JOIN customers c ON c.id = o.customer_id
              WHERE c.id IS NULL ORDER BY o.id"""
''',
     v1=[shop(C1, [(1, 1, 1.0, "x", "d"), (2, 99, 1.0, "x", "d")])],
     v2=[shop([], []), shop(C1, [(1, 1, 1.0, "x", "d")]),
         shop(C1, [(1, None, 1.0, "x", "d"), (2, 2, 1.0, "x", "d")]),
         shop([], [(2, 1, 1.0, "x", "d"), (1, 2, 1.0, "x", "d")]),
         shop(C1, [(1, 4, 1.0, "x", "d"), (2, 5, 1.0, "x", "d"), (3, 3, 1.0, "x", "d"), (4, None, 1.0, "x", "d")])])

PROD = "id INTEGER, name TEXT, category TEXT, revenue REAL"
sqlt(id="t043", title="Top 2 products per category",
     spec=("Table `products(id, name, category, revenue)`. Return `category, name` "
           "for the two products with the highest `revenue` in each category (ties "
           "broken by name A-Z; a category with fewer than 2 products returns what "
           "it has). Order by category, then revenue descending, then name."),
     ref='''
def build_query():
    return """SELECT category, name FROM (
                SELECT category, name, revenue,
                       ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC, name) AS rn
                FROM products) WHERE rn <= 2 ORDER BY category, revenue DESC, name"""
''',
     v1=[db({"products": (PROD, [(1, "p1", "A", 10), (2, "p2", "A", 30), (3, "p3", "A", 20), (4, "p4", "B", 5)])})],
     v2=[db({"products": (PROD, [])}),
         db({"products": (PROD, [(1, "x", "A", 5), (2, "y", "A", 5), (3, "z", "A", 5)])}),
         db({"products": (PROD, [(1, "only", "Z", 1)])}),
         db({"products": (PROD, [(1, "a", "B", 9), (2, "b", "B", 8), (3, "c", "B", 7), (4, "d", "A", 1), (5, "e", "A", 2)])}),
         db({"products": (PROD, [(1, "m", "C", 3), (2, "n", "C", 3), (3, "o", "C", 4)])})])

sqlt(id="t044", title="Days until first order",
     spec=("Tables `customers(signup_date)` and `orders(order_date)`, dates are "
           "`YYYY-MM-DD`. Return `name, days`: for each customer that has orders, "
           "the whole number of days from signup to their EARLIEST order (use "
           "`julianday`, cast to INTEGER). Order by name."),
     ref='''
def build_query():
    return """SELECT c.name, CAST(julianday(MIN(o.order_date)) - julianday(c.signup_date) AS INTEGER) AS days
              FROM customers c JOIN orders o ON o.customer_id = c.id
              GROUP BY c.id, c.name ORDER BY c.name"""
''',
     v1=[shop([(1, "A", "e", "c", "2023-01-01")], [(1, 1, 1.0, "x", "2023-01-11"), (2, 1, 1.0, "x", "2023-02-01")])],
     v2=[shop([], []), shop(C1, []),
         shop([(1, "B", "e", "c", "2023-01-01"), (2, "A", "e", "c", "2023-03-01")],
              [(1, 1, 1.0, "x", "2023-01-01"), (2, 2, 1.0, "x", "2023-03-31"), (3, 2, 1.0, "x", "2023-03-05")]),
         shop([(1, "A", "e", "c", "2023-12-25")], [(1, 1, 1.0, "x", "2024-01-05")]),
         shop([(1, "A", "e", "c", "2024-02-28")], [(1, 1, 1.0, "x", "2024-03-01")])])

STATUSES = "code TEXT"
sqlt(id="t045", title="Order count per status",
     spec=("Tables `statuses(code)` (every valid status) and `orders(status, ...)`. "
           "Return `code, n` for EVERY status in `statuses`, with `n` = number of "
           "orders having that status (0 if none). Order by code."),
     ref='''
def build_query():
    return """SELECT s.code, COUNT(o.id) AS n FROM statuses s LEFT JOIN orders o ON o.status = s.code
              GROUP BY s.code ORDER BY s.code"""
''',
     v1=[db({"statuses": (STATUSES, [("done",), ("new",)]), "orders": (ORD, [(1, 1, 1.0, "done", "d"), (2, 1, 1.0, "done", "d")])})],
     v2=[db({"statuses": (STATUSES, []), "orders": (ORD, [])}),
         db({"statuses": (STATUSES, [("a",), ("b",)]), "orders": (ORD, [])}),
         db({"statuses": (STATUSES, [("a",), ("b",)]), "orders": (ORD, [(1, 1, 1.0, "b", "d"), (2, 1, 1.0, "zzz", "d")])}),
         db({"statuses": (STATUSES, [("x",)]), "orders": (ORD, [(1, 1, 1.0, "x", "d"), (2, 1, 1.0, "x", "d"), (3, 1, 1.0, "x", "d")])})])

sqlt(id="t046", title="Running total per customer",
     spec=("Table `orders`. Return `id, running`: for every order, the running sum "
           "of `amount` over that customer's orders sorted by `order_date`, then "
           "`id`, up to and including this order. Order the result by customer_id, "
           "order_date, id."),
     ref='''
def build_query():
    return """SELECT id, SUM(amount) OVER (PARTITION BY customer_id ORDER BY order_date, id
                                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running
              FROM orders ORDER BY customer_id, order_date, id"""
''',
     v1=[shop([], [(1, 1, 10.0, "x", "2023-01-01"), (2, 1, 5.0, "x", "2023-01-02"), (3, 2, 7.0, "x", "2023-01-01")])],
     v2=[shop([], []), shop([], [(1, 1, 3.0, "x", "d")]),
         shop([], [(2, 1, 1.0, "x", "2023-01-01"), (1, 1, 2.0, "x", "2023-01-01"), (3, 1, 4.0, "x", "2023-01-01")]),
         shop([], [(1, 1, 5.0, "x", "2023-02-01"), (2, 1, 1.0, "x", "2023-01-01"), (3, 2, 9.0, "x", "2023-01-01")]),
         shop([], [(1, 1, -2.0, "x", "2023-01-01"), (2, 1, 2.0, "x", "2023-01-02")])])

EMP = "id INTEGER, name TEXT, salary INTEGER, manager_id INTEGER"
sqlt(id="t047", title="Employees paid more than their manager",
     spec=("Table `employees(id, name, salary, manager_id)`. Return `name` of every "
           "employee whose salary is strictly greater than their manager's salary "
           "(employees without a manager, or whose manager id does not exist, are "
           "not listed). Order by name."),
     ref='''
def build_query():
    return """SELECT e.name FROM employees e JOIN employees m ON m.id = e.manager_id
              WHERE e.salary > m.salary ORDER BY e.name"""
''',
     v1=[db({"employees": (EMP, [(1, "boss", 100, None), (2, "a", 150, 1), (3, "b", 50, 1)])})],
     v2=[db({"employees": (EMP, [])}), db({"employees": (EMP, [(1, "x", 10, None)])}),
         db({"employees": (EMP, [(1, "a", 100, None), (2, "b", 100, 1)])}),
         db({"employees": (EMP, [(1, "a", 100, 9), (2, "b", 1, 2)])}),
         db({"employees": (EMP, [(1, "m", 10, None), (2, "z", 20, 1), (3, "y", 30, 2), (4, "x", 5, 3)])})])

sqlt(id="t048", title="Fill missing cities",
     spec=("Table `customers`. Return `id, city` where a NULL or empty/spaces-only "
           "`city` is shown as `Unknown`. Other cities stay as they are. Order by id."),
     ref='''
def build_query():
    return """SELECT id, CASE WHEN city IS NULL OR trim(city) = '' THEN 'Unknown' ELSE city END AS city
              FROM customers ORDER BY id"""
''',
     v1=[shop(C1, [])],
     v2=[shop([], []), shop([(1, "a", "e", "  ", "d"), (2, "b", "e", "", "d")], []),
         shop([(2, "a", "e", "Goa", "d"), (1, "b", "e", None, "d")], []),
         shop([(1, "a", "e", " Pune ", "d")], [])])

sqlt(id="t049", title="Customers who ordered in both 2023 and 2024",
     spec=("Tables `customers` and `orders` (dates are `YYYY-MM-DD`). Return `name` "
           "of customers with at least one order dated in 2023 AND at least one "
           "dated in 2024 (any status). Order by name."),
     ref='''
def build_query():
    return """SELECT c.name FROM customers c
              WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.order_date LIKE '2023-%')
                AND EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.order_date LIKE '2024-%')
              ORDER BY c.name"""
''',
     v1=[shop(C1, [(1, 1, 1.0, "x", "2023-05-01"), (2, 1, 1.0, "x", "2024-05-01"), (3, 2, 1.0, "x", "2023-05-01")])],
     v2=[shop([], []), shop(C1, []),
         shop(C1, [(1, 1, 1.0, "x", "2023-01-01"), (2, 1, 1.0, "x", "2023-12-31")]),
         shop(C1, [(1, 2, 1.0, "x", "2022-12-31"), (2, 2, 1.0, "x", "2024-01-01"), (3, 2, 1.0, "x", "2023-06-01")]),
         shop(C1, [(1, 3, 1.0, "x", "2023-01-01"), (2, 3, 1.0, "x", "2024-01-01"), (3, 1, 1.0, "x", "2023-02-02"), (4, 1, 1.0, "x", "2025-02-02")])])

sqlt(id="t050", title="Cancellation rate per customer",
     spec=("Table `orders`. For every customer that has at least one order, return "
           "`customer_id, pct`: the percentage of their orders with status "
           "`cancelled`, as a number rounded to 2 decimals (use "
           "`ROUND(100.0 * cancelled / total, 2)`). Order by customer_id."),
     ref='''
def build_query():
    return """SELECT customer_id, ROUND(100.0 * SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct
              FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY customer_id"""
''',
     v1=[shop([], [(1, 1, 1.0, "cancelled", "d"), (2, 1, 1.0, "completed", "d"), (3, 2, 1.0, "completed", "d")])],
     v2=[shop([], []), shop([], [(1, 1, 1.0, "cancelled", "d")]),
         shop([], [(1, 1, 1.0, "cancelled", "d"), (2, 1, 1.0, "cancelled", "d"), (3, 1, 1.0, "completed", "d")]),
         shop([], [(1, 2, 1.0, "completed", "d"), (2, 1, 1.0, "cancelled", "d")]),
         shop([], [(1, 1, 1.0, "cancelled", "d"), (2, 1, 1.0, "x", "d"), (3, 1, 1.0, "x", "d"), (4, 1, 1.0, "x", "d"), (5, 1, 1.0, "x", "d"), (6, 1, 1.0, "x", "d"), (7, 1, 1.0, "x", "d")])])
