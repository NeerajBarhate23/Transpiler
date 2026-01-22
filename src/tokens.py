"""
Token definitions for the Python ↔ C Sorting Code Transpiler
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Any


class TokenType(Enum):
    """All token types supported by the transpiler"""
    
    # Literals
    NUMBER = auto()
    IDENTIFIER = auto()
    STRING = auto()
    
    # Python Keywords
    DEF = auto()
    FOR = auto()
    IN = auto()
    RANGE = auto()
    IF = auto()
    ELSE = auto()
    ELIF = auto()
    WHILE = auto()
    RETURN = auto()
    TRUE = auto()
    FALSE = auto()
    AND = auto()
    OR = auto()
    NOT = auto()
    LEN = auto()
    
    # C Keywords
    VOID = auto()
    INT = auto()
    FLOAT = auto()
    CHAR = auto()
    
    # Operators
    PLUS = auto()          # +
    MINUS = auto()         # -
    MULTIPLY = auto()      # *
    DIVIDE = auto()        # /
    MODULO = auto()        # %
    ASSIGN = auto()        # =
    EQ = auto()            # ==
    NEQ = auto()           # !=
    LT = auto()            # <
    GT = auto()            # >
    LTE = auto()           # <=
    GTE = auto()           # >=
    PLUSEQ = auto()        # +=
    MINUSEQ = auto()       # -=
    INCREMENT = auto()     # ++
    DECREMENT = auto()     # --
    
    # Delimiters
    LPAREN = auto()        # (
    RPAREN = auto()        # )
    LBRACKET = auto()      # [
    RBRACKET = auto()      # ]
    LBRACE = auto()        # {
    RBRACE = auto()        # }
    COMMA = auto()         # ,
    COLON = auto()         # :
    SEMICOLON = auto()     # ;
    
    # Control Flow
    BREAK = auto()
    CONTINUE = auto()
    
    # Python-specific
    INDENT = auto()
    DEDENT = auto()
    NEWLINE = auto()
    
    # Special
    EOF = auto()


@dataclass
class Token:
    """Represents a single token"""
    type: TokenType
    value: Any
    line: int
    column: int
    
    def __repr__(self):
        return f"Token({self.type.name}, {repr(self.value)}, ln:{self.line})"


# Keyword mappings
PYTHON_KEYWORDS = {
    'def': TokenType.DEF,
    'for': TokenType.FOR,
    'in': TokenType.IN,
    'range': TokenType.RANGE,
    'if': TokenType.IF,
    'else': TokenType.ELSE,
    'elif': TokenType.ELIF,
    'while': TokenType.WHILE,
    'return': TokenType.RETURN,
    'True': TokenType.TRUE,
    'False': TokenType.FALSE,
    'and': TokenType.AND,
    'or': TokenType.OR,
    'not': TokenType.NOT,
    'len': TokenType.LEN,
    'break': TokenType.BREAK,
    'continue': TokenType.CONTINUE,
}

C_KEYWORDS = {
    'void': TokenType.VOID,
    'int': TokenType.INT,
    'float': TokenType.FLOAT,
    'char': TokenType.CHAR,
    'for': TokenType.FOR,
    'if': TokenType.IF,
    'else': TokenType.ELSE,
    'while': TokenType.WHILE,
    'return': TokenType.RETURN,
    'break': TokenType.BREAK,
    'continue': TokenType.CONTINUE,
}


if __name__ == "__main__":
    # Quick test
    t = Token(TokenType.DEF, "def", 1, 0)
    print(f"Token created: {t}")
    print(f"Python keywords: {list(PYTHON_KEYWORDS.keys())}")
    print(f"C keywords: {list(C_KEYWORDS.keys())}")
