import unittest
from fractions import Fraction as F
from copy import deepcopy
from desk import Hold
import overnight as n,paid_days as p,fixed_book as f

class Night(unittest.TestCase):
    def setUp(self):
        self.d=n.load()
        self.r=n.run()
    def test_count(self):
        self.assertEqual([(self.r[str(i)]['deliveries'],self.r[str(i)]['postings']) for i in (8,10,11)],[(4,4),(5,4),(5,4)])
    def test_first(self):
        self.assertEqual(self.r['10']['pending'],['S8'])
        self.assertNotIn('net',self.r['10'])
    def test_control(self):
        self.assertEqual([self.r['11'][k] for k in ['net','gross','standing','expense_gbp']],[20,30,30,1600000])
    def test_late(self):
        self.assertEqual(self.r['bad copy unseen']['status'],'BALANCED')
        self.assertEqual(self.r['bad copy seen']['hold'],'conflicting posting P2')
    def test_gap(self):
        self.assertEqual(self.r['gap']['groups']['S7'],['gap',25])
    def test_overlap(self):
        self.assertEqual(self.r['overlap']['groups']['S7'],['overlap',25])
    def test_owners(self):
        self.assertEqual(self.r['11']['groups'],{'S7':['same',25],'S8':['other',-5]})
    def test_history(self):
        self.assertEqual(n.party(self.d['history'],'R1',55),('Birch',None))
    def test_delivery(self):
        self.d['messages'][2][0]='B'
        self.assertRaisesRegex(Hold,'delivery',n.report,self.d,11)
    def test_remove(self):
        self.d['messages'].pop()
        self.assertEqual(n.report(self.d,11)['absent'],[('S8','E2',5)])
    def test_wrong_side(self):
        self.d['messages'][-1][-2:]=['R2',-5]
        self.assertRaisesRegex(Hold,'unexpected',n.report,self.d,11)
    def test_split(self):
        self.assertIn('authority',self.r['no authority']['hold'])
        self.assertEqual([self.r['split'][k] for k in ['gross','settlements','postings']],[30,3,6])
    def test_second(self):
        self.assertIn('hold',self.r['second wrong positions'])
        self.assertEqual(self.r['second']['expense_gbp'],2600000)
    def test_reverse(self):
        self.assertEqual([(self.r[k]['gross'],self.r[k]['standing']) for k in ['reversal','voluntary']],[(80,30),(80,80)])
    def test_link(self):
        d=next(d for k,d,t in n.variants() if k=='reversal')
        d['schedule'][-1][-1]='S8'
        self.assertRaisesRegex(Hold,'reversal',n.report,d,11)
    def test_unseen(self):
        self.d['final'].pop()
        self.assertEqual(n.report(self.d,11)['status'],'WAIT')
    def test_cross(self):
        d=self.d
        d['instructions']['I8']=['E3','R3',25,False]
        d['schedule'][1]=['S8','I8',54,'E3','R3',25,None]
        d['history']+=[['E3',0,60,'Elm'],['R3',0,60,'Elm']]
        d['messages'][3][-2:]=['E3',-25]
        d['messages'][4][-2:]=['R3',25]
        d['close']=[30,70]
        self.assertEqual(n.report(d,11)['groups']['S8'],['same',25])
        d['schedule'][0][4]='R3'
        d['schedule'][1][4]='R1'
        for i in (1,2):d['messages'][i][-2]='R3'
        d['messages'][4][-2]='R1'
        self.assertRaisesRegex(Hold,'route',n.report,d,11)
        d['instructions']['I7'][1]='R3'
        d['instructions']['I8'][1]='R1'
        self.assertEqual(n.report(d,11)['groups'],{'S7':['other',25],'S8':['other',25]})
    def test_cut(self):
        for bad in [-1,60,True,'10']:self.assertRaises(Hold,n.report,self.d,bad)
    def test_currency(self):
        self.d['currency']='EUR'
        self.assertRaises(Hold,n.report,self.d,11)

