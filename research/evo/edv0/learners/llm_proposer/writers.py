"""Who writes the rule shapes: a local language model, or a random writer in the same language (the control). Neither ever sees the checker, the test items or the hidden rule.
The LLM runs from a local file with llama.cpp; no network call is made. Its knowledge is SUPPLIED."""
import re

PROMPT = """A binary file is a list of byte values called b. All valid files of one unknown format obey hidden rules.
Example valid files (decimal byte values):
{files}

Bytes that are the same in all files: {const}
Bytes that differ between files, but the file is refused when one is changed alone: {tied}

Guess what hidden rules could tie these bytes together: think of all the ways a designer could compute one byte from other bytes, from the length, or from the whole body (checksums, counts, copies, combinations, extremes, differences). Write each guess as one Python expression that is true for every valid file.
You may use: len(b), sum, min, max, sorted, set, xor(list), slices, comprehensions, + - * // % ^ & | >>, comparisons.
Write P, Q, R for an unknown position, K for an unknown small number and A, C for unknown constants: a solver will find their values.
Always use the letters for positions and constants, never plain numbers. Two examples of the way to write:
b[P] == (len(b) + C) % 256
b[P] == sum(b[Q:P]) % 256

Write {n} different new guesses, each with a different idea, one expression per line. No explanations, no numbering."""


def show(files, info, n):
    L = "\n".join("%d bytes: %s" % (len(f), " ".join(map(str, f))) for f in sorted(files, key=len)[:3])
    return PROMPT.format(files=L, const=", ".join("b[%d]" % p for p in info["const"]) or "none", tied=", ".join("b[%d]" % p for p in info["tied"]) or "none", n=n)


def lines(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    out = []
    for l in text.splitlines():
        l = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", l.strip()).strip("` ").split("  #")[0].strip()
        l = re.sub(r"^(?:assert|return)\s+", "", l)
        if l and ("==" in l or "<" in l or ">" in l or " in " in l or "all(" in l or "any(" in l):
            out.append(l)
    return out


# Every answer is held to this grammar, so that a tiny model cannot write prose, literal positions or broken Python. Inside it the model is free.
GRAMMAR = r"""
root ::= (line "\n"){N}
line ::= "b[P] == (" expr ") % 256" | "(" expr ") % 256 == C" | seq " == " seq | seq " == sorted(" seq ")"
expr ::= term (op term){0,2}
op ::= " + " | " - " | " * " | " ^ " | " & " | " % " | " // " | " >> "
term ::= item | "len(b)" | "C" | "A" | "K" | "255" | "(" expr ")" | func "(" seq ")" | "len(set(" seq "))" | "sum(x " cmp " " num " for x in " seq ")" | seq ".count(" num ")" | "b[" expr "]"
func ::= "sum" | "xor" | "min" | "max"
cmp ::= ">" | "<" | "=="
num ::= "C" | "0" | "127" | "255" | "1"
item ::= "b[" pos "]" | "b[" pos " + K]"
pos ::= "P" | "Q" | "R" | "-1"
seq ::= "b" | "b[" pos? ":" pos? "]" | "b[" pos? ":" pos? ":2]" | "b[" pos ":" pos " + K]" | "b[" pos ":" pos " + K][::-1]" | "b[::-1]"
"""


class LLMWriter:
    def __init__(self, path, seed=0, threads=4, temperature=.8, ctx=4096):
        from llama_cpp import Llama, LlamaGrammar
        self.name = "llm"; self.m = Llama(model_path=path, n_ctx=ctx, n_threads=threads, seed=seed, verbose=False); self.grammar = LlamaGrammar.from_string(GRAMMAR.replace('{N}', '{12}'), verbose=False); self.temperature = temperature; self.tokens = 0

    def write(self, files, info, n, r):
        """n lines at most, from up to 4 answers of the model. Repeats of a line inside one format are written once."""
        out = []; per = 12
        for turn in range(4):
            msgs = [dict(role="user", content=show(files, info, per))]
            kw = dict(messages=msgs, temperature=self.temperature, top_p=.95, max_tokens=420, seed=r.randrange(1 << 30), repeat_penalty=1.0, grammar=self.grammar)
            a = self.chat(kw)
            for l in lines(a):
                if l not in out:
                    out.append(l)
            if len(out) >= n:
                break
        return out[:n]

    def chat(self, kw):
        # Thinking is switched off for models whose template offers it: close the empty think block by hand.
        tpl = self.m.metadata.get("tokenizer.chat_template", ""); text = kw["messages"][0]["content"]
        if "im_start" in tpl:
            p = "<|im_start|>user\n%s<|im_end|>\n<|im_start|>assistant\n%s" % (text, "<think>\n\n</think>\n\n" if "<think>" in tpl else "")
            k = {x: v for x, v in kw.items() if x != "messages"}; o = self.m.create_completion(p, stop=["<|im_end|>", "<|endoftext|>"], **k)
            self.tokens += o["usage"]["completion_tokens"]; return o["choices"][0]["text"]
        o = self.m.create_chat_completion(**kw); self.tokens += o["usage"]["completion_tokens"]; return o["choices"][0]["message"]["content"]


class RandomWriter:
    """Random expressions from a generic grammar over the same operators. No knowledge of formats; ignores the files."""
    name = "random"

    def write(self, files, info, n, r):
        out = []
        while len(out) < n:
            t = self.cond(r)
            if t not in out:
                out.append(t)
        return out

    def pos(self, r): return r.choice("PQR")

    def seq(self, r):
        p, q = self.pos(r), self.pos(r); k = r.randrange(6)
        return ["b", "b[%s:]" % p, "b[:%s]" % p, "b[%s:%s]" % (p, q), "b[%s:%s+K]" % (p, p), "b[%s::2]" % p][k]

    def num(self, r, d=0):
        k = r.random()
        if d >= 2 or k < .45:
            j = r.randrange(6)
            return ["b[%s]" % self.pos(r), "b[%s]" % self.pos(r), "len(b)", "C", "A", "K"][j]
        if k < .65:
            f = r.choice(["sum", "xor", "min", "max", "len"]); s = self.seq(r)
            return "%s(%s)" % (f, r.choice([s, s, "set(%s)" % s if f == "len" else s]))
        return "(%s %s %s)" % (self.num(r, d + 1), r.choice(["+", "-", "*", "^", "&", "%", "//"]), self.num(r, d + 1))

    def cond(self, r):
        k = r.random()
        if k < .75:
            return "%s == %s %% 256" % ("b[P]", self.num(r))
        if k < .85:
            return "%s %s %s" % (self.num(r), r.choice(["==", "<", "<="]), self.num(r))
        s, t = self.seq(r), self.seq(r)
        return "%s == %s" % (s, r.choice(["sorted(%s)" % s, "%s[::-1]" % t, t]))
