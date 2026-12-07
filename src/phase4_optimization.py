"""Continuous daily labor LP; service parameters are hypothetical."""
import argparse
from scipy.optimize import linprog
import numpy as np

def solve_staffing(demand, wage, productivity, penalty, minimum_hours, maximum_hours):
    if not all(np.isfinite(x) for x in [demand,wage,productivity,penalty,minimum_hours,maximum_hours]) or min(demand,wage,penalty,minimum_hours)<0 or productivity<=0 or maximum_hours<minimum_hours:
        raise ValueError('Invalid inputs: nonnegative values, positive productivity and min <= max required.')
    res=linprog(c=[wage,penalty],A_ub=[[-productivity,-1]],b_ub=[-demand],bounds=[(minimum_hours,maximum_hours),(0,None)],method='highs')
    if not res.success: raise RuntimeError(res.message)
    h=float(res.x[0]); u=max(0.,demand-productivity*h)
    return {'hours':h,'modeled_capacity':productivity*h,'shortage':u,'labor_cost':wage*h,'shortage_penalty':penalty*u,'objective':wage*h+penalty*u,'break_even_penalty':wage/productivity}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--demand',type=float,default=800); p.add_argument('--wage',type=float,default=17); p.add_argument('--productivity',type=float,default=6); p.add_argument('--penalty',type=float,default=5); p.add_argument('--minimum-hours',type=float,default=30); p.add_argument('--maximum-hours',type=float,default=250); a=p.parse_args(); print(solve_staffing(**vars(a)))
