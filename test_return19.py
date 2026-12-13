import unittest
from fractions import Fraction as F
from desk import Hold
import offers as o,marlow_return as m,kiln as k,funding_mix as f
class Offers(unittest.TestCase):
    def test_one(self):
        a=o.run()['first']
        self.assertEqual(a['direct'],['terms first'])
        self.assertEqual(a['paths'][100]['use'],-F(193,2))
    def test_second(self):
        self.assertEqual(o.run()['second']['paths'][101]['terms'],F(101,2))
    def test_neither(self):
        self.assertEqual(o.run()['both']['decision'],'combined only')
    def test_missing(self):
        self.assertEqual(o.run()['missing'],'missing evidence')
    def test_excursion(self):
        self.assertEqual(o.crossing(100,101,(1,100),(1,200),forward=False)['paths'][80]['use'],-F(173,2))
    def test_repair(self):
        a=o.run()['repair']
        self.assertEqual(min(x['terms'] for x in a['paths'].values()),-50)
        self.assertEqual(a['qualifying'],[101,102,103,104,105])
    def test_boundaries(self):
        for n,s in [(47,'all'),(50,'some'),(53,'none')]:
            self.assertEqual(o.crossing(90,110,(1,105),(95,200),n)['decision'],s)
    def test_decline(self):
        for pair in [(0,105),(1,89),(True,105),(50,201),(100,90)]:
            self.assertRaises(Hold,o.crossing,90,110,pair,(95,200))
    def test_falling(self):
        self.assertEqual(list(o.crossing(110,90,(95,200),(1,105))['paths']),list(range(95,106)))
class Group(unittest.TestCase):
    def test_early(self):self.assertEqual(m.group(cut='2028-01-05T10:30Z')['state'],'hold')
    def test_common(self):self.assertEqual(m.group(cut='2028-01-05T11:00Z')['levels'],[1200,1900,2010,None])
    def test_complete(self):self.assertEqual(m.group()['levels'],[1200,1900,2010,2410])
    def test_orders(self):
        self.assertEqual(m.group()['currency_first'],[80,328,902])
        self.assertEqual(m.group()['currency_last'],[320,880,110])
    def test_legs(self):
        r=m.read()
        self.assertEqual(m.group(r[:1]+r[3:])['missing'],['in','out'])
        r[1]['close']='1001'
        self.assertRaises(Hold,m.group,r)
    def test_duplicate(self):self.assertRaises(Hold,m.group,m.read()*2)
    def test_direction(self):
        for col,v in [('ccy','USD'),('plan','0'),('close','-82')]:
            r=m.read()
            r[-1][col]=v
            self.assertRaises(Hold,m.group,r)
    def test_order(self):self.assertEqual(m.group(),m.group(m.read()[::-1]))
    def test_local(self):
        self.assertEqual(m.split()['local']['referred'],[True,True])
        self.assertEqual(m.split()['central']['referred'],[False,False])
    def test_bounds(self):
        self.assertTrue(all(m.split(limit=F(400,9))['central']['referred']))
        self.assertFalse(any(m.split(limit=50)['local']['referred']))
    def test_missing_run(self):
        r=m.mere(((48,49,45),(None,50,48),(47,47,46)))
        self.assertIsNone(r['01']['volume'])
        self.assertEqual(r['12']['volume'],[-3,-1])
class Kiln(unittest.TestCase):
    def test_base(self):
        a=k.review(k.read())
        self.assertEqual(a['levels'],[1200,400,1700,500])
        self.assertEqual((a['joint'],a['residual'],a['status']),(-400,5,'hold'))
    def test_cut(self):
        z=k.run()
        self.assertEqual(z['early']['issued_error'],z['base']['issued_error'])
        self.assertEqual(z['early']['available_estimate'],400)
        self.assertEqual(z['base']['available_estimate'],1200)
    def test_later(self):self.assertEqual(k.run()['later_price']['levels'],[1200,400,1600,400])
    def test_deletion(self):self.assertEqual(k.run()['deleted'],'missing 2028-06-11')
    def test_dupe(self):self.assertRaises(Hold,k.price,k.calendar(k.read())*2)
    def test_date(self):
        for v in ['2028-06-31','2028-05-31',None]:
            self.assertRaises(Hold,k.review,dict(k.read(),repay=v))
    def test_clock(self):self.assertRaises(Hold,k.review,dict(k.read(),notice='2028-06-11T00:00Z'))
    def test_tie(self):self.assertEqual(k.review(dict(k.read(),certificate=500))['status'],'priced')
class Funding(unittest.TestCase):
    def test_flat(self):
        z=f.report()
        self.assertEqual([z['flat'][v] for v in ['mix','within','joint']],[80,0,0])
        self.assertEqual([z[k]['expense_k'] for k in ['plan','actual']],[800,1600])
    def test_lower(self):
        a=f.report()['cut']
        self.assertEqual([a[k] for k in ['mix','within','joint']],[80,-10,-10])
    def test_growth(self):
        g=f.report()['growth']
        self.assertEqual(g['size_first_k'],[400,900])
        self.assertEqual(g['size_last_k'],[600,700])
    def test_reversal(self):
        a,b=f.load()
        self.assertEqual((a['margin_bp'],b['margin_bp']),(420,360))
        self.assertTrue(all(y>x for x,y in zip(a['margin'],b['margin'])))
    def test_boundary(self):self.assertEqual(f.report()['sweep'][24:27],[424,420,416])
    def test_denominator(self):
        self.assertRaises(Hold,f.book,(0,0,520),(0,400,520),0)
        self.assertRaises(Hold,f.book,(80,0,520),(40,400,520),100)
    def test_missing_row(self):
        self.assertRaises(Hold,f.load,f.read()[1:])
        self.assertRaises(Hold,f.load,f.read()*2)
    def test_missing_quote(self):
        x=f.read()
        x[0]['cost_bp']=''
        self.assertRaises(Hold,f.load,x)
    def test_label(self):
        x=f.read()
        x[0]['product']='unused'
        self.assertRaises(Hold,f.load,x)
    def test_tables(self):
        a=f.flows(80,20,60,40)
        self.assertEqual(len(a),21)
        self.assertEqual(a[10],((50,30),(10,10)))
    def test_change(self):
        a=f.flows(30,70,60,40)
        self.assertEqual(len(a),31)
        self.assertEqual(a[0],((30,0),(30,40)))
    def test_incomplete(self):self.assertRaises(Hold,f.flows,30,70,60,50)
    def test_constant_shift(self):
        x=f.read()
        for r in x:r['cost_bp']=str(100+int(r['cost_bp']))
        self.assertEqual(f.bridge(*f.load(x))['mix'],80)
