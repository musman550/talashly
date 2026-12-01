#!/usr/bin/env python3
"""Sakht SAHI-JAWAB test: 50 mushkil sawal x 5 tarah (EN / detail / Roman Urdu / Urdu / Hindi) = 250 test.
Har sawal ka jawab keyword se parakha jata hai (SAHI?), sath zaban + lambai + junk. Sirf stdlib, koi token kharch nahi.
Usage: hardtest.py SITE [workers=8] [count=250]"""
import json, random, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

SITE = (sys.argv[1] if len(sys.argv) > 1 else "http://137.23.39.13:8000").rstrip("/")
W = int(sys.argv[2]) if len(sys.argv) > 2 else 8
COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 250
# (sawal, [har list ka kam az kam ek keyword jawab mein ho])
B = [
 ("What is 17 multiplied by 23?", ["391"]),
 ("What is the derivative of x^3 * sin(x)?", ["cos", r"3x\^?2|3x²|3 ?x"]),
 ("What is the largest prime number below 100?", ["97"]),
 ("What is the time complexity of merge sort?", [r"n ?log"]),
 ("Explain the CAP theorem.", ["consisten", "availab", "partition"]),
 ("What is the capital of Australia?", ["canberra"]),
 ("Who published Principia Mathematica in 1687?", ["newton"]),
 ("What is the speed of light in a vacuum in m/s?", [r"299[ ,.]?792|3 ?[x×*] ?10|300[ ,.]?000"]),
 ("Write a Python function that reverses a string.", ["def ", r"\[::-1\]|reversed|for "]),
 ("Write a SQL query to find the second highest salary in an employees table.", ["select", "salary"]),
 ("What is the chemical formula of table salt?", ["nacl"]),
 ("What is the boiling point of water in Kelvin?", ["373"]),
 ("Solve x^2 - 5x + 6 = 0.", [r"\b2\b", r"\b3\b"]),
 ("What does HTTP status code 404 mean?", [r"not found|نہیں ملا|नहीं मिला|nahi mila|nahin mila"]),
 ("Who developed the theory of general relativity?", ["einstein", "آئن|आइंस|ainstain|einstein"]),
 ("What is the time complexity of binary search?", [r"log"]),
 ("In which year did Pakistan gain independence?", ["1947"]),
 ("Who is the founder of Pakistan?", ["jinnah|جناح|जिन्ना"]),
 ("What is the capital of Japan?", [r"tokyo|ٹوکیو|टोक्यो|tokio"]),
 ("Write a Python function that checks whether a string is a palindrome.", ["def ", r"==|\[::-1\]"]),
 ("What is the integral of 2x dx?", [r"x\^?2|x²"]),
 ("What is the difference between TCP and UDP?", [r"reliab|connection|handshake|بھروس|भरोस"]),
 ("What is Docker and what problem does it solve?", [r"container|کنٹینر|कंटेनर"]),
 ("What is the sum of all integers from 1 to 100?", ["5050"]),
 ("How do I sort a Python dictionary by its values?", ["sorted", "items|values"]),
 ("What is 2 to the power of 10?", ["1024"]),
 ("Who painted the Mona Lisa?", [r"leonardo|da vinci|ڈا ونچی|लियोनार्डो|davinci|vinci"]),
 ("A right triangle has legs 3 and 4. What is the hypotenuse?", [r"\b5\b"]),
 ("Which is the largest planet in our solar system?", [r"jupiter|مشتری|बृहस्पति|brihaspati|mushtari"]),
 ("How do I undo the last git commit but keep my changes?", ["reset", "soft|HEAD"]),
 ("What is the 68-95-99.7 rule in statistics?", ["68", "95"]),
 ("What are the products of photosynthesis?", [r"glucose|sugar|oxygen|گلوکوز|آکسیجن|ग्लूकोज|ऑक्सीजन|shakar|oxijan|oxygen"]),
 ("What does DNS do on the internet?", [r"domain|ip|ڈومین|डोमेन"]),
 ("Show a Python decorator example that times a function.", ["def ", r"wrapper|@"]),
 ("What is the square root of 144?", [r"\b12\b"]),
 ("What is the chemical symbol for gold?", [r"\bAu\b"]),
 ("What is the difference between == and === in JavaScript?", [r"type|ٹائپ|टाइप"]),
 ("What is OAuth 2.0 used for?", [r"authori|token|اجازت|अनुमति|ijazat"]),
 ("What is the 10th Fibonacci number (F1 = F2 = 1)?", [r"\b55\b"]),
 ("Write a Python list comprehension for squares of 1 to 10.", ["for ", r"\*\*|\bx ?\* ?x|pow"]),
 ("State Ohm's law.", [r"V ?= ?I ?R|voltage|current|resistance|وولٹ|वोल्ट"]),
 ("What is a mutex in concurrent programming?", [r"mutual|lock|exclusi|لاک|लॉक"]),
 ("What is Euler's identity?", [r"e\^|π|pi\b|پائی|पाई"]),
 ("What is the difference between a primary key and a foreign key?", [r"unique|reference|یونیک|ریفرنس|अद्वितीय|संदर्भ"]),
 ("Who discovered penicillin?", [r"fleming|فلیمنگ|फ्लेमिंग"]),
 ("How many days are there in a leap year?", ["366"]),
 ("What is the worst-case time complexity of bubble sort?", [r"n\^2|n²|n2|quadratic|n ?\* ?n"]),
 ("What does HTTPS add on top of HTTP?", [r"encrypt|tls|ssl|secure|انکرپ|एन्क्रिप्ट|محفوظ|सुरक्षित"]),
 ("What is the capital of Turkey?", [r"ankara|انقرہ|अंकारा"]),
 ("Write Python code to read a text file line by line.", ["open", "for |readline"]),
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
    req = urllib.request.Request(SITE + "/api/chat", body, {"Content-Type": "application/json", "X-Client-Id": "hardtest-%04d-%d-%d" % (qi, vi, int(T0))})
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
