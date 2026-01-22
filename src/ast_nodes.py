"""
AST Node definitions for the Sorting Code Transpiler
Defines the Abstract Syntax Tree structure
"""

from dataclasses import dataclass, field
from typing import List, Optional, Any, Union


@dataclass
class ASTNode:
    """Base class for all AST nodes"""
    line: int = 0
    
    def accept(self, visitor):
        """Visitor pattern for tree traversal"""
        method_name = f'visit_{self.__class__.__name__}'
        method = getattr(visitor, method_name, visitor.generic_visit)
        return method(self)


@dataclass
class Program(ASTNode):
    """Root node - contains list of function declarations"""
    functions: List['FunctionDecl'] = field(default_factory=list)
    main_body: List['Statement'] = field(default_factory=list)


@dataclass
class FunctionDecl(ASTNode):
    """Function declaration"""
    name: str = ""
    params: List['Parameter'] = field(default_factory=list)
    return_type: Optional[str] = None  # None for Python, 'void'/'int' for C
    body: List['Statement'] = field(default_factory=list)


@dataclass
class Parameter(ASTNode):
    """Function parameter"""
    name: str = ""
    param_type: Optional[str] = None  # None for Python, 'int'/'int[]' for C
    is_array: bool = False


# Statements
@dataclass
class Statement(ASTNode):
    """Base class for statements"""
    pass


@dataclass
class ForLoop(Statement):
    """For loop statement"""
    init_var: str = ""           # Loop variable name (i, j)
    start: 'Expression' = None   # Start value
    end: 'Expression' = None     # End value (exclusive in Python)
    step: 'Expression' = None    # Step value (default 1)
    body: List[Statement] = field(default_factory=list)


@dataclass
class WhileLoop(Statement):
    """While loop statement"""
    condition: 'Expression' = None
    body: List[Statement] = field(default_factory=list)


@dataclass
class IfStatement(Statement):
    """If statement with optional else"""
    condition: 'Expression' = None
    then_body: List[Statement] = field(default_factory=list)
    else_body: List[Statement] = field(default_factory=list)


@dataclass
class Assignment(Statement):
    """Assignment statement"""
    target: 'Expression' = None
    value: 'Expression' = None


@dataclass
class Swap(Statement):
    """Python-style tuple swap: a, b = b, a"""
    left1: 'Expression' = None   # First left target (a)
    left2: 'Expression' = None   # Second left target (b)
    right1: 'Expression' = None  # First right value (b)
    right2: 'Expression' = None  # Second right value (a)


@dataclass
class Break(Statement):
    """Break statement"""
    pass


@dataclass
class Continue(Statement):
    """Continue statement"""
    pass


@dataclass
class VarDecl(Statement):
    """Variable declaration (C-style)"""
    var_type: str = ""
    names: List[str] = field(default_factory=list)
    initial_value: Optional['Expression'] = None


@dataclass
class Return(Statement):
    """Return statement"""
    value: Optional['Expression'] = None


@dataclass
class ExpressionStmt(Statement):
    """Expression used as statement"""
    expression: 'Expression' = None


# Expressions
@dataclass
class Expression(ASTNode):
    """Base class for expressions"""
    pass


@dataclass
class BinaryOp(Expression):
    """Binary operation: left op right"""
    left: Expression = None
    operator: str = ""
    right: Expression = None


@dataclass
class UnaryOp(Expression):
    """Unary operation: op expr or expr op"""
    operator: str = ""
    operand: Expression = None
    prefix: bool = True  # True for ++i, False for i++


@dataclass
class ArrayAccess(Expression):
    """Array access: arr[index]"""
    array: Expression = None
    index: Expression = None


@dataclass
class FunctionCall(Expression):
    """Function call: func(args)"""
    name: str = ""
    arguments: List[Expression] = field(default_factory=list)


@dataclass
class Identifier(Expression):
    """Variable or function name"""
    name: str = ""


@dataclass
class Number(Expression):
    """Numeric literal"""
    value: Union[int, float] = 0


@dataclass
class String(Expression):
    """String literal"""
    value: str = ""


# AST Visitor base class
class ASTVisitor:
    """Base visitor class for AST traversal"""
    
    def visit(self, node: ASTNode):
        return node.accept(self)
    
    def generic_visit(self, node: ASTNode):
        """Default visitor - traverse children"""
        pass


