"""Alternative arithmetic using annual cash amounts and exact shell byte digests."""
from pathlib import Path
from decimal import Decimal as D
import subprocess,csv,json,platform
folder=Path('data/origin')
log=json.load(open(folder/'receipts.json'))
result={}
for name,tag,accepted in [('frozen.csv','Q1',True),('corrected.csv','Q1',False),('engine.json','F01',True)]:
    file=folder/name
    digest=subprocess.check_output(['sha256sum',str(file)],text=True).split()[0]
    n=int(subprocess.check_output(['wc','-c',str(file)],text=True).split()[0])
    assert (digest==log[tag]['sha256'] and n==log[tag]['length'])==accepted
    result[name]=[n,digest,accepted]
    if name.endswith('.csv'):
        with open(file) as f:
            z=sum(D(row[1]) for row in list(csv.reader(f))[1:])
        assert z==(1900 if accepted else 1400)
        result[name].append(str(z))
# Work in pounds from the written schedule and monthly equality, without the engine.
income=D(1800000000)*D('.06')/12+D(120000000)*D('.06')/12+400000
cost=D(1600000000)*D('.03')/12
slope=D(1800000000)/120000
assert (income,cost,slope)==(10000000,4000000,15000)
trace=json.load(open('evidence/origin.json'))
observed=trace['historical']['totals']
assert D(observed['income'])*1000==income and D(observed['expense'])*1000==cost
for row,mark in zip(trace['diagnostics'],[475,455,465],strict=True):
    assert row['mark'][1]==mark
    assert D(row['net'])*1000==income-cost+slope*(mark-475)
assert [x['error'] for x in trace['quay']]==[-500,-500]
result.update(annual_method_monthly_income_gbp=str(income),cost_gbp=str(cost),slope_gbp=str(slope),
              machine=platform.machine(),platform=platform.system(),status='matched')
Path('evidence/origin_check.json').write_text(json.dumps(result,indent=2))
print(result)
