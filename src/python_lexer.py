"""
Python Lexer for the Sorting Code Transpiler
Tokenizes Python source code with indentation handling
"""

import re
from typing import List
from tokens import Token, TokenType, PYTHON_KEYWORDS


class PythonLexer:
    """Lexical analyzer for Python source code"""
    
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 0
        self.tokens: List[Token] = []
        self.indent_stack = [0]  # Stack to track indentation levels
        
    def error(self, message: str):
        raise SyntaxError(f"Lexer error at line {self.line}, col {self.column}: {message}")
    
    def peek(self, offset: int = 0) -> str:
        """Look at character at current position + offset"""
        pos = self.pos + offset
        if pos < len(self.source):
            return self.source[pos]
        return ''
    
    def advance(self) -> str:
        """Move to next character and return current"""
        char = self.peek()
        self.pos += 1
        if char == '\n':
            self.line += 1
            self.column = 0
        else:
            self.column += 1
        return char
    
    def skip_comment(self):
        """Skip Python comment (# to end of line)"""
        while self.peek() and self.peek() != '\n':
            self.advance()
    
    def read_number(self) -> Token:
        """Read integer or float number"""
        start_col = self.column
        num_str = ''
        
        while self.peek().isdigit():
            num_str += self.advance()
        
        if self.peek() == '.' and self.peek(1).isdigit():
            num_str += self.advance()  # consume '.'
            while self.peek().isdigit():
                num_str += self.advance()
            return Token(TokenType.NUMBER, float(num_str), self.line, start_col)
        
        return Token(TokenType.NUMBER, int(num_str), self.line, start_col)
    
    def read_identifier(self) -> Token:
        """Read identifier or keyword"""
        start_col = self.column
        ident = ''
        
        while self.peek() and (self.peek().isalnum() or self.peek() == '_'):
            ident += self.advance()
        
        # Check if it's a keyword
        if ident in PYTHON_KEYWORDS:
            return Token(PYTHON_KEYWORDS[ident], ident, self.line, start_col)
        
        return Token(TokenType.IDENTIFIER, ident, self.line, start_col)
    
    def read_string(self, quote: str) -> Token:
        """Read string literal"""
        start_col = self.column
        self.advance()  # consume opening quote
        string = ''
        
        while self.peek() and self.peek() != quote:
            if self.peek() == '\\':
                self.advance()
                if self.peek():
                    string += self.advance()
            else:
                string += self.advance()
        
        if self.peek() != quote:
            self.error("Unterminated string")
        self.advance()  # consume closing quote
        
        return Token(TokenType.STRING, string, self.line, start_col)
    
    def handle_indentation(self):
        """Handle Python-style indentation at start of line"""
        indent = 0
        while self.peek() == ' ':
            self.advance()
            indent += 1
        while self.peek() == '\t':
            self.advance()
            indent += 4  # Treat tab as 4 spaces
        
        # Skip blank lines and comments
        if self.peek() == '\n' or self.peek() == '#':
            return
        
        current_indent = self.indent_stack[-1]
        
        if indent > current_indent:
            self.indent_stack.append(indent)
            self.tokens.append(Token(TokenType.INDENT, indent, self.line, 0))
        elif indent < current_indent:
            while self.indent_stack and self.indent_stack[-1] > indent:
                self.indent_stack.pop()
                self.tokens.append(Token(TokenType.DEDENT, indent, self.line, 0))
    
    def tokenize(self) -> List[Token]:
        """Tokenize the entire source code"""
        at_line_start = True
        
        while self.pos < len(self.source):
            char = self.peek()
            
            # Handle start of line (indentation)
            if at_line_start:
                self.handle_indentation()
                at_line_start = False
                continue
            
            # Whitespace (not newline)
            if char in ' \t':
                self.advance()
                continue
            
            # Newline
            if char == '\n':
                self.tokens.append(Token(TokenType.NEWLINE, '\\n', self.line, self.column))
                self.advance()
                at_line_start = True
                continue
            
            # Comment
            if char == '#':
                self.skip_comment()
                continue
            
            # Numbers
            if char.isdigit():
                self.tokens.append(self.read_number())
                continue
            
            # Identifiers and keywords
            if char.isalpha() or char == '_':
                self.tokens.append(self.read_identifier())
                continue
            
            # Strings
            if char in '"\'':
                self.tokens.append(self.read_string(char))
                continue
            
            # Two-character operators
            two_char = char + self.peek(1)
            if two_char == '==':
                self.tokens.append(Token(TokenType.EQ, '==', self.line, self.column))
                self.advance()
                self.advance()
                continue
            if two_char == '!=':
                self.tokens.append(Token(TokenType.NEQ, '!=', self.line, self.column))
                self.advance()
                self.advance()
                continue
            if two_char == '<=':
                self.tokens.append(Token(TokenType.LTE, '<=', self.line, self.column))
                self.advance()
                self.advance()
                continue
            if two_char == '>=':
                self.tokens.append(Token(TokenType.GTE, '>=', self.line, self.column))
                self.advance()
                self.advance()
                continue
            if two_char == '+=':
                self.tokens.append(Token(TokenType.PLUSEQ, '+=', self.line, self.column))
                self.advance()
                self.advance()
                continue
            if two_char == '-=':
                self.tokens.append(Token(TokenType.MINUSEQ, '-=', self.line, self.column))
                self.advance()
                self.advance()
                continue
            
            # Single-character operators and delimiters
            single_char_tokens = {
                '+': TokenType.PLUS,
                '-': TokenType.MINUS,
                '*': TokenType.MULTIPLY,
                '/': TokenType.DIVIDE,
                '%': TokenType.MODULO,
                '=': TokenType.ASSIGN,
                '<': TokenType.LT,
                '>': TokenType.GT,
                '(': TokenType.LPAREN,
                ')': TokenType.RPAREN,
                '[': TokenType.LBRACKET,
                ']': TokenType.RBRACKET,
                '{': TokenType.LBRACE,
                '}': TokenType.RBRACE,
                ',': TokenType.COMMA,
                ':': TokenType.COLON,
                ';': TokenType.SEMICOLON,
            }
            
            if char in single_char_tokens:
                self.tokens.append(Token(single_char_tokens[char], char, self.line, self.column))
                self.advance()
                continue
            
            self.error(f"Unexpected character: {char}")
        
        # Add remaining DEDENTs at end of file
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.DEDENT, 0, self.line, 0))
        
        self.tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return self.tokens


def tokenize_python(source: str) -> List[Token]:
    """Convenience function to tokenize Python source"""
    lexer = PythonLexer(source)
    return lexer.tokenize()


if __name__ == "__main__":
    # Test with sample Python code
    test_code = '''def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
'''
    
    print("=" * 60)
    print("PYTHON LEXER TEST")
    print("=" * 60)
    print("Input code:")
    print(test_code)
    print("-" * 60)
    print("Tokens:")
    
    tokens = tokenize_python(test_code)
    for token in tokens:
        print(f"  {token}")
    
    print("-" * 60)
    print(f"Total tokens: {len(tokens)}")
