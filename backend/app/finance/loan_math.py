from decimal import Decimal
import math

def monthly_emi(principal: Decimal, apr_pct: Decimal, months: int) -> Decimal:
    if apr_pct <= 0: 
        raise ValueError
    if principal <0:
        raise ValueError
    r = apr_pct /12 /100
    emi = principal * r * (1 + r)** months / (((1 + r)**months) -1)

    return round(emi, 2)




P = 1000000
R = 8.5
T = 240

print(monthly_emi(P,R,T))