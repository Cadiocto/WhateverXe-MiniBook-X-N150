import copy
import unittest
from clients import PINS, CLIENTS, validate


class Clients(unittest.TestCase):
    def setUp(self):
        self.stock = {'libdrm':dict(status='LINK_FAILED',flags=['-ldrm'],
                                    diagnostic='drm.h: No such file or directory'),
                      'gl':dict(flags=['-lGL']),'glx':dict(status='NO_PC_MATCH')}
        clients = {k:dict(rc=0,source=pc,header=h,symbol=s,undefined_symbol=s,
                          needed=[lib],stock_flags=self.stock[pc]['flags'],
                          extra_include='sdk/drm' if pc=='libdrm' else None)
                   for k,(pc,h,s,lib) in CLIENTS.items()}
        self.result = dict(pins=PINS.copy(),executed=False,clients=clients,
                           system_pair={'drm.h':False,'drm_mode.h':False})

    def test_require_link_and_symbol(self):
        validate(self.result,self.stock)
        for key in CLIENTS:
            for field,value in [('rc',1),('needed',[]),('undefined_symbol',None),
                                ('extra_include','/usr/local'),('stock_flags',[])]:
                bad=copy.deepcopy(self.result)
                bad['clients'][key][field]=value
                with self.assertRaises(ValueError):
                    validate(bad,self.stock)

    def test_require_unmodified_control(self):
        self.stock['libdrm']['status']='LINKED'
        with self.assertRaises(ValueError):
            validate(self.result,self.stock)
