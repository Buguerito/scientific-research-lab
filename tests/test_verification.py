import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import sympy as sp
from lab.store import KINDS
from lab.verification import numerical as num, spectral as spec, symbolic as sym, run


class VerificationTests(unittest.TestCase):
    def test_units_and_conditioning(self):
        from sympy.physics.units import meter, second
        self.assertEqual(sym.dimensions(meter,second)["status"],"FAILED")
        self.assertEqual(num.sensitivity([[1,0],[0,0]],[1,0],[0,1],10)["status"],"INCONCLUSIVE")
        self.assertEqual(num.sensitivity([[1,0],[0,0.001]],[1,0],[0,1],10)["status"],"FAILED")
        self.assertEqual(spec.resolvent_probe([[1]],[],0.1)["status"],"NOT_APPLICABLE")
        with patch("lab.verification.symbolic.shutil.which",return_value=None):
            self.assertEqual(sym.wolfram_control()["status"],"NOT_RUN")

    def test_symbolic(self):
        x = sp.Symbol("x",real=True)
        self.assertEqual(sym.identity(sp.sqrt(x*x),x)["status"],"INCONCLUSIVE")
        self.assertEqual(sym.identity(sp.sqrt(x*x),x,sp.Q.positive(x))["status"],"PASSED")
        self.assertEqual(sym.identity(1,2)["status"],"FAILED")
        self.assertEqual(sym.identity(sp.Float(1),1)["status"],"INCONCLUSIVE")
        for name,expr,args,expected in [
            ("limit",sp.sin(x)/x,(x,0),1), ("integral",x,(x,),x**2/2),
            ("derivative",x**2,(x,),2*x), ("determinant",sp.eye(2),(),1),
            ("substitute",x**2,({x:-x},),x**2)]:
            self.assertEqual(sym.transform(expr,name,args,expected)["status"],"PASSED")

    def test_numeric(self):
        self.assertEqual(num.compare([0,1e6],[1,1e6],0,1e-4)["status"],"FAILED")
        self.assertEqual(num.compare(0,0,0,0)["relative_error"],None)
        self.assertEqual(num.compare(np.inf,np.inf,0,0)["status"],"FAILED")
        self.assertEqual(num.high_precision("1.00000000000000000001","1","1e-21",60)["status"],"FAILED")
        self.assertEqual(num.convergence([1,0,0],[3,2,1],1)["status"],"INCONCLUSIVE")
        self.assertEqual(num.convergence([1,2,3],[3,2,1],1)["status"],"FAILED")
        for ref,tol in (([1,2],0),([1],-1),([1],float("nan"))):
            with self.assertRaises(ValueError):
                num.compare([1],ref,tol,0)

    def test_singular_and_spurious(self):
        s = spec.spectrum([np.eye(2),np.diag([1,0])])
        self.assertEqual(s["infinite"],1)
        self.assertEqual(s["indeterminate"],0)
        z = [[[0]],[[0]]]
        self.assertEqual(spec.equivalent(z,z,1e-8,0)["status"],"INCONCLUSIVE")
        self.assertEqual(spec.match([1],[1,2],0,0)["status"],"INCONCLUSIVE")
        self.assertEqual(spec.match([1j,-1j],[-1j,1j],0,0)["details"]["unstable_if_exp_minus_iwt"].size,1)
        self.assertEqual(spec.equivalent([[[1]],[[0]],[[1]]],[[[-1]],[[0]],[[1]]],1e-10,0)["status"],"FAILED")

    def test_sensitivity(self):
        A = [[0,1e6],[0,0]]
        ans = spec.eigenpair([-np.array(A),np.eye(2)],1,[1,1e-6],1e-10)
        self.assertEqual(ans["status"],"PASSED")
        self.assertTrue(spec.resolvent_probe(A,[1],1e-5)["details"]["inside"][0])
        self.assertEqual(spec.eigenpair([A,np.eye(2)],0,[1,0],1e-9,[[1,0]])["status"],"FAILED")
        self.assertEqual(spec.eigenpair([A,np.eye(2)],0,[0,0],1e-9)["status"],"FAILED")

    def test_human_gate_untouched(self):
        with TemporaryDirectory() as tmp, patch("lab.verification.reports.project",return_value=Path(tmp)):
            human = Path(tmp)/"human.json"
            human.write_bytes(b"untouched")
            item = run("control",num.compare,assumptions="finite",domain="C",claim_id="claim-1",
                       actual=np.array([1j]),reference=np.array([1j]),atol=0,rtol=0)
            raw = Path(item["evidence"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),item["sha256"])
            data = json.loads(raw)
            self.assertNotIn("kind",data)
            self.assertNotIn(data["status"], KINDS)
            self.assertEqual(data["obtained"]["values"][0]["imag"],1)
            self.assertEqual(human.read_bytes(),b"untouched")