# Pretty printer for debugging
class ASTPrinter(ASTVisitor):
    """Pretty prints the AST"""
    
    def __init__(self):
        self.indent = 0
    
    def print_node(self, node_name: str, **attrs):
        indent_str = "  " * self.indent
        attr_str = ", ".join(f"{k}={repr(v)}" for k, v in attrs.items() if v is not None)
        print(f"{indent_str}{node_name}({attr_str})")
    
    def visit_Program(self, node: Program):
        self.print_node("Program")
        self.indent += 1
        for func in node.functions:
            self.visit(func)
        self.indent -= 1
    
    def visit_FunctionDecl(self, node: FunctionDecl):
        self.print_node("FunctionDecl", name=node.name, return_type=node.return_type)
        self.indent += 1
        for param in node.params:
            self.visit(param)
        for stmt in node.body:
            self.visit(stmt)
        self.indent -= 1
    
    def visit_Parameter(self, node: Parameter):
        self.print_node("Parameter", name=node.name, type=node.param_type, is_array=node.is_array)
    
    def visit_ForLoop(self, node: ForLoop):
        self.print_node("ForLoop", var=node.init_var)
        self.indent += 1
        print("  " * self.indent + "start:")
        self.indent += 1
        if node.start:
            self.visit(node.start)
        self.indent -= 1
        print("  " * self.indent + "end:")
        self.indent += 1
        if node.end:
            self.visit(node.end)
        self.indent -= 1
        print("  " * self.indent + "body:")
        self.indent += 1
        for stmt in node.body:
            self.visit(stmt)
        self.indent -= 1
        self.indent -= 1
    
    def visit_IfStatement(self, node: IfStatement):
        self.print_node("IfStatement")
        self.indent += 1
        print("  " * self.indent + "condition:")
        self.indent += 1
        if node.condition:
            self.visit(node.condition)
        self.indent -= 1
        print("  " * self.indent + "then:")
        self.indent += 1
        for stmt in node.then_body:
            self.visit(stmt)
        self.indent -= 1
        self.indent -= 1
    
    def visit_Break(self, node: Break):
        self.print_node("Break")
    
    def visit_Continue(self, node: Continue):
        self.print_node("Continue")

    def visit_Assignment(self, node: Assignment):
        self.print_node("Assignment")
        self.indent += 1
        print("  " * self.indent + "target:")
        self.indent += 1
        self.visit(node.target)
        self.indent -= 1
        print("  " * self.indent + "value:")
        self.indent += 1
        self.visit(node.value)
        self.indent -= 1
        self.indent -= 1
    
    def visit_Swap(self, node: Swap):
        self.print_node("Swap")
        self.indent += 1
        print("  " * self.indent + "swapping:")
        self.indent += 1
        self.visit(node.left1)
        self.visit(node.left2)
        self.indent -= 1
        self.indent -= 1
    
    def visit_Return(self, node: Return):
        self.print_node("Return")
        if node.value:
            self.indent += 1
            self.visit(node.value)
            self.indent -= 1
    
    def visit_BinaryOp(self, node: BinaryOp):
        self.print_node("BinaryOp", op=node.operator)
        self.indent += 1
        self.visit(node.left)
        self.visit(node.right)
        self.indent -= 1
    
    def visit_ArrayAccess(self, node: ArrayAccess):
        self.print_node("ArrayAccess")
        self.indent += 1
        self.visit(node.array)
        self.visit(node.index)
        self.indent -= 1
    
    def visit_FunctionCall(self, node: FunctionCall):
        self.print_node("FunctionCall", name=node.name)
        self.indent += 1
        for arg in node.arguments:
            self.visit(arg)
        self.indent -= 1
    
    def visit_Identifier(self, node: Identifier):
        self.print_node("Identifier", name=node.name)
    
    def visit_Number(self, node: Number):
        self.print_node("Number", value=node.value)


if __name__ == "__main__":
    # Quick test - create sample AST
    print("=" * 60)
    print("AST NODE TEST")
    print("=" * 60)
    
    # Create a simple bubble_sort AST manually
    program = Program(functions=[
        FunctionDecl(
            name="bubble_sort",
            params=[Parameter(name="arr")],
            body=[
                Assignment(
                    target=Identifier(name="n"),
                    value=FunctionCall(name="len", arguments=[Identifier(name="arr")])
                ),
                ForLoop(
                    init_var="i",
                    start=Number(value=0),
                    end=Identifier(name="n"),
                    body=[
                        IfStatement(
                            condition=BinaryOp(
                                left=ArrayAccess(array=Identifier(name="arr"), index=Identifier(name="j")),
                                operator=">",
                                right=ArrayAccess(array=Identifier(name="arr"), 
                                                 index=BinaryOp(Identifier(name="j"), "+", Number(value=1)))
                            ),
                            then_body=[
                                Swap(
                                    left1=ArrayAccess(array=Identifier(name="arr"), index=Identifier(name="j")),
                                    left2=ArrayAccess(array=Identifier(name="arr"), 
                                                     index=BinaryOp(Identifier(name="j"), "+", Number(value=1))),
                                    right1=ArrayAccess(array=Identifier(name="arr"), 
                                                      index=BinaryOp(Identifier(name="j"), "+", Number(value=1))),
                                    right2=ArrayAccess(array=Identifier(name="arr"), index=Identifier(name="j"))
                                )
                            ]
                        )
                    ]
                )
            ]
        )
    ])
    
    printer = ASTPrinter()
    printer.visit(program)
    print("-" * 60)
    print("AST created successfully!")
