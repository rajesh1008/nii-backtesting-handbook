"""Give only the first sheet to a candidate. One new integer 1..99 per private retest."""
import sys
def paper(number):
    if type(number) is not int or not 1<=number<=99:raise ValueError('version 1..99')
    trigger=210+number
    income=4300+3*number
    cost=1600+2*number
    fee=50+number
    adjustment=70+number
    hedge=-60
    loan=income-trigger-hedge
    deposit=cost-trigger-adjustment
    control=income-cost+fee
    return f"""Retest R{number} • Whole GBP thousands, UTC, December 2026 calendar month. Forecast fixed at noon 25 November. Approved income {income} and positive cost {cost}. Charter uses first certificate and refers either absolute component miss at or above {trigger} to Treasury. Independent recommendation and panel closure only. Count loan and designated hedge as income, deposits including adjustments as funding. Exclude service fee. No flash. Certificate 5 January 2027 10:00. Five entries. Bank contributions loan +{loan}, hedge {hedge}, deposit −{deposit}, fee +{fee}. Depositor earns a further +{adjustment} payable by bank. Control +{control}. Planner claims a repaired report closes the case. Use the same tasks and limits as Pier at 09:59 and 10:00.""",f"Reverse the adjustment to a bank credit. Revised control {control+2*adjustment}.",dict(first_income=income-trigger,first_cost=cost-trigger,net=income-cost,changed_cost=cost-trigger-2*adjustment,changed_gap=2*adjustment)
if __name__=='__main__':
    a,b,c=paper(int(sys.argv[1]))
    print(a,'\n\nWITHHOLD CHANGE\n',b,'\n\nASSESSOR ONLY\n',c)
