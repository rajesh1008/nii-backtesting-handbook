import unittest
import response as r,trial as t
from fractions import Fraction as F
from desk import Hold
from copy import deepcopy

class Evidence(unittest.TestCase):
    def setUp(self):
        self.d=r.read('otter')
        self.c=r.read('cards')
    def test_pending(self):
        self.assertEqual(r.otter(self.d,9)['pending'],['second'])
        self.assertEqual(r.otter(self.d,10)['status'],'WAIT control')
    def test_clear(self):
        self.assertEqual(r.otter(self.d,11)['expense_delta'],200000)
    def test_later(self):
        self.d['term'][1][-1]=12
        self.assertEqual(r.otter(self.d,11)['status'],'WAIT terms')
        self.assertEqual(r.otter(self.d,12)['bill'],4000000)
    def test_wrong_amount(self):
        self.d['control'][1]=4700000
        self.assertRaises(Hold,r.otter,self.d,11)
    def test_wrong_case(self):
        self.d['control'][0]='O20'
        self.assertRaises(Hold,r.otter,self.d,11)
    def test_wrong_accounts(self):
        self.d['postings'][:2]=[500000,1000000]
        self.assertRaises(Hold,r.otter,self.d,11)
    def test_notice(self):
        self.d['term'][0][2]=3
        self.assertRaises(Hold,r.otter,self.d,11)
    def test_issued(self):
        self.assertEqual(r.policy(self.c),[6,0,0])
    def test_retro(self):
        self.c['used']='R'
        self.assertRaisesRegex(Hold,'issue',r.policy,self.c)
    def test_relabel(self):
        self.c['cards'][0]['role']='review'
        self.assertRaises(Hold,r.policy,self.c)
    def test_cut(self):
        self.c['cards'][0]['received']=self.c['issue']
        self.assertEqual(r.policy(self.c),[6,0,0])
        self.c['cards'][0]['received']='2028-03-28T12:01Z'
        self.assertRaises(Hold,r.policy,self.c)
    def test_attachment(self):
        self.c['cards'][0]['input']='2028-04-02T00:00Z'
        self.assertRaises(Hold,r.policy,self.c)
    def test_missing(self):
        self.c['cards'].pop(0)
        self.assertRaises(Hold,r.policy,self.c)
    def test_duplicate(self):
        self.c['cards']*=2
        self.assertRaises(Hold,r.policy,self.c)
    def test_wrong_product(self):
        self.c['cards'][0]['product']='Other'
        self.assertRaises(Hold,r.policy,self.c)

class Diary(unittest.TestCase):
    def test_bill(self):
        x=[0,0,100,0,0]
        self.assertEqual(sum(r.path(x,r.policy(r.read('cards'))))-sum(r.path(x)),50)
    def test_drop(self):
        self.assertEqual(r.path([0,0,100,-50,0,0]),[120,140,135,130])
    def test_roundtrip(self):
        self.assertEqual(sum(r.path([0,0,100,-100,0,0])),460)
    def test_march(self):
        self.assertEqual(sum(r.path([0,40,100,0,0])),474)
    def test_missing(self):
        self.assertRaises(Hold,r.path,[None,0,100])
        self.assertRaises(Hold,r.path,[0,100])
    def test_invalid(self):
        self.assertRaises(Hold,r.path,[0,0,100],[10,1,0])
    def test_busy(self):
        for i,j in enumerate([28,5,1]):
            loss,w=r.fit([20]*5+[0]*i,[12]*3+[8,2][:i])
            self.assertEqual((loss,len(w)),(0,j))
        self.assertEqual(w,[(2,3,1)])
    def test_range(self):
        w=r.fit([20]*5,[12]*3)[1]
        bills=[sum(r.path([20,20,0,0,0],k)) for k in w]
        self.assertEqual((min(bills),max(bills)),(300,360))
    def test_noise(self):
        self.assertEqual(r.fit([0,0,100,0,0],[21,28,11]),(6,[(2,3,1)]))
    def test_choice(self):
        z=[0,0,100,0,0],[24,24,12]
        self.assertEqual(r.fit(*z),(36,[(2,2,1)]))
        self.assertEqual(r.fit(*z,'bill'),(6000,[(2,3,1)]))
        self.assertEqual(len(r.fit(*z,'end')[1]),28)
    def test_grid(self):
        self.assertEqual(len(set(r.grid())),286)
    def test_minimum(self):
        m=[0,0,-100,0,0,100,0,0]
        self.assertEqual([sum(r.path(m,start=20,floor=10,mode=k)) for k in ('paid','target')],[190,70])
        self.assertEqual(r.path(m,start=200,floor=10),r.path(m,start=200,floor=10,mode='target'))
    def test_restart(self):
        self.assertEqual(r.path([0,0,100,0,0],start=-40,floor=10,mode='target'),[10,10,20])
        self.assertRaises(Hold,r.path,[0,0,100],start=-40,floor=10)
    def test_shares(self):
        self.assertEqual([r.pooled(*a) for a in [(30,200,400),(48,170,370),(66,140,340)]],[250]*3)
        self.assertRaises(Hold,r.pooled,121,1,2)

