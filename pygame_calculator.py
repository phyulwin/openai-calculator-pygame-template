'''
A scientific calculator implemented with Pygame, featuring a graphical user interface and safe 
mathematical expression evaluation using Python's AST module. Supports basic arithmetic, scientific 
functions, constants, and toggling between radians and degrees for trigonometric calculations.
This file implements a scientific calculator with a graphical interface using Pygame. 
It safely evaluates user-entered mathematical expressions and supports various scientific functions and constants.

'''
import pygame
import sys
import math
import ast
from dataclasses import dataclass

# -------------------- Safe Evaluator --------------------
ALLOWED_FUNCS = {
    'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
    'asin': math.asin, 'acos': math.acos, 'atan': math.atan,
    'sqrt': math.sqrt, 'log': math.log,   # natural log
    'log10': math.log10, 'exp': math.exp,
    'abs': abs, 'floor': math.floor, 'ceil': math.ceil,
    'pow': pow, 'min': min, 'max': max,
}
ALLOWED_CONSTS = {'pi': math.pi, 'e': math.e}

ALLOWED_NODES = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Load,
    ast.Constant, ast.Pow, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod,
    ast.USub, ast.UAdd, ast.FloorDiv, ast.Tuple
)

def safe_eval(expr: str, trig_in_degrees: bool = False):
    """
    Evaluate a math expression safely using AST with allowed operators and functions.
    Supports ^ as power (converted to **). Trig can be in degrees if toggled.
    """
    if not expr.strip():
        return ""

    # Replace caret with Python power
    expr = expr.replace('^', '**')

    # Parse
    try:
        node = ast.parse(expr, mode='eval')
    except Exception as e:
        raise ValueError("Syntax error")

    # Validate nodes
    for n in ast.walk(node):
        if not isinstance(n, ALLOWED_NODES):
            raise ValueError("Unsupported expression")

    def _eval(n):
        if isinstance(n, ast.Expression):
            return _eval(n.body)

        if isinstance(n, ast.Constant):
            if isinstance(n.value, (int, float)):
                return n.value
            raise ValueError("Unsupported constant")

        if isinstance(n, ast.Name):
            if n.id in ALLOWED_CONSTS:
                return ALLOWED_CONSTS[n.id]
            raise ValueError(f"Unknown name: {n.id}")

        if isinstance(n, ast.UnaryOp):
            val = _eval(n.operand)
            if isinstance(n.op, ast.UAdd):
                return +val
            if isinstance(n.op, ast.USub):
                return -val
            raise ValueError("Unsupported unary operator")

        if isinstance(n, ast.BinOp):
            left, right = _eval(n.left), _eval(n.right)
            if isinstance(n.op, ast.Add):
                return left + right
            if isinstance(n.op, ast.Sub):
                return left - right
            if isinstance(n.op, ast.Mult):
                return left * right
            if isinstance(n.op, ast.Div):
                return left / right
            if isinstance(n.op, ast.FloorDiv):
                return left // right
            if isinstance(n.op, ast.Mod):
                return left % right
            if isinstance(n.op, ast.Pow):
                return left ** right
            raise ValueError("Unsupported operator")

        if isinstance(n, ast.Call):
            if not isinstance(n.func, ast.Name):
                raise ValueError("Unsupported function form")
            fname = n.func.id
            if fname not in ALLOWED_FUNCS:
                raise ValueError(f"Unknown function: {fname}")

            args = [_eval(a) for a in n.args]
            # degrees toggle for the main trig trio
            if fname in ('sin', 'cos', 'tan') and trig_in_degrees:
                args = [math.radians(args[0])] + args[1:]

            # log(x, base) support -> math.log(x, base)
            if fname == 'log' and len(args) == 2:
                return math.log(args[0], args[1])

            return ALLOWED_FUNCS[fname](*args)

        if isinstance(n, ast.Tuple):
            return tuple(_eval(elt) for elt in n.elts)

        raise ValueError("Unsupported construct")

    return _eval(node)

# -------------------- UI (Pygame) --------------------
pygame.init()
W, H = 400, 700
SCREEN = pygame.display.set_mode((W, H))
pygame.display.set_caption("Pygame Scientific Calculator")

FONT_LARGE = pygame.font.SysFont("consolas", 32)
FONT_MED = pygame.font.SysFont("consolas", 24)
FONT_SMALL = pygame.font.SysFont("consolas", 18)

BG = (22, 24, 28)
PANEL = (33, 36, 42)
BTN = (48, 52, 61)
BTN_OP = (70, 74, 84)
BTN_ACCENT = (90, 122, 255)
TXT = (235, 240, 255)
ERR = (255, 99, 99)
OK = (88, 214, 141)

display_expr = ""
result_str = ""
error_str = ""
trig_degrees = False

@dataclass
class Button:
    rect: pygame.Rect
    label: str
    kind: str  # 'num','op','ctrl','func','const','misc'

