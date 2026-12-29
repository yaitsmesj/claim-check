"""The cleaning step of evalplus (sanitize.py), with Python's own parser: keep the code, drop the talk, tests and prints around it."""
import ast, re, warnings

warnings.filterwarnings("ignore", category=SyntaxWarning)  # other people's code


def parses(text):
    try:
        ast.parse(text)
        return True
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False


def longest(text):
    if parses(text):
        return text
    fences = [f for f in re.findall(r"```(?:python|py)?[ \t]*\n(.*?)(?:```|\Z)", text, re.S | re.I) if parses(f)]
    if fences:
        return max(fences, key=len)
    lines, best = text.split("\n"), (0, "")
    for i in range(len(lines)):
        if len(lines) - i <= best[0]:
            break
        for j in range(len(lines), i + best[0], -1):
            part = "\n".join(lines[i:j])
            if parses(part):
                best = (j - i, part)
                break
    return best[1]


def clean(text, name):
    kept, found = [], {}
    code = longest(text)
    for node in ast.parse(code).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            kept.append(node)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            found.setdefault(node.name, node)
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            found.setdefault(node.targets[0].id, node)
    used, todo = [], [name]
    while todo:
        n = todo.pop()
        if n in found and n not in used:
            used.append(n)
            todo += [x.id for x in ast.walk(found[n]) if isinstance(x, ast.Name)]
    return "\n".join(ast.get_source_segment(code, n) if not getattr(n, "decorator_list", None) else ast.unparse(n)
                     for n in [*kept, *(v for k, v in found.items() if k in used)])
