#!/usr/bin/env python3
"""node가 없는 환경에서 check.js를 quickjs(JS 엔진)로 그대로 실행하는 래퍼.

실행: python3 mini-apps/salary-calc-2027/tests/run_check_quickjs.py
"""
import pathlib
import sys

import quickjs

HERE = pathlib.Path(__file__).resolve().parent
HTML = HERE.parent / "index.html"
CHECK_JS = HERE / "check.js"

ctx = quickjs.Context()
exit_code = {"v": 0}
out = []
ctx.add_callable("__readHtml", lambda: HTML.read_text(encoding="utf-8"))
ctx.add_callable("__print", lambda s: (out.append(s), print(s))[0])
ctx.add_callable("__exit", lambda c: exit_code.__setitem__("v", int(c)))

shim = r"""
var __dirname = '""" + str(HERE) + r"""';
function require(name){
  if (name === 'fs') return { readFileSync: function(){ return __readHtml(); } };
  if (name === 'path') return { resolve: function(){ return '""" + str(HTML) + r"""'; } };
  throw new Error('unsupported module: ' + name);
}
var process = { exit: function(c){ __exit(c || 0); } };
var console = { log: function(){ __print(Array.prototype.slice.call(arguments).join(' ')); } };
"""
try:
    src = CHECK_JS.read_text(encoding="utf-8")
    if src.startswith("#!"):
        src = src.split("\n", 1)[1]
    ctx.eval(shim + src)
except quickjs.JSException as e:
    print("JS error:", e)
    sys.exit(2)
sys.exit(exit_code["v"])
