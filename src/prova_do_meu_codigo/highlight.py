# Código colorido com Pygments: o bloco do trecho e o código entre crases no texto.

import html
import re

from pygments import highlight
from pygments.formatters.html import HtmlFormatter
from pygments.lexers.python import PythonLexer

INLINE_CODE = re.compile(r"`([^`]+)`")


def highlighted_block(code: str) -> tuple[str, str]:
    """O código colorido em HTML e o CSS das cores (tema escuro monokai)."""
    formatter = HtmlFormatter(style="monokai", cssclass="code")
    block = highlight(code, PythonLexer(), formatter)
    css = formatter.get_style_defs(".code")
    return block, css


def inline_code_html(text: str) -> str:
    """Texto com `código` entre crases: o resto é escapado, o código é colorido."""
    formatter = HtmlFormatter(nowrap=True)
    pieces = INLINE_CODE.split(text)
    out = []
    # split com um grupo alterna: texto, código, texto, código...
    for index, piece in enumerate(pieces):
        if index % 2 == 0:
            out.append(html.escape(piece))
            continue
        colored = highlight(piece, PythonLexer(), formatter).rstrip("\n")
        out.append(f'<code class="code inline">{colored}</code>')
    return "".join(out)
