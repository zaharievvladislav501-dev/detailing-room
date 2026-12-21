# The recording on the facility screen: the double, close, red-lit, as a security feed still.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
reset((1600, 900))
world_color((0.0, 0.0, 0.0), 0.0)
plane('bg', 40, 40, (0, 6, 5), mat('bg', (0.03, 0.03, 0.035), rough=0.9))
d = make_double(); face(d, 1, 'cold', 'neutral')
spot('rim', (-4, 4, 8), (0, 0, 4.7), 2500, (1.0, 0.06, 0.04), 40, 0.5)
area('key', (3, -8, 6), (0, 0, 4.7), 650, (0.6, 0.7, 1.0), 5)
c = camera('Cam', 70, (0, -11, 5.0), (0, 0, 4.85))
still(os.path.join(TEX, 'feed_raw.png'))
