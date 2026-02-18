# Sorting Code Transpiler — Detailed Documentation

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Architecture & Pipeline](#2-architecture--pipeline)
3. [Compiler Design Concepts](#3-compiler-design-concepts)
4. [Source Code Walkthrough](#4-source-code-walkthrough)
   - 4.1 [tokens.py — Token Definitions](#41-tokenspy--token-definitions)
   - 4.2 [python_lexer.py — Python Lexical Analyzer](#42-python_lexerpy--python-lexical-analyzer)
   - 4.3 [c_lexer.py — C Lexical Analyzer](#43-c_lexerpy--c-lexical-analyzer)
   - 4.4 [ast_nodes.py — Abstract Syntax Tree Nodes](#44-ast_nodespy--abstract-syntax-tree-nodes)
   - 4.5 [python_parser.py — Python Parser](#45-python_parserpy--python-parser)
   - 4.6 [c_parser.py — C Parser](#46-c_parserpy--c-parser)
   - 4.7 [python_to_c.py — Python-to-C Code Generator](#47-python_to_cpy--python-to-c-code-generator)
   - 4.8 [c_to_python.py — C-to-Python Code Generator](#48-c_to_pythonpy--c-to-python-code-generator)
   - 4.9 [transpiler.py — CLI Entry Point](#49-transpilerpy--cli-entry-point)
5. [Example Files](#5-example-files)
6. [End-to-End Walkthrough](#6-end-to-end-walkthrough)
7. [Limitations](#7-limitations)
8. [Potential Future Improvements](#8-potential-future-improvements)

---

## 1. Project Overview

This repository implements a **source-to-source compiler (transpiler)** that converts sorting algorithm code between **Python** and **C**. It is not a general-purpose compiler; it is specifically designed for translating simple algorithmic logic — primarily sorting routines such as Bubble Sort, Selection Sort, and Insertion Sort.

The transpiler follows the classic compiler pipeline:

```
Source Code → Lexer → Tokens → Parser → AST → Code Generator → Target Code
```

Each stage is implemented as a separate Python module, keeping the concerns cleanly separated.

---

## 2. Architecture & Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                      transpiler.py (CLI)                    │
│  Detects source language, reads file, dispatches conversion │
└────────────────┬──────────────────────────┬─────────────────┘
                 │                          │
        Python → C path              C → Python path
                 │                          │
                 ▼                          ▼
┌────────────────────────┐   ┌────────────────────────┐
│   python_lexer.py      │   │      c_lexer.py        │
│   (Lexical Analysis)   │   │   (Lexical Analysis)   │
│   Source → Tokens       │   │   Source → Tokens       │
└──────────┬─────────────┘   └──────────┬─────────────┘
           │                            │
           ▼                            ▼
┌────────────────────────┐   ┌────────────────────────┐
│   python_parser.py     │   │      c_parser.py       │
│   (Syntax Analysis)    │   │   (Syntax Analysis)    │
│   Tokens → AST         │   │   Tokens → AST         │
└──────────┬─────────────┘   └──────────┬─────────────┘
           │                            │
           ▼                            ▼
┌────────────────────────┐   ┌────────────────────────┐
│   python_to_c.py       │   │    c_to_python.py      │
│   (Code Generation)    │   │   (Code Generation)    │
│   AST → C Source       │   │   AST → Python Source  │
└────────────────────────┘   └────────────────────────┘

Shared data structures:  tokens.py  +  ast_nodes.py
```

### Data Flow Summary

| Stage              | Input              | Output             | Module(s)                          |
|--------------------|--------------------|--------------------|-------------------------------------|
| Lexical Analysis   | Raw source string  | List of `Token`s   | `python_lexer.py`, `c_lexer.py`    |
| Syntax Analysis    | List of `Token`s   | `Program` AST      | `python_parser.py`, `c_parser.py`  |
| Code Generation    | `Program` AST      | Target source code | `python_to_c.py`, `c_to_python.py` |
| CLI Orchestration  | File path + flags  | Printed/saved code | `transpiler.py`                    |

---

## 3. Compiler Design Concepts

This section maps each classical compiler design concept to the specific place in the codebase where it is used.

### 3.1 Lexical Analysis (Tokenization)

**What it is:** The first phase of a compiler that reads raw source characters and groups them into meaningful units called *tokens* (also called *lexemes*).

**Where it is used:**
- `python_lexer.py` — the `PythonLexer` class (lines 11–234)
- `c_lexer.py` — the `CLexer` class (lines 10–221)

**How it works in this project:**
Both lexers use a single-pass, character-by-character approach. They maintain a position pointer (`self.pos`) that advances through the source string. At each position, the lexer checks the current character and decides what kind of token to produce:
- Digits → numeric literal (`read_number`)
- Letters/underscores → identifier or keyword (`read_identifier`)
- Quotes → string literal (`read_string`)
- Operator characters → operator tokens
- `#` or `//` or `/* */` → comments (skipped)

Each token carries a `TokenType` (from `tokens.py`), its literal value, and source location (`line`, `column`) for error reporting.

### 3.2 Indentation-Based Scoping (Python Lexer)

**What it is:** Python uses indentation to define block structure instead of braces. The lexer must track indentation levels and emit synthetic `INDENT` and `DEDENT` tokens.

**Where it is used:** `python_lexer.py`, method `handle_indentation()` (lines 98–120)

**How it works:**
The lexer maintains an `indent_stack` (initially `[0]`). At the start of each new line, it counts leading spaces. If the count is greater than the top of the stack, it pushes the new level and emits an `INDENT` token. If smaller, it pops levels and emits `DEDENT` tokens until the stack matches. At end-of-file, remaining levels are popped as `DEDENT`s.

### 3.3 Keyword Recognition

**What it is:** After reading an identifier, the lexer checks whether it is a reserved keyword (e.g., `def`, `for`, `int`, `void`) and assigns the corresponding token type instead of `IDENTIFIER`.

**Where it is used:**
- `tokens.py` — `PYTHON_KEYWORDS` and `C_KEYWORDS` dictionaries (lines 96–128)
- `python_lexer.py` — `read_identifier()` checks `PYTHON_KEYWORDS` (line 73)
- `c_lexer.py` — `read_identifier()` checks `C_KEYWORDS` (line 87)

### 3.4 Syntax Analysis (Parsing) — Recursive Descent

**What it is:** The parser takes the flat list of tokens produced by the lexer and organizes them into a hierarchical **Abstract Syntax Tree (AST)** according to the language grammar. This project uses **recursive descent parsing**, a top-down parsing technique where each grammar rule is implemented as a function that may call other rule-functions.

**Where it is used:**
- `python_parser.py` — the `PythonParser` class (lines 17–404)
- `c_parser.py` — the `CParser` class (lines 17–347)

**How it works:**
Each parser starts at the top-level rule (`parse()`) and calls sub-rules. For example, `PythonParser.parse()` calls `parse_function()` for `def` keywords, and `parse_statement()` for other constructs. `parse_statement()` in turn dispatches to `parse_for()`, `parse_while()`, `parse_if()`, etc. Expression parsing uses the standard **operator precedence** technique with separate functions for each precedence level:

```
parse_expression → parse_logic_or → parse_logic_and → parse_comparison
→ parse_additive → parse_multiplicative → parse_unary → parse_postfix → parse_primary
```

This chain ensures that `*` binds tighter than `+`, which binds tighter than `<`, etc.

### 3.5 Operator Precedence Parsing

**What it is:** A technique where different precedence levels of operators are handled by different functions in the recursive descent parser. Higher-precedence operators are parsed deeper in the call stack.

**Where it is used:**
- `python_parser.py` — methods `parse_logic_or`, `parse_logic_and`, `parse_comparison`, `parse_additive`, `parse_multiplicative`, `parse_unary`, `parse_postfix`, `parse_primary` (lines 279–404)
- `c_parser.py` — methods `parse_comparison`, `parse_additive`, `parse_multiplicative`, `parse_unary`, `parse_postfix`, `parse_primary` (lines 255–347)

**Precedence table (highest at bottom):**

| Level | Operators           | Parser Method           |
|-------|---------------------|-------------------------|
| 1     | `or`                | `parse_logic_or`        |
| 2     | `and`               | `parse_logic_and`       |
| 3     | `< > <= >= == !=`   | `parse_comparison`      |
| 4     | `+ -`               | `parse_additive`        |
| 5     | `* / %`             | `parse_multiplicative`  |
| 6     | unary `-`, `not`    | `parse_unary`           |
| 7     | `[]`, `()` (postfix)| `parse_postfix`         |
| 8     | literals, `(expr)`  | `parse_primary`         |

### 3.6 Abstract Syntax Tree (AST)

**What it is:** A tree data structure that represents the hierarchical syntactic structure of the source code, stripped of syntactic sugar (no braces, semicolons, or indentation tokens).

**Where it is defined:** `ast_nodes.py` (lines 1–371)

**Key node types:**

| Node Class      | Represents                                 |
|-----------------|---------------------------------------------|
| `Program`       | Root node — holds functions and main body   |
| `FunctionDecl`  | Function definition with name, params, body |
| `Parameter`     | A single function parameter                 |
| `ForLoop`       | A for loop (var, start, end, step, body)    |
| `WhileLoop`     | A while loop (condition, body)              |
| `IfStatement`   | If/else statement (condition, then, else)   |
| `Assignment`    | Variable assignment (target = value)        |
| `Swap`          | Python tuple swap (a, b = b, a)             |
| `VarDecl`       | C-style variable declaration                |
| `Return`        | Return statement                            |
| `Break`         | Break statement                             |
| `Continue`      | Continue statement                          |
| `BinaryOp`      | Binary operation (left op right)            |
| `UnaryOp`       | Unary operation (op expr or expr op)        |
| `ArrayAccess`   | Array subscript (arr[index])                |
| `FunctionCall`  | Function call (name + arguments)            |
| `Identifier`    | Variable/function name                      |
| `Number`        | Numeric literal                             |
| `String`        | String literal                              |

The AST is **language-independent** — both the Python parser and the C parser produce the same AST types. This is the key design decision that makes bidirectional conversion possible.

### 3.7 Visitor Pattern

**What it is:** A design pattern that separates an algorithm from the objects it operates on. Each AST node has an `accept(visitor)` method that calls the visitor's corresponding `visit_<NodeType>` method.

**Where it is used:**
- `ast_nodes.py` — `ASTNode.accept()` (line 15), `ASTVisitor` base class (lines 182–190), `ASTPrinter` (lines 194–320)
- `python_to_c.py` — `PythonToCGenerator` extends `ASTVisitor` (line 14)
- `c_to_python.py` — `CToPythonGenerator` extends `ASTVisitor` (line 14)

**How it works:**
The `accept()` method on `ASTNode` uses Python's reflection (`getattr`) to find the appropriate visit method:

```python
def accept(self, visitor):
    method_name = f'visit_{self.__class__.__name__}'
    method = getattr(visitor, method_name, visitor.generic_visit)
    return method(self)
```

This means adding a new AST node type only requires adding a new `visit_<NodeType>` method to each visitor — no modification to existing code.

### 3.8 Source-to-Source Compilation (Transpilation)

**What it is:** Translation from one high-level language to another (as opposed to compilation to machine code or bytecode).

**Where it is used:**
- `python_to_c.py` — `PythonToCGenerator` walks the AST and emits C source code
- `c_to_python.py` — `CToPythonGenerator` walks the AST and emits Python source code

**Key translation patterns:**

| Python Construct              | C Equivalent                           | Handler                            |
|-------------------------------|----------------------------------------|------------------------------------|
| `def func(arr):`             | `void func(int arr[], int n) {`        | `visit_FunctionDecl`               |
| `for i in range(n):`         | `for (i = 0; i < n; i++) {`           | `visit_ForLoop`                    |
| `for i in range(a, b):`     | `for (i = a; i < b; i++) {`           | `visit_ForLoop`                    |
| `while cond:`                | `while (cond) {`                       | `visit_WhileLoop`                  |
| `if cond:`                   | `if (cond) {`                          | `visit_IfStatement`                |
| `a, b = b, a` (tuple swap)   | `temp=a; a=b; b=temp;`                | `visit_Swap`                       |
| `n = len(arr)`               | *(skipped — n is a parameter)*         | `visit_Assignment`                 |
| `print(x)`                   | `printf("%d\n", x)`                    | `generate_expr` (FunctionCall)     |
| `and` / `or`                 | `&&` / `||`                            | `generate_expr` (BinaryOp)         |

### 3.9 Symbol/Variable Collection

**What it is:** Before emitting the body of a C function, the generator scans the AST to find all local variables that need `int` declarations (since C requires upfront declaration).

**Where it is used:** `python_to_c.py`, method `collect_variables()` (lines 106–128)

**How it works:**
The method recursively walks all statements in a function body. For each `Assignment` whose target is an `Identifier`, it adds the name to a `local_vars` set. For `ForLoop`s, it adds the loop variable. For `Swap` nodes, it adds `"temp"`. Variables that are function parameters (plus the implicit `n` for array length) are excluded.

### 3.10 Pattern-Based Idiom Translation

**What it is:** Recognizing language-specific idioms in one language and translating them to the equivalent idiom in the other language.

**Where it is used:**
- `python_to_c.py` — `visit_Swap` converts Python tuple swap `a, b = b, a` into a three-statement temp-variable swap in C (lines 186–193)
- `c_to_python.py` — `is_temp_swap` + `emit_temp_swap_as_python_swap` detects the C temp-variable pattern (`temp = a; a = b; b = temp;`) and emits a single Python tuple swap (lines 136–164)

---

## 4. Source Code Walkthrough

### 4.1 `tokens.py` — Token Definitions

**Purpose:** Defines the vocabulary of the transpiler — all possible token types that the lexers can produce, plus the `Token` data structure and keyword lookup tables.

**Key components:**

#### `TokenType` (Enum)
An enumeration of every token type the transpiler understands, organized into categories:

- **Literals:** `NUMBER`, `IDENTIFIER`, `STRING` — represent numeric constants, variable/function names, and string constants.
- **Python Keywords:** `DEF`, `FOR`, `IN`, `RANGE`, `IF`, `ELSE`, `ELIF`, `WHILE`, `RETURN`, `TRUE`, `FALSE`, `AND`, `OR`, `NOT`, `LEN` — keywords specific to the Python source language.
- **C Keywords:** `VOID`, `INT`, `FLOAT`, `CHAR` — type keywords specific to C. Control flow keywords like `FOR`, `IF`, `WHILE`, `RETURN` are shared.
- **Operators:** `PLUS`, `MINUS`, `MULTIPLY`, `DIVIDE`, `MODULO`, `ASSIGN`, `EQ`, `NEQ`, `LT`, `GT`, `LTE`, `GTE`, `PLUSEQ`, `MINUSEQ`, `INCREMENT`, `DECREMENT` — arithmetic, comparison, and compound assignment operators.
- **Delimiters:** `LPAREN`, `RPAREN`, `LBRACKET`, `RBRACKET`, `LBRACE`, `RBRACE`, `COMMA`, `COLON`, `SEMICOLON` — punctuation that delimits code structure.
- **Control Flow:** `BREAK`, `CONTINUE` — loop control keywords.
- **Python-specific:** `INDENT`, `DEDENT`, `NEWLINE` — synthetic tokens for Python's whitespace-sensitive grammar.
- **Special:** `EOF` — marks end of input.

#### `Token` (Dataclass)
```python
@dataclass
class Token:
    type: TokenType   # What kind of token (from enum above)
    value: Any        # The literal value (e.g., 42, "arr", "+")
    line: int         # Source line number (for error messages)
    column: int       # Source column number (for error messages)
```

Each token stores its type, value, and position. The position information is used to produce meaningful error messages during parsing.

#### `PYTHON_KEYWORDS` / `C_KEYWORDS` (Dictionaries)
Lookup tables mapping keyword strings to their `TokenType`. When the lexer reads an identifier like `"def"`, it checks these dictionaries. If found, it emits the keyword token type (e.g., `TokenType.DEF`) instead of `TokenType.IDENTIFIER`.

---

### 4.2 `python_lexer.py` — Python Lexical Analyzer

**Purpose:** Converts a Python source string into a list of `Token` objects, handling Python's indentation-based block structure.

**Class: `PythonLexer`**

#### Constructor (`__init__`)
Initializes the lexer state:
- `source` — the raw Python source code string
- `pos` — current character position (starts at 0)
- `line` / `column` — current source location for error reporting
- `tokens` — the output list of tokens being built
- `indent_stack` — a stack of indentation levels, initialized to `[0]` (no indentation)

#### Character Navigation
- `peek(offset=0)` — returns the character at `pos + offset` without advancing; returns `''` at end-of-input.
- `advance()` — returns the current character and moves `pos` forward by one. Updates `line` and `column` counters.

#### Comment Handling
- `skip_comment()` — when a `#` is encountered, advances past all characters until a newline is reached.

#### Token Reading Methods

**`read_number()`** — Reads consecutive digit characters. If a `.` followed by a digit is found, reads as a float; otherwise, returns an integer token.

**`read_identifier()`** — Reads consecutive alphanumeric/underscore characters. Checks the result against `PYTHON_KEYWORDS`; if found, returns the keyword token type.

**`read_string(quote)`** — Reads characters between matching quote characters (`'` or `"`). Supports backslash escape sequences (`\\`, `\"`, etc.). Raises an error on unterminated strings.

#### Indentation Handling

**`handle_indentation()`** — Called at the start of each line. Counts leading spaces (tabs count as 4 spaces). Compares against the top of `indent_stack`:
- If **greater**, pushes the new level and emits an `INDENT` token.
- If **smaller**, pops levels and emits `DEDENT` tokens until the stack aligns.
- Blank lines and comment-only lines are skipped.

This mechanism converts Python's whitespace-based scoping into explicit tokens that the parser can process as if they were braces.

#### Main Tokenization Loop (`tokenize()`)

Iterates over the source character by character using a `while` loop:
1. At the start of each line, calls `handle_indentation()`.
2. Skips in-line whitespace (spaces and tabs that are not at line start).
3. On `\n`, emits a `NEWLINE` token and sets `at_line_start = True`.
4. On `#`, skips the comment.
5. On digits, calls `read_number()`.
6. On letters/underscores, calls `read_identifier()`.
7. On `"` or `'`, calls `read_string()`.
8. Checks for two-character operators (`==`, `!=`, `<=`, `>=`, `+=`, `-=`) first.
9. Falls through to single-character operators and delimiters.
10. At end-of-input, emits remaining `DEDENT` tokens and an `EOF` token.

#### Convenience Function
```python
def tokenize_python(source: str) -> List[Token]:
```
Creates a `PythonLexer` and returns its tokenized output — used by `python_parser.py`.

---

### 4.3 `c_lexer.py` — C Lexical Analyzer

**Purpose:** Converts a C source string into a list of `Token` objects.

**Class: `CLexer`**

The C lexer is structurally similar to the Python lexer but simpler in some ways (no indentation tracking) and more complex in others (two kinds of comments, additional operators).

#### Key Differences from PythonLexer

| Feature                | PythonLexer                     | CLexer                              |
|------------------------|---------------------------------|--------------------------------------|
| Block structure        | Indentation (`INDENT`/`DEDENT`) | Braces (`LBRACE`/`RBRACE`)          |
| Comments               | `#` to end-of-line              | `//` single-line, `/* */` multi-line |
| Increment/Decrement    | Not supported                   | `++` and `--` tokens                |
| Newline handling        | `NEWLINE` tokens emitted        | Whitespace — skipped entirely        |

#### Comment Handling
- `skip_single_comment()` — skips `//` to end of line.
- `skip_multi_comment()` — skips `/* ... */`, raising an error if the closing `*/` is not found.

#### Tokenization Loop
Similar to the Python lexer but:
- All whitespace (including newlines) is skipped uniformly.
- No indentation tracking is needed.
- `++` and `--` are recognized as two-character operators.

---

### 4.4 `ast_nodes.py` — Abstract Syntax Tree Nodes

**Purpose:** Defines the data structures that represent the parsed program as a tree. This is the **intermediate representation (IR)** shared between both parsers and both code generators.

#### Base Class: `ASTNode`
All AST nodes inherit from `ASTNode`, which provides:
- `line: int` — the source line number (for error reporting)
- `accept(visitor)` — implements the **Visitor Pattern** by dynamically dispatching to `visitor.visit_<ClassName>`

#### Program Structure Nodes

**`Program`** — The root of the AST. Contains:
- `functions: List[FunctionDecl]` — all function definitions
- `main_body: List[Statement]` — top-level statements (Python script body or C `main()`)

**`FunctionDecl`** — A function definition. Contains:
- `name: str` — function name
- `params: List[Parameter]` — parameter list
- `return_type: Optional[str]` — `None` for Python, `"void"` / `"int"` for C
- `body: List[Statement]` — function body statements

**`Parameter`** — A single parameter. Contains:
- `name: str` — parameter name
- `param_type: Optional[str]` — type annotation (C only)
- `is_array: bool` — whether this is an array parameter (C's `int arr[]`)

#### Statement Nodes

**`ForLoop`** — Normalized for-loop representation:
- `init_var` — loop variable name (e.g., `"i"`)
- `start` — start value expression
- `end` — end value expression (exclusive, as in Python's `range()`)
- `step` — step value (optional)
- `body` — loop body

This normalization is important: Python's `for i in range(a, b)` and C's `for (i = a; i < b; i++)` both produce the same AST structure.

**`WhileLoop`** — `condition` + `body`

**`IfStatement`** — `condition` + `then_body` + optional `else_body`

**`Assignment`** — `target` (expression) + `value` (expression)

**`Swap`** — A Python-specific node for tuple swaps `a, b = b, a`. Contains `left1`, `left2`, `right1`, `right2`. This dedicated node makes it easy for the C generator to emit the three-line temp-variable pattern.

**`VarDecl`** — C-style variable declaration (e.g., `int i, j, temp;`). Contains `var_type`, `names`, and optional `initial_value`.

**`Return`**, **`Break`**, **`Continue`** — control flow statements.

**`ExpressionStmt`** — wraps an expression used as a statement (e.g., a function call like `print(x)`).

#### Expression Nodes

**`BinaryOp`** — `left`, `operator` (string like `"+"`, `"<"`, `"and"`), `right`

**`UnaryOp`** — `operator`, `operand`, `prefix` (True for `++i`, False for `i++`)

**`ArrayAccess`** — `array` (expression) + `index` (expression), representing `arr[i]`

**`FunctionCall`** — `name` (string) + `arguments` (list of expressions)

**`Identifier`** — a variable or function name

**`Number`** — an integer or float literal

**`String`** — a string literal

#### Visitor Infrastructure

**`ASTVisitor`** — base class with a `visit(node)` method that calls `node.accept(self)`, and a `generic_visit` fallback.

**`ASTPrinter`** — a concrete visitor that pretty-prints the AST to stdout. Useful for debugging. It implements `visit_Program`, `visit_FunctionDecl`, `visit_ForLoop`, `visit_IfStatement`, `visit_Assignment`, `visit_Swap`, `visit_Return`, `visit_BinaryOp`, `visit_ArrayAccess`, `visit_FunctionCall`, `visit_Identifier`, `visit_Number`, `visit_Break`, and `visit_Continue`.

---

### 4.5 `python_parser.py` — Python Parser

**Purpose:** Takes the list of tokens from `PythonLexer` and builds a `Program` AST using recursive descent parsing.

**Class: `PythonParser`**

#### Token Navigation
- `current()` — returns the token at `self.pos`
- `peek(offset)` — looks ahead
- `advance()` — returns the current token and moves forward
- `match(*types)` — checks if the current token matches any of the given types
- `expect(type, message)` — asserts the current token is of the given type, advances, or raises a `SyntaxError`
- `skip_newlines()` — consumes any `NEWLINE` tokens

#### Top-Level Parsing (`parse()`)
The entry point. Loops until `EOF`:
1. If the current token is `DEF`, calls `parse_function()` and adds the result to `program.functions`.
2. If the current token is `IF` (for `if __name__ == "__main__":` blocks), consumes the condition and parses the indented body as `program.main_body`.
3. Otherwise, parses a statement and adds it to `program.main_body`.

#### Function Parsing (`parse_function()`)
Expects `DEF <name> ( <params> ) : NEWLINE INDENT`, then calls `parse_block()` for the body.

#### Parameter Parsing (`parse_parameters()`)
Reads comma-separated identifiers. In Python mode, no type annotations are expected.

#### Block Parsing (`parse_block()`)
Reads statements until a `DEDENT` or `EOF` token is encountered. This works because the lexer emitted matching `INDENT` / `DEDENT` tokens for each block.

#### Statement Parsing (`parse_statement()`)
Dispatches based on the current token:
- `FOR` → `parse_for()`
- `WHILE` → `parse_while()`
- `IF` → `parse_if()`
- `RETURN` → `parse_return()`
- `BREAK` / `CONTINUE` → returns the corresponding AST node
- Otherwise → `parse_assignment_or_expr()`

#### For Loop Parsing (`parse_for()`)
Expects `for <var> in range(...)`:
- Single argument `range(n)` → start=0, end=n
- Two arguments `range(a, b)` → start=a, end=b
- Three arguments `range(a, b, step)` → start=a, end=b, step=step

#### Assignment / Swap Detection (`parse_assignment_or_expr()`)
After parsing the left-hand expression:
- If a `COMMA` follows, it's a **tuple swap**: reads `left1, left2 = right1, right2` and creates a `Swap` node.
- If `=` follows, it's a regular `Assignment`.
- Otherwise, it's an `ExpressionStmt` (e.g., a bare function call).

#### Expression Parsing
Uses the **operator precedence** chain described in [Section 3.5](#35-operator-precedence-parsing):

```
parse_expression → parse_logic_or → parse_logic_and → parse_comparison
→ parse_additive → parse_multiplicative → parse_unary → parse_postfix → parse_primary
```

**`parse_postfix()`** — handles array access (`[...]`) and function calls (`(...)`) after a primary expression. For function calls, it checks that the callee is an `Identifier` to create a `FunctionCall` node.

**`parse_primary()`** — handles:
- `NUMBER` → `Number` node
- `STRING` → `String` node
- `IDENTIFIER` / `LEN` / `RANGE` → `Identifier` node
- `LPAREN ... RPAREN` → parenthesized sub-expression
- `TRUE` → `Number(1)`, `FALSE` → `Number(0)`

#### Convenience Function
```python
def parse_python(source: str) -> Program:
```
Tokenizes and parses in one call.

---

### 4.6 `c_parser.py` — C Parser

**Purpose:** Takes the list of tokens from `CLexer` and builds a `Program` AST.

**Class: `CParser`**

Structurally parallel to `PythonParser` but adapted for C syntax.

#### Top-Level Parsing (`parse()`)
Loops until `EOF`. Expects every top-level construct to be a function definition starting with a type keyword (`void`, `int`, `float`, `char`).

#### Function Parsing (`parse_function()`)
Reads `<return_type> <name> ( <params> ) { <body> }`.

#### Parameter Parsing (`parse_parameter()`)
Reads `int name` or `int name[]` — always expects `int` as the type (a limitation). Sets `is_array = True` if brackets follow the name.

#### Block Parsing (`parse_block()`)
Reads statements until `RBRACE` (closing brace).

#### Statement Parsing (`parse_statement()`)
Dispatches based on the current token:
- `FOR` → `parse_for()`
- `WHILE` → `parse_while()`
- `IF` → `parse_if()`
- `RETURN` → `parse_return()`
- `BREAK` / `CONTINUE` → returns the node, consuming the trailing semicolon
- `INT` / `FLOAT` / `CHAR` → `parse_var_decl()` (variable declaration)
- Otherwise → `parse_expr_statement()`

#### For Loop Parsing (`parse_for()`)
Parses `for ( <var> = <start> ; <condition> ; <update> )`:
- Reads the init variable and its start value.
- Reads the condition; extracts the right-hand side of a comparison as the `end` value.
- Reads (and discards) the update expression.
- This creates the same normalized `ForLoop` structure as the Python parser.

#### Variable Declaration Parsing (`parse_var_decl()`)
Reads `int i, j, temp;` — produces a `VarDecl` node with a list of names. Optionally reads an initial value after `=`.

#### Expression Statement (`parse_expr_statement()`)
Parses an expression. If followed by `=`, it's an `Assignment`. Otherwise, it's wrapped in `ExpressionStmt`. Expects a trailing `;`.

#### Expression Parsing
Uses the same precedence chain as the Python parser, but also handles:
- C's `++` and `--` operators (both prefix in `parse_unary` and postfix in `parse_postfix`)
- No `and`/`or` keywords (C uses `&&`/`||`, but these are not currently parsed)

---

### 4.7 `python_to_c.py` — Python-to-C Code Generator

**Purpose:** Walks the AST produced by the Python parser and emits equivalent C source code.

**Class: `PythonToCGenerator` (extends `ASTVisitor`)**

#### Code Emission Helpers
- `indent()` — returns the current indentation string (4 spaces per level)
- `emit(code)` — appends raw text to the output buffer
- `emit_line(code)` — appends an indented line with newline

#### `generate(program)` — Entry Point
1. Emits `#include <stdio.h>`.
2. Visits each function declaration.
3. If there is a `main_body`, wraps it in `int main() { ... return 0; }`.

#### `visit_FunctionDecl(node)`
1. Calls `collect_variables()` to find all local variables.
2. Converts the parameter list: if a parameter is named `arr`, emits `int arr[], int n` (automatically adding the array size parameter).
3. Emits local variable declarations (e.g., `int i, j, temp;`).
4. Generates the function body.

#### `collect_variables(statements, excluded_vars)`
Recursively scans statements to find all variables that need `int` declarations:
- `Assignment` to an `Identifier` → adds the variable name
- `ForLoop` → adds the loop variable, recurses into body
- `Swap` → adds `"temp"`
- Recurses into `WhileLoop`, `IfStatement` bodies
- `excluded_vars` prevents re-declaring function parameters and `n`

#### `visit_ForLoop(node)`
Emits `for (<var> = <start>; <var> < <end>; <var>++) {`.

#### `visit_WhileLoop(node)`
Emits `while (<condition>) {`.

#### `visit_IfStatement(node)`
Emits `if (<condition>) { ... }` with optional `else { ... }`.

#### `visit_Assignment(node)`
Emits `<target> = <value>;`. Special case: if the value is a `len()` call, the assignment is **skipped** because in the C version, `n` is passed as a parameter.

#### `visit_Swap(node)`
Converts the Python tuple swap into three C statements:
```c
temp = arr[j];
arr[j] = arr[j + 1];
arr[j + 1] = temp;
```

#### `generate_expr(node)` — Expression Code Generation
Recursively converts expression AST nodes to C source strings:
- `Number` → its string value
- `String` → double-quoted string
- `Identifier` → name (with `len` → `n` special case)
- `BinaryOp` → `(left op right)` with `and`→`&&`, `or`→`||`
- `UnaryOp` → prefix or postfix form
- `ArrayAccess` → `array[index]`
- `FunctionCall`:
  - `len(...)` → `n`
  - `print(...)` → `printf(...)` with format string generation
  - Other → `name(args)`

---

### 4.8 `c_to_python.py` — C-to-Python Code Generator

**Purpose:** Walks the AST produced by the C parser and emits equivalent Python source code.

**Class: `CToPythonGenerator` (extends `ASTVisitor`)**

#### `generate(program)` — Entry Point
Visits each function declaration and returns the joined output.

#### `visit_FunctionDecl(node)`
Two cases:
1. **`main` function** — emits `if __name__ == "__main__":` and the body (skipping `return 0` and variable declarations).
2. **Other functions** — emits `def name(params):`. Removes the `n` parameter from the signature and inserts `n = len(arr)` at the top of the body. Skips `VarDecl` statements (Python doesn't need them). If no explicit `return` is found, auto-adds `return arr`.

#### `visit_ForLoop(node)`
Emits `for <var> in range(<end>):` if start is 0, or `for <var> in range(<start>, <end>):` otherwise.

#### `visit_IfStatement(node)`
Emits `if <condition>:`. Before emitting the body, checks whether the then-body is a **temp-variable swap pattern** using `is_temp_swap()`.

#### Swap Detection (`is_temp_swap`, `emit_temp_swap_as_python_swap`)
`is_temp_swap(statements)` returns `True` if:
1. There are exactly 3 statements.
2. All three are `Assignment`s.
3. The first assigns to a variable named `temp`.

If detected, `emit_temp_swap_as_python_swap` emits the Pythonic `a, b = b, a` form instead of three separate assignments.

#### `generate_expr(node)` — Expression Code Generation
- `UnaryOp` with `++` → `expr + 1`, with `--` → `expr - 1`
- `FunctionCall` named `printf` → `print(...)` with format string stripping
- Other nodes are straightforward mappings

---

### 4.9 `transpiler.py` — CLI Entry Point

**Purpose:** Provides a command-line interface for running the transpiler.

#### Language Detection (`detect_language`)
Checks the file extension:
- `.py` → `"python"`
- `.c` / `.h` → `"c"`
- Otherwise → `"unknown"`

#### Transpilation Dispatch (`transpile`)
Routes to the appropriate conversion function:
- `("python", "c")` → `python_to_c(source)`
- `("c", "python")` → `c_to_python(source)`

#### CLI Argument Parsing (`main`)
Uses `argparse` to accept:
- `input` — input file path (positional argument)
- `--to` — target language (`python`, `py`, or `c`) (required)
- `--output` / `-o` — output file path (optional; defaults to stdout)
- `--verbose` / `-v` — enable verbose output

**Workflow:**
1. Detect source language from file extension.
2. Validate that source ≠ target.
3. Read the input file.
4. Call `transpile()`.
5. Write output to file or stdout.
6. Handle errors gracefully with informative messages.

---

## 5. Example Files

The `examples/` directory contains sample input files for testing:

| File                    | Description                                                  |
|-------------------------|--------------------------------------------------------------|
| `bubble_sort.py`        | Python Bubble Sort — nested for loops with tuple swap        |
| `bubble_sort.c`         | C Bubble Sort — nested for loops with temp-variable swap     |
| `selection_sort.py`     | Python Selection Sort — tracking min index, tuple swap       |
| `selection_sort.c`      | C Selection Sort — tracking min index, temp-variable swap    |
| `insertion_sort.py`     | Python Insertion Sort — uses a while loop inside a for loop  |
| `fibonacci.py`          | Fibonacci sequence — script-level code with while loop       |
| `hello.py`              | Hello World — `print()` and `if __name__ == "__main__":`     |
| `loops.py`              | Loop control — demonstrates `break` and `continue`           |

---

## 6. End-to-End Walkthrough

To illustrate how the transpiler works, here is a step-by-step trace of converting `bubble_sort.py` to C.

### Step 1: Input Python Code

```python
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
```

### Step 2: Lexical Analysis (`PythonLexer`)

The lexer produces a token stream (abbreviated):

```
DEF "def"  →  IDENT "bubble_sort"  →  LPAREN  →  IDENT "arr"  →  RPAREN  →  COLON  →  NEWLINE
INDENT(4)
IDENT "n"  →  ASSIGN  →  LEN "len"  →  LPAREN  →  IDENT "arr"  →  RPAREN  →  NEWLINE
FOR "for"  →  IDENT "i"  →  IN  →  RANGE  →  LPAREN  →  IDENT "n"  →  RPAREN  →  COLON  →  NEWLINE
INDENT(8)
FOR "for"  →  IDENT "j"  →  IN  →  RANGE  →  LPAREN  →  NUMBER 0  →  COMMA  →  IDENT "n" ... →  NEWLINE
INDENT(12)
IF "if"  →  IDENT "arr"  →  LBRACKET  →  IDENT "j"  →  RBRACKET  →  GT  → ... →  COLON  →  NEWLINE
INDENT(16)
IDENT "arr" → LBRACKET → IDENT "j" → RBRACKET → COMMA → ... (tuple swap) → NEWLINE
DEDENT  →  DEDENT  →  DEDENT
RETURN  →  IDENT "arr"  →  NEWLINE
DEDENT  →  EOF
```

### Step 3: Parsing (`PythonParser`)

The parser builds this AST:

```
Program
  └── FunctionDecl(name="bubble_sort")
        ├── Parameter(name="arr")
        └── body:
              ├── Assignment(target=Identifier("n"), value=FunctionCall("len", [Identifier("arr")]))
              ├── ForLoop(var="i", start=0, end=Identifier("n"))
              │     └── ForLoop(var="j", start=0, end=BinaryOp(n - i - 1))
              │           └── IfStatement(condition=BinaryOp(arr[j] > arr[j+1]))
              │                 └── Swap(arr[j], arr[j+1], arr[j+1], arr[j])
              └── Return(value=Identifier("arr"))
```

### Step 4: Code Generation (`PythonToCGenerator`)

The generator walks the AST:

1. **`visit_FunctionDecl`**: Sees `arr` parameter → emits `int arr[], int n`. Calls `collect_variables()` → finds `{i, j, temp}`. Emits `int i, j, temp;`.
2. **`visit_Assignment`** for `n = len(arr)`: Detects `len()` call → **skips** (n is now a parameter).
3. **`visit_ForLoop`** for `i`: Emits `for (i = 0; i < n; i++)`.
4. **`visit_ForLoop`** for `j`: Emits `for (j = 0; j < ((n - i) - 1); j++)`.
5. **`visit_IfStatement`**: Emits `if ((arr[j] > arr[(j + 1)]))`.
6. **`visit_Swap`**: Emits three lines: `temp = arr[j]; arr[j] = arr[(j + 1)]; arr[(j + 1)] = temp;`.
7. **`visit_Return`**: Skipped for void function (or emits `return;` depending on context).

### Step 5: Output C Code

```c
#include <stdio.h>

void bubble_sort(int arr[], int n) {
    int i, j, temp;
    for (i = 0; i < n; i++) {
        for (j = 0; j < ((n - i) - 1); j++) {
            if ((arr[j] > arr[(j + 1)])) {
                temp = arr[j];
                arr[j] = arr[(j + 1)];
                arr[(j + 1)] = temp;
            }
        }
    }
}
```

---

## 7. Limitations

### 7.1 Language Coverage

| Limitation                              | Details                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| **Sorting algorithms only**             | Designed for simple iterative sorting; general programs may fail      |
| **No recursion support**                | Merge sort, quick sort, and other recursive algorithms are not handled|
| **No class/object support**             | Python classes and C structs are not recognized                       |
| **No import/include support**           | `import math`, `#include <stdlib.h>` etc. are not parsed             |
| **No list comprehensions**              | `[x*2 for x in arr]` is not supported                               |
| **No lambda functions**                 | `lambda x: x + 1` is not handled                                    |
| **No exception handling**               | `try/except` and `throw` are not recognized                          |
| **No generators**                       | `yield` is not supported                                             |

### 7.2 Type System

| Limitation                              | Details                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| **All variables assumed `int`**         | No support for `float`, `double`, `char`, strings as variables       |
| **No type inference**                   | The C generator always declares variables as `int`                   |
| **Array type hardcoded**                | Arrays are always `int arr[]`                                        |
| **C parser only accepts `int` params**  | Function parameters must be `int` or `int[]`                         |

### 7.3 Syntax & Parsing

| Limitation                              | Details                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| **No multi-line strings**               | Triple-quoted strings (`"""..."""`) are not supported                 |
| **No f-strings**                        | Python f-strings are not parsed                                      |
| **No `elif` chains**                    | The token exists but the parser has limited `elif` handling           |
| **No `for-else` / `while-else`**        | Python's else clause on loops is not recognized                      |
| **No `switch`/`case`**                  | C's switch statement is not parsed                                   |
| **No ternary operator**                 | Neither Python's `x if cond else y` nor C's `cond ? x : y`          |
| **No `do-while`**                       | C's `do { } while();` is not supported                               |
| **No pointer arithmetic**              | C pointers are not handled                                           |
| **No `#define` / preprocessor**         | C preprocessor directives are ignored                                |

### 7.4 Code Generation

| Limitation                              | Details                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| **`printf` format limited**             | Only `%d` integer format is generated; no `%f`, `%s`, `%c`          |
| **No dynamic memory**                  | `malloc`/`free` are not generated                                    |
| **`return arr` in void function**       | The Python `return arr` is emitted as C `return arr;` in a void function, which may cause compiler warnings |
| **Parenthesization in expressions**     | Generated C code may have redundant parentheses                      |

### 7.5 Semantic Analysis

| Limitation                              | Details                                                              |
|-----------------------------------------|----------------------------------------------------------------------|
| **No symbol table**                     | No tracking of variable scopes or types across the program           |
| **No type checking**                    | No verification that operations are valid for their operand types    |
| **No dead code detection**              | Unreachable code is not flagged                                      |
| **No optimization passes**             | No constant folding, dead code elimination, or other optimizations   |

---

## 8. Potential Future Improvements

1. **Type inference** — Analyze Python code to determine variable types and generate appropriate C types (`float`, `char*`, etc.).
2. **Symbol table** — Build a proper symbol table during parsing to track variable scopes, types, and usage.
3. **Support for more algorithms** — Add recursive function support for merge sort, quick sort, binary search, etc.
4. **Additional languages** — Extend to Java, JavaScript, or other languages.
5. **Error recovery** — Instead of stopping at the first error, collect multiple errors and report them together.
6. **Semantic analysis pass** — Add a separate pass between parsing and code generation for type checking and validation.
7. **Optimization passes** — Add constant folding, dead code elimination, and expression simplification.
8. **Comment preservation** — Carry comments through the AST so they appear in the generated output.
9. **Comprehensive `printf`/`print` mapping** — Detect string/float arguments and use appropriate format specifiers.
10. **Unit test suite** — Add automated tests for each component (lexer, parser, generator) with expected input/output pairs.
