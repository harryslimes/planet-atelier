import math,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import analysis as an


def fib(n):
 i=np.arange(n)+.5;z=1-2*i/n;ph=i*math.pi*(3-math.sqrt(5));s=np.sqrt(1-z*z)
 return np.column_stack([s*np.sin(ph),z,s*np.cos(ph)])


def planet(radius,height,material,palette=((30,80,160),(90,150,70),(230,230,230))):
 """Outermost surface voxels of a planet r = R(1+height(d)) with material(d) per direction."""
 d=fib(int(12*radius*radius*4));top=np.rint(d*(radius*(1+height(d)))[:,None]).astype(int)
 top,idx=np.unique(top,axis=0,return_index=True)
 vox=np.column_stack([top,material(d[idx]),np.zeros(len(top),int)])
 return dict(title='t',status='complete',radius=radius,voxels=vox,materials=['ocean','land','snow'][:len(palette)] if len(palette)<=3 else [f'm{i}' for i in range(len(palette))],palette=np.asarray(palette,float))


CENTRES=np.array([[1,0,0],[0,.6,.8],[-.7,-.5,.5]],float)
def continents(d):return np.max(d@CENTRES.T,axis=1)
_W=np.random.default_rng(5);_K=_W.normal(size=(300,3));_K/=np.linalg.norm(_K,axis=1)[:,None];_F=np.exp(_W.uniform(np.log(2),np.log(60),300));_P=_W.uniform(0,2*np.pi,300)
def smooth_height(d):
 """Realistic relief (~3% of radius): continents plus fractal detail with power falling as frequency^-2."""
 return .025*np.tanh((continents(d)-.72)*10)+.004*(np.cos((d@_K.T)*_F+_P)/_F**.5).sum(1)/np.sqrt((1/_F).sum())*4
def smooth_material(d):return np.where(continents(d)>.7,np.where(np.abs(d[:,1])>.8,2,1),0)


class SphericalHarmonicTests(unittest.TestCase):
 def test_round_trip(self):
  g=an.grid_geometry(48);L=24;rng=np.random.default_rng(0);a=np.zeros((L+1,L+1),complex)
  for l in range(L+1):a[l,0]=rng.normal();a[l,1:l+1]=rng.normal(size=l)+1j*rng.normal(size=l)
  b=an.sh_analyse(an.sh_synthesise(a,g),g,L)
  self.assertLess(np.abs(a-b).max(),1e-8)


class TopologyTests(unittest.TestCase):
 def test_euler_characteristic(self):
  g=an.grid_geometry(48);lat=np.degrees(g['lat'])[:,None]*np.ones((1,96))
  self.assertEqual(an.euler_characteristic(np.ones((48,96),bool)),2)
  self.assertEqual(an.euler_characteristic(lat>60),1)                   # polar cap: disc
  self.assertEqual(an.euler_characteristic(np.abs(lat)<20),0)           # equatorial band: annulus
  self.assertEqual(an.euler_characteristic(np.abs(lat)>60),2)           # two caps
 def test_persistence_counts_separate_peaks(self):
  x=np.zeros((24,48));x[8,10]=3;x[16,30]=2;x[12,20]=.2
  self.assertEqual(an.persistence_counts(x,.5),1)                       # global max is not counted; the small bump is noise


class InvarianceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.small=an.analyse(planet(64,smooth_height,smooth_material),96)['metrics']
  cls.large=an.analyse(planet(256,smooth_height,smooth_material),96)['metrics']
 def test_voxel_count_does_not_drive_metrics(self):
  self.assertGreater(self.large['voxels'],12*self.small['voxels'])
  for key,tol in [('spectral_slope',.35),('large_scale_share',.03),('correlation_length',3),('scale_entropy',.05),('mi_short',.05),('mi_long',.02),
                  ('intricacy',.1*self.large['intricacy']),('land_fraction',.01),('randomness',.05),('zonality',.02)]:
   self.assertLess(abs(self.small[key]-self.large[key]),tol,key)
 def test_noise_is_not_structure(self):
  rng=np.random.default_rng(1)
  noisy=an.analyse(planet(80,lambda d:.02*rng.random(len(d)),lambda d:rng.integers(0,3,len(d))),96)['metrics']
  self.assertLess(noisy['mi_short'],.05);self.assertGreater(self.small['mi_short'],.3)
  self.assertGreater(noisy['randomness'],.8);self.assertLess(self.small['randomness'],.5)
  self.assertLess(noisy['spectral_slope'],1);self.assertGreater(self.small['spectral_slope'],2)
 def test_near_duplicate_shades_merge(self):
  pal=((30,80,160),(90,150,70),(230,230,230),(92,151,72))
  split=lambda d:np.where((smooth_material(d)==1)&(d[:,0]>0),3,smooth_material(d))
  m=an.analyse(planet(60,smooth_height,split,pal),96)['metrics']
  self.assertEqual(m['color_classes'],3);self.assertEqual(m['materials_used'],4)
  base=an.analyse(planet(60,smooth_height,smooth_material),96)['metrics']
  self.assertLess(abs(m['intricacy']/base['intricacy']-1),.01)       # only argmax ties may differ
 def test_under_resolved_planet_is_flagged(self):
  self.assertTrue(self.small['resolved'])
  self.assertFalse(an.analyse(planet(40,smooth_height,smooth_material),96)['metrics']['resolved'])
  self.assertEqual(an.best_grid([40,256]),48);self.assertEqual(an.best_grid([64,256]),96);self.assertEqual(an.best_grid([130]),192)
 def test_smooth_coast_dimension_near_one(self):
  self.assertLess(abs(self.large['coast_dimension']-1),.15)


if __name__=='__main__':unittest.main()
