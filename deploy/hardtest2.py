#!/usr/bin/env python3
"""Sakht SAHI-JAWAB test #2 (trick, reasoning, math, code): 50 mushkil sawal x 5 tarah (EN / detail / Roman Urdu / Urdu / Hindi) = 250 test.
Har sawal ka jawab keyword se parakha jata hai (SAHI?), sath zaban + lambai + junk. Sirf stdlib, koi token kharch nahi.
Usage: hardtest.py SITE [workers=8] [count=250]"""
import json, random, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

SITE = (sys.argv[1] if len(sys.argv) > 1 else "http://137.23.39.13:8000").rstrip("/")
W = int(sys.argv[2]) if len(sys.argv) > 2 else 8
COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 250
# (sawal, [har list ka kam az kam ek keyword jawab mein ho])
B = [
 ("A bat and a ball cost $1.10 in total. The bat costs $1.00 more than the ball. How much does the ball cost?", [r"0\.05|5 cents|five cents|5¢"]),
 ("If 5 machines take 5 minutes to make 5 widgets, how long would 100 machines take to make 100 widgets?", [r"\b5 minutes|five minutes"]),
 ("What is the next number in the sequence 2, 6, 12, 20, 30?", [r"\b42\b"]),
 ("What is the sum of the first 20 odd numbers?", [r"\b400\b"]),
 ("What is 15 percent of 240?", [r"\b36\b"]),
 ("A train travels 120 km in 1.5 hours. What is its average speed in km/h?", [r"\b80\b"]),
 ("How many seconds are there in one day?", [r"86[ ,.]?400"]),
 ("Solve for x: 3x + 7 = 22.", [r"\b5\b"]),
 ("What is the derivative of ln(x^2)?", [r"2 ?/ ?x|\\frac\{2\}\{x\}|2x\^?-1|2/x"]),
 ("What does the Python expression [1, 2, 3][::-1] return?", [r"\[3, ?2, ?1\]"]),
 ("In Python, what does print(0.1 + 0.2 == 0.3) output and why?", ["false", r"float|binary|precision|round"]),
 ("What is the difference between a list and a tuple in Python?", ["mutable", "immutable|cannot be (changed|modified)|can.t be"]),
 ("How does git rebase differ from git merge?", [r"history|linear|replay|reapply"]),
 ("What is the difference between a process and a thread?", [r"memory|address space|share"]),
 ("What is a deadlock and what are the four necessary conditions for it?", ["mutual exclusion", "hold and wait|hold-and-wait", "circular"]),
 ("What is the average time complexity of inserting into a hash table?", [r"O\(1\)|constant"]),
 ("What does ACID stand for in database transactions?", ["atomic", "consisten", "isolat", "durab"]),
 ("What is the difference between supervised and unsupervised learning?", [r"label"]),
 ("What is the vanishing gradient problem in neural networks?", [r"gradient", r"small|vanish|zero|shrink"]),
 ("What is gradient descent?", [r"minimi|loss|cost|error"]),
 ("What is the capital of Canada?", [r"ottawa"]),
 ("Who was the first person to walk on the Moon?", [r"armstrong"]),
 ("In which year did World War II end?", [r"1945"]),
 ("What is the longest river in Africa?", [r"\bnile\b"]),
 ("Who wrote The Wealth of Nations?", [r"adam smith"]),
 ("What is the atomic number of carbon?", [r"\b6\b"]),
 ("What is called the powerhouse of the cell?", [r"mitochondri"]),
 ("Which gas do plants absorb from the atmosphere for photosynthesis?", [r"carbon dioxide|co2|co₂"]),
 ("What is the smallest prime number?", [r"\b2\b"]),
 ("What is the freezing point of water in Fahrenheit?", [r"\b32\b"]),
 ("Who formulated the three laws of motion?", [r"newton"]),
 ("What is the currency of Japan?", [r"\byen\b|¥|円"]),
 ("How many bits are there in a byte?", [r"\b8\b|eight"]),
 ("What does RAM stand for?", [r"random.access memory"]),
 ("Who wrote the Persian works Gulistan and Bostan?", [r"sa.?di|saadi|shirazi"]),
 ("Who wrote the lyrics of the national anthem of Pakistan?", [r"hafeez|hafiz jalandhari|jalandhari"]),
 ("Who is known as the national poet of Pakistan?", [r"iqbal"]),
 ("What is the largest ocean on Earth?", [r"pacific"]),
 ("What is 25 squared?", [r"\b625\b"]),
 ("Which planet is known as the Red Planet?", [r"\bmars\b"]),
 ("Which is heavier: a kilogram of feathers or a kilogram of steel?", [r"same|equal|neither|both weigh"]),
 ("How many months of the year have 28 days?", [r"all (12|twelve)|\b12\b|twelve|every month|all of them|all months"]),
 ("If a rooster lays an egg on top of a roof, which way does the egg roll?", [r"rooster.{0,40}(not|n.t|cannot)|roosters (do|don)|male|does not lay|doesn.t lay"]),
 ("What is 7 factorial (7!)?", [r"5040|5,040"]),
 ("Convert 100 degrees Celsius to Fahrenheit.", [r"\b212\b"]),
 ("What is the binary representation of the decimal number 10?", [r"1010"]),
 ("Write a recursive Python function to compute the factorial of n.", ["def ", "factorial", r"return"]),
 ("Write a JavaScript function that checks whether a number is prime.", [r"function|=>", r"prime", r"return"]),
 ("Write a SQL query to count the number of rows per category in a table called products.", ["group by", "count"]),
 ("What are the chemical formulas of water and carbon dioxide?", [r"H2O|H₂O", r"CO2|CO₂"]),
]
PRE = [("en", ""), ("en", "Explain in detail with an example: "), ("roman", "Roman Urdu mein jawab do: "),
       ("ur", "اردو میں جواب دیں: "), ("hi", "हिंदी में उत्तर दें: ")]
