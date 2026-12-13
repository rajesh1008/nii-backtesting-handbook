import unittest
from fractions import Fraction as F
import attribution as a, draw_days as d,path_prices as p,tariff as t
from desk import Hold
class Branch(unittest.TestCase):
    def test_pencil(self):
        self.assertEqual(a.plain(10000,F(4,100),11000,F(5,100)),(40,100,10))
    def test_draft(self):
        self.assertEqual(a.report()['draft']['L'],dict(submitted=[40,100,None],gap=10,state='return'))
    def test_funding(self):
        self.assertEqual(a.branch()['D']['terms']['BR'],-20)
    def test_sign(self):
        self.assertEqual(a.expand(a.quote(10000,10),a.quote(10000,-10),-1)['R'],2000)
    def test_floor(self):
        self.assertEqual(a.expand(a.quote(10000,10),a.quote(10000,0),-1)['R'],1000)
    def test_quiet(self):
        self.assertEqual(sum(a.report()['quiet'].values()),-50000)
    def test_quiet_reverse(self):
        self.assertEqual(sum(a.expand(a.quote(100000000,500),a.quote(101000000,505)).values()),10050000)
    def test_reorder(self):
        self.assertEqual(a.branch(a.read()[::-1]),a.branch())
    def test_missing(self):
        for i in range(4):
            rows=a.read()
            del rows[i]
            self.assertRaises(Hold,a.branch,rows)
    def test_duplicate(self):
        for r in a.read(): self.assertRaises(Hold,a.branch,a.read()+[r])
    def test_cut(self):
        self.assertRaises(Hold,a.branch,cut='2028-01-05T09:59Z')
    def test_unit_and_cut(self):
        for k,v in [('basis','360'),('days','364'),('gbp','-2'),('side','cost'),('bp',''),
                    ('control_pence','4.00'),('known_utc','2026-12-30T12:01Z'),('tag','J')]:
            x=a.read()
            x[0][k]=v
            self.assertRaises(Hold,a.branch,x)
    def test_relative(self):
        self.assertEqual(a.portion(40,100,10),(F(300,7),F(750,7)))
    def test_zero_weight(self):
        self.assertRaises(Hold,a.portion,0,0,500)
    def test_cancellation(self):
        self.assertEqual(a.portion(50000,-50000,-500),(49750,-50250))
    def test_double_gap(self):
        x=a.read()
        x[0]['control_pence']='403'
        x[1]['control_pence']='553'
        b=a.branch(x)
        self.assertEqual(b['L']['unexplained'],0)
        self.assertRaises(Hold,a.questions,b)
    def test_changed_rate(self):
        x=a.read()
        x[1]['bp']='600'
        self.assertEqual(a.branch(x)['L']['close_gap'],-110)
    def test_questions(self):
        q=a.questions(a.branch())
        self.assertEqual(q['local'],['LR','DB','DR'])
        self.assertEqual(sum(q['entries'][i] for i in q['local']),-40)
        self.assertFalse(q['central'])
    def test_threshold(self):
        self.assertEqual(a.questions(a.branch(),'RB',50)['central'],['B','R'])
        self.assertFalse(a.questions(a.branch(),'RB',51)['central'])
    def test_invalid(self):
        for x in [False,1.2,-1]:
            self.assertRaises(Hold,a.quote,x,400)
        for o in ['BT','RRB','BRTT',None]:
            self.assertRaises(Hold,a.assign,{},o)
    def test_reverse(self):
        b=a.quote(100,400)
        c=a.quote(110,500)
        self.assertEqual(a.mean(a.expand(c,b)),dict(B=-45,R=-105,T=0))
class Quay(unittest.TestCase):
    def test_seven(self):
        self.assertEqual(d.draw()['terms'],dict(B=120,R=300,T=80,BR=30,BT=8,RT=20,BRT=2))
    def test_mean(self):
        self.assertEqual(d.draw()['mean'],dict(B=F(419,3),R=F(977,3),T=F(284,3)))
    def test_move(self):
        x=d.read()
        x[1]['draw']='2028-03-02'
        r=d.draw(x)
        self.assertEqual((r['state'],r['residual'],sum(r['terms'].values())),('hold',55,505))
    def test_same_gap(self):
        x=d.read()
        x[1]['control_gbp']='1815'
        self.assertEqual(d.draw(x)['residual'],55)
    def test_bad_window(self):
        for k,v in [('draw','2028-03-32'),('draw','2028-02-29'),('stop','2028-04-01'),('basis','365'),('bp','')]:
            rows=d.read()
            rows[1][k]=v
            self.assertRaises(Hold,d.draw,rows)
    def test_release(self):
        self.assertRaises(Hold,d.draw,cut='2028-04-05T11:59Z')
    def test_coverage(self):
        self.assertRaises(Hold,d.draw,d.read()[:1])
        self.assertRaises(Hold,d.draw,d.read()*2)
    def test_tied_trace(self):
        x=(360000,400,30)
        y=(396000,440,32)
        u,v=[d.walk(x,y,k) for k in ('BRT','RBT')]
        for z in (u,v):
            self.assertEqual([e['level'] for e in z[1]],[1200,1320,1452,F(7744,5)])
        self.assertNotEqual(u[1][1]['inputs'],v[1][1]['inputs'])
    def test_small(self):
        self.assertEqual(sum(a.expand(a.quote(360000,400,30,360),a.quote(396000,500,28,360)).values()),34000)
class Prices(unittest.TestCase):
    def test_order(self):
        self.assertEqual(p.panel(p.read()[::-1]),p.panel())
    def test_wrong_day(self):
        for r in (p.read()[:1],p.read()*2,[]):
            self.assertRaises(Hold,p.panel,r)
    def test_noprice(self):
        self.assertIsNone(p.entry(None)['split'])
        self.assertEqual(p.entry(0)['split'],[0,0,5])
        self.assertEqual(p.entry(400)['split'],[4,0,1])
    def test_weight(self):
        self.assertRaises(Hold,p.compare,(0,0),(400,400),(1,1),(200,200))
    def test_swap(self):
        z=p.trial()
        self.assertEqual(z['base']['interaction'],20)
        self.assertEqual(z['swap']['adjustment'],-20)
        self.assertEqual(z['rate_only'],dict(equal=45,high=18,low=18))
    def test_symmetric(self):
        self.assertEqual(p.compare((1,1,1),(400,)*3,(1,2,1),(200,400,600))['adjustment'],0)
    def test_illustration(self):
        self.assertEqual([t.earn(120,0,m) for m in ('all','excess')],[360,460])
    def test_old_schedule(self):
        self.assertEqual(t.explain(add=0)['schedule']['balance_first'],[-97,0])
    def test_gate(self):
        self.assertEqual(t.explain()['schedule']['corners'],[400,303,450,F(707,2)])
        self.assertEqual(t.explain()['observed']['corners'],[400,404,350,F(707,2)])
    def test_bad_input(self):
        for x in (-1,201,True,100.1):
            self.assertRaises(Hold,t.earn,x,0)
