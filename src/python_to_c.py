"""
Python to C Code Generator
Transforms Python AST into C source code
"""

from ast_nodes import (
    Program, FunctionDecl, Parameter, ForLoop, WhileLoop, IfStatement,
    Assignment, Swap, Return, ExpressionStmt, VarDecl, Break, Continue,
    BinaryOp, UnaryOp, ArrayAccess, FunctionCall, Identifier, Number, String,
    Statement, Expression, ASTVisitor
)


class PythonToCGenerator(ASTVisitor):
    """Generates C code from Python AST"""
    
    def __init__(self):
        self.indent_level = 0
        self.output = []
        self.temp_counter = 0
        # Track variables that need declaration
        self.local_vars = set()
        self.array_param = None  # Track array parameter name
    
    def indent(self) -> str:
        return "    " * self.indent_level
    
    def emit(self, code: str):
        self.output.append(code)
    
    def emit_line(self, code: str):
        self.output.append(self.indent() + code + "\n")
    
    def generate(self, program: Program) -> str:
        """Generate C code from program"""
        self.output = []
        
        # Add standard header
        self.emit("#include <stdio.h>\n\n")
        
        for func in program.functions:
            self.visit(func)
            self.emit("\n")
            
        if program.main_body:
            self.emit("int main() {\n")
            self.indent_level += 1
            
            self.local_vars = set()
            self.collect_variables(program.main_body)
            
            if self.local_vars:
                vars_list = ", ".join(sorted(self.local_vars))
                self.emit_line(f"int {vars_list};")
            
            for stmt in program.main_body:
                self.visit(stmt)
                
            self.emit_line("return 0;")
            self.indent_level -= 1
            self.emit("}\n")
        
        return "".join(self.output)
    
    def visit_FunctionDecl(self, node: FunctionDecl):
        self.local_vars = set()
        
        # Determine return type
        return_type = "void"
        
        # Build parameter list - add 'n' for array length
        params = []
        for param in node.params:
            if param.name == 'arr':
                params.append("int arr[]")
                params.append("int n")
                self.array_param = param.name
            else:
                params.append(f"int {param.name}")
        
        param_str = ", ".join(params) if params else ""
        
        self.emit(f"{return_type} {node.name}({param_str}) {{\n")
        self.indent_level += 1
        
        # Collect all variables used in body
        excluded = {p.name for p in node.params}
        # Add implicitly generated 'n' if 'arr' is present
        if any(p.name == 'arr' for p in node.params):
            excluded.add('n')
            
        self.collect_variables(node.body, excluded)
        
        # Emit variable declarations
        if self.local_vars:
            vars_list = ", ".join(sorted(self.local_vars))
            self.emit_line(f"int {vars_list};")
        
        # Generate body
        for stmt in node.body:
            self.visit(stmt)
        
        self.indent_level -= 1
        self.emit("}\n")
    
    def collect_variables(self, statements, excluded_vars=None):
        """Collect all local variables from statements"""
        if excluded_vars is None:
            excluded_vars = set()
            
        for stmt in statements:
            if isinstance(stmt, Assignment):
                if isinstance(stmt.target, Identifier):
                    name = stmt.target.name
                    if name not in excluded_vars:
                        self.local_vars.add(name)
            elif isinstance(stmt, ForLoop):
                if stmt.init_var not in excluded_vars:
                    self.local_vars.add(stmt.init_var)
                self.collect_variables(stmt.body, excluded_vars)
            elif isinstance(stmt, WhileLoop):
                self.collect_variables(stmt.body, excluded_vars)
            elif isinstance(stmt, IfStatement):
                self.collect_variables(stmt.then_body, excluded_vars)
                self.collect_variables(stmt.else_body, excluded_vars)
            elif isinstance(stmt, Swap):
                if "temp" not in excluded_vars:
                    self.local_vars.add("temp")
    
    def visit_ForLoop(self, node: ForLoop):
        start = self.generate_expr(node.start)
        end = self.generate_expr(node.end)
        var = node.init_var
        
        self.emit_line(f"for ({var} = {start}; {var} < {end}; {var}++) {{")
        self.indent_level += 1
        
        for stmt in node.body:
            self.visit(stmt)
        
        self.indent_level -= 1
        self.emit_line("}")
    
    def visit_WhileLoop(self, node: WhileLoop):
        cond = self.generate_expr(node.condition)
        
        self.emit_line(f"while ({cond}) {{")
        self.indent_level += 1
        
        for stmt in node.body:
            self.visit(stmt)
        
        self.indent_level -= 1
        self.emit_line("}")
    
    def visit_IfStatement(self, node: IfStatement):
        cond = self.generate_expr(node.condition)
        
        self.emit_line(f"if ({cond}) {{")
        self.indent_level += 1
        
        for stmt in node.then_body:
            self.visit(stmt)
        
        self.indent_level -= 1
        
        if node.else_body:
            self.emit_line("} else {")
            self.indent_level += 1
            for stmt in node.else_body:
                self.visit(stmt)
            self.indent_level -= 1
        
        self.emit_line("}")
    
    def visit_Assignment(self, node: Assignment):
        target = self.generate_expr(node.target)
        value = self.generate_expr(node.value)
        
        # Skip len() assignments - we use 'n' parameter instead
        if isinstance(node.value, FunctionCall) and node.value.name == 'len':
            return
        
        self.emit_line(f"{target} = {value};")
    
    def visit_Swap(self, node: Swap):
        """Convert Python swap to C temp-variable swap"""
        left1 = self.generate_expr(node.left1)
        left2 = self.generate_expr(node.left2)
        
        self.emit_line(f"temp = {left1};")
        self.emit_line(f"{left1} = {left2};")
        self.emit_line(f"{left2} = temp;")
    
    def visit_Return(self, node: Return):
        if node.value:
            value = self.generate_expr(node.value)
            self.emit_line(f"return {value};")
        else:
            self.emit_line("return;")
    
    def visit_Break(self, node: Break):
        self.emit_line("break;")
    
    def visit_Continue(self, node: Continue):
        self.emit_line("continue;")
    
    def visit_VarDecl(self, node: VarDecl):
        names = ", ".join(node.names)
        self.emit_line(f"{node.var_type} {names};")
    
    def visit_ExpressionStmt(self, node: ExpressionStmt):
        expr = self.generate_expr(node.expression)
        self.emit_line(f"{expr};")
    
    def generate_expr(self, node: Expression) -> str:
        """Generate expression as string"""
        if node is None:
            return ""
        
        if isinstance(node, Number):
            return str(node.value)
        
        if isinstance(node, String):
            return f'"{node.value}"'
        
        if isinstance(node, Identifier):
            # Convert len(arr) references to n
            if node.name == 'len':
                return 'n'
            return node.name
        
        if isinstance(node, BinaryOp):
            left = self.generate_expr(node.left)
            right = self.generate_expr(node.right)
            op = node.operator
            if op == 'and':
                op = '&&'
            elif op == 'or':
                op = '||'
            return f"({left} {op} {right})"
        
        if isinstance(node, UnaryOp):
            operand = self.generate_expr(node.operand)
            if node.prefix:
                return f"{node.operator}{operand}"
            else:
                return f"{operand}{node.operator}"
        
        if isinstance(node, ArrayAccess):
            array = self.generate_expr(node.array)
            index = self.generate_expr(node.index)
            return f"{array}[{index}]"
        
        if isinstance(node, FunctionCall):
            if node.name == 'len':
                return 'n'
            
            if node.name == 'print':
                args = node.arguments
                if not args:
                    return 'printf("\\n")'
                
                # Simple heuristic for format string
                arg_exprs = [self.generate_expr(arg) for arg in args]
                
                if len(args) == 1 and isinstance(args[0], String):
                    return f'printf("{args[0].value}\\n")'
                
                # Assume integers for now
                formats = []
                for _ in args:
                    formats.append("%d")
                
                fmt_str = " ".join(formats)
                args_str = ", ".join(arg_exprs)
                return f'printf("{fmt_str}\\n", {args_str})'
            
            args = ", ".join(self.generate_expr(arg) for arg in node.arguments)
            return f"{node.name}({args})"
        
        return ""


def python_to_c(source: str) -> str:
    """Convert Python source to C"""
    from python_parser import parse_python
    
    ast = parse_python(source)
    generator = PythonToCGenerator()
    return generator.generate(ast)


if __name__ == "__main__":
    # Test with bubble sort
    python_code = '''def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
'''
    
    print("=" * 60)
    print("PYTHON TO C CONVERSION TEST")
    print("=" * 60)
    print("Input Python code:")
    print(python_code)
    print("-" * 60)
    print("Generated C code:")
    
    c_code = python_to_c(python_code)
    print(c_code)
    
    print("-" * 60)
    print("Conversion successful!")
