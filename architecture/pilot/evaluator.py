"""Evaluator-only oracle. Not in repository tools, prompts, memory, or agent feedback.
References use closed-form results, not the candidate or trusted functions.
"""
import math
from .language import Program, Rejected
from .connectors import prepare

def reference(spec,data):
    if spec['domain']=='climate':
        if spec['structure']=='dag': return sorted(data)[-1]-sorted(data)[0]
        if spec['structure']=='linear': return math.fsum(data)/3+273.15
        # Independent closed-form cooling trajectory and termination step.
        for n in range(1,33):
            if max(data)/2**n+273.15<=280: return math.fsum(data)/3/2**n+273.15
        raise ValueError('reference nonconvergence')
    a,b=[v/1000 for v in data]
    factor=1
    if spec['structure']=='cyclic':
        for n in range(1,33):
            factor=.8**n
            if (a+b)*factor<=2: break
        else: raise ValueError('reference nonconvergence')
    # Solve reduced admittance matrix using Cramer's rule (det=300).
    angles=[(-20*a-10*b)*factor/300,(-10*a-20*b)*factor/300]
    return [a+b]+angles if spec['structure']=='dag' else angles

def equal(a,b):
    if isinstance(b,list): return isinstance(a,list) and len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return type(a) in (float,int) and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)

def execute(candidate,spec,data):
    try:
        registry,functions,_=prepare(candidate.get('connectors',[]))
        if spec.get('backend')=='scientific':
            from .scientific_backend import functions as scientific_functions
            functions={**scientific_functions(),**functions}
        result=Program(candidate['source'],spec,registry,functions).run(data)
        ok=equal(result['output'],reference(spec,data))
        return dict(ok=ok,white_box=True,black_box=ok,**result,
                    feedback=[] if ok else ['independent output assertion failed'])
    except Exception as e:
        # Never disclose a private expected value or arbitrary exception text.
        return dict(ok=False,white_box=False,black_box=False,trace=getattr(e,'trace',[]),iterations=getattr(e,'iterations',0),feedback=['execution or contract failure: '+(str(e) if isinstance(e,Rejected) else type(e).__name__)])

def regression(candidate,spec,original_data):
    # Fixed independent inputs + previously failing public input. No expected values exposed.
    private_inputs=([[0,10,20],[-5,5,15]] if spec['domain']=='climate' else [[500,1000],[2000,3000]])
    cases=[execute(candidate,spec,x) for x in [original_data]+private_inputs]
    return dict(ok=all(x['ok'] for x in cases),cases=len(cases))
