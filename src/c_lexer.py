"""
C Lexer for the Sorting Code Transpiler
Tokenizes C source code with brace-based scoping
"""

from typing import List
from tokens import Token, TokenType, C_KEYWORDS


class CLexer:
    """Lexical analyzer for C source code"""
    
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 0
        self.tokens: List[Token] = []
        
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
    
    def skip_whitespace(self):
        """Skip whitespace characters"""
        while self.peek() in ' \t\n\r':
            self.advance()
    
    def skip_single_comment(self):
        """Skip // comment"""
        while self.peek() and self.peek() != '\n':
            self.advance()
    
    def skip_multi_comment(self):
        """Skip /* */ comment"""
        self.advance()  # consume /
        self.advance()  # consume *
        while self.pos < len(self.source):
            if self.peek() == '*' and self.peek(1) == '/':
                self.advance()
                self.advance()
                return
            self.advance()
        self.error("Unterminated multi-line comment")
    
    def read_number(self) -> Token:
        """Read integer or float number"""
        start_col = self.column
        num_str = ''
        
        while self.peek().isdigit():
            num_str += self.advance()
        
        if self.peek() == '.' and self.peek(1).isdigit():
            num_str += self.advance()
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
        
        if ident in C_KEYWORDS:
            return Token(C_KEYWORDS[ident], ident, self.line, start_col)
        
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
        self.advance()
        
        return Token(TokenType.STRING, string, self.line, start_col)
    
    def tokenize(self) -> List[Token]:
        """Tokenize the entire C source code"""
        
        while self.pos < len(self.source):
            char = self.peek()
            
            # Whitespace
            if char in ' \t\n\r':
                self.advance()
                continue
            
            # Comments
            if char == '/' and self.peek(1) == '/':
                self.skip_single_comment()
                continue
            if char == '/' and self.peek(1) == '*':
                self.skip_multi_comment()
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
            if char == '"':
                self.tokens.append(self.read_string('"'))
                continue
            if char == '\'':
                self.tokens.append(self.read_string('\''))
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
            if two_char == '++':
                self.tokens.append(Token(TokenType.INCREMENT, '++', self.line, self.column))
                self.advance()
                self.advance()
                continue
            if two_char == '--':
                self.tokens.append(Token(TokenType.DECREMENT, '--', self.line, self.column))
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
        
        self.tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return self.tokens


def tokenize_c(source: str) -> List[Token]:
    """Convenience function to tokenize C source"""
    lexer = CLexer(source)
    return lexer.tokenize()


if __name__ == "__main__":
    # Test with sample C code
    test_code = '''void bubble_sort(int arr[], int n) {
    int i, j, temp;
    for (i = 0; i < n - 1; i++) {
        for (j = 0; j < n - i - 1; j++) {
            if (arr[j] > arr[j + 1]) {
                temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
}
'''
    
    print("=" * 60)
    print("C LEXER TEST")
    print("=" * 60)
    print("Input code:")
    print(test_code)
    print("-" * 60)
    print("Tokens:")
    
    tokens = tokenize_c(test_code)
    for token in tokens:
        print(f"  {token}")
    
    print("-" * 60)
    print(f"Total tokens: {len(tokens)}")
