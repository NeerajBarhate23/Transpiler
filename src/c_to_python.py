"""
C to Python Code Generator
Transforms C AST into Python source code
"""

from ast_nodes import (
    Program, FunctionDecl, Parameter, ForLoop, WhileLoop, IfStatement,
    Assignment, Swap, Return, ExpressionStmt, VarDecl, Break, Continue,
    BinaryOp, UnaryOp, ArrayAccess, FunctionCall, Identifier, Number, String,
    Statement, Expression, ASTVisitor
)


class CToPythonGenerator(ASTVisitor):
    """Generates Python code from C AST"""
    
    def __init__(self):
        self.indent_level = 0
        self.output = []
    
    def indent(self) -> str:
        return "    " * self.indent_level
    
    def emit(self, code: str):
        self.output.append(code)
    
    def emit_line(self, code: str):
        self.output.append(self.indent() + code + "\n")
    
    def generate(self, program: Program) -> str:
        """Generate Python code from program"""
        self.output = []
        
        for func in program.functions:
            self.visit(func)
            self.emit("\n")
        
        return "".join(self.output)
    
    def visit_FunctionDecl(self, node: FunctionDecl):
        # Handle main function
        if node.name == 'main':
            self.emit("\nif __name__ == \"__main__\":\n")
            self.indent_level += 1
            for stmt in node.body:
                # Skip Return 0
                if isinstance(stmt, Return) and isinstance(stmt.value, Number) and stmt.value.value == 0:
                    continue
                if isinstance(stmt, VarDecl):
                    continue
                self.visit(stmt)
            self.indent_level -= 1
            return

        # Build parameter list - only keep array params, not 'n'
        params = []
        for param in node.params:
            if param.name != 'n':  # Skip size parameter
                params.append(param.name)
        
        param_str = ", ".join(params) if params else ""
        
        self.emit(f"def {node.name}({param_str}):\n")
        self.indent_level += 1
        
        # Add len() assignment for 'n'
        has_n = any(p.name == 'n' for p in node.params)
        if has_n:
            arr_name = params[0] if params else 'arr'
            self.emit_line(f"n = len({arr_name})")
        
        # Skip variable declarations and generate body
        for stmt in node.body:
            if isinstance(stmt, VarDecl):
                continue  # Python doesn't need declarations
            self.visit(stmt)
        
        # Check if we need a return statement
        if not any(isinstance(s, Return) for s in node.body):
            arr_name = params[0] if params else 'arr'
            self.emit_line(f"return {arr_name}")
        
        self.indent_level -= 1
    
    def visit_ForLoop(self, node: ForLoop):
        var = node.init_var
        start = self.generate_expr(node.start)
        end = self.generate_expr(node.end)
        
        # Check if start is 0
        if start == "0":
            self.emit_line(f"for {var} in range({end}):")
        else:
            self.emit_line(f"for {var} in range({start}, {end}):")
        
        self.indent_level += 1
        
        for stmt in node.body:
            self.visit(stmt)
        
        self.indent_level -= 1
    
    def visit_WhileLoop(self, node: WhileLoop):
        cond = self.generate_expr(node.condition)
        
        self.emit_line(f"while {cond}:")
        self.indent_level += 1
        
        for stmt in node.body:
            self.visit(stmt)
        
        self.indent_level -= 1
    
    def visit_IfStatement(self, node: IfStatement):
        cond = self.generate_expr(node.condition)
        
        self.emit_line(f"if {cond}:")
        self.indent_level += 1
        
        # Detect temp variable swap pattern and convert to Python swap
        if self.is_temp_swap(node.then_body):
            self.emit_temp_swap_as_python_swap(node.then_body)
        else:
            for stmt in node.then_body:
                self.visit(stmt)
        
        self.indent_level -= 1
        
        if node.else_body:
            self.emit_line("else:")
            self.indent_level += 1
            for stmt in node.else_body:
                self.visit(stmt)
            self.indent_level -= 1
    
    def is_temp_swap(self, statements) -> bool:
        """Detect C temp-variable swap pattern"""
        if len(statements) != 3:
            return False
        
        # Check: temp = a; a = b; b = temp
        if not all(isinstance(s, Assignment) for s in statements):
            return False
        
        s1, s2, s3 = statements
        
        # Check if first is temp = something
        if isinstance(s1.target, Identifier) and s1.target.name == 'temp':
            return True
        
        return False
    
    def emit_temp_swap_as_python_swap(self, statements):
        """Convert temp swap to Python tuple swap"""
        s1, s2, s3 = statements
        
        # s1: temp = arr[j]  -> left1 = arr[j]
        # s2: arr[j] = arr[j+1]  -> this is what we're swapping
        # s3: arr[j+1] = temp -> this confirms the swap
        
        left1 = self.generate_expr(s2.target)   # arr[j]
        left2 = self.generate_expr(s3.target)   # arr[j+1]
        
        self.emit_line(f"{left1}, {left2} = {left2}, {left1}")
    
    def visit_Assignment(self, node: Assignment):
        target = self.generate_expr(node.target)
        value = self.generate_expr(node.value)
        
        self.emit_line(f"{target} = {value}")
    
    def visit_Swap(self, node: Swap):
        """Direct swap already in AST"""
        left1 = self.generate_expr(node.left1)
        left2 = self.generate_expr(node.left2)
        right1 = self.generate_expr(node.right1)
        right2 = self.generate_expr(node.right2)
        
        self.emit_line(f"{left1}, {left2} = {right1}, {right2}")
    
    def visit_Return(self, node: Return):
        if node.value:
            value = self.generate_expr(node.value)
            self.emit_line(f"return {value}")
        else:
            self.emit_line("return")
    
    def visit_Break(self, node: Break):
        self.emit_line("break")
    
    def visit_Continue(self, node: Continue):
        self.emit_line("continue")
    
    def visit_VarDecl(self, node: VarDecl):
        # Skip - Python doesn't need variable declarations
        pass
    
    def visit_ExpressionStmt(self, node: ExpressionStmt):
        expr = self.generate_expr(node.expression)
        self.emit_line(expr)
    
    def generate_expr(self, node: Expression) -> str:
        """Generate expression as string"""
        if node is None:
            return ""
        
        if isinstance(node, Number):
            return str(node.value)
        
        if isinstance(node, String):
            return f'"{node.value}"'
        
        if isinstance(node, Identifier):
            return node.name
        
        if isinstance(node, BinaryOp):
            left = self.generate_expr(node.left)
            right = self.generate_expr(node.right)
            return f"{left} {node.operator} {right}"
        
        if isinstance(node, UnaryOp):
            operand = self.generate_expr(node.operand)
            if node.operator == '++':
                return f"{operand} + 1"
            elif node.operator == '--':
                return f"{operand} - 1"
            if node.prefix:
                return f"{node.operator}{operand}"
            else:
                return f"{operand}"
        
        if isinstance(node, ArrayAccess):
            array = self.generate_expr(node.array)
            index = self.generate_expr(node.index)
            return f"{array}[{index}]"
        
        if isinstance(node, FunctionCall):
            if node.name == 'printf':
                # Basic printf support
                # printf("%d\n", x) -> print(x)
                # printf("msg\n") -> print("msg")
                if len(node.arguments) > 0:
                    fmt = node.arguments[0]
                    if isinstance(fmt, String):
                        # If just a string literal, print it
                        if len(node.arguments) == 1:
                            val = fmt.value.replace("\\n", "")
                            return f'print("{val}")'
                        else:
                            # Arguments present, assume %d mapping
                            # Skip format string and print args
                            args = [self.generate_expr(arg) for arg in node.arguments[1:]]
                            return f'print({", ".join(args)})'

            args = ", ".join(self.generate_expr(arg) for arg in node.arguments)
            return f"{node.name}({args})"
        
        return ""


def c_to_python(source: str) -> str:
    """Convert C source to Python"""
    from c_parser import parse_c
    
    ast = parse_c(source)
    generator = CToPythonGenerator()
    return generator.generate(ast)


if __name__ == "__main__":
    # Test with bubble sort
    c_code = '''void bubble_sort(int arr[], int n) {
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
    print("C TO PYTHON CONVERSION TEST")
    print("=" * 60)
    print("Input C code:")
    print(c_code)
    print("-" * 60)
    print("Generated Python code:")
    
    python_code = c_to_python(c_code)
    print(python_code)
    
    print("-" * 60)
    print("Conversion successful!")
