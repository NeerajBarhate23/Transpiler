"""
Sorting Code Transpiler - Main Entry Point
Converts sorting algorithms between Python and C

Usage:
    python transpiler.py input_file.py --to c
    python transpiler.py input_file.c --to python
    python transpiler.py input_file.py --to c --output output.c
"""

import argparse
import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.dirname(__file__))

from python_to_c import python_to_c
from c_to_python import c_to_python


def detect_language(filename: str) -> str:
    """Detect source language from file extension"""
    ext = os.path.splitext(filename)[1].lower()
    if ext == '.py':
        return 'python'
    elif ext in ['.c', '.h']:
        return 'c'
    else:
        return 'unknown'


def transpile(source: str, source_lang: str, target_lang: str) -> str:
    """Transpile source code from one language to another"""
    if source_lang == 'python' and target_lang == 'c':
        return python_to_c(source)
    elif source_lang == 'c' and target_lang == 'python':
        return c_to_python(source)
    else:
        raise ValueError(f"Unsupported conversion: {source_lang} -> {target_lang}")


def main():
    parser = argparse.ArgumentParser(
        description='Sorting Code Transpiler - Convert sorting algorithms between Python and C',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python transpiler.py bubble_sort.py --to c
  python transpiler.py bubble_sort.c --to python
  python transpiler.py selection_sort.py --to c --output selection_sort.c
        '''
    )
    
    parser.add_argument('input', help='Input source file (.py or .c)')
    parser.add_argument('--to', required=True, choices=['python', 'c', 'py'],
                        help='Target language (python/py or c)')
    parser.add_argument('--output', '-o', help='Output file (default: stdout)')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Show verbose output')
    
    args = parser.parse_args()
    
    # Normalize target language
    target_lang = 'python' if args.to == 'py' else args.to
    
    # Detect source language
    source_lang = detect_language(args.input)
    if source_lang == 'unknown':
        print(f"Error: Cannot detect language for file: {args.input}", file=sys.stderr)
        print("Supported extensions: .py, .c", file=sys.stderr)
        sys.exit(1)
    
    # Check if conversion is valid
    if source_lang == target_lang:
        print(f"Error: Source and target languages are the same ({source_lang})", file=sys.stderr)
        sys.exit(1)
    
    # Read input file
    try:
        with open(args.input, 'r', encoding='utf-8') as f:
            source_code = f.read()
    except FileNotFoundError:
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    except IOError as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        sys.exit(1)
    
    if args.verbose:
        print(f"Converting {source_lang} -> {target_lang}", file=sys.stderr)
        print(f"Input: {args.input}", file=sys.stderr)
    
    # Perform transpilation
    try:
        output_code = transpile(source_code, source_lang, target_lang)
    except SyntaxError as e:
        print(f"Syntax error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error during transpilation: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Write output
    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output_code)
            if args.verbose:
                print(f"Output written to: {args.output}", file=sys.stderr)
        except IOError as e:
            print(f"Error writing file: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output_code)
    
    if args.verbose:
        print("Transpilation successful!", file=sys.stderr)


if __name__ == "__main__":
    main()
