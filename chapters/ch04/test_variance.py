import unittest
from desk import Hold
from precision import display,band,assess,run
from variance_lab import larch,notice,kestrel,drift,bridge

class Slide(unittest.TestCase):
    def test_sign(self):
        for v in range(-200,201):self.assertEqual(display(v,100),-display(-v,100))
    def test_ties(self):self.assertEqual([display(t,100) for t in (-1050,-950,-50,50,950,1050)],[-1100,-1000,-100,100,1000,1100])
    def test_negative(self):self.assertEqual(band(-1000,100),(-1049,-950))
    def test_zero(self):self.assertEqual(band(0,100),(-49,49))
    def test_identity(self):self.assertEqual(band(-99,1),(-99,-99))
    def test_odd(self):self.assertEqual(band(9,3),(8,10))
    def test_round_first(self):self.assertNotEqual(display(8950,100)-10000,display(8950-10000,100))
    def test_bad_band(self):self.assertRaises(Hold,band,10,100)
    def test_zero_step(self):self.assertRaises(Hold,display,0,0)
    def test_boolean(self):self.assertRaises(Hold,display,True,10)
    def test_float(self):self.assertRaises(Hold,assess,0,0,0,0.0)
    def test_negative_limit(self):self.assertRaises(Hold,assess,0,0,0,limit=-1)
    def test_exact(self):self.assertEqual(assess(-1000,-1000,0,-40),dict(possible=60,hits=50,below=10,state='undecided'))
    def test_conflict(self):self.assertEqual(assess(-1000,-1000,0,-50)['state'],'conflict')
    def test_derived(self):self.assertEqual(assess(-1000,-1000,None,-50)['state'],'refer')
    def test_interior(self):self.assertEqual(assess(-900,-900,0)['state'],'below')
    def test_all(self):self.assertEqual(assess(-1000,-1000,0)['hits'],4950)
    def test_offset(self):self.assertEqual(run()['cards'],81)

class TwoDesks(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(month=m,desk=d,actual=a,X=x,Y=y) for m,d,a,x,y in
           [('2026-01','East',2400,3000,2550),('2026-01','West',1600,1000,1750),
            ('2026-02','East',3300,3000,3200),('2026-02','West',900,1000,800)]]
    def test_first(self):self.assertEqual(larch('X'),dict(gaps=[0,200],bank_mae='100',desk_mae='400',months=2,desk_months=4))
    def test_second(self):self.assertEqual(larch('Y')['desk_mae'],'125')
    def test_opposite(self):self.assertEqual(larch('Y')['bank_mae'],'250')
    def test_order(self):self.assertEqual(larch('X',self.rows[::-1]),larch('X'))
    def test_service(self):self.assertRaises(Hold,larch,'Z')
    def test_missing(self):self.assertRaises(Hold,larch,'X',self.rows[1:])
    def test_duplicate(self):self.assertRaises(Hold,larch,'X',self.rows[:-1]+self.rows[:1])
    def test_type(self):
        self.rows[0]['X']=None
        self.assertRaises(Hold,larch,'X',self.rows)
    def test_month(self):
        self.rows[0]['month']='2027-01'
        self.assertRaises(Hold,larch,'Y',self.rows)
    def test_schema(self):
        self.rows[0]['unit']='pounds'
        self.assertRaises(Hold,larch,'Y',self.rows)
    def test_shift(self):
        for k in range(-600,601):
            self.rows[0]['X']=3000-k
            self.rows[1]['X']=1000+k
            r=larch('X',self.rows)
            self.assertEqual(r['gaps'],[0,200])
            if k==100:self.assertEqual(r['desk_mae'],'350')
            if k==600:self.assertEqual(r['desk_mae'],'100')

class Loan(unittest.TestCase):
    def test_early(self):self.assertEqual(kestrel(0,True),(120,130,-10))
    def test_mid(self):self.assertEqual(kestrel(15,True),(360,190,170))
    def test_end(self):self.assertEqual(kestrel(30,True),kestrel(30,False))
    def test_fixed(self):self.assertEqual(kestrel(15,False)[2],110)
    def test_late(self):self.assertEqual(notice('2026-05-28T12:01Z')['error'],-180)
    def test_available(self):self.assertEqual(notice('2026-05-28T12:00Z')['error'],0)
    def test_broken(self):self.assertEqual(notice('2026-05-28T12:00Z',30)['error'],180)
    def test_invalid_days(self):self.assertRaises(Hold,kestrel,31,True)
    def test_before(self):self.assertRaises(Hold,kestrel,-1,False)
    def test_untyped(self):self.assertRaises(Hold,kestrel,5,1)
    def test_scope(self):self.assertRaises(Hold,notice,'2025-05-28T12:00Z')
    def test_edge(self):
        self.assertTrue(notice('2026-05-28T12:01Z',17)['refer'])
        self.assertFalse(notice('2026-05-28T12:01Z',18)['refer'])

class Challenge(unittest.TestCase):
    def test_missing(self):self.assertIsNone(bridge(50,47,None,46,45)['interaction'])
    def test_additive(self):self.assertEqual(bridge(50,47,49,46,45)['interaction'],0)
    def test_cross(self):self.assertEqual(bridge(50,47,48,46,45)['interaction'],1)
    def test_reverse(self):self.assertEqual(bridge(50,47,48,46,45)['rate_first'],[-2,-2,-1])
    def test_skip(self):self.assertEqual(bridge(50,43,None,46,45)['volume_first'],[-7,3,-1])
    def test_unsupported(self):self.assertRaises(Hold,bridge,50,47,'',46,45)
    def test_original(self):self.assertEqual(drift()['errors'],[-400,-400])
    def test_changed(self):self.assertEqual(drift('S12')['flags'],['income'])
    def test_wrong(self):
        for v in ['S11','S12']:
            self.assertEqual(drift(v)['gap'],drift(v,move=True)['gap'])
            self.assertEqual(drift(v,move=True)['state'],'invalid classification')
            self.assertFalse(drift(v,move=True)['flags'])
    def test_late(self):self.assertEqual(drift('S12',True),dict(state='hold'))
    def test_resume(self):self.assertEqual(drift('S12',True,'2026-10-05T12:01Z'),drift('S12'))
    def test_unknown(self):self.assertRaises(Hold,drift,'S13')