def make_buttons():
    # Layout: top has mode + clear; below is a grid
    pad = 8
    top_h = 120
    btn_h = 64
    btn_w = (W - pad*5)//4

    buttons = []

    # Top row (mode + clear)
    buttons.append(Button(pygame.Rect(pad, top_h, btn_w*2 + pad, btn_h),
                          "RAD/DEG", "misc"))
    buttons.append(Button(pygame.Rect(pad*3 + btn_w*2, top_h, btn_w, btn_h),
                          "C", "ctrl"))
    buttons.append(Button(pygame.Rect(pad*4 + btn_w*3, top_h, btn_w, btn_h),
                          "⌫", "ctrl"))

    # Grid rows (from top to bottom)
    labels = [
        ["(", ")", "pi", "e"],
        ["sin", "cos", "tan", "sqrt"],
        ["log", "log10", "exp", "^"],
        ["7", "8", "9", "/"],
        ["4", "5", "6", "*"],
        ["1", "2", "3", "-"],
        ["0", ".", "=", "+"],
    ]

    y = top_h + btn_h + pad
    for row in labels:
        x = pad
        for lab in row:
            kind = "num" if lab.isdigit() or lab == "." else "op"
            if lab in ("(", ")", "^", "/", "*", "-", "+", "="):
                kind = "op"
            if lab in ("log", "log10", "exp", "sin", "cos", "tan", "sqrt"):
                kind = "func"
            if lab in ("pi", "e"):
                kind = "const"
            if lab in ("=",):
                kind = "ctrl"
            buttons.append(Button(pygame.Rect(x, y, btn_w, btn_h), lab, kind))
            x += btn_w + pad
        y += btn_h + pad

    return buttons

BUTTONS = make_buttons()

def draw_display():
    disp_rect = pygame.Rect(10, 10, W-20, 100)   # was height 60
    pygame.draw.rect(SCREEN, PANEL, disp_rect, border_radius=8)

    expr_surface = FONT_LARGE.render(display_expr if display_expr else " ", True, TXT)
    SCREEN.blit(expr_surface, (disp_rect.x + 10, disp_rect.y + 10))

    msg = error_str if error_str else result_str
    if msg:
        col = ERR if error_str else OK
        res_surface = FONT_MED.render(str(msg), True, col)
        SCREEN.blit(res_surface, (disp_rect.x + 10, disp_rect.y + 60))  # inside the panel

    mode = "DEG" if trig_degrees else "RAD"
    tag = FONT_SMALL.render(f"Trig mode: {mode}", True, TXT)
    SCREEN.blit(tag, (W - tag.get_width() - 12, disp_rect.y + 60))

def draw_buttons():
    for b in BUTTONS:
        color = BTN
        if b.kind == "op":
            color = BTN_OP
        if b.label in ("=",):
            color = BTN_ACCENT
        pygame.draw.rect(SCREEN, color, b.rect, border_radius=8)
        lab = FONT_MED.render(b.label, True, TXT)
        SCREEN.blit(lab, (b.rect.centerx - lab.get_width()/2, b.rect.centery - lab.get_height()/2))

def insert_text(txt):
    global display_expr, error_str
    error_str = ""
    display_expr += txt

def backspace():
    global display_expr
    display_expr = display_expr[:-1]

def clear_all():
    global display_expr, result_str, error_str
    display_expr = ""
    result_str = ""
    error_str = ""

def evaluate():
    global result_str, error_str
    try:
        val = safe_eval(display_expr, trig_in_degrees=trig_degrees)
        if isinstance(val, float):
            # Nicely format
            result_str = str(val) if abs(val) > 1e-12 else f"{val:.12g}"
        else:
            result_str = str(val)
        error_str = ""
    except Exception as e:
        error_str = str(e)
        result_str = ""

def handle_button_click(pos):
    global trig_degrees
    for b in BUTTONS:
        if b.rect.collidepoint(pos):
            if b.label == "RAD/DEG":
                trig_degrees = not trig_degrees
                return
            if b.label == "C":
                clear_all()
                return
            if b.label == "⌫":
                backspace()
                return
            if b.label == "=":
                evaluate()
                return

            # Insert tokens with appropriate function syntax
            token = b.label
            if token in ("sin","cos","tan","sqrt","log","log10","exp"):
                insert_text(f"{token}(")
            elif token in ("pi","e"):
                insert_text(token)
            else:
                insert_text(token)
            return

def handle_keydown(ev):
    # Basic typing; Enter to =; Backspace; Ctrl+L to clear
    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        evaluate()
        return
    if ev.key == pygame.K_BACKSPACE:
        backspace()
        return
    if ev.key == pygame.K_ESCAPE:
        clear_all()
        return

    ch = ev.unicode
    if not ch:
        return
    allowed_chars = "0123456789.+-*/()^,%"
    # Accept letters for functions/constants
    if ch.isalpha() or ch in allowed_chars:
        insert_text(ch)

def main():
    clock = pygame.time.Clock()
    while True:
        SCREEN.fill(BG)
        draw_display()
        draw_buttons()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                handle_button_click(event.pos)
            elif event.type == pygame.KEYDOWN:
                handle_keydown(event)

        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    main()