# Sorting Code Transpiler

A source-to-source compiler (transpiler) that converts sorting algorithms between **Python** and **C**.

## Features

- ✅ **Python → C**: Convert Python sorting code to C
- ✅ **C → Python**: Convert C sorting code to Python
- ✅ Handles Python tuple swap → C temp variable swap
- ✅ Handles C temp swap → Python tuple swap
- ✅ Converts `len(arr)` ↔ `n` parameter

## Supported Sorting Algorithms

- Bubble Sort
- Selection Sort
- Insertion Sort (partial - while loops)

## Project Structure

```
project/
├── src/
│   ├── tokens.py         # Token definitions
│   ├── python_lexer.py   # Python lexical analyzer
│   ├── c_lexer.py        # C lexical analyzer
│   ├── ast_nodes.py      # AST node classes
│   ├── python_parser.py  # Python parser
│   ├── c_parser.py       # C parser
│   ├── python_to_c.py    # Python → C generator
│   ├── c_to_python.py    # C → Python generator
│   └── transpiler.py     # Main CLI entry point
├── examples/
│   ├── bubble_sort.py
│   ├── selection_sort.py
│   └── insertion_sort.py
└── README.md
```

## Usage

### Convert Python to C

```bash
cd src
python transpiler.py ../examples/bubble_sort.py --to c
```

### Convert C to Python

```bash
python transpiler.py input.c --to python
```

### Save to file

```bash
python transpiler.py bubble_sort.py --to c --output bubble_sort.c
```

## Example Conversion

### Python Input
```python
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
```

### C Output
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

## Architecture

```
Source Code → Lexer → Tokens → Parser → AST → Code Generator → Target Code
```

1. **Lexer**: Tokenizes source code into tokens
2. **Parser**: Builds Abstract Syntax Tree from tokens
3. **Code Generator**: Transforms AST to target language

## Compiler Design Concepts Used

- Lexical Analysis (Tokenization)
- Syntax Analysis (Parsing)
- Abstract Syntax Trees (AST)
- Recursive Descent Parsing
- Visitor Pattern for AST traversal
- Source-to-source compilation

## Limitations

- Only supports simple sorting algorithms
- No multi-line string/docstring support
- No recursion support (merge sort, quick sort)
- Limited type inference