class Price(unittest.TestCase):
    def test_day(self):
        self.assertEqual(p.calendar(p.inputs()['card'])['expense'],1368000)
    def test_return(self):
        self.assertEqual(p.calendar([(1,121,20,360),(121,151,56,360),(151,361,20,360)])['expense'],828000)
    def test_missing(self):
        for k in [180,182]:
            self.assertRaises(Hold,p.calendar,[(1,k,20,360),(181,361,56,360)])
    def test_empty(self):
        self.assertIsNone(p.calendar([(1,361,0,360)])['savings_bp'])
    def test_ends(self):
        self.assertRaises(Hold,p.calendar,[(1,360,20,360)])
    def test_paired(self):
        a=p.run()['days']
        self.assertEqual([a[k]['paired_gbp'] for k in ('east','west')],[180000,-180000])
        self.assertEqual(a['east']['expense']+a['west']['expense'],2280000)
    def test_survivors(self):
        a,r,b,s=p.run()['survivors']
        self.assertEqual((r,s),(368,381))
        self.assertEqual(p.replace(a,{'first':20},{'next':(20,412)})[1],360)
    def test_invalid(self):
        a=p.run()['survivors'][0]
        for q in (19,21,True):
            self.assertRaises(Hold,p.replace,a,{'first':q},{'next':(20,412)})
    def test_band(self):
        self.assertEqual(p.bands([100001,99999]),600002)
        self.assertEqual(p.bands([100001,99999],'excess'),400002)
    def test_strict(self):
        self.assertEqual(p.bands([100000]*2,'strict'),400000)
        self.assertEqual(p.bands([100000]*2),800000)
    def test_fx(self):
        a,b,c=p.run()['crown']
        self.assertEqual((a[1],b[1],c[2]),(3000000,4000000,F(3600,7)))
        self.assertEqual((b[1]+600000)*10000/(b[0]+60000000),F(2300,7))
    def test_break(self):
        self.assertEqual([p.saving(k) for k in (7,8,10)],[-11000,26000,100000])
    def test_fee(self):
        self.assertEqual([p.saving(k,fee=50000) for k in (7,8,10)],[-11000,26000,150000])
    def test_min(self):
        self.assertRaises(Hold,p.saving,8,minimum=5)
    def test_all(self):
        self.assertEqual(p.saving(10,500),-2600000)

class Control(unittest.TestCase):
    def setUp(self):self.r=f.run()
    def test_larch(self):
        a,b=self.r['Larch']
        self.assertEqual([a['mix_bp'],b['mix_bp'],b['growth'],a['nii']],[100,30,-300000,-1200000])
    def test_otter(self):
        a,b=self.r['Otter']
        self.assertEqual((a['growth'],a['mix_bp'],a['nii']),(1900000,F(-100,3),-900000))
        self.assertEqual((b['growth'],sum(b['mix'].values())),(1012500,-612500))
    def test_swaps(self):
        self.assertEqual([self.r[k] for k in ['balances','pairs','duplicate']],['expense','quote','key or unit'])
    def test_line(self):
        self.assertEqual(self.r['wrong line'],"missing ['Line'] unexpected ['Other']")
        self.assertIn('Line',self.r['missing'])
    def test_limits(self):
        for k in ('uniform','proportional'):self.assertEqual(self.r[k]['mix_bp'],0)
    def test_funding(self):
        d=f.load('Otter')
        d['controls'][0][0]=201
        self.assertRaisesRegex(Hold,'funding',f.bridge,d)
    def test_negative(self):
        d=f.load('Otter')
        d['rows'][1][0][1]=-1
        self.assertRaises(Hold,f.bridge,d)
    def test_reorder(self):
        d=f.load('Otter')
        d['rows'][1].reverse()
        self.assertEqual(f.bridge(d),self.r['Otter'][0])
