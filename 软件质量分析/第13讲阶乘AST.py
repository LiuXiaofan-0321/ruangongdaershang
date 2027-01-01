import ast
import os

code = """
def ite(n):
    f = 1
    while n > 0:
        f *= n
        n -= 1
    return f
"""

tree = ast.parse(code)
print(ast.dump(tree, indent=4), flush=True)
if os.name == "nt":
    os.system("pause")
