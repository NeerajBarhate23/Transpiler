"""
Python Parser for the Sorting Code Transpiler
Parses Python tokens into AST
"""

from typing import List, Optional
from tokens import Token, TokenType
from python_lexer import tokenize_python
from ast_nodes import (
    Program, FunctionDecl, Parameter, ForLoop, WhileLoop, IfStatement,
    Assignment, Swap, Return, ExpressionStmt, VarDecl, Break, Continue,
    BinaryOp, UnaryOp, ArrayAccess, FunctionCall, Identifier, Number, String,
    Statement, Expression, ASTPrinter
)


class PythonParser:
    """Parser for Python source code"""
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
    
    def error(self, message: str):
        token = self.current()
        raise SyntaxError(f"Parse error at line {token.line}: {message} (got {token.type.name})")
    
    def current(self) -> Token:
        """Get current token"""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]  # Return EOF
    
    def peek(self, offset: int = 0) -> Token:
        """Look ahead at token"""
        pos = self.pos + offset
        if pos < len(self.tokens):
            return self.tokens[pos]
        return self.tokens[-1]
    
    def advance(self) -> Token:
        """Move to next token and return current"""
        token = self.current()
        self.pos += 1
        return token
    
    def match(self, *types: TokenType) -> bool:
        """Check if current token matches any of the given types"""
        return self.current().type in types
    
    def expect(self, token_type: TokenType, message: str = "") -> Token:
        """Consume token of expected type or error"""
        if self.current().type != token_type:
            self.error(message or f"Expected {token_type.name}")
        return self.advance()
    
    def skip_newlines(self):
        """Skip any NEWLINE tokens"""
        while self.match(TokenType.NEWLINE):
            self.advance()
    
    def parse(self) -> Program:
        """Parse program"""
        program = Program()
        
        self.skip_newlines()
        
        while not self.match(TokenType.EOF):
            if self.match(TokenType.DEF):
                program.functions.append(self.parse_function())
            elif self.match(TokenType.IF):
                # Check for if __name__ == "__main__":
                # For simplicity, we just parse the body of the if statement
                # assuming it is the main block
                self.advance() # consume if
                
                # Consume condition (hack: assume it matches)
                while not self.match(TokenType.COLON):
                    self.advance()
                self.expect(TokenType.COLON)
                
                self.skip_newlines()
                self.expect(TokenType.INDENT)
                program.main_body.extend(self.parse_block())
            else:
                self.skip_newlines()
                if self.match(TokenType.EOF):
                    break
                # Treat other top-level statements as part of script body (main)
                stmt = self.parse_statement()
                program.main_body.append(stmt)
        
        return program
    
    def parse_function(self) -> FunctionDecl:
        """Parse function definition"""
        self.expect(TokenType.DEF)
        
        name_token = self.expect(TokenType.IDENTIFIER, "Expected function name")
        func = FunctionDecl(name=name_token.value, line=name_token.line)
        
        self.expect(TokenType.LPAREN)
        
        # Parse parameters
        if not self.match(TokenType.RPAREN):
            func.params = self.parse_parameters()
        
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        
        # Parse body
        func.body = self.parse_block()
        
        return func
    
    def parse_parameters(self) -> List[Parameter]:
        """Parse function parameters"""
        params = []
        
        name = self.expect(TokenType.IDENTIFIER)
        params.append(Parameter(name=name.value, line=name.line))
        
        while self.match(TokenType.COMMA):
            self.advance()
            name = self.expect(TokenType.IDENTIFIER)
            params.append(Parameter(name=name.value, line=name.line))
        
        return params
    
    def parse_block(self) -> List[Statement]:
        """Parse indented block of statements"""
        statements = []
        
        while not self.match(TokenType.DEDENT, TokenType.EOF):
            self.skip_newlines()
            if self.match(TokenType.DEDENT, TokenType.EOF):
                break
            statements.append(self.parse_statement())
            self.skip_newlines()
        
        if self.match(TokenType.DEDENT):
            self.advance()
        
        return statements
    
    def parse_statement(self) -> Statement:
        """Parse a single statement"""
        if self.match(TokenType.FOR):
            return self.parse_for()
        elif self.match(TokenType.WHILE):
            return self.parse_while()
        elif self.match(TokenType.IF):
            return self.parse_if()
        elif self.match(TokenType.RETURN):
            return self.parse_return()
        elif self.match(TokenType.BREAK):
            token = self.advance()
            return Break(line=token.line)
        elif self.match(TokenType.CONTINUE):
            token = self.advance()
            return Continue(line=token.line)
        else:
            return self.parse_assignment_or_expr()
    
    def parse_for(self) -> ForLoop:
        """Parse for loop: for i in range(...)"""
        token = self.expect(TokenType.FOR)
        loop = ForLoop(line=token.line)
        
        var = self.expect(TokenType.IDENTIFIER)
        loop.init_var = var.value
        
        self.expect(TokenType.IN)
        self.expect(TokenType.RANGE, "Expected 'range' in for loop")
        self.expect(TokenType.LPAREN)
        
        # Parse range arguments
        first_arg = self.parse_expression()
        
        if self.match(TokenType.COMMA):
            self.advance()
            second_arg = self.parse_expression()
            loop.start = first_arg
            loop.end = second_arg
            
            if self.match(TokenType.COMMA):
                self.advance()
                loop.step = self.parse_expression()
        else:
            loop.start = Number(value=0)
            loop.end = first_arg
        
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        
        loop.body = self.parse_block()
        
        return loop
    
    def parse_while(self) -> WhileLoop:
        """Parse while loop"""
        token = self.expect(TokenType.WHILE)
        loop = WhileLoop(line=token.line)
        
        loop.condition = self.parse_expression()
        
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        
        loop.body = self.parse_block()
        
        return loop
    
    def parse_if(self) -> IfStatement:
        """Parse if statement"""
        token = self.expect(TokenType.IF)
        stmt = IfStatement(line=token.line)
        
        stmt.condition = self.parse_expression()
        
        self.expect(TokenType.COLON)
        self.skip_newlines()
        self.expect(TokenType.INDENT)
        
        stmt.then_body = self.parse_block()
        
        # Handle else
        self.skip_newlines()
        if self.match(TokenType.ELSE):
            self.advance()
            self.expect(TokenType.COLON)
            self.skip_newlines()
            self.expect(TokenType.INDENT)
            stmt.else_body = self.parse_block()
        
        return stmt
    
    def parse_return(self) -> Return:
        """Parse return statement"""
        token = self.expect(TokenType.RETURN)
        stmt = Return(line=token.line)
        
        if not self.match(TokenType.NEWLINE, TokenType.DEDENT, TokenType.EOF):
            stmt.value = self.parse_expression()
        
        return stmt
    
    def parse_assignment_or_expr(self) -> Statement:
        """Parse assignment or expression statement"""
        expr = self.parse_expression()
        
        # Check for Python tuple swap: a, b = b, a
        if self.match(TokenType.COMMA):
            left1 = expr
            self.advance()
            left2 = self.parse_expression()
            
            self.expect(TokenType.ASSIGN)
            
            right1 = self.parse_expression()
            self.expect(TokenType.COMMA)
            right2 = self.parse_expression()
            
            return Swap(left1=left1, left2=left2, right1=right1, right2=right2, line=expr.line)
        
        # Regular assignment
        if self.match(TokenType.ASSIGN):
            self.advance()
            value = self.parse_expression()
            return Assignment(target=expr, value=value, line=expr.line)
        
        return ExpressionStmt(expression=expr, line=expr.line)
    
    def parse_expression(self) -> Expression:
        """Parse expression (entry point)"""
        return self.parse_logic_or()
    
    def parse_logic_or(self) -> Expression:
        """Parse 'or' operator"""
        left = self.parse_logic_and()
        
        while self.match(TokenType.OR):
            op = self.advance()
            right = self.parse_logic_and()
            left = BinaryOp(left=left, operator='or', right=right, line=op.line)
        
        return left
    
    def parse_logic_and(self) -> Expression:
        """Parse 'and' operator"""
        left = self.parse_comparison()
        
        while self.match(TokenType.AND):
            op = self.advance()
            right = self.parse_comparison()
            left = BinaryOp(left=left, operator='and', right=right, line=op.line)
        
        return left
    
    def parse_comparison(self) -> Expression:
        """Parse comparison operators"""
        left = self.parse_additive()
        
        while self.match(TokenType.LT, TokenType.GT, TokenType.LTE, TokenType.GTE, 
                        TokenType.EQ, TokenType.NEQ):
            op = self.advance()
            right = self.parse_additive()
            left = BinaryOp(left=left, operator=op.value, right=right, line=op.line)
        
        return left
    
    def parse_additive(self) -> Expression:
        """Parse + and - operators"""
        left = self.parse_multiplicative()
        
        while self.match(TokenType.PLUS, TokenType.MINUS):
            op = self.advance()
            right = self.parse_multiplicative()
            left = BinaryOp(left=left, operator=op.value, right=right, line=op.line)
        
        return left
    
    def parse_multiplicative(self) -> Expression:
        """Parse * / % operators"""
        left = self.parse_unary()
        
        while self.match(TokenType.MULTIPLY, TokenType.DIVIDE, TokenType.MODULO):
            op = self.advance()
            right = self.parse_unary()
            left = BinaryOp(left=left, operator=op.value, right=right, line=op.line)
        
        return left
    
    def parse_unary(self) -> Expression:
        """Parse unary operators"""
        if self.match(TokenType.MINUS, TokenType.NOT):
            op = self.advance()
            return UnaryOp(operator=op.value, operand=self.parse_unary(), line=op.line)
        
        return self.parse_postfix()
    
    def parse_postfix(self) -> Expression:
        """Parse postfix operations (array access, function calls)"""
        expr = self.parse_primary()
        
        while True:
            if self.match(TokenType.LBRACKET):
                self.advance()
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET)
                expr = ArrayAccess(array=expr, index=index, line=expr.line)
            elif self.match(TokenType.LPAREN):
                self.advance()
                args = []
                if not self.match(TokenType.RPAREN):
                    args.append(self.parse_expression())
                    while self.match(TokenType.COMMA):
                        self.advance()
                        args.append(self.parse_expression())
                self.expect(TokenType.RPAREN)
                
                if isinstance(expr, Identifier):
                    expr = FunctionCall(name=expr.name, arguments=args, line=expr.line)
                else:
                    self.error("Invalid function call")
            else:
                break
        
        return expr
    
    def parse_primary(self) -> Expression:
        """Parse primary expressions"""
        if self.match(TokenType.NUMBER):
            token = self.advance()
            return Number(value=token.value, line=token.line)
        
        if self.match(TokenType.STRING):
            token = self.advance()
            return String(value=token.value, line=token.line)
        
        if self.match(TokenType.IDENTIFIER, TokenType.LEN, TokenType.RANGE):
            token = self.advance()
            return Identifier(name=token.value, line=token.line)
        
        if self.match(TokenType.LPAREN):
            self.advance()
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return expr
        
        if self.match(TokenType.TRUE):
            self.advance()
            return Number(value=1)
        
        if self.match(TokenType.FALSE):
            self.advance()
            return Number(value=0)
        
        self.error("Expected expression")


def parse_python(source: str) -> Program:
    """Convenience function to parse Python source"""
    tokens = tokenize_python(source)
    parser = PythonParser(tokens)
    return parser.parse()


if __name__ == "__main__":
    # Test with bubble sort
    test_code = '''def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
'''
    
    print("=" * 60)
    print("PYTHON PARSER TEST")
    print("=" * 60)
    print("Input code:")
    print(test_code)
    print("-" * 60)
    print("AST:")
    
    try:
        ast = parse_python(test_code)
        printer = ASTPrinter()
        printer.visit(ast)
        print("-" * 60)
        print("Parsing successful!")
    except SyntaxError as e:
        print(f"Error: {e}")