MODELS = ["mus-7.01", "mus-7.01-deep", "mus-7.01-code", "mus-7.01-polyglot", "mus-7.01-flash"]
JUNK = re.compile(r"something went wrong|internal server|traceback|undefined|server is very busy|server abhi bohat masroof|no answer found", re.I)
res, lock, T0 = [], threading.Lock(), time.time()
JOBS = [(k, v) for v in range(len(PRE)) for k in range(len(B))][:COUNT]


def run(job):
    qi, vi = job
    q, kws = B[qi]
    lang, pre = PRE[vi]
    msg = f"{pre}{q} [#{qi}.{vi}.{int(T0) % 1000}]"
    model = MODELS[(qi + vi) % len(MODELS)]
    body = json.dumps({"message": msg, "private": True, "model": model, "history": []}).encode()
    req = urllib.request.Request(SITE + "/api/chat", body, {"Content-Type": "application/json", "X-Client-Id": "hardtest2-%04d-%d-%d" % (qi, vi, int(T0))})
    t0, first, mode, err, text = time.time(), None, "", None, ""
    try:
        with urllib.request.urlopen(req, timeout=330) as resp:
            ev = ""
            for raw in resp:
                line = raw.decode("utf8", "replace").strip()
                if line.startswith("event:"):
                    ev = line[6:].strip()
                elif line.startswith("data:"):
                    try:
                        d = json.loads(line[5:].strip())
                    except ValueError:
                        continue
                    if ev == "token" and isinstance(d, str):
                        first = first if first is not None else time.time() - t0
                        text += d
                    elif ev == "replace" and isinstance(d, str):
                        text = d
                    elif ev == "error":
                        err = "error " + (str(d.get("code") or d.get("message") or d)[:60] if isinstance(d, dict) else str(d)[:60])
                    elif ev == "done" and isinstance(d, dict):
                        mode = d.get("mode", "")
    except urllib.error.HTTPError as e:
        err = f"HTTP {e.code}"
    except Exception as e:  # noqa: BLE001
        err = type(e).__name__
    low = text.lower()
    right = all(re.search(k, text if k.startswith(r"\bAu") else low, re.I if not k.startswith(r"\bAu") else 0) for k in kws)
    right_any = any(re.search(k, low, re.I) for k in kws)
    if err:
        out = err
    elif JUNK.search(text) or len(text.strip()) < 20:
        out = "busy/short"
    elif right or (right_any and len(kws) > 1 and vi > 1):
        out = "correct"
    else:
        out = "wrong?"
    with lock:
        res.append({"q": q[:46], "v": PRE[vi][0] + str(vi), "model": model[8:] or "std", "out": out, "mode": mode,
                    "total": time.time() - t0, "first": first, "head": text[:90].replace("\n", " ")})


with ThreadPoolExecutor(max_workers=W) as ex:
    list(ex.map(run, JOBS))
n = len(res)
c = lambda f: sum(1 for r in res if f(r))
served = c(lambda r: r["out"] in ("correct", "wrong?"))
print(f"TOTAL={n} workers={W} wall={time.time() - T0:.0f}s")
print(f"CORRECT={c(lambda r: r['out'] == 'correct')} ({100 * c(lambda r: r['out'] == 'correct') // max(1, n)}% of all) | of SERVED={100 * c(lambda r: r['out'] == 'correct') // max(1, served)}% | wrong?={c(lambda r: r['out'] == 'wrong?')} busy/short={c(lambda r: r['out'] == 'busy/short')} errors={c(lambda r: r['out'] not in ('correct', 'wrong?', 'busy/short'))}")
ec = {}
for r in res:
    if r["out"] not in ("correct", "wrong?", "busy/short"):
        ec[r["out"]] = ec.get(r["out"], 0) + 1
print("ERROR TYPES:", ec)
for key in ("v", "model", "mode"):
    d = {}
    for r in res:
        a = d.setdefault(r[key], [0, 0, 0]); a[1] += 1; a[0] += r["out"] == "correct"; a[2] += r["out"] in ("correct", "wrong?")
    print(f"BY {key} correct/served/total:", json.dumps({k: f"{a[0]}/{a[2]}/{a[1]}" for k, a in sorted(d.items())}))
tt = sorted(r["total"] for r in res if r["out"] == "correct")
pc = lambda v, p: round(v[min(len(v) - 1, int(len(v) * p))], 1) if v else None
print(f"correct total p50={pc(tt, .5)} p95={pc(tt, .95)}")
for r in [r for r in res if r["out"] == "wrong?"][:25]:
    print(f"WRONG? [{r['v']}/{r['model']}/{r['mode']}] {r['q']!r} :: {r['head']!r}")
