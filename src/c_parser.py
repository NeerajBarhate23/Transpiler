"""
C Parser for the Sorting Code Transpiler
Parses C tokens into AST
"""

from typing import List, Optional
from tokens import Token, TokenType
from c_lexer import tokenize_c
from ast_nodes import (
    Program, FunctionDecl, Parameter, ForLoop, WhileLoop, IfStatement,
    Assignment, Swap, Return, ExpressionStmt, VarDecl, Break, Continue,
    BinaryOp, UnaryOp, ArrayAccess, FunctionCall, Identifier, Number, String,
    Statement, Expression, ASTPrinter
)


class CParser:
    """Parser for C source code"""
    
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
    
    def error(self, message: str):
        token = self.current()
        raise SyntaxError(f"Parse error at line {token.line}: {message} (got {token.type.name})")
    
    def current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]
    
    def peek(self, offset: int = 0) -> Token:
        pos = self.pos + offset
        if pos < len(self.tokens):
            return self.tokens[pos]
        return self.tokens[-1]
    
    def advance(self) -> Token:
        token = self.current()
        self.pos += 1
        return token
    
    def match(self, *types: TokenType) -> bool:
        return self.current().type in types
    
    def expect(self, token_type: TokenType, message: str = "") -> Token:
        if self.current().type != token_type:
            self.error(message or f"Expected {token_type.name}")
        return self.advance()
    
    def parse(self) -> Program:
        """Parse program"""
        program = Program()
        
        while not self.match(TokenType.EOF):
            if self.match(TokenType.VOID, TokenType.INT, TokenType.FLOAT, TokenType.CHAR):
                program.functions.append(self.parse_function())
            else:
                self.error("Expected function definition")
        
        return program
    
    def parse_function(self) -> FunctionDecl:
        """Parse function definition"""
        return_type = self.advance().value  # void, int, etc.
        
        name_token = self.expect(TokenType.IDENTIFIER, "Expected function name")
        func = FunctionDecl(name=name_token.value, return_type=return_type, line=name_token.line)
        
        self.expect(TokenType.LPAREN)
        
        if not self.match(TokenType.RPAREN):
            func.params = self.parse_parameters()
        
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.LBRACE)
        
        func.body = self.parse_block()
        
        return func
    
    def parse_parameters(self) -> List[Parameter]:
        """Parse function parameters"""
        params = []
        
        param = self.parse_parameter()
        params.append(param)
        
        while self.match(TokenType.COMMA):
            self.advance()
            params.append(self.parse_parameter())
        
        return params
    
    def parse_parameter(self) -> Parameter:
        """Parse single parameter"""
        param_type = self.expect(TokenType.INT, "Expected parameter type").value
        name = self.expect(TokenType.IDENTIFIER, "Expected parameter name")
        
        is_array = False
        if self.match(TokenType.LBRACKET):
            self.advance()
            self.expect(TokenType.RBRACKET)
            is_array = True
            param_type += "[]"
        
        return Parameter(name=name.value, param_type=param_type, is_array=is_array, line=name.line)
    
    def parse_block(self) -> List[Statement]:
        """Parse block of statements (between braces)"""
        statements = []
        
        while not self.match(TokenType.RBRACE, TokenType.EOF):
            statements.append(self.parse_statement())
        
        if self.match(TokenType.RBRACE):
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
            self.expect(TokenType.SEMICOLON)
            return Break(line=token.line)
        elif self.match(TokenType.CONTINUE):
            token = self.advance()
            self.expect(TokenType.SEMICOLON)
            return Continue(line=token.line)
        elif self.match(TokenType.INT, TokenType.FLOAT, TokenType.CHAR):
            return self.parse_var_decl()
        else:
            return self.parse_expr_statement()
    
    def parse_for(self) -> ForLoop:
        """Parse C for loop: for(init; cond; update)"""
        token = self.expect(TokenType.FOR)
        loop = ForLoop(line=token.line)
        
        self.expect(TokenType.LPAREN)
        
        # Parse init: i = 0
        var = self.expect(TokenType.IDENTIFIER)
        loop.init_var = var.value
        self.expect(TokenType.ASSIGN)
        loop.start = self.parse_expression()
        self.expect(TokenType.SEMICOLON)
        
        # Parse condition: i < n or i < n - 1, etc.
        cond_expr = self.parse_expression()
        
        # Extract end from condition (assumes format: var < end or var <= end)
        if isinstance(cond_expr, BinaryOp):
            loop.end = cond_expr.right
        
        self.expect(TokenType.SEMICOLON)
        
        # Parse update: i++ or i = i + 1
        self.parse_expression()  # Skip update
        
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.LBRACE)
        
        loop.body = self.parse_block()
        
        return loop
    
    def parse_while(self) -> WhileLoop:
        """Parse while loop"""
        token = self.expect(TokenType.WHILE)
        loop = WhileLoop(line=token.line)
        
        self.expect(TokenType.LPAREN)
        loop.condition = self.parse_expression()
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.LBRACE)
        
        loop.body = self.parse_block()
        
        return loop
    
    def parse_if(self) -> IfStatement:
        """Parse if statement"""
        token = self.expect(TokenType.IF)
        stmt = IfStatement(line=token.line)
        
        self.expect(TokenType.LPAREN)
        stmt.condition = self.parse_expression()
        self.expect(TokenType.RPAREN)
        self.expect(TokenType.LBRACE)
        
        stmt.then_body = self.parse_block()
        
        if self.match(TokenType.ELSE):
            self.advance()
            self.expect(TokenType.LBRACE)
            stmt.else_body = self.parse_block()
        
        return stmt
    
    def parse_return(self) -> Return:
        """Parse return statement"""
        token = self.expect(TokenType.RETURN)
        stmt = Return(line=token.line)
        
        if not self.match(TokenType.SEMICOLON):
            stmt.value = self.parse_expression()
        
        self.expect(TokenType.SEMICOLON)
        return stmt
    
    def parse_var_decl(self) -> VarDecl:
        """Parse variable declaration"""
        var_type = self.advance().value
        decl = VarDecl(var_type=var_type, line=self.current().line)
        
        name = self.expect(TokenType.IDENTIFIER)
        decl.names.append(name.value)
        
        while self.match(TokenType.COMMA):
            self.advance()
            name = self.expect(TokenType.IDENTIFIER)
            decl.names.append(name.value)
        
        if self.match(TokenType.ASSIGN):
            self.advance()
            decl.initial_value = self.parse_expression()
        
        self.expect(TokenType.SEMICOLON)
        return decl
    
    def parse_expr_statement(self) -> Statement:
        """Parse expression statement (assignment or function call)"""
        expr = self.parse_expression()
        
        if self.match(TokenType.ASSIGN):
            self.advance()
            value = self.parse_expression()
            self.expect(TokenType.SEMICOLON)
            return Assignment(target=expr, value=value, line=expr.line)
        
        self.expect(TokenType.SEMICOLON)
        return ExpressionStmt(expression=expr, line=expr.line)
    
    def parse_expression(self) -> Expression:
        return self.parse_comparison()
    
    def parse_comparison(self) -> Expression:
        left = self.parse_additive()
        
        while self.match(TokenType.LT, TokenType.GT, TokenType.LTE, TokenType.GTE,
                        TokenType.EQ, TokenType.NEQ):
            op = self.advance()
            right = self.parse_additive()
            left = BinaryOp(left=left, operator=op.value, right=right, line=op.line)
        
        return left
    
    def parse_additive(self) -> Expression:
        left = self.parse_multiplicative()
        
        while self.match(TokenType.PLUS, TokenType.MINUS):
            op = self.advance()
            right = self.parse_multiplicative()
            left = BinaryOp(left=left, operator=op.value, right=right, line=op.line)
        
        return left
    
    def parse_multiplicative(self) -> Expression:
        left = self.parse_unary()
        
        while self.match(TokenType.MULTIPLY, TokenType.DIVIDE, TokenType.MODULO):
            op = self.advance()
            right = self.parse_unary()
            left = BinaryOp(left=left, operator=op.value, right=right, line=op.line)
        
        return left
    
    def parse_unary(self) -> Expression:
        if self.match(TokenType.MINUS, TokenType.INCREMENT, TokenType.DECREMENT):
            op = self.advance()
            return UnaryOp(operator=op.value, operand=self.parse_unary(), prefix=True, line=op.line)
        
        return self.parse_postfix()
    
    def parse_postfix(self) -> Expression:
        expr = self.parse_primary()
        
        while True:
            if self.match(TokenType.LBRACKET):
                self.advance()
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET)
                expr = ArrayAccess(array=expr, index=index, line=expr.line)
            elif self.match(TokenType.INCREMENT):
                self.advance()
                expr = UnaryOp(operator="++", operand=expr, prefix=False, line=expr.line)
            elif self.match(TokenType.DECREMENT):
                self.advance()
                expr = UnaryOp(operator="--", operand=expr, prefix=False, line=expr.line)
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
                break
        
        return expr
    
    def parse_primary(self) -> Expression:
        if self.match(TokenType.NUMBER):
            token = self.advance()
            return Number(value=token.value, line=token.line)
        
        if self.match(TokenType.STRING):
            token = self.advance()
            return String(value=token.value, line=token.line)
        
        if self.match(TokenType.IDENTIFIER):
            token = self.advance()
            return Identifier(name=token.value, line=token.line)
        
        if self.match(TokenType.LPAREN):
            self.advance()
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN)
            return expr
        
        self.error("Expected expression")


def parse_c(source: str) -> Program:
    """Convenience function to parse C source"""
    tokens = tokenize_c(source)
    parser = CParser(tokens)
    return parser.parse()


if __name__ == "__main__":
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
    print("C PARSER TEST")
    print("=" * 60)
    print("Input code:")
    print(test_code)
    print("-" * 60)
    print("AST:")
    
    try:
        ast = parse_c(test_code)
        printer = ASTPrinter()
        printer.visit(ast)
        print("-" * 60)
        print("Parsing successful!")
    except SyntaxError as e:
        print(f"Error: {e}")