class Walk(unittest.TestCase):
    def setUp(self):self.d=t.read_trial()
    def test_fixtures(self):
        for k in ['stable','half','freeze']:self.assertEqual(t.read_trial(k),t.generate(k))
    def test_may(self):
        for k in ['stable','half','freeze']:self.assertEqual(t.forecast(t.read_trial(k),5)['levels'],[240,305,260])
    def test_stable(self):
        self.assertEqual(t.scores(t.walk(self.d))['absolute'],[360000,F(1198000,7),0])
    def test_half(self):
        self.assertEqual(t.scores(t.walk(t.read_trial('half')))['absolute'],[300000,F(1254500,21),130500])
    def test_freeze(self):
        self.assertEqual(t.scores(t.walk(t.read_trial('freeze')))['absolute'],[0,F(16308500,63),258000])
    def test_wrong(self):
        self.d[5]['view']=-100
        rec=t.walk(self.d)
        self.assertEqual(rec[1]['levels'],[260,204,180])
        self.assertEqual(rec[2],t.walk(t.read_trial())[2])
    def test_estimation(self):
        self.d[0]['checked']=t.stamp(4,26)
        rows=t.walk(self.d)
        self.assertEqual(rows[0]['levels'],[240,320,None])
        self.assertEqual(t.scores(rows)['absolute'],[340000,F(883000,7),0])
        self.assertEqual(t.scores(rows,True)['absolute'][2],20000)
    def test_deadline(self):
        self.d[0]['checked']=t.stamp(4,25)
        self.assertEqual(t.forecast(self.d,5)['levels'][-1],260)
    def test_certificate(self):
        early=t.walk(self.d,t.stamp(5,25))
        self.assertEqual(len(early),2)
        self.assertIsNone(t.scores(early)['absolute'])
        self.assertEqual(t.scores(t.walk(self.d,t.stamp(6,5)))['used'],[5])
    def test_wrong_month(self):
        self.d[4]['certified']=t.stamp(5,25)
        self.assertRaises(Hold,t.walk,self.d)
    def test_tie(self):
        self.assertTrue(t.forecast(self.d,6)['upper'])
    def test_view(self):
        self.d[4]['filed']=t.stamp(4,25,13)
        self.assertRaises(Hold,t.forecast,self.d,5)
    def test_ledger(self):
        self.d[4]['gbp']+=1
        self.assertRaisesRegex(Hold,'ledger',t.walk,self.d)
    def test_prefix(self):
        for i in range(5,11):
            items=deepcopy(self.d[:i])
            for k in ['customer','market','gbp','checked','certified']:del items[-1][k]
            self.assertEqual(t.forecast(items,i),t.forecast(self.d,i))
    def test_subset(self):
        self.assertEqual(t.forecast(self.d,9)['group'],[1,5])
    def test_schema(self):
        self.assertRaises(Hold,t.walk,self.d+self.d[:1])
        self.assertRaises(Hold,t.walk,self.d[1:])
    def test_no_variation(self):
        self.assertIsNone(t.beta([{'market':0,'customer':10}]))
    def test_opening(self):
        self.d[2]['base']+=1
        self.assertRaisesRegex(Hold,'opening',t.forecast,self.d,5)
