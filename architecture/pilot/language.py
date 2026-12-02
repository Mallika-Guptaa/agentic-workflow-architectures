"""Fail-closed Python subset. No eval/exec/imports, attributes, IO, or arbitrary functions."""
import ast
import copy
from .contracts import REGISTRY, BOOL, matches
from . import science

class Rejected(ValueError): pass

class Program:
    def __init__(self, source, spec, registry=None, functions=None):
        self.registry = registry or REGISTRY
        self.functions = functions or {}
        self.aliases={name:next((base for base in ('to_kelvin','kw_to_mw') if contract==REGISTRY[base]),name) for name,contract in self.registry.items()}
        self.spec = spec
        if not isinstance(source,str) or len(source)>16000: raise Rejected('source size')
        try: self.tree = ast.parse(source)
        except (SyntaxError, RecursionError): raise Rejected('invalid syntax') from None
        self.errors=[]; self.calls=[]; self.loops=0; self.budget=0
        env={'data':spec['input']}
        self._block(self.tree.body,env,False)
        if 'result' not in env: self.errors.append('missing result')
        elif env['result'] != spec['output']: self.errors.append('result schema mismatch')
        if sorted(set(self.calls)) != sorted(spec['required_calls']): self.errors.append('structural node set mismatch')
        if bool(self.loops) != (spec['structure']=='cyclic'): self.errors.append('structure/loop mismatch')
        if self.loops>1: raise Rejected('only one loop permitted')
        self.graph=self._graph()
        if spec['structure']=='linear' and any(len(x['depends_on'])>1 for x in self.graph):
            self.errors.append('linear graph has merge')
        if spec['structure']=='dag' and not any(len(x['depends_on'])>1 for x in self.graph):
            self.errors.append('DAG requires merge')

    def _tick(self):
        self.budget+=1
        if self.budget>500: raise Rejected('AST budget')

    def _expr(self,n,env):
        self._tick()
        if isinstance(n,ast.Name):
            if n.id not in env: raise Rejected('undefined variable: '+n.id)
            return env[n.id]
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in self.registry:
            name=n.func.id; args,out=self.registry[name]; self.calls.append(self.aliases[name])
            if n.args or any(k.arg is None for k in n.keywords): raise Rejected('named arguments required')
            names=[k.arg for k in n.keywords]
            if len(names)!=len(set(names)) or set(names)!=set(args):
                self.errors.append(name+': argument mapping mismatch')
            for k in n.keywords:
                got=self._expr(k.value,env)
                if k.arg in args:
                    for key in ('type','shape','unit','semantic'):
                        if got[key]!=args[k.arg][key]: self.errors.append(f'{name}.{k.arg}: {key} mismatch')
            return copy.deepcopy(out)
        if isinstance(n,ast.Constant) and type(n.value) in (str,int,float,bool):
            return dict(type='string' if isinstance(n.value,str) else 'number',shape=[],unit='unknown',semantic='unknown')
        if isinstance(n,ast.List) and len(n.elts)<=16:
            items=[self._expr(x,env) for x in n.elts]
            return dict(type='number',shape=[len(items)]+(items[0]['shape'] if items else []),unit='unknown',semantic='unknown')
        raise Rejected('unsupported expression: '+type(n).__name__)

    def _block(self,body,env,in_loop):
        for n in body:
            self._tick()
            if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
                key=n.targets[0].id
                if key=='data' or key in self.registry or key.startswith('_'): raise Rejected('reserved binding')
                value=self._expr(n.value,env)
                if in_loop and key in env and env[key]!=value: self.errors.append('loop state schema changed')
                env[key]=value
            elif isinstance(n,ast.For) and not in_loop and isinstance(n.target,ast.Name):
                r=n.iter
                if not (isinstance(r,ast.Call) and isinstance(r.func,ast.Name) and r.func.id=='range'
                        and len(r.args)==1 and not r.keywords and isinstance(r.args[0],ast.Constant)
                        and type(r.args[0].value) is int and 1<=r.args[0].value<=32 and not n.orelse):
                    raise Rejected('loop must use literal range(1..32)')
                if n.target.id in env or n.target.id in self.registry: raise Rejected('loop binding collision')
                self.loops+=1
                # Bound is part of specification, never supplied by an agent.
                if r.args[0].value>self.spec['max_iterations']: self.errors.append('loop exceeds specification bound')
                inner=copy.deepcopy(env); self._block(n.body,inner,True)
                for key in env: env[key]=inner[key]
            elif isinstance(n,ast.If) and in_loop and not n.orelse and len(n.body)==1 and isinstance(n.body[0],ast.Break):
                if self._expr(n.test,env)!=BOOL: self.errors.append('termination predicate type')
            else: raise Rejected('unsupported statement: '+type(n).__name__)

    def _graph(self):
        graph=[]; bindings={}
        for n in ast.walk(self.tree):
            if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call):
                deps=sorted({bindings[k.value.id] for k in n.value.keywords if isinstance(k.value,ast.Name) and k.value.id in bindings})
                target=n.targets[0].id
                graph.append(dict(node=target,function=n.value.func.id,depends_on=deps))
                bindings[target]=target
        return graph

    def run(self,data):
        # Validation is required even when this is called by regression BEFORE Test 1.
        if self.errors: raise Rejected('schema or structure gate failed')
        if not matches(data,self.spec['input']): raise Rejected('input schema')
        env={'data':copy.deepcopy(data)}; trace=[]; iterations=0
        def expr(n):
            if isinstance(n,ast.Name): return copy.deepcopy(env[n.id])
            if isinstance(n,ast.Constant): return n.value
            if isinstance(n,ast.List): return [expr(x) for x in n.elts]
            name=n.func.id; kwargs={k.arg:expr(k.value) for k in n.keywords}
            args,out=self.registry[name]
            if not all(matches(kwargs[k],s) for k,s in args.items()): raise Rejected('white-box input contract')
            function=self.functions.get(name) or getattr(science,name)
            value=function(**kwargs)
            if not matches(value,out): raise Rejected('white-box output contract')
            trace.append(dict(call=name,arguments=copy.deepcopy(kwargs),output=copy.deepcopy(value)))
            if len(trace)>256: raise Rejected('call budget')
            return value
        def block(body):
            nonlocal iterations
            for n in body:
                if isinstance(n,ast.Assign): env[n.targets[0].id]=expr(n.value)
                elif isinstance(n,ast.If):
                    if expr(n.test): return True
                elif isinstance(n,ast.For):
                    stopped=False
                    for _ in range(n.iter.args[0].value):
                        iterations+=1
                        if block(n.body): stopped=True; break
                    if not stopped: raise Rejected('loop exhausted without convergence')
            return False
        try:
            block(self.tree.body)
        except Exception as e:
            e.trace=trace
            e.iterations=iterations
            raise
        if set(self.aliases[t['call']] for t in trace)!=set(self.spec['required_calls']): raise Rejected('white-box missing call')
        return dict(output=env['result'],trace=trace,iterations=iterations)

def analyze(source,spec,registry=None):
    try:
        p=Program(source,spec,registry)
        return dict(ok=not p.errors,issues=p.errors,graph=p.graph)
    except (Rejected, ValueError, RecursionError) as e:
        return dict(ok=False,issues=[str(e)],graph=[])
