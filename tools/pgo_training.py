#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# What a build with REGEX_PGO=1 is optimised for: common patterns on several
# kinds of text, and the tests, which cover far more of the code but mostly on
# tiny strings.
import unittest

import regex

PROSE = """The quick brown fox jumps over the lazy dog, and then it runs away.
"Where did it go?" asked John Smith (john.smith@example.com) on 2024-03-15.
See https://www.example.com/path/page.html?id=42&x=y#top, or call 555-1234.
Der Fluß fließt; où est le café? Он ушёл домой. 東京は日本の首都です。

""" * 40
CODE = """def compute(self, values, *, limit=100, name='total'):
    # Add the values up to the limit.
    total = 0.0
    for index, value in enumerate(values):
        if value is not None and index < limit:
            total += float(value) * 1.5e-3
    return {"name": name, "total": total, "ok": True}

""" * 40
HTML = """<div class="item" id="n1"><a href="/a/b?c=1" title='A "link"'>Link</a>
  <!-- a comment --><img src="x.png" alt=""><p>Some <b>bold</b> text &amp; more</p>
  {% if user.name %}<span>{{ user.name|upper }}</span>{% else %}-{% endif %}
</div>
""" * 40
LOG = """127.0.0.1 - - [10/Oct/2023:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 2326
2023-10-10 13:55:36,123 ERROR [worker-3] module.name: Something failed: code=17
""" * 40

I, M, S, X = regex.I, regex.M, regex.S, regex.X
PATTERNS = [
    # Literals, sets and repeats.
    (r"fox", 0), (r"john", I), (r"\w+", 0), (r"\s+", 0), (r"\d+", 0), (r"[a-z]+", 0),
    (r"[a-z]+", I), (r"[^\s,.]+", 0), (r"\b\w{5,8}\b", 0), (r"[ \t]+$", M), (r"^\s*\S+", M),
    (r"\n{2,}", 0), (r".+", 0), (r"(?:\r\n|\r|\n)", 0), (r"\p{Lu}\p{Ll}+", 0),
    # Alternation, groups and backreferences.
    (r"dog|cat|error|link", I), (r"\b(?:def|for|if|in|return|and|not|is)\b", 0),
    (r"(\d{4})-(\d\d)-(\d\d)", 0), (r"(?P<key>\w+)=(?P<value>[^\s&,;)]+)", 0),
    (r"(['\"])(?:\\.|(?!\1).)*\1", 0), (r"\"[^\"]*\"|'[^']*'", 0), (r"\b(\w)\w*\1\b", I),
    # Lazy, possessive, atomic and lookaround.
    (r"<!--.*?-->", S), (r"\{%.*?%\}|\{\{.*?\}\}", S), (r"\([^()]*+\)", 0),
    (r"(?>\w+)(?=\()", 0), (r"(?<=\s)[a-z]+(?!\w|\()", 0), (r"(?<!\w)#.*$", M),
    # Whole tokens.
    (r"[\w.+-]+@[\w-]+\.[\w.-]+", 0), (r"https?://[^\s\"'<>]+", I),
    (r"\b\d{1,3}(?:\.\d{1,3}){3}\b", 0), (r"[-+]?\d*\.?\d+(?:e[-+]?\d+)?", I),
    (r"<(/?)([a-z][a-z0-9]*)((?:\s+[\w:-]+(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+))?)*)\s*/?>", I),
    (r"^(\S+) \S+ \S+ \[([^\]]+)\] \"(\w+) (\S+)[^\"]*\" (\d{3}) (\d+)$", M),
    (r"""(?P<string>"[^"\n]*"|'[^'\n]*')   # A string,
      | (?P<number>\d+(?:\.\d*)?(?:e[-+]?\d+)?)  # a number,
      | (?P<name>[^\W\d]\w*)  # a name,
      | (?P<comment>\#[^\n]*)  # a comment,
      | (?P<operator>[-+*/=<>!]=?|[()\[\]{},:.])  # or an operator.
      """, X),
]

def main():
    for text in (PROSE, CODE, HTML, LOG):
        lines = text.splitlines()[ : 40]
        for source, flags in PATTERNS:
            pattern = regex.compile(source, flags)
            for match in pattern.finditer(text):
                match.group(), match.span()
            pattern.findall(text)
            pattern.sub(" ", text)
            pattern.split(text)
            pattern.sub(lambda m: m[0].upper(), text)
            for line in lines:
                pattern.match(line)
                pattern.search(line)
                pattern.fullmatch(line)
        # The same on bytes.
        data = text.encode("utf-8")
        for source, flags in PATTERNS:
            if "\\p" not in source:
                pattern = regex.compile(source.encode("ascii"), flags)
                pattern.findall(data)
                pattern.sub(b" ", data)

if __name__ == "__main__":
    main()
    unittest.main("regex.tests.test_regex")
