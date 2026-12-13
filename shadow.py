"""Fictional desk approvals and diagnostic runs for an earnings case."""
from vintage import instant,need
import json
def classify(ref,amount,cut,latest_input,sealed,role,at):
    for t in (cut,latest_input,sealed,at):instant(t)
    need(type(amount)==int and role in ('adopted','trial','rerun'),'record')
    need(latest_input<=sealed,'cannot use unseen inputs')
    if at<sealed:return dict(ref=ref,state='unseen')
    state='diagnostic' if role=='rerun' or latest_input>cut or sealed>cut else role
    row=dict(ref=ref,state=state,plan=amount)
    if at>='2028-07-03T10:00Z':row['difference']=45-amount
    return row
def experiment(at='2028-07-03T12:00Z'):
    c='2028-05-25T12:00Z'
    return [classify(k,f,c,t,s,r,at) for k,f,t,s,r in [
      ('F',50,'2028-05-25T11:00Z',c,'adopted'),
      ('S',48,'2028-05-25T11:00Z','2028-05-25T11:59Z','trial'),
      ('V',47,'2028-07-02T10:00Z','2028-07-03T11:00Z','rerun'),
      ('VR',46,'2028-07-02T11:00Z','2028-07-03T11:05Z','rerun')]]
if __name__=='__main__':print(json.dumps(experiment(),indent=2))
